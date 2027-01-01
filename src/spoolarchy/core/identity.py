"""Group only on documented product evidence. Native IDs never participate."""

from collections import defaultdict
from dataclasses import dataclass

from ..config import Alias
from ..models import (
    Capabilities,
    InventorySnapshot,
    PhysicalInventoryUnit,
    ProductMembership,
    Reason,
)

type Row = PhysicalInventoryUnit | ProductMembership


@dataclass(frozen=True)
class Group:
    key: str
    source: tuple[Row, ...]
    target: tuple[Row, ...]
    uncertain: bool


@dataclass(frozen=True)
class IdentityAssessment:
    source: InventorySnapshot
    target: InventorySnapshot
    groups: tuple[Group, ...]
    aliases: tuple[Alias, ...]
    blocked: Reason | None = None


def validate_observation(snapshot: InventorySnapshot, capabilities: Capabilities) -> bool:
    """The adapter attests to completeness only after native accounting and scope checks."""
    kind = PhysicalInventoryUnit if capabilities.granularity == "unit" else ProductMembership
    return (
        snapshot.complete
        and not snapshot.diagnostics
        and snapshot.scope == capabilities.scope
        and capabilities.completeness != "unknown"
        and capabilities.refusal("read") is None
        and all(isinstance(r, kind) for r in snapshot.records if r.managed)
    )


def assess_identity(
    source: InventorySnapshot, target: InventorySnapshot, aliases: tuple[Alias, ...] = ()
) -> IdentityAssessment:
    def block(reason: Reason) -> IdentityAssessment:
        return IdentityAssessment(source, target, (), aliases, reason)

    if not source.complete or source.diagnostics:
        return block("source_incomplete")
    if not target.complete or target.diagnostics:
        return block("target_incomplete")
    if source.scope.realm_id == target.scope.realm_id:
        raise ValueError("cannot reconcile the source with itself")
    keys = {a.alias: a.canonical for a in aliases}
    if len(keys) != len(aliases) or keys.keys() & set(keys.values()):
        raise ValueError("ambiguous aliases")
    uncertain: set[str] = set()
    left: dict[str, list[Row]] = defaultdict(list)
    right: dict[str, list[Row]] = defaultdict(list)
    physical: dict[str, str] = {}
    for snapshot, index in ((source, left), (target, right)):
        units: dict[str, str] = {}
        for r in snapshot.records:
            if not r.managed:
                continue
            identity = r.product
            if identity.key is None:
                if not identity.candidates:
                    return block("identity_ambiguous")
                uncertain.update(keys.get(c, c) for c in identity.candidates)
                continue
            key = keys.get(identity.key, identity.key)
            if isinstance(r, PhysicalInventoryUnit) and r.unit_key:
                previous = physical.setdefault(r.unit_key, key)
                if previous != key:
                    uncertain.update((key, previous))
                if r.unit_key in units:
                    uncertain.update((key, units[r.unit_key]))
                units[r.unit_key] = key
            index[key].append(r)
    # Different coding systems cannot establish independence by string inequality.
    products = left.keys() | right.keys() | uncertain
    if len({p.partition(":")[0] for p in products}) > 1:
        return block("identity_ambiguous")

    def ordered(rows: list[Row]) -> tuple[Row, ...]:
        return tuple(sorted(rows, key=lambda r: r.native.locator))

    groups = tuple(
        Group(k, ordered(left[k]), ordered(right[k]), k in uncertain) for k in sorted(products)
    )
    return IdentityAssessment(source, target, groups, aliases)
