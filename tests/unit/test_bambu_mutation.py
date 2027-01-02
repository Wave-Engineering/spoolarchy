"""Synthetic Bambu transaction boundaries. No routes, sessions or real account data."""

import httpx
import pytest

from spoolarchy.config import Limits
from spoolarchy.models import Scope, WritePrecondition
from spoolarchy.strategies.bambu_cloud import PageReceipt, read_pages
from spoolarchy.strategies.bambu_mutation import (
    Change,
    CloudMutations,
    DeleteSpool,
    NewSpool,
    Receipt,
    SetWeight,
)

SCOPE = Scope(realm_id="test", token="synthetic")
NEW = NewSpool(
    filamentId="TEST",
    filamentVendor="Example",
    filamentName="Sample",
    filamentType="PLA",
    color="#101010",
    grams=250,
)
# Intentionally larger than the largest safe JavaScript integer.
KEY = 2**53 + 1
EDIT = SetWeight(id=KEY, grams=200)
REMOVE = DeleteSpool(id=KEY)


def row(key: int) -> dict[str, object]:
    return dict(
        id=key,
        filamentId="TEST",
        filamentVendor="Example",
        filamentName="Sample",
        filamentType="PLA",
        color="#101010",
        colors=None,
        netWeight=250,
        totalNetWeight=250,
        depleted=False,
        status=0,
    )


class Trial:
    def __init__(self) -> None:
        # A different physical unit of the exact same product must survive every step.
        self.rows = {1: row(1) | {"note": "private", "inPrinter": True}}
        self.version = 1
        self.calls: list[Change] = []
        self.reads = 0
        self.fault = ""
        self.service = CloudMutations(SCOPE, Limits(), self.read, self.write)

    @property
    def pre(self) -> WritePrecondition:
        return WritePrecondition(scope=SCOPE, revision=str(self.version))

    async def read(self, offset: int, limit: int) -> PageReceipt:
        self.reads += 1
        if self.fault == "expired" and self.calls:
            return PageReceipt(httpx.Response(401))
        body: dict[str, object] = {"hits": list(self.rows.values())[offset : offset + limit]}
        if self.fault != "hits_only":
            body["total"] = len(self.rows)
        return PageReceipt(httpx.Response(200, json=body), self.pre)

    async def write(self, change: Change, pre: WritePrecondition) -> Receipt:
        self.calls.append(change)
        if self.fault == "race":
            self.version += 1
        if pre != self.pre:
            return Receipt("rejected")
        if isinstance(change, NewSpool):
            assert change == NEW and KEY not in self.rows
            self.rows[KEY] = row(KEY)
        elif isinstance(change, SetWeight):
            self.rows[change.id]["netWeight"] = change.grams
        else:
            del self.rows[change.id]
        self.version += 1
        if self.fault == "lost_ack":
            raise httpx.ReadTimeout("private")
        if self.fault == "collateral":
            self.rows[1]["note"] = "changed"
        if self.fault == "wrong_row":
            self.rows[KEY]["netWeight"] = 250
            self.rows[1]["netWeight"] = 200
        if self.fault == "extra":
            self.rows[3] = row(3)
        return Receipt("applied", 1 if self.fault == "wrong_id" else KEY)


@pytest.mark.asyncio
async def test_cloud_mutation_outcome() -> None:
    trial = Trial()
    original = trial.rows[1].copy()
    sequence: tuple[Change, ...] = (NEW, EDIT, REMOVE)
    for step, change in enumerate(sequence, start=1):
        before = trial.pre
        result = await trial.service.apply(change, before)
        assert result.status == "confirmed" and result.locator
        assert result.locator.locator == str(KEY) and result.locator.realm_id == "test"
        assert trial.reads == 2 * step
        assert original == trial.rows[1]
        if step < 3:
            assert trial.rows[KEY]["netWeight"] == (250 if step == 1 else 200)
    assert trial.rows == {1: original}
    assert trial.calls == [NEW, EDIT, REMOVE]


