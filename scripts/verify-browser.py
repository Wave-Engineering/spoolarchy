"""Run against disposable, loopback-only fixtures. Requires Chromium and Playwright."""

import os
import re
import secrets
import shutil
import socket
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports/browser"
REPORTS.mkdir(parents=True, exist_ok=True)


@contextmanager
def fixture(failure):
    token = secrets.token_urlsafe()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    with subprocess.Popen(
        [str(ROOT / ".venv/bin/python"), "-m", "tests.browser.server"],
        cwd=ROOT,
        env=dict(
            os.environ,
            TRIAL_TOKEN=token,
            TRIAL_PORT=str(port),
            TRIAL_FAILURE="1" if failure else "",
        ),
    ) as server:
        try:
            for _ in range(100):
                assert server.poll() is None
                try:
                    with urlopen(origin + "/healthz", timeout=1) as response:
                        assert response.status == 200
                    break
                except URLError:
                    time.sleep(0.1)
            else:
                raise AssertionError("fixture startup timeout")
            yield origin, token
        finally:
            server.terminate()
            server.wait(timeout=10)


def check_brand(page):
    """Resolve tokens in Chromium and verify the actual font faces used by each role."""
    page.evaluate(
        """async () => {
          const root = getComputedStyle(document.documentElement);
          const probe = document.createElement("span");
          document.body.append(probe);
          function role(selector, prop, name, pseudo = null) {
            const token = "--" + name;
            if (!root.getPropertyValue(token).trim()) throw Error("Missing " + token);
            probe.style[prop] = "var(" + token + ")";
            const expected = getComputedStyle(probe)[prop];
            const actual = getComputedStyle(document.querySelector(selector), pseudo)[prop];
            if (!expected || actual !== expected)
              throw Error(selector + " " + prop + ": " + actual + " != " + expected);
          }
          role("body", "backgroundColor", "color-surface-900");
          role("body", "color", "color-text-100");
          role("#console .panel", "backgroundColor", "color-surface-800");
          role("#console .panel", "paddingTop", "spacing-6");
          role("#create", "backgroundColor", "color-brand-cyan");
          role("#create", "color", "color-text-inverse");
          role(".masthead", "backgroundImage", "gradient-signature", "::after");
          role("#inventory .badge.available", "color", "color-semantic-success");
          await document.fonts.ready;
          for (const [selector, font, size, name] of [
            ["h1", "display", "xl", "Outfit"],
            ["body", "body", "base", "Plus Jakarta Sans"],
            ["#inventory code", "mono", "sm", "JetBrains Mono"]
          ]) {
            role(selector, "fontFamily", "font-" + font);
            role(selector, "fontSize", "font-size-web-" + size);
            const style = getComputedStyle(document.querySelector(selector));
            const spec = style.fontWeight + " " + style.fontSize + ' "' + name + '"';
            if (!document.fonts.check(spec)) throw Error("Font unavailable " + spec);
            const faces = await document.fonts.load(spec, "Spoolarchy 123");
            if (!faces.length || !faces.every(face => face.status === "loaded"))
              throw Error("Unloaded face " + spec);
          }
          probe.remove();
        }"""
    )
    print("Verified brand colors, spacing, gradient and loaded display, body and code faces")


def check_contrast(page, state, selectors, *, indicator="color"):
    """Sample rendered controls and text, including inherited and transparent surfaces."""
    ratios = page.evaluate(
        """({selectors, indicator}) => {
          const focus = indicator === "outlineColor";
          const ctx = document.createElement('canvas').getContext('2d');
          function luminance(colors) {
            ctx.clearRect(0, 0, 1, 1);
            for (const color of colors) {
              ctx.fillStyle = color;
              ctx.fillRect(0, 0, 1, 1);
            }
            const pixel = ctx.getImageData(0, 0, 1, 1).data;
            if (pixel[3] !== 255) throw Error("Missing opaque base");
            const [r,g,b] = Array.from(pixel, c => {
              const n = c / 255;
              return n <= 0.04045 ? n/12.92 : ((n+0.055)/1.055)**2.4;
            });
            return 0.2126*r + 0.7152*g + 0.0722*b;
          }
          const ratios = {};
          for (const selector of selectors) {
            const el = document.querySelector(selector);
            if (!el || !el.getClientRects().length) throw Error("No visible " + selector);
            const style = getComputedStyle(el);
            if (focus && (style.outlineStyle === "none" || parseFloat(style.outlineWidth) < 2))
              throw Error("Missing keyboard outline");
            if (indicator === "borderTopColor" && parseFloat(style.borderTopWidth) < 1)
              throw Error("Missing control border");
            const surface = [];
            for (let n = indicator === "color" ? el : el.parentElement; n; n = n.parentElement)
              surface.unshift(getComputedStyle(n).backgroundColor);
            const a = luminance([...surface, style[indicator]]);
            const b = luminance(surface);
            ratios[selector] = (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
          }
          return ratios;
        }""",
        {"selectors": selectors, "indicator": indicator},
    )
    minimum = min(ratios.values())
    assert minimum >= (4.5 if indicator == "color" else 3), (state, ratios)
    print("Minimum contrast", state, round(minimum, 2))


