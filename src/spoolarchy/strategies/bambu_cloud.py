"""Bambu Cloud list accounting, independent of provider sign-in and dispatch.

No production transport is registered. A browser response can supply rows, but
cannot on its own establish an owner, a stable revision or a complete inventory.
"""

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator

from ..config import Limits
from ..models import KnowledgeValue, Scope, WritePrecondition

PAGE_SIZE = 20

type Grams = Annotated[int, Field(ge=0, le=2**63 - 1)]
type ReadIssue = Literal[
    "authorization_required",
    "read_failed",
    "invalid_page",
    "limit_exceeded",
    "scope_unverified",
    "snapshot_unverified",
    "termination_unverified",
    "page_overflow",
    "duplicate_id",
    "count_mismatch",
]


class Spool(BaseModel):
    """Keep only evidence needed for mapping. Never retain notes or device IDs."""

    model_config = ConfigDict(frozen=True, strict=True, extra="ignore", hide_input_in_errors=True)
    id: int = Field(ge=1, le=2**63 - 1)
    filamentId: str
    filamentVendor: str
    filamentName: str
    filamentType: str
    color: str
    colors: tuple[str, ...] | None
    netWeight: Grams | None
    totalNetWeight: Grams | None
    depleted: bool
    status: int = Field(ge=0, le=1)

    # Compare unmapped fields across observations without exposing them.
    # Private attributes participate in model equality and survive model_copy.
    _extra_digest: bytes = PrivateAttr(default=b"")

    @field_validator("colors", mode="before")
    @classmethod
    def freeze_colors(cls, value: object) -> object:
        return tuple(value) if isinstance(value, list) else value

    @property
    def needs_info(self) -> bool:
        return self.status == 1

    @property
    def mass(self) -> KnowledgeValue:
        if self.netWeight is None:
            return KnowledgeValue(name="mass_g", kind="unknown")
        return KnowledgeValue(name="mass_g", kind="known", value=self.netWeight)


class _Page(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    hits: list[Spool]
    total: int | None = Field(default=None, ge=0)


@dataclass(frozen=True)
class PageReceipt:
    response: httpx.Response = field(repr=False)
    # Independent, verified provider evidence only. Never echo the configured
    # account or derive a revision from a page hash or record timestamps.
    observed: WritePrecondition | None = None


type ReadPage = Callable[[int, int], Awaitable[PageReceipt]]


@dataclass(frozen=True)
class ListObservation:
    """Diagnostic rows only. Never substitute this for an InventorySnapshot."""

    rows: tuple[Spool, ...] = field(repr=False)
    issues: tuple[ReadIssue, ...]
    observed: WritePrecondition | None = field(default=None, repr=False)


def _unique_keys(items: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate JSON key")
    return result


def _decode(response: httpx.Response) -> _Page | ReadIssue:
    if response.status_code in (401, 403):
        return "authorization_required"
    if response.status_code != 200:
        return "read_failed"
    try:
        data = json.loads(response.content, object_pairs_hook=_unique_keys)
        page = _Page.model_validate(data)
        for row, raw in zip(page.hits, data["hits"], strict=True):
            extra = {k: v for k, v in raw.items() if k not in Spool.model_fields}
            if extra:
                encoded = json.dumps(extra, sort_keys=True, allow_nan=False).encode()
                row._extra_digest = hashlib.sha256(encoded).digest()
        return page
    except (ValueError, RecursionError):
        return "invalid_page"


async def read_pages(read_page: ReadPage, scope: Scope, limits: Limits) -> ListObservation:
    """Bounded, single-pass list check. Never infer termination from page length."""
    try:
        async with asyncio.timeout(limits.snapshot_timeout_seconds):
            return await _collect(read_page, scope, limits)
    except (TimeoutError, httpx.HTTPError):
        return ListObservation((), ("read_failed",))


async def _collect(read_page: ReadPage, scope: Scope, limits: Limits) -> ListObservation:
    rows: dict[int, Spool] = {}
    baseline: WritePrecondition | None = None
    total: int | None = None
    for _ in range(limits.max_pages):
        size = min(PAGE_SIZE, limits.max_records - len(rows))
        async with asyncio.timeout(limits.operation_timeout_seconds):
            receipt = await read_page(len(rows), size)
        page = _decode(receipt.response)
        if isinstance(page, str):
            return ListObservation((), (page,))
        if len(rows) + len(page.hits) > limits.max_records or (
            page.total is not None and page.total > limits.max_records
        ):
            return ListObservation((), ("limit_exceeded",))
        observed = receipt.observed
        if observed is not None and observed.scope != scope:
            return ListObservation((), ("scope_unverified",))
        if baseline is not None and baseline != observed:
            return ListObservation((), ("snapshot_unverified",))
        if total is not None and page.total != total:
            return ListObservation((), ("count_mismatch",))
        for spool in page.hits:
            if spool.id in rows:
                return ListObservation((), ("duplicate_id",))
            rows[spool.id] = spool
        issues: list[ReadIssue] = []
        if observed is None:
            issues.extend(("scope_unverified", "snapshot_unverified"))
        if page.total is None:
            issues.append("termination_unverified")
        if len(page.hits) > size:
            issues.append("page_overflow")
        if issues:
            # The observed web response stops here, even if it is nonempty.
            return ListObservation(tuple(rows.values()), tuple(issues))
        baseline, total = observed, page.total
        assert total is not None
        if len(rows) == total:
            return ListObservation(tuple(rows.values()), (), baseline)
        if not page.hits or len(rows) > total:
            return ListObservation((), ("count_mismatch",))
    return ListObservation((), ("limit_exceeded",))
