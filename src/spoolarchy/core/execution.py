"""Execute one admitted run. The caller owns scheduling and Strategy lifetimes."""

import asyncio
from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID

from ..config import Limits, RuntimeConfig
from ..models import (
    Capabilities,
    InventorySnapshot,
    Mutation,
    MutationOutcome,
    MutationPlan,
    PhysicalInventoryUnit,
    ProductIdentity,
    Reason,
    ReconciliationRun,
    Scope,
    VassalWork,
)
from ..ports import InventoryStrategy
from .identity import Row, validate_observation
from .plan import build_plan


class _Stop(Exception):
    def __init__(self, reason: Reason, *, source: bool = False):
        self.reason = reason
        self.source = source


async def _observe(
    strategy: InventoryStrategy, scope: Scope, limits: Limits, *, source: bool = False
) -> tuple[InventorySnapshot, Capabilities]:
    reason: Reason = "source_incomplete" if source else "target_incomplete"
    try:
        async with asyncio.timeout(limits.snapshot_timeout_seconds):
            snapshot = await strategy.observe(scope)
            async with asyncio.timeout(limits.operation_timeout_seconds):
                caps = await strategy.capabilities()
        if snapshot.scope == scope and caps.scope == scope:
            if len(snapshot.records) <= limits.max_records and validate_observation(
                snapshot, caps
            ):
                return snapshot, caps
            reason = caps.refusal("read") or (
                snapshot.diagnostics[0] if snapshot.diagnostics else reason
            )
    except Exception:
        # A provider error must never become authoritative absence or leak its payload.
        pass
    raise _Stop(reason, source=source)


async def _fresh(
    strategy: InventoryStrategy,
    snapshot: InventorySnapshot,
    caps: Capabilities,
    limits: Limits,
    *,
    source: bool = False,
) -> None:
    try:
        async with asyncio.timeout(limits.operation_timeout_seconds):
            if await strategy.check_freshness(snapshot) == "current" and (
                await strategy.capabilities() == caps
            ):
                return
    except Exception:
        pass
    raise _Stop("stale_snapshot", source=source)


def _records(snapshot: InventorySnapshot) -> dict[str, Row]:
    return {r.native.locator: r for r in snapshot.records}


def _delta(
    before: InventorySnapshot, after: InventorySnapshot, action: Mutation, outcome: MutationOutcome
) -> bool:
    """Verify every observed record, including unrelated and unmanaged records."""
    if before.revision == after.revision:
        return False
    expected, actual = _records(before), _records(after)
    native = outcome.locator or action.locator
    if native is None or native.realm_id != before.scope.realm_id:
        return False
    key = native.locator
    if action.locator and key != action.locator.locator:
        return False
    old = expected.pop(key, None)
    new = actual.pop(key, None)
    if expected != actual:
        return False
    if action.action == "delete":
        return old is not None and old.native == action.locator and new is None
    if (
        not new
        or not new.managed
        or (native.revision and outcome.locator and native != new.native)
    ):
        return False
    if action.intent:
        if old or new.product != ProductIdentity(key=action.intent.key):
            return False
        if isinstance(new, PhysicalInventoryUnit):
            if new.unit_key != action.intent.unit_key:
                return False
        elif action.intent.unit_key is not None:
            return False
        fields = action.intent.fields
        availability = "available"
    else:
        if not old or old.native != action.locator or not action.patch:
            return False
        if old.product != new.product or type(old) is not type(new):
            return False
        if isinstance(old, PhysicalInventoryUnit) and (
            not isinstance(new, PhysicalInventoryUnit) or old.unit_key != new.unit_key
        ):
            return False
        fields = old.fields + action.patch.fields
        availability = (
            old.availability
            if action.patch.available is None
            else ("available" if action.patch.available else "unavailable")
        )
    # Native rereads can reorder fields and replace projection provenance.
    return new.availability == availability and {f.name: (f.kind, f.value) for f in fields} == {
        f.name: (f.kind, f.value) for f in new.fields
    }


