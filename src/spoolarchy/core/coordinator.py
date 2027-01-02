"""Single event-loop admission for one process. All status is transient."""

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

from ..config import Triggers
from ..models import MutationOutcome, ReconciliationRun


class Busy(Exception):
    """Conflicting access or closed intake. No provider operation was dispatched."""


class Coordinator:
    def __init__(
        self,
        triggers: Triggers,
        runner: Callable[[UUID], Awaitable[ReconciliationRun]],
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._triggers = triggers
        self._runner = runner
        self._clock = clock
        self._sleep = sleep
        self._lock = asyncio.Lock()
        self._idle = asyncio.Event()
        self._idle.set()
        self._closed = False
        self._startup_sent = False
        self._timer: asyncio.Task[None] | None = None
        self._worker: asyncio.Task[None] | None = None
        self._current: ReconciliationRun | None = None
        self._latest: ReconciliationRun | None = None
        self._pending: UUID | None = None

    @property
    def current(self) -> ReconciliationRun | None:
        return self._current

    @property
    def latest(self) -> ReconciliationRun | None:
        return self._latest

    @property
    def pending(self) -> bool:
        return self._pending is not None

    async def wait_idle(self) -> None:
        await self._idle.wait()

    async def start(self) -> None:
        """Arm periodic requests. Startup reconciliation waits for source readiness."""
        async with self._lock:
            if self._closed:
                raise Busy
            if self._triggers.periodic and self._timer is None:
                deadline = self._clock() + self._triggers.interval_seconds
                self._timer = asyncio.create_task(self._periodic(deadline))

    async def _periodic(self, deadline: float) -> None:
        while not self._closed:
            delay = deadline - self._clock()
            if delay > 0:
                await self._sleep(delay)
                continue
            async with self._lock:
                if self._closed:
                    return
                self._request()
            # Skip missed ticks instead of replaying a backlog after suspension.
            deadline = self._clock() + self._triggers.interval_seconds

    async def source_ready(self) -> None:
        async with self._lock:
            if not self._closed and self._triggers.startup and not self._startup_sent:
                self._startup_sent = True
                self._request()

    async def source_changed(self, outcome: MutationOutcome) -> None:
        async with self._lock:
            if (
                not self._closed
                and self._triggers.on_source_change
                and outcome.status == "confirmed"
            ):
                self._request()

    async def request_run(self) -> tuple[UUID, bool]:
        async with self._lock:
            if self._closed:
                raise Busy
            return self._request()

    def _request(self) -> tuple[UUID, bool]:
        if not self._idle.is_set():
            if self._pending is None:
                self._pending = uuid4()
            # A direct operation has no active run ID. Reserve one for its follow-up.
            return (self._current.run_id if self._current else self._pending), True
        run_id = uuid4()
        self._launch(run_id)
        return run_id, False

    def _launch(self, run_id: UUID) -> None:
        self._idle.clear()
        self._current = ReconciliationRun(
            run_id=run_id, started_at=datetime.now(UTC), state="running"
        )
        self._worker = asyncio.create_task(self._execute(self._current))

    def _release(self) -> None:
        # Hand admission directly to the follow-up without an intervening idle state.
        if self._pending is None:
            self._idle.set()
        else:
            next_id, self._pending = self._pending, None
            self._launch(next_id)

    @asynccontextmanager
    async def exclusive(self) -> AsyncIterator[None]:
        """Reserve admission. Never hold the state lock over provider I/O."""
        async with self._lock:
            if self._closed or not self._idle.is_set():
                raise Busy
            self._idle.clear()
        try:
            yield
        finally:
            async with self._lock:
                self._release()

    async def _execute(self, active: ReconciliationRun) -> None:
        try:
            result = await self._runner(active.run_id)
            if result.run_id != active.run_id or result.state not in (
                "complete",
                "blocked",
                "incomplete",
            ):
                raise ValueError("invalid terminal report")
        except (Exception, asyncio.CancelledError):
            # An exception after dispatch cannot establish whether an effect occurred.
            result = ReconciliationRun(
                run_id=active.run_id,
                started_at=active.started_at,
                finished_at=datetime.now(UTC),
                state="incomplete",
                reasons=("indeterminate",),
            )
        async with self._lock:
            self._latest = result
            self._current = None
            self._worker = None
            self._release()

    async def close(self) -> None:
        """Stop intake and wait for the already admitted operation to settle."""
        async with self._lock:
            self._closed = True
            self._pending = None
            timer = self._timer
            if timer is not None:
                timer.cancel()
        if timer is not None:
            await asyncio.gather(timer, return_exceptions=True)
        await self.wait_idle()
