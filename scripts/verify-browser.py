"""Run against disposable, loopback-only fixtures. Requires Chromium and Playwright."""

import os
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


def trial(browser, failure):
    with fixture(failure) as (origin, token):
        context = browser.new_context(
            viewport={"width": 1280, "height": 900}, reduced_motion="reduce"
        )
        page = context.new_page()
        page.set_default_timeout(4000)
        errors = []
        trace = []

        def inspect(route):
            req = route.request
            if not req.url.startswith(origin + "/") or token in req.url:
                errors.append("unexpected destination")
                route.abort()
                return
            path = req.url[len(origin) :]
            if path.startswith("/api/"):
                if req.headers.get("authorization") != "Bearer " + token:
                    errors.append("missing operator authorization")
                trace.append((req.method, path))
            route.continue_()

        context.route("**/*", inspect)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(origin)
        page.locator("#token").fill(token)
        page.keyboard.press("Enter")
        expect(page.locator("#inventory")).to_contain_text("90071992547409931234")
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
            page.get_by_role("button", name="Copy ID").focus()
            page.keyboard.press("Enter")
            page.wait_for_function(
                "async value => (await navigator.clipboard.readText()) === value", arg=identity
            )
        page.locator("#search").fill("")
        page.screenshot(path=REPORTS / "source.png", full_page=True)
        # Measure the rendered system preview. This cannot establish brand conformance.
        contrast = page.evaluate("""() => {
          const ctx = document.createElement('canvas').getContext('2d');
          function luminance(color) {
            ctx.fillStyle = color;
            ctx.fillRect(0, 0, 1, 1);
            const rgb = ctx.getImageData(0, 0, 1, 1).data.slice(0, 3);
            const [r,g,b] = Array.from(rgb, c => {
              const n = c / 255;
              return n <= 0.04045 ? n/12.92 : ((n+0.055)/1.055)**2.4;
            });
            return 0.2126*r + 0.7152*g + 0.0722*b;
          }
          return ['body','.panel','#create','#search','#refresh'].map(selector => {
            const s = getComputedStyle(document.querySelector(selector));
            const a = luminance(s.color), b = luminance(s.backgroundColor);
            return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
          });
        }""")
        assert min(contrast) >= 4.5, contrast
        print("Minimum preview text contrast", round(min(contrast), 2))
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
            page.screenshot(path=REPORTS / "uncertain.png", full_page=True)
        else:
            row = page.locator("#inventory tbody tr").filter(has_text="sku:blue")
            expect(row).to_be_visible()
            row.get_by_text("Edit", exact=True).click()
            page.get_by_label("TD", exact=True).fill("3")
            page.get_by_role("button", name="Save").click()
            expect(row).to_contain_text("TD · 3")
            row.get_by_text("Delete", exact=True).click()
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
