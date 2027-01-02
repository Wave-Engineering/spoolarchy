"""Deterministic admission and scheduling tests using a paused runner and virtual clock."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest

from spoolarchy.config import Triggers
from spoolarchy.core.coordinator import Busy, Coordinator
from spoolarchy.models import MutationOutcome, ReconciliationRun

pytestmark = pytest.mark.asyncio


class Runner:
    def __init__(self) -> None:
        self.started: asyncio.Queue[UUID] = asyncio.Queue()
        self.release = asyncio.Event()
        self.calls: list[UUID] = []

    async def __call__(self, key: UUID) -> ReconciliationRun:
        self.calls.append(key)
        self.started.put_nowait(key)
        started = datetime.now(UTC)
        await self.release.wait()
        self.release.clear()
        return ReconciliationRun(
            run_id=key, state="complete", started_at=started, finished_at=datetime.now(UTC)
        )

    async def entered(self) -> UUID:
        return await asyncio.wait_for(self.started.get(), 2)


async def idle(coord: Coordinator) -> None:
    await asyncio.wait_for(coord.wait_idle(), 2)


async def test_coordinator_pending_and_busy() -> None:
    runner = Runner()
    coord = Coordinator(Triggers(), runner)
    await coord.start()
    await coord.source_ready()
    await coord.source_changed(MutationOutcome(status="confirmed"))
    assert coord.current is None and coord.latest is None
    first, coalesced = await coord.request_run()
    assert not coalesced and await runner.entered() == first
    assert coord.current and coord.current.run_id == first
    assert await asyncio.gather(*(coord.request_run() for _ in range(32))) == [(first, True)] * 32
    with pytest.raises(Busy):
        async with coord.exclusive():
            pytest.fail("provider operation reached during run")
    assert coord.pending
    runner.release.set()
    second = await runner.entered()
    assert second != first and not coord.pending
    assert coord.latest and coord.latest.run_id == first
    runner.release.set()
    await idle(coord)
    assert coord.current is None and coord.latest.run_id == second
    assert runner.calls == [first, second]
    await coord.close()


async def test_exclusive_follow_up_and_triggers() -> None:
    runner = Runner()
    coord = Coordinator(Triggers(startup=True, on_source_change=True), runner)
    await coord.start()
    assert coord.current is None
    async with coord.exclusive():
        with pytest.raises(Busy):
            async with coord.exclusive():
                pytest.fail("nested admission")
        await coord.source_ready()
        assert coord.pending
        reserved, merged = await coord.request_run()
        assert merged and await coord.request_run() == (reserved, True)
        assert not runner.calls
    assert await runner.entered() == reserved
    await coord.source_ready()
    assert not coord.pending
    runner.release.set()
    await idle(coord)
    async with coord.exclusive():
        await coord.source_changed(MutationOutcome(status="rejected"))
        await coord.source_changed(MutationOutcome(status="indeterminate"))
        assert not coord.pending
        await coord.source_changed(MutationOutcome(status="confirmed"))
        assert coord.pending
    assert await runner.entered() != reserved
    runner.release.set()
    await idle(coord)
    assert len(runner.calls) == 2
    await coord.close()


async def test_runner_failure_redacted_and_unwind() -> None:
    calls = 0

    async def failure(key: UUID) -> ReconciliationRun:
        nonlocal calls
        calls += 1
        raise ValueError("private")

    coord = Coordinator(Triggers(), failure)
    with pytest.raises(ValueError):
        async with coord.exclusive():
            await coord.request_run()
            raise ValueError("aborted")
    await idle(coord)
    assert calls == 1 and coord.latest and coord.latest.state == "incomplete"
    assert coord.latest.reasons == ("indeterminate",) and "private" not in repr(coord.latest)
    async with coord.exclusive():
        assert not coord.pending
    await coord.close()


async def test_periodic_skips_missed_ticks_and_drains_on_close() -> None:
    runner = Runner()
    clock = 0.0
    delays: asyncio.Queue[float] = asyncio.Queue()
    tick = asyncio.Event()
    stopped = asyncio.Event()

    async def sleep(seconds: float) -> None:
        delays.put_nowait(seconds)
        try:
            await tick.wait()
        except asyncio.CancelledError:
            stopped.set()
            raise
        tick.clear()

    coord = Coordinator(
        Triggers(periodic=True, interval_seconds=30), runner, clock=lambda: clock, sleep=sleep
    )
    await coord.start()
    await coord.start()
    assert await asyncio.wait_for(delays.get(), 2) == 30
    assert not runner.calls
    clock = 301.0
    tick.set()
    await runner.entered()
    assert await asyncio.wait_for(delays.get(), 2) == 30
    assert not coord.pending
    clock += 30
    tick.set()
    assert await asyncio.wait_for(delays.get(), 2) == 30
    assert coord.pending
    closing = asyncio.create_task(coord.close())
    await asyncio.wait_for(stopped.wait(), 2)
    assert not closing.done() and not coord.pending
    with pytest.raises(Busy):
        await coord.request_run()
    runner.release.set()
    await asyncio.wait_for(closing, 2)
    assert len(runner.calls) == 1 and coord.latest and coord.latest.state == "complete"
    await coord.close()
    with pytest.raises(Busy):
        async with coord.exclusive():
            pytest.fail("admission after shutdown")
