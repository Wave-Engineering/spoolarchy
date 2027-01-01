"""Compute each Realm's desired membership in isolation from every other destination."""

from collections import defaultdict
from dataclasses import dataclass

from ..models import (
    Capabilities,
    Finding,
    InventorySnapshot,
    KnowledgeValue,
    NativeIntent,
    PhysicalInventoryUnit,
    ProductMembership,
    Property,
    ReferenceFact,
)
from .identity import Group, IdentityAssessment, Row, validate_observation

type Catalog = dict[tuple[str, Property], set[KnowledgeValue]]


@dataclass(frozen=True)
class Desired:
    key: str
    current: Row | None
    intent: NativeIntent | None  # None means proven surplus or ineligible
    omissions: tuple[Finding, ...] = ()


@dataclass(frozen=True)
class Projection:
    assessment: IdentityAssessment
    capabilities: Capabilities
    entries: tuple[Desired, ...]
    holds: tuple[Finding, ...]
    omissions: tuple[Finding, ...]


def _resolve(
    key: str,
    units: tuple[Row, ...],
    current: Row | None,
    caps: Capabilities,
    catalog: Catalog,
    unit_key: str | None = None,
) -> Desired | Finding:
    if not units:
        return Desired(key, current, None)
    values: list[KnowledgeValue] = []
    missing: list[Finding] = []
    local = {f.name: f for f in current.fields} if current else {}
    for name in sorted(caps.supported):
        facts = {
            f.model_copy(update={"origin": "source"})
            for r in units
            for f in r.fields
            if f.name == name and f.kind != "unknown"
        }
        if len(facts) > 1 or any(f.kind == "invalid" for f in facts):
            return Finding(key=key, reason="invalid_property", property_name=name)
        value = next(iter(facts), None)
        existing = local.get(name)
        if value is None:
            if existing and existing.kind == "known":
                value = existing.model_copy(update={"origin": "local"})
            else:
                refs = catalog.get((key, name), set())
                if len(refs) == 1:
                    value = next(iter(refs))
                elif refs:
                    missing.append(
                        Finding(key=key, reason="reference_conflict", property_name=name)
                    )
        if (not value or value.kind == "cleared") and name in caps.required:
            missing.append(
                Finding(key=key, reason="missing_required_property", property_name=name)
            )
        elif value and value.kind == "cleared" and name not in caps.clearable:
            if existing and existing.kind not in ("cleared", "unknown"):
                return Finding(key=key, reason="unsupported_projection", property_name=name)
        elif value:
            values.append(value)
    if any(f.reason == "missing_required_property" for f in missing):
        return Desired(key, current, None, tuple(missing))
    return Desired(
        key,
        current,
        NativeIntent(key=key, unit_key=unit_key, available=True, fields=tuple(values)),
        tuple(missing),
    )


def _group(group: Group, caps: Capabilities, catalog: Catalog) -> list[Desired] | Finding:
    key = group.key
    ambiguous = Finding(key=key, reason="identity_ambiguous")
    if group.uncertain:
        return ambiguous
    if any(r.availability == "unknown" for r in (*group.source, *group.target)):
        return Finding(key=key, reason="availability_unknown")
    active = tuple(r for r in group.source if r.availability == "available")
    if len(group.source) > 1 and any(isinstance(r, ProductMembership) for r in group.source):
        return ambiguous
    if caps.granularity == "product":
        if len(group.target) > 1:
            return ambiguous
        desired = _resolve(key, active, next(iter(group.target), None), caps, catalog)
        return desired if isinstance(desired, Finding) else [desired]

    # Product membership cannot give rise to even one hypothetical physical spool.
    if any(isinstance(r, ProductMembership) for r in active):
        return Finding(key=key, reason="unsupported_projection")
    # One to one correspondence requires documented shared physical evidence.
    source: dict[str, Row] = {}
    target: dict[str, Row] = {}
    for rows, index in ((active, source), (group.target, target)):
        for r in rows:
            if not isinstance(r, PhysicalInventoryUnit) or not r.unit_key:
                return ambiguous
            index[r.unit_key] = r
    if len({u.partition(":")[0] for u in source.keys() | target.keys()}) > 1:
        return ambiguous
    results = []
    for u in sorted(source.keys() | target.keys()):
        desired = _resolve(
            key, (source[u],) if u in source else (), target.get(u), caps, catalog, u
        )
        if isinstance(desired, Finding):
            return desired
        results.append(desired)
    return results


def project(
    source: InventorySnapshot,
    target: InventorySnapshot,
    capabilities: Capabilities,
    references: tuple[ReferenceFact, ...],
    assessment: IdentityAssessment,
) -> Projection:
    if source != assessment.source or target != assessment.target:
        raise ValueError("assessment belongs to different observations")
    blocked = assessment.blocked
    if not blocked and not validate_observation(target, capabilities):
        blocked = "target_incomplete"
    if blocked:
        return Projection(assessment, capabilities, (), (Finding(key=None, reason=blocked),), ())
    aliases = {a.alias: a.canonical for a in assessment.aliases}
    catalog: Catalog = defaultdict(set)
    for ref in references:
        catalog[aliases.get(ref.key, ref.key), ref.fact.name].add(
            ref.fact.model_copy(update={"origin": "reference"})
        )
    entries: list[Desired] = []
    holds: list[Finding] = []
    omissions: list[Finding] = []
    for group in assessment.groups:
        result = _group(group, capabilities, catalog)
        if isinstance(result, Finding):
            if result.reason == "unsupported_projection":
                omissions.append(result)
                if not group.target:
                    continue
            holds.append(result)
        else:
            entries.extend(result)
            omissions.extend(f for entry in result for f in entry.omissions)
    return Projection(assessment, capabilities, tuple(entries), tuple(holds), tuple(omissions))
