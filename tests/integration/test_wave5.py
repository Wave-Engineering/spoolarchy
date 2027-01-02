"""Exercise the Wave 5 service boundary without access to a native provider."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from pydantic import SecretStr

from spoolarchy.config import RealmDefinition, RuntimeConfig, Triggers
from spoolarchy.core.coordinator import Busy
from spoolarchy.core.service import InventoryService
from spoolarchy.models import (
    AccessState,
    FieldPatch,
    InventorySnapshot,
    MutationOutcome,
    NativeIntent,
    ReconciliationRun,
    Scope,
    WritePrecondition,
)
from spoolarchy.registry import Registration, Registry
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings
from tests.fixtures.inventory import td

pytestmark = pytest.mark.asyncio
A = NativeIntent(key="sku:A", fields=(td(1),))
B = NativeIntent(key="sku:B", fields=(td(2),))


class Realms:
    """Restart with fresh sessions and only the external stores' rows and revisions."""

    def __init__(self, *names: str):
        self.definitions = tuple(
            RealmDefinition(id=name, strategy="fixture", settings=FixtureSettings(store=name))
            for name in names
        )
        self.stores: dict[str, FakeStrategy] = {}

    def open(self, definition: RealmDefinition) -> FakeStrategy:
        store = FakeStrategy(definition)
        previous = self.stores.get(definition.id)
        if previous:
            store.rows = previous.rows.copy()
            store.version = previous.version
        self.stores[definition.id] = store
        return store

    @asynccontextmanager
    async def running(
        self, sovereign: str, triggers: Triggers | None = None
    ) -> AsyncIterator[InventoryService]:
        config = RuntimeConfig(
            sovereign_id=sovereign, realms=self.definitions, triggers=triggers or Triggers()
        )
        registry = Registry(fixture=Registration(FixtureSettings, self.open))
        service = InventoryService(config, registry)
        async with asyncio.timeout(5):
            await service.start()
            try:
                yield service
            finally:
                await service.close()


async def reconcile(service: InventoryService) -> ReconciliationRun:
    run_id, coalesced = await service.request_run()
    assert not coalesced
    await service.coordinator.wait_idle()
    latest = service.latest
    assert latest and latest.run_id == run_id and service.current is None
    return latest


async def add(service: InventoryService, realm: str, item: NativeIntent) -> None:
    snapshot = await service.observe(realm)
    result = await service.mutate(item, snapshot.precondition)
    assert result.status == "confirmed"


async def test_it12_it16_restart_then_reverse_roles() -> None:
    realms = Realms("left", "right")
    async with realms.running("left") as service:
        await add(service, "left", A)
        assert (await reconcile(service)).state == "complete"
        left = await service.observe("left")
        right = await service.observe("right")
        assert left.revision == right.revision == "1"
        assert left.records[0].native.locator == right.records[0].native.locator
        # Matching locator strings across Realms never authorize a direct Vassal edit.
        rejected = await service.mutate(None, left.precondition, right.records[0].native)
        assert rejected.status == "rejected"

    async with realms.running("left") as service:
        assert service.latest is None and service.current is None
        assert (await reconcile(service)).state == "complete"
        assert (await service.observe("left")).precondition == left.precondition
        assert (await service.observe("right")).precondition == right.precondition

    async with realms.running("right") as service:
        source = await service.observe("right")
        update = await service.mutate(
            FieldPatch(fields=(td(3),)), source.precondition, source.records[0].native
        )
        assert update.status == "confirmed"
        assert (await reconcile(service)).state == "complete"
        for name in ("left", "right"):
            observed = await service.observe(name)
            assert observed.revision == "2" and len(observed.records) == 1
            assert observed.records[0].fields[0].value == 3
            assert observed.records[0].native.realm_id == name


async def test_it03_busy_and_coalesced_runs_use_fresh_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    realms = Realms("a", "b")
    async with realms.running("a") as service:
        source = realms.stores["a"]
        previous = await service.observe("a")
        entered, release = asyncio.Event(), asyncio.Event()
        observe = source.observe

        async def pause(scope: Scope) -> InventorySnapshot:
            snapshot = await observe(scope)
            if not entered.is_set():
                entered.set()
                await release.wait()
                return snapshot.model_copy(update={"complete": False})
            return snapshot

        monkeypatch.setattr(source, "observe", pause)
        active, pending = await service.request_run()
        assert not pending
        try:
            await entered.wait()
            assert service.current and service.current.run_id == active
            for _ in range(5):
                assert await service.request_run() == (active, True)
            with pytest.raises(Busy):
                await service.mutate(A, previous.precondition)
            with pytest.raises(Busy):
                await service.connect("a")
            assert source.version == 0 and realms.stores["b"].version == 0
            # An external write occurs after the first snapshot. The pending run must reread.
            assert (await source.create(B, previous.precondition)).status == "confirmed"
        finally:
            release.set()
        await service.coordinator.wait_idle()
        assert service.latest and service.latest.run_id != active
        assert service.latest.state == "complete"
        target = await service.observe("b")
        assert target.revision == "1" and target.records[0].product.key == B.key


