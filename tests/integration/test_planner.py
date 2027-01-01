"""IT-06..08. Replay pure plans only against the test store, never a provider."""

import pytest

from spoolarchy.config import RealmDefinition
from spoolarchy.models import KnowledgeValue, NativeIntent, ReferenceFact
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings
from tests.fixtures.inventory import CAPS, decide, row, snap, td


def test_it06_retire_units_one_at_a_time() -> None:
    unknown = KnowledgeValue(name="mass_g", kind="unknown")
    units = [row("a", "sku:A", unknown, unit=f"serial:{i}") for i in range(3)]
    target = snap("b", row("b", "sku:A", td(99)))
    for i in range(3):
        result = decide(snap("a", *units), target)
        assert [a.action for a in result.actions] == ["noop"]
        units[i] = units[i].model_copy(update={"availability": "unavailable"})
    assert decide(snap("a", *units), target).actions[0].action == "delete"
    units[0] = units[0].model_copy(update={"availability": "unknown"})
    assert decide(snap("a", *units), target).actions[0].reason == "availability_unknown"


def test_it07_local_properties_are_isolated() -> None:
    source = snap("a", row("a", "sku:A"))
    original = snap("b", row("b", "sku:A", td(99)))
    other = snap("c")
    refs = (ReferenceFact(key="sku:A", fact=td(2), catalog="example"),)
    assert decide(source, original, refs=refs).actions[0].action == "noop"
    other_caps = CAPS.model_copy(update={"scope": other.scope})
    assert not decide(source, other, other_caps).actions
    (action,) = decide(source, other, other_caps, refs).actions
    assert action.intent and action.intent.fields[0].value == 2
    assert not source.records[0].fields
    assert original.records[0].fields == (td(99),)


@pytest.mark.asyncio
async def test_it08_repeat_writes_nothing() -> None:
    store = FakeStrategy(
        RealmDefinition(id="b", strategy="fixture", settings=FixtureSettings(store="test"))
    )
    for key in ("sku:retained", "sku:surplus"):
        observed = await store.observe(store.scope)
        await store.create(NativeIntent(key=key, fields=(td(99),)), observed.precondition)
    source = snap("a", row("a", "sku:new", td(1)), row("a", "sku:retained", td(2)))
    for expected in (["create", "update", "delete"], ["noop", "noop"]):
        target = await store.observe(store.scope)
        result = decide(source, target, store.caps)
        assert [a.action for a in result.actions] == expected
        before = store.version
        for action in result.actions:
            pre = (await store.observe(store.scope)).precondition
            if action.action == "create":
                assert action.intent
                outcome = await store.create(action.intent, pre)
            elif action.action == "update":
                assert action.patch and action.locator
                outcome = await store.update(action.locator, action.patch, pre)
            elif action.action == "delete":
                assert action.locator
                outcome = await store.delete(action.locator, pre)
            else:
                continue
            assert outcome.status == "confirmed"
        assert store.version - before == (0 if "noop" in expected else 3)