@pytest.mark.asyncio
async def test_no_unverified_dispatch() -> None:
    trial = Trial()
    disabled = CloudMutations(SCOPE, Limits(), trial.read)
    other = Scope(realm_id="test", token="other")
    for change in (NEW, EDIT, REMOVE):
        assert (await disabled.apply(change, trial.pre)).reason == "unsupported_operation"
        for bad in (
            trial.pre.model_copy(update={"scope": other}),
            trial.pre.model_copy(update={"revision": "old"}),
        ):
            assert (await trial.service.apply(change, bad)).status == "rejected"
    for change in (EDIT, REMOVE):
        assert (await trial.service.apply(change, trial.pre)).status == "rejected"
    trial.fault = "hits_only"
    assert (await trial.service.apply(NEW, trial.pre)).status == "rejected"
    assert not trial.calls


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault", ["race", "lost_ack", "expired", "collateral", "extra", "wrong_id", "wrong_row"]
)
async def test_drift_or_lost_response_stops_without_replay(fault: str) -> None:
    trial = Trial()
    trial.rows[KEY] = row(KEY)
    trial.fault = fault
    outcome = await trial.service.apply(EDIT, trial.pre)
    assert outcome.status == ("rejected" if fault == "race" else "indeterminate")
    assert trial.calls == [EDIT] and "private" not in repr(outcome)
    if fault == "lost_ack":
        seen = await read_pages(trial.read, SCOPE, Limits())
        assert {r.id: r.netWeight for r in seen.rows}[KEY] == 200
        assert "private" not in repr(seen.rows) and trial.calls == [EDIT]


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [NEW, EDIT, REMOVE])
async def test_lost_ack_cannot_trigger_second_dispatch(change: Change) -> None:
    trial = Trial()
    if not isinstance(change, NewSpool):
        trial.rows[KEY] = row(KEY)
    trial.fault = "lost_ack"
    pre = trial.pre
    assert (await trial.service.apply(change, pre)).status == "indeterminate"
    assert (await trial.service.apply(change, pre)).reason == "stale_snapshot"
    assert trial.calls == [change]
    assert (KEY in trial.rows) == (change != REMOVE)


@pytest.mark.asyncio
async def test_reject_invalid_weight_or_missing_name() -> None:
    trial = Trial()
    for overrides in (
        {"filamentName": ""},
        {"status": 1},
        {"totalNetWeight": 100},
        {"depleted": True},
        {"netWeight": 200},
    ):
        trial.rows[KEY] = row(KEY) | overrides
        assert (await trial.service.apply(EDIT, trial.pre)).reason == "unsupported_projection"
    assert not trial.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [401, 403])
async def test_expired_preflight_requires_authorization(status: int) -> None:
    trial = Trial()

    async def expired(offset: int, limit: int) -> PageReceipt:
        return PageReceipt(httpx.Response(status))

    service = CloudMutations(SCOPE, Limits(), expired, trial.write)
    for change in (NEW, EDIT, REMOVE):
        outcome = await service.apply(change, trial.pre)
        assert outcome.status == "rejected" and outcome.reason == "authorization_required"
    assert not trial.calls


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "limits,capacity", [(Limits(max_pages=1), 20), (Limits(max_records=7), 7)]
)
async def test_create_requires_room_for_readback(limits: Limits, capacity: int) -> None:
    trial = Trial()
    trial.rows = {i: row(i) for i in range(1, capacity + 1)}
    service = CloudMutations(SCOPE, limits, trial.read, trial.write)
    result = await service.apply(NEW, trial.pre)
    assert result.status == "rejected" and result.reason == "unsafe_write"
    assert not trial.calls
    del trial.rows[capacity]
    trial.version += 1
    assert (await service.apply(NEW, trial.pre)).status == "confirmed"
    assert trial.calls == [NEW]
