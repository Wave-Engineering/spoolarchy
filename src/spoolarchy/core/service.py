"""One admission boundary for operator commands, credentials and reconciliation."""

import asyncio
from contextlib import suppress
from uuid import UUID

from pydantic import SecretStr

from ..config import RuntimeConfig
from ..models import (
    AccessState,
    Capabilities,
    FieldPatch,
    InventorySnapshot,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    Operation,
    Reason,
    ReconciliationRun,
    WritePrecondition,
)
from ..registry import Registry
from .coordinator import Coordinator
from .execution import reconcile
from .identity import validate_observation
from .revision import revision_token


def reject(reason: Reason) -> MutationOutcome:
    return MutationOutcome(status="rejected", reason=reason)


class InventoryService:
    def __init__(self, config: RuntimeConfig, registry: Registry):
        self.config = config
        self.scopes = {d.id: d.scope for d in config.realms}
        self.strategies = {d.id: registry.create_strategy(d) for d in config.realms}
        self._access: dict[str, AccessState] = {k: "unavailable" for k in self.strategies}
        self.coordinator = Coordinator(config.triggers, self._run)

    async def _run(self, run_id: UUID) -> ReconciliationRun:
        ready = {k: v for k, v in self.strategies.items() if self._access[k] == "ready"}
        return await reconcile(self.config, ready, run_id)

    @property
    def current(self) -> ReconciliationRun | None:
        return self.coordinator.current

    @property
    def latest(self) -> ReconciliationRun | None:
        return self.coordinator.latest

    async def request_run(self) -> tuple[UUID, bool]:
        return await self.coordinator.request_run()

    async def _connect(self, realm_id: str, credential: SecretStr | None) -> AccessState:
        adapter = self.strategies[realm_id]
        self._access[realm_id] = "unavailable"
        try:
            async with asyncio.timeout(self.config.limits.connect_timeout_seconds):
                access = await adapter.connect(credential)
                caps = await adapter.capabilities()
                if caps.scope != self.scopes[realm_id] or caps.access != access:
                    await adapter.close()
                    return "unavailable"
                self._access[realm_id] = access
                return access
        except Exception:
            return "unavailable"

    async def start(self) -> None:
        async with self.coordinator.exclusive():
            states = await asyncio.gather(*(self._connect(k, None) for k in self.strategies))
        await self.coordinator.start()
        if dict(zip(self.strategies, states, strict=True))[self.config.sovereign_id] == "ready":
            await self.coordinator.source_ready()

    async def close(self) -> None:
        await self.coordinator.close()
        for adapter in self.strategies.values():
            with suppress(Exception):
                async with asyncio.timeout(self.config.limits.operation_timeout_seconds):
                    await adapter.close()

    async def connect(self, realm_id: str, credential: SecretStr | None = None) -> AccessState:
        async with self.coordinator.exclusive():
            state = await self._connect(realm_id, credential)
            if state == "ready" and realm_id == self.config.sovereign_id:
                await self.coordinator.source_ready()
            return state

    async def capabilities(self, realm_id: str) -> Capabilities:
        async with asyncio.timeout(self.config.limits.operation_timeout_seconds):
            caps = await self.strategies[realm_id].capabilities()
        if caps.scope != self.scopes[realm_id]:
            raise PermissionError("scope changed")
        if self._access[realm_id] != "ready":
            return caps.model_copy(update={"access": self._access[realm_id]})
        return caps

    async def _read(self, realm_id: str) -> InventorySnapshot:
        if (await self.capabilities(realm_id)).access != "ready":
            raise PermissionError("session unavailable")
        scope = self.scopes[realm_id]
        async with asyncio.timeout(self.config.limits.snapshot_timeout_seconds):
            snap = await self.strategies[realm_id].observe(scope)
        if snap.scope != scope or len(snap.records) > self.config.limits.max_records:
            raise PermissionError("observation outside configured bounds")
        return snap

    async def observe(self, realm_id: str) -> InventorySnapshot:
        async with self.coordinator.exclusive():
            return await self._read(realm_id)

    async def mutate(
        self,
        change: NativeIntent | FieldPatch | None,
        pre: WritePrecondition,
        locator: NativeRecordIdentity | None = None,
        *,
        expected_snapshot: InventorySnapshot | None = None,
    ) -> MutationOutcome:
        async with self.coordinator.exclusive():
            result = await self._change(change, pre, locator, expected_snapshot)
            await self.coordinator.source_changed(result)
            return result

    async def _change(
        self,
        change: NativeIntent | FieldPatch | None,
        pre: WritePrecondition,
        locator: NativeRecordIdentity | None,
        expected_snapshot: InventorySnapshot | None,
    ) -> MutationOutcome:
        source = self.config.sovereign_id
        strategy = self.strategies[source]
        if pre.scope != self.scopes[source] or (locator and locator.realm_id != source):
            return reject("stale_snapshot")
        if isinstance(change, NativeIntent) != (locator is None):
            return reject("unsupported_projection")
        operation: Operation = (
            "create" if locator is None else ("delete" if change is None else "update")
        )
        try:
            caps = await self.capabilities(source)
            if refusal := caps.refusal(operation):
                return reject(refusal)
            snap = await self._read(source)
            caps = await self.capabilities(source)
            if refusal := caps.refusal(operation):
                return reject(refusal)
            if not validate_observation(snap, caps):
                return reject("source_incomplete")
            if expected_snapshot is not None and revision_token(
                expected_snapshot
            ) != revision_token(snap):
                return reject("stale_snapshot")
            if pre != snap.precondition:
                return reject("stale_snapshot")
            if locator and not any(r.managed and r.native == locator for r in snap.records):
                return reject("stale_snapshot")
            if change is not None:
                known = {f.name for f in change.fields if f.kind == "known"}
                if any(
                    f.name not in caps.supported
                    or (
                        f.kind == "cleared"
                        and (f.name not in caps.clearable or f.name in caps.required)
                    )
                    for f in change.fields
                ):
                    return reject("unsupported_projection")
                if isinstance(change, NativeIntent):
                    if change.unit_key and caps.granularity == "product":
                        return reject("unsupported_projection")
                    if not caps.required <= known:
                        return reject("missing_required_property")
                elif not change.fields and change.available is None:
                    return reject("unsupported_projection")
            async with asyncio.timeout(self.config.limits.snapshot_timeout_seconds):
                if await strategy.check_freshness(snap) != "current":
                    return reject("stale_snapshot")
        except Exception:
            return reject("source_incomplete")
        try:
            async with asyncio.timeout(self.config.limits.operation_timeout_seconds):
                if isinstance(change, NativeIntent):
                    result = await strategy.create(change, pre)
                else:
                    assert locator is not None
                    if change is None:
                        result = await strategy.delete(locator, pre)
                    else:
                        result = await strategy.update(locator, change, pre)
            if result.status != "confirmed":
                return result
            if (
                result.locator is None
                or result.locator.realm_id != source
                or (locator and result.locator.locator != locator.locator)
                or (
                    not locator
                    and any(r.native.locator == result.locator.locator for r in snap.records)
                )
            ):
                return MutationOutcome(status="indeterminate", reason="verification_mismatch")
            return result
        except Exception:
            return MutationOutcome(status="indeterminate", reason="indeterminate")
