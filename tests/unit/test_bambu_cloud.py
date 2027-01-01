"""Synthetic transport evidence. No credentials and no provider dispatch."""

import json
from pathlib import Path

import httpx
import pytest

from spoolarchy.config import Limits
from spoolarchy.models import Scope, WritePrecondition
from spoolarchy.strategies.bambu_cloud import ListObservation, PageReceipt, read_pages

SCOPE = Scope(realm_id="cloud", token="test-only")
BOUND = WritePrecondition(scope=SCOPE, revision="test-revision")
SAMPLE = Path(__file__).parents[1] / "fixtures/bambu/page.json"


def spool(i: int) -> dict[str, object]:
    row: dict[str, object] = json.loads(SAMPLE.read_bytes())["hits"][0]
    return row | {"id": i, "status": 0}


def page(
    *ids: int, total: int | None = None, observed: WritePrecondition | None = BOUND
) -> PageReceipt:
    body: dict[str, object] = {"hits": [spool(i) for i in ids]}
    if total is not None:
        body["total"] = total
    return PageReceipt(httpx.Response(200, json=body), observed)


class Script:
    def __init__(self, *receipts: PageReceipt):
        self.receipts = iter(receipts)
        self.calls: list[tuple[int, int]] = []

    async def read(self, offset: int, limit: int) -> PageReceipt:
        self.calls.append((offset, limit))
        return next(self.receipts)

    async def collect(self, limits: Limits | None = None) -> ListObservation:
        return await read_pages(self.read, SCOPE, limits or Limits())


@pytest.mark.asyncio
async def test_hits_only_overflow_stops_before_second_request() -> None:
    # A provider can repeat the full list despite offset and limit.
    response = page(*range(1, 24), observed=None)
    script = Script(response, response)
    result = await script.collect()
    assert script.calls == [(0, 20)] and len(result.rows) == 23
    assert result.observed is None
    assert set(result.issues) == {
        "scope_unverified",
        "snapshot_unverified",
        "termination_unverified",
        "page_overflow",
    }
    for p in (page(), page(1)):
        assert (await Script(p).collect()).issues == ("termination_unverified",)
    assert (await Script(page(total=0, observed=None)).collect()).observed is None


@pytest.mark.asyncio
async def test_cloud_pagination_and_expiry() -> None:
    assert await Script(page(total=0)).collect() == ListObservation((), (), BOUND)
    first = page(*range(1, 21), total=21)
    script = Script(first, page(21, total=21))
    result = await script.collect()
    assert script.calls == [(0, 20), (20, 20)] and result.observed == BOUND
    assert not result.issues and len(result.rows) == 21
    other = WritePrecondition(
        scope=Scope(realm_id="cloud", token="other"), revision="test-revision"
    )
    changed = WritePrecondition(scope=SCOPE, revision="drift")
    for second, issue in (
        (page(1, total=21), "duplicate_id"),
        (page(total=21), "count_mismatch"),
        (page(21, total=22), "count_mismatch"),
        (page(21, total=21, observed=other), "scope_unverified"),
        (page(21, total=21, observed=changed), "snapshot_unverified"),
        (page(21, total=21, observed=None), "snapshot_unverified"),
        (PageReceipt(httpx.Response(401)), "authorization_required"),
        (PageReceipt(httpx.Response(503, text="sensitive")), "read_failed"),
        (PageReceipt(httpx.Response(204)), "read_failed"),
    ):
        failure = await Script(first, second).collect()
        assert failure.issues == (issue,) and not failure.rows and failure.observed is None
        assert "sensitive" not in repr(failure)
    for limits in (Limits(max_pages=1), Limits(max_records=20)):
        assert (await Script(first).collect(limits)).issues == ("limit_exceeded",)


@pytest.mark.asyncio
async def test_invalid_observations_fail_closed() -> None:
    for bad in (
        {"id": True},
        {"id": 1.1},
        {"status": True},
        {"status": 2},
        {"depleted": "false"},
        {"netWeight": -1},
        {"colors": [False]},
    ):
        response = httpx.Response(200, json={"hits": [spool(1) | bad], "total": 1})
        assert (await Script(PageReceipt(response, BOUND)).collect()).issues == ("invalid_page",)
    for raw in (
        '{"hits":[],"total":0,"hits":[]}',
        '{"hits":[],"total":false}',
        '{"hits":[],"total":0,"error":"sensitive"}',
        "<html>Login</html>",
    ):
        result = await Script(PageReceipt(httpx.Response(200, text=raw), BOUND)).collect()
        assert result.issues == ("invalid_page",) and not result.rows

    async def timeout(offset: int, limit: int) -> PageReceipt:
        raise httpx.ReadTimeout("sensitive")

    assert await read_pages(timeout, SCOPE, Limits()) == ListObservation((), ("read_failed",))


@pytest.mark.asyncio
async def test_info_needed_and_depleted_are_independent() -> None:
    missing = spool(1) | {
        "status": 1,
        "filamentId": "",
        "filamentName": "",
        "filamentVendor": "",
        "note": "sensitive",
        "amsSn": "private",
    }
    depleted = spool(2) | {"depleted": True, "netWeight": 0}
    response = httpx.Response(200, json={"hits": [missing, depleted]})
    result = await Script(PageReceipt(response)).collect()
    a, b = result.rows
    assert a.needs_info and not a.depleted and a.mass.kind == "unknown"
    assert b.depleted and not b.needs_info and b.mass.value == 0
    assert all(secret not in repr(result.rows) for secret in ("sensitive", "private"))
