"""Same checks for installed wheel and running image, only on synthetic loopback profiles."""

import json
import os
import re
import sys
import time
from http.client import HTTPConnection
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
url = sys.argv[1]
match = re.fullmatch(r"http://127\.0\.0\.1:([0-9]+)", url)
assert match
port = int(match[1])
token = Path(os.environ["SPOOLARCHY_API_TOKEN_FILE"]).read_text().rstrip("\r\n")
assert token


def check(route, status=200, *, method="GET", auth=True, asset=False):
    client = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Authorization": "Bearer " + token} if auth else {}
        client.request(method, route, headers=headers)
        response = client.getresponse()
        body = response.read()
        assert token.encode() not in body and b"personal_library.json" not in body
        assert response.status == status, (route, response.status, status)
        if status != 200:
            assert response.getheader("Inventory-Revision") is None
        if asset:
            name = route[1:] or "index.html"
            web = Path(__file__).resolve().parents[1] / "src/spoolarchy/web"
            assert body == (web / name).read_bytes()
            policy = response.getheader("Content-Security-Policy", "")
            assert "default-src 'none'" in policy and "font-src 'self'" in policy
            return
        return json.loads(body)
    finally:
        client.close()


for _ in range(100):
    try:
        assert check("/healthz", auth=False) == {"status": "ok"}
        break
    except ConnectionRefusedError:
        time.sleep(0.1)
else:
    raise AssertionError("loopback server unavailable")
for route in (
    "/",
    "/style.css",
    "/app.js",
    "/brand/tokens.css",
    "/fonts/Outfit-variable.woff2",
    "/fonts/PlusJakartaSans-variable.woff2",
    "/fonts/JetBrainsMono-variable.woff2",
):
    check(route, auth=False, asset=True)
for route in ("/brand/NOTICE", "/brand/manifest.json"):
    check(route, 404, auth=False)
print("Served shell, token CSS and three fonts match the source bytes")
check("/api/v1/settings", 401, auth=False)
settings = check("/api/v1/settings")
assert settings["sovereign_id"] == "source"
assert {r["id"] for r in settings["realms"]} == {"source", "target"}
for realm in settings["realms"]:
    assert realm["strategy"] == "hueforge" and realm["access"] == "ready"
    assert realm["capabilities"]["write_mode"] == "disabled"
    check("/api/v1/realms/" + realm["id"] + "/inventory", 503)
check("/api/v1/sovereign/inventory", 503)
initial = check("/api/v1/reconciliations/current")
assert initial["latest"] is None and initial["current"] is None and not initial["pending"]
check("/api/v1/reconciliations", 202, method="POST")
for _ in range(100):
    report = check("/api/v1/reconciliations/current")
    if report["latest"]:
        assert report["latest"]["state"] == "blocked"
        assert not any(w["outcomes"] for w in report["latest"]["work"])
        break
    time.sleep(0.05)
else:
    raise AssertionError("no terminal report")
print("HueForge artifact parity passed with unverified authority blocked")
