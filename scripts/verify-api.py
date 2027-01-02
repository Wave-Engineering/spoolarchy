"""Exercise the installed entry point over TCP without a real operator or provider."""

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

fixtures = Path(__file__).resolve().parents[1] / "tests/fixtures/hueforge"

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    target = shutil.copytree(fixtures, root / "Filaments")
    original = (target / "personal_library.json").read_bytes()
    token = secrets.token_urlsafe(32)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    config = root / "smoke.toml"
    config.write_text(f"""
sovereign_id = "cloud"
[server]
port = {port}
[[realms]]
id = "cloud"
strategy = "bambu_cloud"
[realms.settings]
expected_account_id = "smoke-account"
[[realms]]
id = "local"
strategy = "hueforge"
[realms.settings]
filaments_dir = {json.dumps(str(target))}
""")
    url = f"http://127.0.0.1:{port}"
    with (
        subprocess.Popen(
            [str(Path(sys.executable).with_name("spoolarchy")), "serve", "--config", str(config)],
            env={
                k: v
                for k, v in dict(os.environ, SPOOLARCHY_API_TOKEN=token).items()
                if k != "SPOOLARCHY_API_TOKEN_FILE"
            },
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ) as server,
        httpx.Client(base_url=url, trust_env=False) as api,
    ):
        try:
            for _ in range(100):
                assert server.poll() is None, "installed server exited early"
                try:
                    assert api.get("/healthz").json() == {"status": "ok"}
                    break
                except httpx.ConnectError:
                    time.sleep(0.1)
            else:
                raise AssertionError("installed server startup timeout")
            for path in ("/", "/style.css", "/app.js"):
                asset = api.get(path)
                assert asset.status_code == 200 and asset.content
                assert "default-src 'none'" in asset.headers["content-security-policy"]
                assert token not in asset.text
            assert api.get("/api/v1/settings").status_code == 401
            api.headers["Authorization"] = f"Bearer {token}"
            for path in ("settings", "realms", "openapi.json", "reconciliations/current"):
                r = api.get("/api/v1/" + path)
                assert r.status_code == 200, (path, r.status_code)
                assert not any(x in r.text for x in (token, str(target), "smoke-account"))
            r = api.get("/api/v1/sovereign/inventory")
            assert r.status_code == 503 and "inventory-revision" not in r.headers
            r = api.get("/api/v1/realms/local/inventory")
            assert r.status_code in (409, 503) and "inventory-revision" not in r.headers
            assert api.post("/api/v1/reconciliations").status_code == 202
            for _ in range(100):
                report = api.get("/api/v1/reconciliations/current").json()
                if report["latest"]:
                    assert report["latest"]["state"] == "blocked"
                    break
                time.sleep(0.05)
            else:
                raise AssertionError("no terminal report")
        finally:
            server.terminate()
            output, _ = server.communicate(timeout=10)
            assert token.encode() not in output
    assert original == (target / "personal_library.json").read_bytes()
    print("Installed API smoke passed")

    source = shutil.copytree(fixtures, root / "Source")
    config.write_text(f"""
sovereign_id = "source"
[server]
port = {port}
[[realms]]
id = "source"
strategy = "hueforge"
[realms.settings]
filaments_dir = {json.dumps(str(source))}
[[realms]]
id = "target"
strategy = "hueforge"
[realms.settings]
filaments_dir = {json.dumps(str(target))}
""")
    secret = root / "operator"
    secret.write_text(token)
    env = dict(os.environ, SPOOLARCHY_API_TOKEN_FILE=str(secret))
    env.pop("SPOOLARCHY_API_TOKEN", None)
    for _ in range(2):
        with subprocess.Popen(
            [str(Path(sys.executable).with_name("spoolarchy")), "serve", "--config", str(config)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ) as server:
            try:
                subprocess.run(
                    [sys.executable, "-I", str(Path(__file__).with_name("verify-hf.py")), url],
                    env=env,
                    check=True,
                    timeout=25,
                )
            finally:
                server.terminate()
                logs, _ = server.communicate(timeout=10)
                assert token.encode() not in logs
    for library in (source, target):
        assert original == (library / "personal_library.json").read_bytes()
