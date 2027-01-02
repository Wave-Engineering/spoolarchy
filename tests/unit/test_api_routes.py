"""Operator-visible workflow with one isolated process and two synthetic stores."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.api.schemas import encode_locator
from spoolarchy.config import RealmDefinition, RuntimeConfig
from spoolarchy.core.service import InventoryService
from spoolarchy.models import MutationOutcome, NativeRecordIdentity
from tests.fixtures.fake_strategy import FIXTURES, FakeStrategy, FixtureSettings

SOURCE = "/api/v1/sovereign/inventory"
TARGET = "/api/v1/realms/peer/inventory"
RUN = "/api/v1/reconciliations"
CREATE = {"key": "sku:red", "fields": {"td": {"kind": "known", "value": 2}}}


@pytest.fixture
def api() -> Iterator[tuple[TestClient, InventoryService]]:
    config = RuntimeConfig(
        sovereign_id="leader",
        realms=tuple(
            RealmDefinition(
                id=key, strategy="fixture", settings=FixtureSettings(store="private-" + key)
            )
            for key in ("leader", "peer")
        ),
    )
    app = create_app(config, SecretStr("test-operator"), FIXTURES)
    with TestClient(
        app, base_url="http://127.0.0.1:8080", headers={"Authorization": "Bearer test-operator"}
    ) as client:
        yield client, app.state.service


def pre(client: TestClient) -> dict[str, str]:
    return {"If-Inventory-Revision": client.get(SOURCE).headers["Inventory-Revision"]}


def test_api_read_models(api: tuple[TestClient, InventoryService]) -> None:
    client, service = api
    data = client.get("/api/v1/settings")
    assert data.status_code == 200 and data.json()["sovereign_id"] == "leader"
    assert data.json()["realms"] == client.get("/api/v1/realms").json()
    assert "private-" not in data.text
    assert client.get("/api/v1/realms/missing/inventory").status_code == 404
    assert client.get(TARGET).json()["comparison"]["status"] == "unknown"
    assert client.get(RUN + "/current").json()["latest"] is None
    assert client.post(TARGET, json=CREATE).status_code == 405
    assert client.patch("/api/v1/settings", json=CREATE).status_code == 405
    connected = client.post(
        "/api/v1/realms/leader/connect", json={"credential": "provider-secret"}
    )
    assert connected.status_code == 200 and "provider-secret" not in connected.text
    assert client.get("/api/v1/openapi.json").json()["paths"][SOURCE]["post"]["security"]
    first = client.post(SOURCE, json=CREATE, headers=pre(client))
    assert first.status_code == 201 and first.json()["outcome"] == "confirmed"
    assert first.json()["next_observation_required"] is True
    triggered = client.post(RUN)
    assert triggered.status_code == 202 and triggered.json()["disposition"] == "admitted"
    assert client.portal
    client.portal.call(service.coordinator.wait_idle)
    status = client.get(RUN + "/current")
    assert "private-" not in status.text and "provider-secret" not in status.text
    report = status.json()["latest"]
    assert report["state"] == "complete" and report["run_id"] == triggered.json()["active_run_id"]
    assert report["work"][0]["outcomes"] == {"confirmed": 1}
    source = client.get(SOURCE)
    peer = client.get(TARGET)
    assert "Inventory-Revision" not in peer.headers and "private-" not in peer.text
    assert peer.json()["comparison"]["status"] == "stale"
    left, right = source.json()["records"][0], peer.json()["records"][0]
    assert left["native_id"] == right["native_id"] == "1"
    assert left["locator"] != right["locator"]
    assert client.delete(SOURCE + "/" + right["locator"], headers=pre(client)).status_code == 422


def test_scope_revision_and_single_record_lifecycle(
    api: tuple[TestClient, InventoryService],
) -> None:
    client, service = api
    initial = pre(client)
    assert client.post(SOURCE, json=CREATE).status_code == 428
    large = 2**53 + 1
    store = service.strategies["leader"]
    assert isinstance(store, FakeStrategy)
    store.version = large - 1
    assert client.post(SOURCE, json=CREATE, headers=initial).status_code == 409
    created = client.post(SOURCE, json=CREATE, headers=pre(client)).json()
    assert created["native_id"] == str(large)
    path = SOURCE + "/" + created["locator"]
    change = {"fields": {"td": {"kind": "cleared"}}}
    assert client.patch(path, json=change).status_code == 428
    assert client.delete(path).status_code == 428
    old = pre(client)
    assert client.patch(path, json=change, headers=old).status_code == 200
    assert client.get(SOURCE).json()["records"][0]["fields"]["td"]["kind"] == "cleared"
    assert client.delete(path, headers=old).status_code == 409
    assert client.delete(path, headers=pre(client)).status_code == 200
    assert client.get(SOURCE).json()["records"] == []
    assert client.delete(path, headers=pre(client)).status_code == 404
    missing = encode_locator(
        store.scope, NativeRecordIdentity(realm_id="leader", locator="missing")
    )
    assert client.delete(SOURCE + "/" + missing, headers=pre(client)).status_code == 404


def test_unavailable_and_mutation_failures(api: tuple[TestClient, InventoryService]) -> None:
    client, service = api
    store = service.strategies["leader"]
    assert isinstance(store, FakeStrategy)
    headers = pre(client)
    store.complete = False
    bad = client.get(SOURCE)
    assert bad.status_code == 503 and "Inventory-Revision" not in bad.headers
    assert "records" not in bad.json()
    store.complete = True
    store.failure = MutationOutcome(status="indeterminate", reason="indeterminate")
    lost = client.post(SOURCE, json=CREATE, headers=headers)
    assert lost.status_code == 504 and lost.json()["outcome"] == "indeterminate"
    store.failure = MutationOutcome(status="rejected", reason="rejected")
    assert client.post(SOURCE, json=CREATE, headers=headers).status_code == 502
    store.caps = store.caps.model_copy(update={"operations": frozenset({"read"})})
    assert client.post(SOURCE, json=CREATE, headers=headers).status_code == 403
    assert store.version == 0


def test_admitted_read_rejects_content_drift_with_same_native_revision(
    api: tuple[TestClient, InventoryService], monkeypatch: pytest.MonkeyPatch
) -> None:
    from spoolarchy.models import InventorySnapshot, Scope

    client, service = api
    created = client.post(SOURCE, json=CREATE, headers=pre(client)).json()
    before = pre(client)
    store = service.strategies["leader"]
    assert isinstance(store, FakeStrategy)
    original = store.observe
    reads = 0

    async def race(scope: Scope) -> InventorySnapshot:
        nonlocal reads
        reads += 1
        if reads == 2:
            key = created["native_id"]
            store.rows[key] = store.rows[key].model_copy(update={"availability": "unavailable"})
        return await original(scope)

    monkeypatch.setattr(store, "observe", race)
    result = client.delete(SOURCE + "/" + created["locator"], headers=before)
    assert result.status_code == 409 and result.json()["code"] == "stale_snapshot"
    assert store.version == 1 and len(store.rows) == 1