async def test_it10_lost_ack_stops_one_target_then_recovers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    realms = Realms("a", "b", "c")
    async with realms.running("a") as service:
        await add(service, "a", A)
        await add(service, "a", B)
        target = realms.stores["b"]
        create = target.create
        calls: list[str] = []

        async def lose_ack(record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            calls.append(record.key)
            outcome = await create(record, pre)
            if len(calls) == 1:
                assert outcome.status == "confirmed"
                raise TimeoutError("simulated lost acknowledgment")
            return outcome

        monkeypatch.setattr(target, "create", lose_ack)
        run = await reconcile(service)
        assert run.state == "incomplete"
        work = {w.realm_id: w for w in run.work}
        assert work["b"].verification == "incomplete"
        assert [o.status for o in work["b"].outcomes] == ["indeterminate"]
        assert work["c"].verification == "verified"
        assert calls == [A.key] and target.version == 1 and realms.stores["c"].version == 2
        assert (await reconcile(service)).state == "complete"
        assert calls == [A.key, B.key]
        assert all(s.version == 2 for s in realms.stores.values())


async def test_incomplete_empty_blocks_then_verified_empty_retires() -> None:
    realms = Realms("a", "b")
    async with realms.running("a") as service:
        await add(service, "a", A)
        assert (await reconcile(service)).state == "complete"
        source = await service.observe("a")
        result = await service.mutate(None, source.precondition, source.records[0].native)
        assert result.status == "confirmed"
        realms.stores["a"].complete = False
        assert (await reconcile(service)).state == "blocked"
        assert realms.stores["b"].version == 1
        realms.stores["a"].complete = True
        assert (await reconcile(service)).state == "complete"
        assert (await reconcile(service)).state == "complete"
        target = await service.observe("b")
        assert target.complete and target.revision == "2" and target.records == ()


async def test_it12_no_vassals_and_unsupported_granularity() -> None:
    async with Realms("only").running("only", Triggers(on_source_change=True)) as service:
        await add(service, "only", A)
        await service.coordinator.wait_idle()
        assert service.latest and service.latest.state == "complete" and not service.latest.work
        assert (await service.observe("only")).revision == "1"

    realms = Realms("a", "b")
    async with realms.running("a") as service:
        await add(service, "a", A)
        target = realms.stores["b"]
        target.caps = target.caps.model_copy(update={"granularity": "unit"})
        run = await reconcile(service)
        assert run.state == "complete" and target.version == 0
        plan = run.work[0].plan
        assert plan and [o.reason for o in plan.omissions] == ["unsupported_projection"]


async def test_it09_source_drift_stops_all_remaining_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Vassals are processed in ID order regardless of their declaration order.
    realms = Realms("c", "a", "b")
    async with realms.running("a") as service:
        await add(service, "a", A)
        await add(service, "a", B)
        source, first, later = (realms.stores[k] for k in ("a", "b", "c"))
        create = first.create

        async def drift(record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            outcome = await create(record, pre)
            source.version += 1
            return outcome

        monkeypatch.setattr(first, "create", drift)
        run = await reconcile(service)
        assert run.state == "incomplete" and "stale_snapshot" in run.reasons
        assert first.version == 1 and later.version == 0
        assert [r.product.key for r in first.rows.values()] == [A.key]


async def test_failed_reconnect_revokes_previous_session(monkeypatch: pytest.MonkeyPatch) -> None:
    realms = Realms("a", "b")
    async with realms.running("a") as service:
        await add(service, "a", A)
        source = realms.stores["a"]
        pre = (await service.observe("a")).precondition
        calls: list[str] = []
        observe, create = source.observe, source.create

        async def fail(credential: SecretStr | None) -> AccessState:
            # The provider's old capabilities still say ready after failed reauthorization.
            raise TimeoutError("private")

        async def read(scope: Scope) -> InventorySnapshot:
            calls.append("observe")
            return await observe(scope)

        async def write(record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            calls.append("create")
            return await create(record, pre)

        with monkeypatch.context() as patch:
            patch.setattr(source, "connect", fail)
            patch.setattr(source, "observe", read)
            patch.setattr(source, "create", write)
            assert await service.connect("a") == "unavailable"
            with pytest.raises(PermissionError):
                await service.observe("a")
            assert (await service.mutate(B, pre)).status == "rejected"
            blocked = await reconcile(service)
            assert blocked.state == "blocked" and "private" not in repr(blocked)
            assert not calls and realms.stores["b"].version == 0

        assert await service.connect("a") == "ready"
        assert (await reconcile(service)).state == "complete"
        assert realms.stores["b"].version == 1