async def _apply(
    strategy: InventoryStrategy, action: Mutation, target: InventorySnapshot, limits: Limits
) -> MutationOutcome:
    pre = target.precondition
    try:
        async with asyncio.timeout(limits.operation_timeout_seconds):
            if action.intent:
                return await strategy.create(action.intent, pre)
            assert action.locator
            if action.patch:
                return await strategy.update(action.locator, action.patch, pre)
            assert action.action == "delete"
            return await strategy.delete(action.locator, pre)
    except Exception:
        return MutationOutcome(status="indeterminate", reason="indeterminate")


async def reconcile(
    config: RuntimeConfig, strategies: Mapping[str, InventoryStrategy], run_id: UUID
) -> ReconciliationRun:
    started = datetime.now(UTC)
    work: list[VassalWork] = []
    limits = config.limits
    sovereign = next(r for r in config.realms if r.id == config.sovereign_id)
    reader = strategies.get(sovereign.id)
    try:
        if reader is None:
            raise _Stop("source_incomplete", source=True)
        source, source_caps = await _observe(reader, sovereign.scope, limits, source=True)
        await _fresh(reader, source, source_caps, limits, source=True)
    except _Stop as error:
        return ReconciliationRun(
            run_id=run_id,
            started_at=started,
            finished_at=datetime.now(UTC),
            state="blocked",
            reasons=(error.reason,),
        )

    def make_plan(snapshot: InventorySnapshot, caps: Capabilities) -> MutationPlan:
        return build_plan(
            source,
            snapshot,
            source_capabilities=source_caps,
            target_capabilities=caps,
            aliases=config.aliases,
            references=config.facts,
        )

    source_error: Reason | None = None
    for realm in sorted(config.realms, key=lambda r: r.id):
        if realm.id == sovereign.id:
            continue
        plan: MutationPlan | None = None
        outcomes: list[MutationOutcome] = []
        reasons: list[Reason] = []
        try:
            if source_error:
                raise _Stop(source_error, source=True)
            writer = strategies.get(realm.id)
            if writer is None or writer is reader:
                raise _Stop("target_incomplete")
            baseline, caps = await _observe(writer, realm.scope, limits)
            plan = make_plan(baseline, caps)
            for action in plan.actions:
                if action.action == "hold":
                    assert action.reason
                    reasons.append(action.reason)
                    continue
                if action.action == "noop":
                    continue
                if action.action == "create" and len(baseline.records) >= limits.max_records:
                    raise _Stop("unsafe_write")
                await _fresh(writer, baseline, caps, limits)
                await _fresh(reader, source, source_caps, limits, source=True)
                result = await _apply(writer, action, baseline, limits)
                if not isinstance(result, MutationOutcome):
                    result = MutationOutcome(status="indeterminate", reason="indeterminate")
                outcomes.append(result)
                if result.status != "confirmed":
                    raise _Stop(result.reason or result.status)
                actual, current = await _observe(writer, realm.scope, limits)
                if current != caps or not _delta(baseline, actual, action, result):
                    raise _Stop("verification_mismatch")
                baseline = actual

            final, current = await _observe(writer, realm.scope, limits)
            if (
                current != caps
                or baseline.revision != final.revision
                or _records(baseline) != _records(final)
            ):
                raise _Stop("verification_mismatch")
            await _fresh(writer, final, caps, limits)
            await _fresh(reader, source, source_caps, limits, source=True)
            if not reasons and any(a.action != "noop" for a in make_plan(final, current).actions):
                raise _Stop("verification_mismatch")
        except _Stop as error:
            reasons.append(error.reason)
            if error.source:
                source_error = error.reason
        work.append(
            VassalWork(
                realm_id=realm.id,
                plan=plan,
                outcomes=tuple(outcomes),
                verification="incomplete" if reasons else "verified",
                reasons=tuple(dict.fromkeys(reasons)),
            )
        )
    run_reasons = tuple(dict.fromkeys(r for w in work for r in w.reasons))
    return ReconciliationRun(
        run_id=run_id,
        started_at=started,
        finished_at=datetime.now(UTC),
        state="blocked"
        if source_error and not any(w.outcomes for w in work)
        else "incomplete"
        if run_reasons
        else "complete",
        source=source,
        work=tuple(work),
        reasons=run_reasons,
    )
