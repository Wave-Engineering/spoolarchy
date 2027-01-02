"""Common port tests for injected Bambu page receipts. All data are synthetic."""

import httpx
import pytest
from pydantic import SecretStr

from spoolarchy.config import Limits
from spoolarchy.core.identity import validate_observation
from spoolarchy.models import (
    FieldPatch,
    NativeIntent,
    NativeRecordIdentity,
    PhysicalInventoryUnit,
    ProductIdentity,
    Scope,
    WritePrecondition,
)
from spoolarchy.ports import InventoryStrategy
from spoolarchy.strategies.bambu_cloud import PageReceipt
from spoolarchy.strategies.bambu_strategy import BambuCloudStrategy
from tests.unit.test_bambu_cloud import BOUND, SCOPE, Script, page, spool


def observed(*rows: dict[str, object]) -> PageReceipt:
    return PageReceipt(httpx.Response(200, json={"hits": rows, "total": len(rows)}), BOUND)


@pytest.mark.asyncio
async def test_unit_evidence_and_unresolved_product() -> None:
    large = 2**53 + 1
    script = Script(
        observed(
            spool(large)
            | {"netWeight": 10, "note": "secret", "color": "aB1234ff", "colors": ["#AB1234"]},
            spool(2) | {"netWeight": 0, "depleted": True},
            spool(3) | {"filamentVendor": "", "filamentName": "", "status": 1},
            spool(4) | {"netWeight": 20, "depleted": True},
            spool(5) | {"netWeight": 0},
            spool(6) | {"netWeight": 20, "totalNetWeight": 5},
        )
    )
    strategy: InventoryStrategy = BambuCloudStrategy(SCOPE, Limits(), script.read)
    assert await strategy.connect(None) == "ready"
    snapshot = await strategy.observe(SCOPE)
    assert validate_observation(snapshot, await strategy.capabilities())
    assert "secret" not in repr(snapshot)
    assert all(
        isinstance(r, PhysicalInventoryUnit)
        and r.unit_key is None
        and r.product == ProductIdentity()
        for r in snapshot.records
    )
    depleted, missing, conflict, zero, excess, active = snapshot.records
    assert active.native.locator == str(large) and active.availability == "available"
    assert depleted.availability == "unavailable"
    assert all(r.availability == "unknown" for r in (missing, conflict, zero, excess))
    assert {f.name: f.value for f in active.fields} == {
        "name": "Synthetic",
        "material": "PLA",
        "manufacturer": "Example",
        "color": "#AB1234",
        "mass_g": 10,
    }
    assert {f.name for f in missing.fields if f.kind == "unknown"} == {
        "name",
        "manufacturer",
        "mass_g",
    }
    assert next(f for f in zero.fields if f.name == "mass_g").value == 0


@pytest.mark.asyncio
async def test_unrepresentable_colors() -> None:
    script = Script(
        observed(
            spool(1) | {"color": ""},
            spool(2) | {"color": "#abcdef00"},
            spool(3) | {"colors": ["#123456", "#ffffff"]},
            spool(4) | {"colors": ["#ffffff"]},
            spool(5) | {"color": "#12345z"},
        )
    )
    client = BambuCloudStrategy(SCOPE, Limits(), script.read)
    await client.connect(None)
    records = (await client.observe(SCOPE)).records
    colors = [f for row in records for f in row.fields if f.name == "color"]
    assert [f.kind for f in colors] == ["unknown"] + ["invalid"] * 4
    assert all(f.value is None for f in colors)


@pytest.mark.asyncio
async def test_scoped_observation_and_expiry() -> None:
    other = Scope(realm_id="cloud", token="different")
    script = Script(
        page(1, observed=None),
        page(1, total=1, observed=WritePrecondition(scope=other, revision="test-revision")),
        page(total=0),
        PageReceipt(httpx.Response(401)),
    )
    client = BambuCloudStrategy(SCOPE, Limits(), script.read)
    assert not (await client.observe(SCOPE)).complete
    assert await client.connect(SecretStr("secret")) == "unsupported"
    assert not (await client.observe(SCOPE)).complete
    assert await client.connect(None) == "ready"
    with pytest.raises(PermissionError):
        await client.observe(other)
    assert script.calls == []
    for _ in range(2):
        failed = await client.observe(SCOPE)
        assert not failed.complete and not failed.records and failed.diagnostics
        assert await client.check_freshness(failed) == "unknown"
    empty = await client.observe(SCOPE)
    assert empty.complete and not empty.records
    assert await client.check_freshness(empty) == "unknown"
    assert (await client.capabilities()).access == "authorization_required"
    assert (await client.observe(SCOPE)).diagnostics == ("authorization_required",)
    assert (await client.capabilities()).completeness == "unknown"
    assert len(script.calls) == 4


@pytest.mark.asyncio
async def test_freshness_and_disabled_mutations() -> None:
    changed = WritePrecondition(scope=SCOPE, revision="new")
    script = Script(
        page(1, 2, total=2),
        page(2, 1, total=2),
        page(1, 2, total=2, observed=changed),
        page(1, 3, total=2),
    )
    client = BambuCloudStrategy(SCOPE, Limits(), script.read)
    await client.connect(None)
    snap = await client.observe(SCOPE)
    foreign = snap.model_copy(update={"scope": Scope(realm_id="cloud", token="different")})
    assert await client.check_freshness(foreign) == "stale"
    assert await client.check_freshness(snap) == "current"
    assert await client.check_freshness(snap) == "stale"
    assert await client.check_freshness(snap) == "stale"
    caps = await client.capabilities()
    assert caps.operations == {"read"} and caps.write_mode == "disabled"
    pre = snap.precondition
    native = NativeRecordIdentity(realm_id="cloud", locator="1")
    for result in (
        await client.create(NativeIntent(key="test:product"), pre),
        await client.update(native, FieldPatch(available=False), pre),
        await client.delete(native, pre),
    ):
        assert result.status == "rejected" and result.reason == "unsupported_operation"
    await client.close()
    assert await client.connect(None) == "unavailable"
    assert not (await client.observe(SCOPE)).complete
    assert len(script.calls) == 4


@pytest.mark.asyncio
async def test_reused_revision_preserves_native_evidence() -> None:
    first = spool(1) | {"note": "private-note", "filamentId": "other-preset"}
    script = Script(
        observed(first, spool(2)),
        observed(spool(2), first),
        observed(first | {"filamentId": "replacement"}, spool(2)),
        observed(first | {"note": "changed"}, spool(2)),
    )
    client = BambuCloudStrategy(SCOPE, Limits(), script.read)
    await client.connect(None)
    snapshot = await client.observe(SCOPE)
    for private in ("private-note", "other-preset", BOUND.revision):
        assert private not in snapshot.model_dump_json()
    assert await client.check_freshness(snapshot) == "current"
    assert await client.check_freshness(snapshot) == "stale"
    assert await client.check_freshness(snapshot) == "stale"


@pytest.mark.asyncio
@pytest.mark.parametrize("reconnect", [False, True])
async def test_connection_change_aborts_pending_pages(reconnect: bool) -> None:
    async def interrupted(offset: int, limit: int) -> PageReceipt:
        assert offset == 0
        if reconnect:
            await client.connect(None)
        else:
            await client.close()
        return page(1, total=2)

    client = BambuCloudStrategy(SCOPE, Limits(), interrupted)
    await client.connect(None)
    result = await client.observe(SCOPE)
    assert not result.complete and not result.records
    assert result.diagnostics == ("rejected",)
    assert (await client.capabilities()).completeness == "unknown"
