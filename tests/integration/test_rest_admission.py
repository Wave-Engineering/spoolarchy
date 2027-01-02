"""REST clients share one admission boundary with timed and manual reconciliation."""

import asyncio
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr

from spoolarchy.api.app import create_app
from spoolarchy.config import RealmDefinition, RuntimeConfig
from spoolarchy.core.service import InventoryService
from spoolarchy.models import (
    InventorySnapshot,
    NativeRecordIdentity,
    ProductIdentity,
    ProductMembership,
    Scope,
)
from tests.fixtures.fake_strategy import FIXTURES, FakeStrategy, FixtureSettings


@pytest.mark.asyncio
async def test_busy_reconnect_and_edit_preserve_scoped_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = RuntimeConfig(
        sovereign_id="first",
        realms=tuple(
            RealmDefinition(id=k, strategy="fixture", settings=FixtureSettings(store=k))
            for k in ("first", "other")
        ),
    )
    app = create_app(config, SecretStr("trial"), FIXTURES)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1:8080/api/v1/",
            headers={"Authorization": "Bearer trial"},
        ) as client,
    ):
        service: InventoryService = app.state.service
        key = str(uuid4())
        for realm, adapter in service.strategies.items():
            assert isinstance(adapter, FakeStrategy)
            adapter.rows[key] = ProductMembership(
                native=NativeRecordIdentity(realm_id=realm, locator=key),
                product=ProductIdentity(key="sku:shared"),
                availability="available",
            )
        source = await client.get("sovereign/inventory")
        other = await client.get("realms/other/inventory")
        first = source.json()["records"][0]
        second = other.json()["records"][0]
        assert first["native_id"] == second["native_id"] == key
        assert first["locator"] != second["locator"]
        gate, entered = asyncio.Event(), asyncio.Event()
        reader = service.strategies["first"]
        observe = reader.observe

        async def blocked(scope: Scope) -> InventorySnapshot:
            entered.set()
            await gate.wait()
            return await observe(scope)

        monkeypatch.setattr(reader, "observe", blocked)
        try:
            trigger = await client.post("reconciliations")
            await asyncio.wait_for(entered.wait(), 2)
            again = await client.post("reconciliations")
            assert again.json()["active_run_id"] == trigger.json()["active_run_id"]
            assert again.json()["pending"] and again.json()["disposition"] == "coalesced"
            busy = await client.delete(
                "sovereign/inventory/" + first["locator"],
                headers={"If-Inventory-Revision": source.headers["Inventory-Revision"]},
            )
            assert busy.status_code == 409 and busy.json()["code"] == "busy"
            assert (await client.post("realms/first/connect")).status_code == 409
            assert (await client.get("realms/other/inventory")).status_code == 409
        finally:
            gate.set()
        await asyncio.wait_for(service.coordinator.wait_idle(), 2)
        assert service.latest and service.latest.state == "complete"
        assert (await client.get("sovereign/inventory")).json()["records"] == [first]
