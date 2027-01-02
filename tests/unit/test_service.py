import pytest
from pydantic import ValidationError

from spoolarchy.config import RealmDefinition, RuntimeConfig, Triggers
from spoolarchy.core.service import InventoryService
from spoolarchy.models import FieldPatch, KnowledgeValue, MutationOutcome, NativeIntent
from tests.fixtures.fake_strategy import FIXTURES, FakeStrategy, FixtureSettings
from tests.fixtures.inventory import td


def runtime() -> InventoryService:
    return InventoryService(
        RuntimeConfig(
            sovereign_id="one",
            triggers=Triggers(on_source_change=True),
            realms=(
                RealmDefinition(id="one", strategy="fixture", settings=FixtureSettings(store="a")),
            ),
        ),
        FIXTURES,
    )


def test_periodic_minimum() -> None:
    with pytest.raises(ValidationError):
        Triggers(periodic=True, interval_seconds=29)


@pytest.mark.asyncio
async def test_service_freshness_stop_and_outcome() -> None:
    svc = runtime()
    await svc.start()
    source = svc.strategies["one"]
    assert isinstance(source, FakeStrategy)
    first = await svc.observe("one")
    intent = NativeIntent(key="sku:p", fields=(td(2),))
    source.freshness = "unknown"
    assert (await svc.mutate(intent, first.precondition)).reason == "stale_snapshot"
    source.freshness = "current"
    source.failure = MutationOutcome(status="indeterminate", reason="indeterminate")
    assert (await svc.mutate(intent, first.precondition)).status == "indeterminate"
    assert (svc.current, svc.latest) == (None, None)
    source.failure = None
    result = await svc.mutate(intent, first.precondition)
    assert result.locator and result.status == "confirmed"
    await svc.coordinator.wait_idle()
    assert svc.latest and svc.latest.state == "complete"
    assert (await svc.mutate(None, first.precondition, result.locator)).reason == "stale_snapshot"
    now = await svc.observe("one")
    bad = FieldPatch(fields=(KnowledgeValue(name="mass_g", kind="known", value=12),))
    assert (
        await svc.mutate(bad, now.precondition, result.locator)
    ).reason == "unsupported_projection"
    assert (await svc.mutate(None, now.precondition, result.locator)).status == "confirmed"
    await svc.coordinator.wait_idle()
    assert not source.rows
    await svc.close()


@pytest.mark.asyncio
async def test_native_revision_reuse_does_not_bypass_admission() -> None:
    svc = runtime()
    await svc.start()
    source = svc.strategies["one"]
    assert isinstance(source, FakeStrategy)
    first = await svc.observe("one")
    intent = NativeIntent(key="sku:one")
    assert (await source.create(intent, first.precondition)).status == "confirmed"
    source.version = 0
    outcome = await svc.mutate(intent, first.precondition, expected_snapshot=first)
    assert outcome.reason == "stale_snapshot" and source.version == 0
    await svc.close()