def check_dialog(page):
    """Exercise the add dialog in the narrow layout using only keyboard navigation."""
    page.set_viewport_size({"width": 375, "height": 760})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    inventory = page.locator("#inventory")
    assert inventory.evaluate("(el) => el.scrollWidth <= el.clientWidth")
    expect(inventory.get_by_role("columnheader", name="Native ID")).to_have_count(1)
    expect(inventory.get_by_role("row")).to_have_count(3)
    expect(inventory.locator(".column-label").first).to_be_visible()
    check_contrast(page, "mobile labels", ["#inventory .column-label"])
    page.screenshot(path=REPORTS / "source-narrow.png", full_page=True)
    page.locator("#search").focus()
    page.keyboard.press("Tab")
    expect(page.get_by_role("button", name="Refresh inventory")).to_be_focused()
    page.keyboard.press("Tab")
    opener = page.get_by_role("button", name="Add filament")
    expect(opener).to_be_focused()
    check_contrast(page, "keyboard focus", [":focus-visible"], indicator="outlineColor")
    page.keyboard.press("Enter")
    modal = page.get_by_role("dialog", name="Add filament")
    expect(modal).to_be_visible()
    expect(page.get_by_label("Product key")).to_be_focused()
    page.keyboard.press("Tab")
    expect(modal.get_by_role("combobox", name="Availability")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(page.get_by_label("Product key")).to_be_focused()
    assert modal.evaluate("(dialog) => dialog.scrollWidth <= dialog.clientWidth")
    check_contrast(page, "dialog", ["#editor label", "#editor input", "#editor .muted"])
    page.screenshot(path=REPORTS / "dialog-narrow.png")
    page.keyboard.press("Escape")
    expect(modal).to_be_hidden()
    expect(opener).to_be_focused()
    page.set_viewport_size({"width": 1280, "height": 900})


def trial(browser, failure):
    with fixture(failure) as (origin, token):
        context = browser.new_context(
            viewport={"width": 1280, "height": 900}, reduced_motion="reduce"
        )
        page = context.new_page()
        page.set_default_timeout(4000)
        errors = []
        trace = []
        assets = set()

        def inspect(route):
            req = route.request
            if not req.url.startswith(origin + "/") or token in req.url:
                errors.append("unexpected destination")
                route.abort()
                return
            path = req.url[len(origin) :]
            if req.resource_type in ("stylesheet", "font"):
                assets.add(path)
            if path.startswith("/api/"):
                if req.headers.get("authorization") != "Bearer " + token:
                    errors.append("missing operator authorization")
                trace.append((req.method, path))
            route.continue_()

        context.route("**/*", inspect)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(origin)
        check_contrast(page, "login", ["h1", "#login-form .muted", "#login-form button"])
        page.screenshot(path=REPORTS / "login.png", full_page=True)
        page.keyboard.press("Tab")
        expect(page.get_by_role("link", name="Skip to console")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.get_by_label("Operator token")).to_be_focused()
        page.keyboard.insert_text(token)
        page.keyboard.press("Enter")
        expect(page.locator("#inventory")).to_contain_text("90071992547409931234")
        expect(page.locator("#console")).not_to_have_attribute("aria-busy", "true")
        expect(page.locator("#inventory .badge").first).to_have_text("available")
        check_brand(page)
        assert assets == {
            "/brand/tokens.css",
            "/style.css",
            "/fonts/Outfit-variable.woff2",
            "/fonts/JetBrainsMono-variable.woff2",
            "/fonts/PlusJakartaSans-variable.woff2",
        }, assets
        print("Verified same-origin assets", sorted(assets))
        assert not page.locator("#token").input_value()
        assert token not in page.content()
        assert (
            not page.evaluate("localStorage.length+sessionStorage.length")
            and not context.cookies()
        )
        assert not page.locator("#inventory pla").count()
        context.grant_permissions(["clipboard-read", "clipboard-write"], origin=origin)
        for identity in ("90071992547409931234", "04fdbf8a-25a2-46d0-8400-089d2feef54a"):
            page.locator("#search").fill(identity)
            expect(page.locator("#inventory tbody tr")).to_have_count(1)
            expect(page.locator("#inventory code")).to_have_text(identity)
            copy = page.get_by_role("button", name="Copy ID")
            expect(copy).to_have_accessible_name(re.compile(re.escape(identity) + "$"))
            copy.focus()
            page.keyboard.press("Enter")
            page.wait_for_function(
                "async value => (await navigator.clipboard.readText()) === value", arg=identity
            )
        page.locator("#search").fill("")
        page.screenshot(path=REPORTS / "source.png", full_page=True)
        check_contrast(
            page,
            "source",
            [
                "body",
                "#console .panel",
                "#create",
                "#search",
                "#refresh",
                "#inventory .muted",
                "#inventory .badge",
                "#inventory .quiet",
            ],
        )
        check_contrast(
            page, "control borders", ["#search", "#refresh", "#create"], indicator="borderTopColor"
        )
        if not failure:
            check_dialog(page)
        expect(page.locator("#console")).not_to_have_attribute("aria-busy", "true")
        page.locator("#create").focus()
        page.keyboard.press("Enter")
        page.get_by_label("Product key").fill("sku:blue")
        page.get_by_label("TD", exact=True).fill("2")
        page.get_by_role("button", name="Save").click()
        status = page.locator("#status")
        if failure:
            expect(status).to_contain_text("indeterminate")
            expect(page.locator("#inventory")).not_to_contain_text("sku:blue")
            check_contrast(page, "uncertain", ["#status"])
            page.screenshot(path=REPORTS / "uncertain.png", full_page=True)
        else:
            row = page.locator("#inventory tbody tr").filter(has_text="sku:blue")
            expect(row).to_be_visible()
            row.get_by_text("Edit", exact=True).click()
            page.get_by_label("TD", exact=True).fill("3")
            page.get_by_role("button", name="Save").click()
            expect(row).to_contain_text("TD · 3")
            expect(page.locator("#inventory")).to_be_focused()
            remove = row.get_by_role("button", name=re.compile("Delete .*sku:blue"))
            remove.focus()
            page.keyboard.press("Space")
            modal = page.get_by_role("dialog", name="Delete filament")
            expect(modal.get_by_role("button", name="Cancel")).to_be_focused()
            expect(modal).to_have_accessible_description(re.compile("sku:blue.*Native ID"))
            page.keyboard.press("Enter")
            expect(remove).to_be_focused()
            page.keyboard.press("Enter")
            page.get_by_text("Confirm delete", exact=True).click()
            expect(status).to_contain_text("delete · confirmed")
            expect(row).to_have_count(0)
            # A second operator changes the scope after this page opens the dialog.
            page.locator("#create").click()
            page.get_by_label("Product key").fill("sku:stale")
            source = origin + "/api/v1/sovereign/inventory"
            headers = {"Authorization": "Bearer " + token}
            live = context.request.get(source, headers=headers)
            headers["If-Inventory-Revision"] = live.headers["inventory-revision"]
            assert (
                context.request.post(
                    source, headers=headers, data={"key": "sku:concurrent"}
                ).status
                == 201
            )
            page.get_by_role("button", name="Save").click()
            expect(status).to_contain_text("stale snapshot")
            expect(page.locator("#inventory")).to_contain_text("sku:concurrent")
            expect(page.locator("#inventory")).not_to_contain_text("sku:stale")
            page.locator("#run").click()
            expect(page.locator("#run-status")).to_contain_text("missing_required_property")
            page.locator("#realms button").filter(has_text="local").click()
            expect(page.locator("#details")).to_contain_text("Comparison · stale")
            expect(page.locator("#create")).to_be_hidden()
            check_contrast(page, "vassal", ["#details .notice", "#details .muted"])
            page.screenshot(path=REPORTS / "vassal.png", full_page=True)
            page.locator("#details button").click()
            expect(page.locator("#console")).not_to_have_attribute("aria-busy", "true")
            page.locator("summary").click()
            expect(page.locator("#settings")).to_contain_text("sovereign_id")
            page.screenshot(path=REPORTS / "settings.png", full_page=True)
            page.locator("#realms button").filter(has_text="expired").click()
            expect(status).to_contain_text("authorization required")
            page.set_viewport_size({"width": 375, "height": 760})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            check_contrast(page, "expired", ["#status.error", "#settings pre"])
            page.screenshot(path=REPORTS / "expired.png", full_page=True)
            assert ("POST", "/api/v1/realms/local/connect") in trace
        writes = [
            m for m, p in trace if m != "GET" and p.startswith("/api/v1/sovereign/inventory")
        ]
        assert writes == (["POST"] if failure else ["POST", "PATCH", "DELETE", "POST"]), writes
        assert not any(
            m != "GET"
            and not p.endswith("/connect")
            and (p.endswith("/settings") or "/realms/" in p)
            for m, p in trace
        )
        page.locator("#logout").click()
        expect(page.locator("#console")).to_be_hidden()
        expect(page.get_by_label("Operator token")).to_be_focused()
        assert "90071992547409931234" not in page.content()
        assert (
            not page.evaluate("localStorage.length+sessionStorage.length")
            and not context.cookies()
        )
        print("Passed browser trial", writes)
        assert not errors, errors
        context.close()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.getenv("SPOOLARCHY_BROWSER")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
    )
    try:
        trial(browser, False)
        trial(browser, True)
    finally:
        browser.close()
