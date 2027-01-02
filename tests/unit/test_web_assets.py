"""Public shell and authenticated API share one origin and no session cookies."""

import re
from importlib.resources import files

from fastapi.testclient import TestClient
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.config import RealmDefinition, RuntimeConfig
from tests.fixtures.fake_strategy import FIXTURES, FixtureSettings

BASE = "http://127.0.0.1:8080"
TOKEN = "only-in-the-operator-environment"
CONFIG = RuntimeConfig(
    sovereign_id="example",
    realms=(
        RealmDefinition(
            id="example", strategy="fixture", settings=FixtureSettings(store="hidden-scope")
        ),
    ),
)


def test_static_ui_contract() -> None:
    app = create_app(CONFIG, SecretStr(TOKEN), FIXTURES)
    with TestClient(app, base_url=BASE) as client:
        for path, name, mime in (
            ("/", "index.html", "text/html"),
            ("/app.js", "app.js", "text/javascript"),
            ("/style.css", "style.css", "text/css"),
        ):
            result = client.get(path)
            assert result.status_code == 200 and result.content
            assert result.content == files("spoolarchy").joinpath("web", name).read_bytes()
            assert result.headers["content-type"].partition(";")[0] == mime
            assert result.headers["cache-control"] == "no-store"
            assert result.headers["x-content-type-options"] == "nosniff"
            assert result.headers["referrer-policy"] == "no-referrer"
            assert result.headers["cross-origin-resource-policy"] == "same-origin"
            assert (
                "set-cookie" not in result.headers
                and "access-control-allow-origin" not in result.headers
            )
            policy = {
                part.strip() for part in result.headers["content-security-policy"].split(";")
            }
            assert {
                "default-src 'none'",
                "base-uri 'none'",
                "frame-ancestors 'none'",
                "form-action 'none'",
                "script-src 'self'",
                "style-src 'self'",
                "connect-src 'self'",
            } <= policy
            assert TOKEN not in result.text and "hidden-scope" not in result.text
            assert not re.search(
                r"\b(?:localStorage|sessionStorage|indexedDB|document\.cookie)\b",
                result.text,
                re.I,
            )
            assert not re.search(
                r"https?://|(?:href|src)\s*=\s*['\"]//|url\(\s*['\"]?//", result.text, re.I
            )
            assert path not in app.openapi()["paths"]
        assert client.get("/api/v1/settings").status_code == 401
        assert client.get("/api/v1/openapi.json").status_code == 401
        assert client.get("/", headers={"Origin": "https://foreign.example"}).status_code == 403
        assert client.get("/", headers={"Host": "foreign.example"}).status_code == 400
        assert client.get("/?token=hidden").status_code == 400
        assert client.post("/app.js").status_code == 405
        for path in (
            "/index.html",
            "/web/app.js",
            "/app.js.map",
            "/style.css/",
            "/brand/tokens.css",
            "/%2e%2e/cli.py",
            "/favicon.ico",
            "/missing",
        ):
            assert client.get(path, follow_redirects=False).status_code == 404
