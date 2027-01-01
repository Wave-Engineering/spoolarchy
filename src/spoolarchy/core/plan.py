"""Compile immutable, ordered native intents. Execution still requires fresh evidence."""

from ..config import Alias
from ..models import (
    Capabilities,
    FieldPatch,
    InventorySnapshot,
    Mutation,
    MutationPlan,
    ReferenceFact,
)
from .identity import IdentityAssessment, assess_identity, validate_observation
from .projection import Desired, Projection, project


def _change(entry: Desired) -> Mutation | None:
    key, row, intent = entry.key, entry.current, entry.intent
    if intent is None:
        if not row or row.availability == "unavailable":
            return None
        return Mutation(action="delete", key=key, locator=row.native)
    if row is None:
        return Mutation(action="create", key=key, intent=intent)
    existing = {f.name: (f.kind, f.value) for f in row.fields}
    fields = tuple(
        f
        for f in intent.fields
        if f.origin != "local"
        and existing.get(f.name) != (f.kind, f.value)
        and not (f.kind == "cleared" and existing.get(f.name, ("unknown", None))[0] == "unknown")
    )
    if not fields and row.availability == "available":
        return Mutation(action="noop", key=key, locator=row.native)
    patch = FieldPatch(fields=fields, available=True if row.availability != "available" else None)
    return Mutation(action="update", key=key, locator=row.native, patch=patch)


def _order(action: Mutation) -> tuple[int, str, str, str]:
    return (
        ("create", "update", "delete", "noop", "hold").index(action.action),
        action.key or "",
        action.locator.locator if action.locator else "",
        (action.intent.unit_key or "") if action.intent else "",
    )


def plan(
    projection: Projection, target: InventorySnapshot, assessment: IdentityAssessment
) -> MutationPlan:
    if projection.assessment != assessment or assessment.target != target:
        raise ValueError("projection belongs to different observations")
    actions = [Mutation(action="hold", key=f.key, reason=f.reason) for f in projection.holds]
    for entry in projection.entries:
        change = _change(entry)
        if not change:
            continue
        if change.action in ("create", "update", "delete"):
            if reason := projection.capabilities.refusal(change.action):
                change = Mutation(action="hold", key=entry.key, reason=reason)
        actions.append(change)
    return MutationPlan(
        source=assessment.source.precondition,
        target=target.precondition,
        actions=tuple(sorted(actions, key=_order)),
        omissions=projection.omissions,
    )


def build_plan(
    source: InventorySnapshot,
    target: InventorySnapshot,
    *,
    source_capabilities: Capabilities,
    target_capabilities: Capabilities,
    aliases: tuple[Alias, ...] = (),
    references: tuple[ReferenceFact, ...] = (),
) -> MutationPlan:
    """Coordinator entry point. Check both scopes before treating absence as evidence."""
    if not validate_observation(source, source_capabilities):
        return MutationPlan(
            source=source.precondition,
            target=target.precondition,
            actions=(Mutation(action="hold", key=None, reason="source_incomplete"),),
        )
    assessment = assess_identity(source, target, aliases)
    projection = project(source, target, target_capabilities, references, assessment)
    return plan(projection, target, assessment)
