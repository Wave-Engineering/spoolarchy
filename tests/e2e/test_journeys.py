"""Exercise the ASGI service through REST. Only external inventory and faults use fixtures."""

import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.config import RealmDefinition
from spoolarchy.models import (
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    WritePrecondition,
)
from spoolarchy.registry import Registration, Registry
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings

SOURCE = "/api/v1/sovereign/inventory"
RUNS = "/api/v1/reconciliations"
CURRENT = RUNS + "/current"
SETTINGS = "/api/v1/settings"
IDLE = {"current": None, "latest": None, "pending": False}


class Deployment:
    """Each start re-reads TOML and constructs new sessions over the external stores."""

    def __init__(self, root: Path, *names: str, automatic: bool = False):
        self.path = root / "deployment.toml"
        self.body = f"[triggers]\non_source_change = {str(automatic).lower()}\n" + "".join(
            f'[[realms]]\nid = "{name}"\nstrategy = "fixture"\nsettings.store = "{name}"\n'
            for name in names
        )
        self.stores: dict[str, FakeStrategy] = {}

    def connect(self, definition: RealmDefinition) -> FakeStrategy:
        adapter = FakeStrategy(definition)
        if previous := self.stores.get(definition.id):
            adapter.rows = previous.rows.copy()
            adapter.version = previous.version
        self.stores[definition.id] = adapter
        return adapter

    def start(self, sovereign: str) -> TestClient:
        self.path.write_text(f'sovereign_id = "{sovereign}"\n' + self.body)
        registry = Registry(fixture=Registration(FixtureSettings, self.connect))
        app = create_app(registry.check(self.path), SecretStr("operator"), registry)
        return TestClient(
            app,
            base_url="http://127.0.0.1:8080",
            headers={"Authorization": "Bearer operator"},
        )


def rows(api: TestClient, realm: str) -> list[dict[str, Any]]:
    response = api.get(f"/api/v1/realms/{realm}/inventory")
    assert response.status_code == 200
    records: list[dict[str, Any]] = response.json()["records"]
    return records


def write(api: TestClient, method: str, path: str, data: object = None) -> str:
    observed = api.get(SOURCE)
    assert observed.status_code == 200
    result = api.request(
        method,
        path,
        headers={"If-Inventory-Revision": observed.headers["Inventory-Revision"]},
        json=data,
    )
    assert result.status_code == (201 if method == "POST" else 200)
    assert result.json()["outcome"] == "confirmed"
    locator = result.json()["locator"]
    assert isinstance(locator, str)
    return SOURCE + "/" + locator


def finish(api: TestClient, *, after: str | None = None) -> dict[str, Any]:
    # Manual admission returns a correlation ID. For source-triggered runs,
    # wait for a different report from the one visible before the edit.
    if after is None:
        admitted = api.post(RUNS)
        assert admitted.status_code == 202
        run_id = admitted.json()["active_run_id"]
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        status = api.get(CURRENT).json()
        latest: dict[str, Any] | None = status["latest"]
        if (
            latest
            and latest["run_id"] != after
            and not status["current"]
            and not status["pending"]
        ):
            if after is None:
                assert latest["run_id"] == run_id
            return latest
        time.sleep(0.01)
    pytest.fail("No terminal report for the requested run")


def test_e2e01_authorized_crud_and_source_trigger(tmp_path: Path) -> None:
    site = Deployment(tmp_path, "a", "b", automatic=True)
    with pytest.raises(ValueError, match="sovereign"):
        site.start("missing")
    with site.start("a") as api:
        assert api.get(SETTINGS).json()["triggers"]["on_source_change"]
        assert api.patch(SETTINGS, json={"sovereign_id": "b"}).status_code == 405
        assert api.post("/api/v1/realms/b/inventory", json={}).status_code == 405
        revision = {"If-Inventory-Revision": api.get(SOURCE).headers["Inventory-Revision"]}
        unauthorized = {**revision, "Authorization": "Bearer invalid"}
        assert api.post(SOURCE, headers=unauthorized, json={"key": "sku:A"}).status_code == 401
        assert api.post(SOURCE, headers=revision, json={"key": "invalid"}).status_code == 422
        assert api.get(CURRENT).json() == IDLE and not rows(api, "a")

        path = write(api, "POST", SOURCE, {"key": "sku:A"})
        report = finish(api, after="")
        assert report["state"] == "complete"
        assert report["work"][0]["verification"] == "verified"
        assert [row["product"]["key"] for row in rows(api, "b")] == ["sku:A"]

        edit = {"fields": {"name": {"kind": "known", "value": "Jade"}}}
        assert api.patch(path, json=edit, headers=revision).status_code == 409
        write(api, "PATCH", path, edit)
        report = finish(api, after=report["run_id"])
        assert report["work"][0]["planned"] == {"update": 1}
        assert rows(api, "b")[0]["fields"]["name"]["value"] == "Jade"

        write(api, "DELETE", path)
        report = finish(api, after=report["run_id"])
        assert report["state"] == "complete" and report["work"][0]["planned"] == {"delete": 1}
        assert rows(api, "a") == rows(api, "b") == []


