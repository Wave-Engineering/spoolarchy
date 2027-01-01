from spoolarchy.config import Alias
from spoolarchy.models import KnowledgeValue, ProductIdentity
from tests.fixtures.inventory import decide, row, snap, td


def test_identity_uncertain_color() -> None:
    color = KnowledgeValue(name="color", kind="known", value="#abcdef")
    source = snap("a", row("a", "sku:A", color, td(2)), row("a", "sku:C", td(3)))
    shade = row("b", "sku:X", color, td(1))
    for candidates in (frozenset({"sku:A", "sku:B"}), frozenset()):
        uncertain = shade.model_copy(update={"product": ProductIdentity(candidates=candidates)})
        result = decide(source, snap("b", uncertain, row("b", "sku:B", td(1))))
        if candidates:
            assert [(a.action, a.key) for a in result.actions] == [
                ("create", "sku:C"),
                ("hold", "sku:A"),
                ("hold", "sku:B"),
            ]
        else:
            assert len(result.actions) == 1 and result.actions[0].reason == "identity_ambiguous"


def test_no_implicit_namespace_or_locator_matching() -> None:
    source = snap("a", row("a", "sku:X", td(2), locator="7"))
    other = snap("b", row("b", "sku:Y", td(2), locator="7"))
    assert [a.action for a in decide(source, other).actions] == ["create", "delete"]
    target = snap("b", row("b", "other:X", td(2), locator="7"))
    assert decide(source, target).actions[0].action == "hold"
    alias = Alias(alias="other:X", canonical="sku:X")
    assert decide(source, target, aliases=(alias,)).actions[0].action == "noop"


def test_conflicting_unit_keys_and_duplicate_targets() -> None:
    source = snap("a", row("a", "sku:X", unit="serial:7"))
    target = snap("b", row("b", "sku:X", td(2)), row("b", "sku:X", td(3), locator="2"))
    assert [a.action for a in decide(source, target).actions] == ["hold"]
    conflict = snap(
        "a",
        row("a", "sku:X", td(1), unit="serial:1"),
        row("a", "sku:Y", td(1), unit="serial:1", locator="2"),
    )
    assert [a.action for a in decide(conflict, snap("b")).actions] == ["hold", "hold"]
