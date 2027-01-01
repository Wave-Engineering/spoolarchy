import pytest

from spoolarchy.config import RealmDefinition
from spoolarchy.models import (
    FieldPatch,
    KnowledgeValue,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
)
from spoolarchy.ports import InventoryStrategy
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings


@pytest.mark.asyncio
async def test_strategy_contract() -> None:
    store = FakeStrategy(
        RealmDefinition(id="a", strategy="fixture", settings=FixtureSettings(store="one"))
    )
    strategy: InventoryStrategy = store
    assert await strategy.connect(None) == "ready"
    scope = (await strategy.capabilities()).scope
    empty = await strategy.observe(scope)
    intent = NativeIntent(key="sku:123")
    created = await strategy.create(intent, empty.precondition)
    assert created.locator and created.status == "confirmed"
    assert await strategy.check_freshness(empty) == "stale"
    assert (await strategy.create(intent, empty.precondition)).reason == "stale_snapshot"
    snap = await strategy.observe(scope)
    td = KnowledgeValue(name="td", kind="known", value=2)
    patch = FieldPatch(fields=(td,))
    foreign = NativeRecordIdentity(realm_id="b", locator=created.locator.locator)
    assert (await strategy.delete(foreign, snap.precondition)).status == "rejected"
    assert (await strategy.update(created.locator, patch, snap.precondition)).status == "confirmed"
    snap = await strategy.observe(scope)
    assert snap.records[0].fields == (td,)
    caps = store.caps
    for change, reason in (
        ({"write_mode": "disabled"}, "unsafe_write"),
        ({"operations": frozenset({"read"})}, "unsupported_operation"),
    ):
        store.caps = caps.model_copy(update=change)
        assert (await strategy.delete(created.locator, snap.precondition)).reason == reason
    store.caps = caps
    store.failure = MutationOutcome(status="indeterminate", reason="indeterminate")
    assert await strategy.delete(created.locator, snap.precondition) == store.failure
    store.failure = None
    assert await strategy.check_freshness(snap) == "current"
    assert (await strategy.delete(created.locator, snap.precondition)).status == "confirmed"
    assert not (await strategy.observe(scope)).records
    await strategy.close()
    with pytest.raises(PermissionError):
        await strategy.observe(scope)