def test_e2e02_only_sovereign_changes_and_local_td_survives(tmp_path: Path) -> None:
    site = Deployment(tmp_path, "a", "b")
    with site.start("a") as api:
        original = site.path.read_text()
        path = write(api, "POST", SOURCE, {"key": "sku:A"})
        write(api, "POST", SOURCE, {"key": "sku:retired", "available": False})
        assert finish(api)["state"] == "complete"
        assert [row["product"]["key"] for row in rows(api, "b")] == ["sku:A"]
        # A measurement exists only in A when sovereignty changes.
        write(api, "PATCH", path, {"fields": {"td": {"kind": "known", "value": 2.5}}})

    with site.start("b") as api:
        assert site.path.read_text() == original.replace(
            'sovereign_id = "a"', 'sovereign_id = "b"'
        )
        assert api.get(CURRENT).json() == IDLE
        assert api.get(SETTINGS).json()["sovereign_id"] == "b"
        record = api.get(SOURCE).json()["records"][0]
        assert "td" not in record["fields"]
        change = {"fields": {"name": {"kind": "known", "value": "Renamed"}}}
        write(api, "PATCH", SOURCE + "/" + record["locator"], change)
        report = finish(api)
        assert report["state"] == "complete" and report["work"][0]["realm_id"] == "a"
        active, retired = rows(api, "a")
        assert active["fields"]["td"]["value"] == 2.5
        assert active["fields"]["name"]["value"] == "Renamed"
        assert retired["availability"] == "unavailable"
        assert len(rows(api, "b")) == 1 and "td" not in rows(api, "b")[0]["fields"]
        assert finish(api)["work"][0]["outcomes"] == {}


def test_e2e05_failures_recovery_and_verified_empty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = Deployment(tmp_path, "a", "b", "c")
    with site.start("a") as api:
        for key in ("sku:A", "sku:B"):
            write(api, "POST", SOURCE, {"key": key})
        a, b = site.stores["a"], site.stores["b"]
        a.complete = False
        assert finish(api)["state"] == "blocked"
        assert not rows(api, "b") and not rows(api, "c")
        a.complete = True

        create = b.create
        attempts: list[str] = []

        async def lose_reply(intent: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            attempts.append(intent.key)
            await create(intent, pre)
            raise TimeoutError

        monkeypatch.setattr(b, "create", lose_reply)
        report = finish(api)
        assert report["state"] == "incomplete"
        failed, independent = report["work"]
        assert failed["outcomes"] == {"indeterminate": 1}
        assert independent["verification"] == "verified"
        assert attempts == ["sku:A"] and len(rows(api, "c")) == 2
        persisted = rows(api, "b")
        assert len(persisted) == 1

    with site.start("a") as api:
        assert api.get(CURRENT).json() == IDLE
        assert rows(api, "b") == persisted
        recovered = finish(api)
        assert recovered["state"] == "complete"
        assert recovered["work"][0]["planned"] == {"noop": 1, "create": 1}
        assert recovered["work"][1]["outcomes"] == {}
        assert [row["product"]["key"] for row in rows(api, "b")] == ["sku:A", "sku:B"]

        for record in rows(api, "a"):
            write(api, "DELETE", SOURCE + "/" + record["locator"])
        source, target = site.stores["a"], site.stores["b"]
        source.complete = False
        assert finish(api)["state"] == "blocked"
        assert len(rows(api, "b")) == len(rows(api, "c")) == 2
        source.complete = True

        delete = target.delete

        async def drift(locator: NativeRecordIdentity, pre: WritePrecondition) -> MutationOutcome:
            outcome = await delete(locator, pre)
            source.version += 1
            return outcome

        with monkeypatch.context() as faults:
            faults.setattr(target, "delete", drift)
            stale = finish(api)
            assert stale["state"] == "incomplete" and "stale_snapshot" in stale["reasons"]
            assert len(rows(api, "b")) == 1 and len(rows(api, "c")) == 2
        assert finish(api)["state"] == "complete"
        assert rows(api, "a") == rows(api, "b") == rows(api, "c") == []
