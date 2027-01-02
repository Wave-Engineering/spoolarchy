"""Exercise the operator boundary with a disposable, isolated service lifespan."""

import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.api.auth import MAX_REQUEST, load_token
from spoolarchy.cli import main
from spoolarchy.config import RealmDefinition, RuntimeConfig, Server
from spoolarchy.core.coordinator import Busy
from tests.fixtures.fake_strategy import FIXTURES, FixtureSettings

BASE = "http://127.0.0.1:8080"
TOKEN = SecretStr("synthetic-operator")
AUTH = {"Authorization": f"Bearer {TOKEN.get_secret_value()}"}
SETTINGS = "/api/v1/settings"
SCHEMA = "/api/v1/openapi.json"
CONFIG = RuntimeConfig(
    sovereign_id="test",
    realms=(
        RealmDefinition(id="test", strategy="fixture", settings=FixtureSettings(store="private")),
    ),
)


def test_api_auth_and_redaction() -> None:
    app = create_app(CONFIG, TOKEN, FIXTURES)
    with TestClient(app, base_url=BASE) as client:
        service = app.state.service
        assert client.get("/healthz").json() == {"status": "ok"}
        for method, path in (
            ("GET", SCHEMA),
            ("GET", SETTINGS),
            ("GET", "/api/v1/realms"),
            ("POST", "/api/v1/realms/test/connect"),
            ("POST", "/api/v1/reconciliations"),
            ("DELETE", "/api/v1/sovereign/inventory/private"),
        ):
            result = client.request(method, path, content=b"private")
            assert result.status_code == 401 and result.headers["www-authenticate"] == "Bearer"
            assert "private" not in result.text
        for wrong in ("Basic private", "Bearer private", "Bearer", "Bearer  synthetic-operator"):
            assert client.get(SETTINGS, headers={"Authorization": wrong}).status_code == 401
        duplicate = list(AUTH.items()) * 2
        assert client.get(SETTINGS, headers=duplicate).status_code == 401
        assert client.get(SETTINGS, headers=AUTH | {"Origin": BASE}).status_code == 200
        docs = client.get(SCHEMA, headers=AUTH)
        assert docs.status_code == 200 and docs.headers["cache-control"] == "no-store"
        assert docs.json()["paths"][SETTINGS]["get"]["security"]
        assert TOKEN.get_secret_value() not in docs.text and "private" not in docs.text
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path, headers=AUTH).status_code == 404
    assert not hasattr(app.state, "service")
    assert (service.current, service.latest) == (None, None)
    with TestClient(app, base_url=BASE):
        assert app.state.service is not service


def test_host_origin_and_limits() -> None:
    for host in ("0.0.0.0", "*", "outside.example"):
        with pytest.raises(ValueError):
            create_app(CONFIG.model_copy(update={"server": Server(host=host)}), TOKEN, FIXTURES)
    with TestClient(create_app(CONFIG, TOKEN, FIXTURES), base_url=BASE, headers=AUTH) as client:
        for header, value in (
            ("Host", "other"),
            ("Host", "127.0.0.1:8888"),
            ("X-Forwarded-Host", "other"),
            ("Forwarded", "host=other"),
            ("Origin", "null"),
            ("Origin", "http://other"),
        ):
            res = client.get(SETTINGS, headers={header: value})
            assert res.status_code in (400, 403)
            assert "access-control-allow-origin" not in res.headers
        assert client.get(SETTINGS + "?token=private").status_code == 400
        path = "/api/v1/sovereign/inventory"
        assert client.post(path, content=b"x" * (MAX_REQUEST + 1)).status_code == 413
        assert client.post(path, content=iter([b"x" * MAX_REQUEST, b"x"])).status_code == 413
        assert client.post(path, content=b"{}").status_code == 415
        assert client.request("DELETE", path + "/private", json={}).status_code == 400
        assert client.post("/api/v1/reconciliations", json={}).status_code == 400
        for body in (b"{", b'{"a":{"field":1,"field":2}}', b'{"a":NaN}'):
            res = client.post(path, content=body, headers={"Content-Type": "application/json"})
            assert res.status_code == 400


def test_sanitized_exceptions_and_response_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app(CONFIG, TOKEN, FIXTURES)

    @app.post("/api/v1/test")
    async def test_route(data: dict[str, int]) -> str:
        if "busy" in data:
            raise Busy("private")
        if "large" in data:
            return "private" * 1000
        raise ValueError("private")

    monkeypatch.setattr("spoolarchy.api.auth.MAX_RESPONSE", 512)
    with TestClient(app, base_url=BASE, headers=AUTH) as client:
        for payload, status in (
            ({"field": "private"}, 422),
            ({"busy": 0}, 409),
            ({"large": 1}, 500),
            ({}, 500),
        ):
            response = client.post("/api/v1/test", json=payload)
            assert response.status_code == status and "private" not in response.text


def test_serve_and_operator_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    token, path = "SPOOLARCHY_API_TOKEN", "SPOOLARCHY_API_TOKEN_FILE"
    monkeypatch.delenv(token, raising=False)
    monkeypatch.delenv(path, raising=False)
    config = tmp_path / "test.toml"
    config.write_text(
        'sovereign_id="test"\n[[realms]]\nid="test"\nstrategy="fixture"\n'
        '[realms.settings]\nstore="private"\n'
    )
    monkeypatch.setattr(sys, "argv", ["spoolarchy", "serve", "--config", str(config)])
    run = Mock()
    monkeypatch.setattr("uvicorn.run", run)
    with pytest.raises(SystemExit):
        main(registry=FIXTURES)
    for bad in ("", "with spaces", "line\nbreak", "a" * 4097, "é"):
        monkeypatch.setenv(token, bad)
        with pytest.raises(ValueError):
            load_token()
    file = tmp_path / "token"
    file.write_bytes(b"private\r\n")
    monkeypatch.setenv(path, str(file))
    monkeypatch.setenv(token, "private")
    with pytest.raises(SystemExit):
        main(registry=FIXTURES)
    run.assert_not_called()
    monkeypatch.delenv(token)
    assert load_token().get_secret_value() == "private"
    main(registry=FIXTURES)
    run.assert_called_once()
    args = run.call_args
    assert isinstance(args.args[0], FastAPI)
    assert (
        args.kwargs["workers"] == 1
        and not args.kwargs["access_log"]
        and not args.kwargs["proxy_headers"]
    )
    captured = capsys.readouterr()
    assert "private" not in captured.out + captured.err
