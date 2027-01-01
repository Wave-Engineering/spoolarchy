from itertools import permutations

import pytest

from spoolarchy.core.identity import assess_identity, validate_observation
from spoolarchy.core.plan import plan
from spoolarchy.core.projection import project
from spoolarchy.models import KnowledgeValue
from tests.fixtures.inventory import CAPS, decide, row, snap, td


def test_plan_order_and_noop() -> None:
    name = KnowledgeValue(name="name", kind="known", value="original")
    src = (row("a", "sku:B", td(1)), row("a", "sku:C", td(2)), row("a", "sku:A", td(1)))
    outside = row("b", "sku:Z", td(2)).model_copy(update={"managed": False})
    dst = (row("b", "sku:C", td(9), name, locator="42"), row("b", "sku:D", td(99)), outside)
    plans = {
        decide(snap("a", *s), snap("b", *t)) for s in permutations(src) for t in permutations(dst)
    }
    (result,) = plans
    assert [(a.action, a.key) for a in result.actions] == [
        ("create", "sku:A"),
        ("create", "sku:B"),
        ("update", "sku:C"),
        ("delete", "sku:D"),
    ]
    update = result.actions[2]
    assert update.patch and [f.name for f in update.patch.fields] == ["td"]
    assert update.locator == dst[0].native
    same = snap(
        "b", row("b", "sku:A", td(1)), row("b", "sku:B", td(1)), row("b", "sku:C", td(2), name)
    )
    assert [a.action for a in decide(snap("a", *src), same).actions] == ["noop"] * 3


def test_empty_is_different_from_incomplete() -> None:
    target = snap("b", row("b", "sku:A", td(9)))
    source = snap("a")
    assert decide(source, target).actions[0].action == "delete"
    assert decide(snap("a", complete=False), target).actions[0].reason == "source_incomplete"
    assert decide(source, snap("b", complete=False)).actions[0].reason == "target_incomplete"
    unsafe = CAPS.model_copy(update={"write_mode": "disabled"})
    assert decide(source, target, unsafe).actions[0].reason == "unsafe_write"
    assert not validate_observation(source, CAPS)
    assert validate_observation(target, CAPS)
    assessment = assess_identity(source, target)
    projection = project(source, target, CAPS, (), assessment)
    with pytest.raises(ValueError):
        plan(projection, snap("b"), assessment)


def test_bound_source_capabilities_required() -> None:
    from spoolarchy.core.plan import build_plan

    source = snap("a")
    target = snap("b", row("b", "sku:X", td(2)))
    caps = CAPS.model_copy(update={"scope": source.scope})
    for invalid in (
        CAPS,
        caps.model_copy(update={"completeness": "unknown"}),
        caps.model_copy(update={"access": "authorization_required"}),
    ):
        result = build_plan(source, target, source_capabilities=invalid, target_capabilities=CAPS)
        assert len(result.actions) == 1 and result.actions[0].reason == "source_incomplete"
    result = build_plan(source, target, source_capabilities=caps, target_capabilities=CAPS)
    assert result.actions[0].action == "delete"
    result = build_plan(source, target, source_capabilities=caps, target_capabilities=caps)
    assert result.actions[0].reason == "target_incomplete"
