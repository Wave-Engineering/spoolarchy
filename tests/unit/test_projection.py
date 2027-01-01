from spoolarchy.models import KnowledgeValue, ReferenceFact
from tests.fixtures.inventory import CAPS, decide, row, snap, td

CLEAR = KnowledgeValue(name="td", kind="cleared")
UNKNOWN = KnowledgeValue(name="td", kind="unknown")
INVALID = KnowledgeValue(name="td", kind="invalid")
REF = ReferenceFact(key="sku:X", fact=td(2), catalog="sample:1")


def test_projection_precedence() -> None:
    target = snap("b", row("b", "sku:X", td(99)))
    for value, expected in (
        (td(1), "update"),
        (CLEAR, "delete"),
        (UNKNOWN, "noop"),
        (INVALID, "hold"),
    ):
        src = snap("a", row("a", "sku:X", value))
        (action,) = decide(src, target, refs=(REF,)).actions
        assert action.action == expected
        if expected == "update":
            assert action.patch and action.patch.fields[0].value == 1
    optional = CAPS.model_copy(update={"required": frozenset()})
    clear = snap("a", row("a", "sku:X", CLEAR))
    (action,) = decide(clear, target, optional, (REF,)).actions
    assert action.patch and action.patch.fields[0].kind == "cleared"
    restricted = optional.model_copy(update={"clearable": frozenset()})
    assert decide(clear, target, restricted).actions[0].action == "hold"


def test_unusable_local_conflicting_references_and_gap() -> None:
    src = snap("a", row("a", "sku:X"))
    bad = snap("b", row("b", "sku:X", INVALID))
    assert decide(src, bad).actions[0].action == "delete"
    (action,) = decide(src, bad, refs=(REF,)).actions
    assert action.patch and action.patch.fields[0].origin == "reference"
    empty = snap("b")
    assert not decide(src, empty).actions
    conflict = ReferenceFact(key="sku:X", fact=td(3), catalog="sample:2")
    result = decide(src, empty, refs=(REF, conflict))
    assert result == decide(src, empty, refs=(conflict, REF))
    assert not result.actions and {f.reason for f in result.omissions} == {
        "missing_required_property",
        "reference_conflict",
    }
    assert not decide(snap("a"), empty, refs=(REF,)).actions


def test_unit_aggregation() -> None:
    mass = KnowledgeValue(name="mass_g", kind="known", value=50)
    for other in (td(2), UNKNOWN, td(3), INVALID, CLEAR):
        src = snap(
            "a",
            row("a", "sku:X", td(2), mass, unit="tag:1"),
            row("a", "sku:X", other, unit="tag:2"),
        )
        (action,) = decide(src, snap("b")).actions
        if other in (td(2), UNKNOWN):
            assert action.intent and [f.name for f in action.intent.fields] == ["td"]
        else:
            assert action.reason == "invalid_property"


def test_no_fictional_units() -> None:
    caps = CAPS.model_copy(update={"granularity": "unit"})
    result = decide(snap("a", row("a", "sku:X", td(2))), snap("b"), caps)
    assert not result.actions and result.omissions[0].reason == "unsupported_projection"
    src = snap(
        "a", row("a", "sku:X", td(2), unit="serial:1"), row("a", "sku:X", td(2), unit="serial:2")
    )
    actions = decide(src, snap("b"), caps).actions
    assert [a.intent.unit_key for a in actions if a.intent] == ["serial:1", "serial:2"]
    target = snap("b", row("b", "sku:Y", td(2), unit="serial:1"))
    assert [a.action for a in decide(src, target, caps).actions] == ["hold", "hold"]
