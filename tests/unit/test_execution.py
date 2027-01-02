"""IT-09/10/12/16 with disposable, role-neutral native stores."""

from uuid import uuid4

import pytest

from spoolarchy.config import RealmDefinition, RuntimeConfig
from spoolarchy.core.execution import reconcile
from spoolarchy.models import (
    InventorySnapshot,
    MutationOutcome,
    NativeIntent,
    Scope,
    WritePrecondition,
)
from tests.fixtures.fake_strategy import FakeStrategy, FixtureSettings
from tests.fixtures.inventory import td


def setup_realms(*names: str) -> tuple[RuntimeConfig, dict[str, FakeStrategy]]:
    realms = tuple(
        RealmDefinition(id=name, strategy="fixture", settings=FixtureSettings(store=name))
        for name in names
    )
    return RuntimeConfig(sovereign_id=names[0], realms=realms), {
        r.id: FakeStrategy(r) for r in realms
    }


async def put(store: FakeStrategy, key: str, value: int = 2) -> None:
    pre = (await store.observe(store.scope)).precondition
    result = await store.create(NativeIntent(key="sku:" + key, fields=(td(value),)), pre)
    assert result.status == "confirmed"


@pytest.mark.asyncio
async def test_execution_advances_baseline_restarts_and_switches_roles() -> None:
    cfg, stores = setup_realms("a", "b")
    a, b = stores.values()
    await put(a, "A")
    await put(a, "B")
    await put(b, "B", 5)
    await put(b, "surplus")
    run = await reconcile(cfg, stores, uuid4())
    assert run.state == "complete" and run.work[0].verification == "verified"
    assert len(run.work[0].outcomes) == 3 and a.version == 2 and b.version == 5
    for config in (cfg, cfg.model_copy(update={"sovereign_id": "b"})):
        again = await reconcile(config, stores, uuid4())
        assert again.state == "complete" and not again.work[0].outcomes
        assert (a.version, b.version) == (2, 5)
    solo, one = setup_realms("solo")
    assert (await reconcile(solo, one, uuid4())).state == "complete"


@pytest.mark.asyncio
async def test_invalid_empty_source_and_target_isolation() -> None:
    cfg, stores = setup_realms("a", "b", "c")
    a, b, c = stores.values()
    await put(b, "surplus")
    await put(c, "surplus")
    a.complete = False
    assert (await reconcile(cfg, stores, uuid4())).state == "blocked"
    assert b.rows and c.rows
    a.complete = True
    b.complete = False
    run = await reconcile(cfg, stores, uuid4())
    assert run.state == "incomplete" and b.rows and not c.rows
    assert run.work[0].reasons == ("target_incomplete",)
    assert run.work[1].verification == "verified"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault", ["source", "collateral", "timeout", "target", "rejected", "unsafe"]
)
async def test_service_freshness_stop_and_outcome(fault: str) -> None:
    cfg, stores = setup_realms("a", "b", "c")
    a, _, c = stores.values()

    class Disrupted(FakeStrategy):
        async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
            result = await super().create(record, pre)
            if fault == "source":
                a.freshness = "unknown"
            if fault == "target":
                self.freshness = "stale"
            if fault == "timeout":
                raise TimeoutError("private")
            if fault == "collateral":
                self.rows["surplus"] = self.rows["1"].model_copy(
                    update={
                        "native": self.rows["1"].native.model_copy(update={"locator": "surplus"})
                    }
                )
            return result

    b = Disrupted(cfg.realms[1])
    stores["b"] = b
    if fault == "rejected":
        b.failure = MutationOutcome(status="rejected")
    if fault == "unsafe":
        b.caps = b.caps.model_copy(update={"write_mode": "disabled"})
    await put(a, "A")
    await put(a, "B")
    run = await reconcile(cfg, stores, uuid4())
    assert run.state == "incomplete" and "private" not in repr(run)
    assert b.version == (0 if fault in ("rejected", "unsafe") else 1)
    assert c.version == (0 if fault == "source" else 2)
    assert a.version == 2
    if fault == "timeout":
        assert run.work[0].outcomes[0].status == "indeterminate"
    if fault == "collateral":
        assert run.work[0].reasons == ("verification_mismatch",)
    if fault == "unsafe":
        assert run.work[0].reasons == ("unsafe_write",)


@pytest.mark.asyncio
async def test_final_readback_detects_change_after_own_delta() -> None:
    cfg, stores = setup_realms("a", "b")

    class Drift(FakeStrategy):
        reads = 0

        async def observe(self, scope: Scope) -> InventorySnapshot:
            self.reads += 1
            if self.reads == 3:
                self.rows.clear()  # Faulty provider retained a revision across a change.
            return await super().observe(scope)

    target = Drift(cfg.realms[1])
    stores["b"] = target
    await put(stores["a"], "A")
    result = await reconcile(cfg, stores, uuid4())
    assert result.state == "incomplete" and result.reasons == ("verification_mismatch",)
    assert target.version == 1 and target.reads == 3 and len(result.work[0].outcomes) == 1


@pytest.mark.asyncio
async def test_source_scope_record_limits_and_diagnostics() -> None:
    cfg, stores = setup_realms("a", "b")
    a, b = stores.values()
    await put(a, "A")
    await put(a, "B")
    tight = cfg.model_copy(update={"limits": cfg.limits.model_copy(update={"max_records": 1})})
    assert (await reconcile(tight, stores, uuid4())).state == "blocked"
    original = a.caps
    for change in ({"completeness": "unknown"}, {"scope": b.scope}, {"access": "unsupported"}):
        a.caps = original.model_copy(update=change)
        assert (await reconcile(cfg, stores, uuid4())).state == "blocked"
    assert b.version == 0
