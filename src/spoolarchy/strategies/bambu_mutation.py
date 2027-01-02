"""Single conditional operation and independent readback. No live transport yet."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

from ..config import Limits
from ..models import MutationOutcome, NativeRecordIdentity, Scope, WritePrecondition
from .bambu_cloud import PAGE_SIZE, ReadPage, Spool, read_pages


class NewSpool(BaseModel):
    """Only the narrow manual-spool case used in the controlled trial."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", hide_input_in_errors=True)
    filamentId: str = Field(pattern=r"\S")
    filamentVendor: str = Field(pattern=r"\S")
    filamentName: str = Field(pattern=r"\S")
    filamentType: str = Field(pattern=r"\S")
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    grams: int = Field(gt=0, le=2**63 - 1)


class DeleteSpool(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
    id: int = Field(gt=0, le=2**63 - 1)


class SetWeight(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
    id: int = Field(gt=0, le=2**63 - 1)
    grams: int = Field(gt=0, le=2**63 - 1)


type Change = NewSpool | SetWeight | DeleteSpool


@dataclass(frozen=True)
class Receipt:
    status: Literal["applied", "rejected", "indeterminate"]
    spool_id: int | None = None


# Only a transport that enforces the scope revision AT the provider may implement
# this function. A fresh GET alone does not make an unconditional operation safe.
type ConditionalWrite = Callable[[Change, WritePrecondition], Awaitable[Receipt]]


@dataclass(frozen=True)
class CloudMutations:
    scope: Scope
    limits: Limits
    read_page: ReadPage = field(repr=False)
    conditional_write: ConditionalWrite | None = field(default=None, repr=False)

    async def apply(self, change: Change, pre: WritePrecondition) -> MutationOutcome:
        if self.conditional_write is None:
            return MutationOutcome(status="rejected", reason="unsupported_operation")
        if pre.scope != self.scope:
            return MutationOutcome(status="rejected", reason="stale_snapshot")
        before = await read_pages(self.read_page, self.scope, self.limits)
        if "authorization_required" in before.issues:
            return MutationOutcome(status="rejected", reason="authorization_required")
        if before.issues or before.observed != pre:
            return MutationOutcome(status="rejected", reason="stale_snapshot")
        expected = {row.id: row for row in before.rows}
        if isinstance(change, NewSpool):
            capacity = min(self.limits.max_records, PAGE_SIZE * self.limits.max_pages)
            if len(expected) >= capacity:
                return MutationOutcome(status="rejected", reason="unsafe_write")
        else:
            old = expected.get(change.id)
            if old is None:
                return MutationOutcome(status="rejected", reason="stale_snapshot")
            if isinstance(change, SetWeight):
                if (
                    old.needs_info
                    or old.depleted
                    or not old.filamentName.strip()
                    or not old.totalNetWeight
                    or change.grams > old.totalNetWeight
                    or change.grams == old.netWeight
                ):
                    return MutationOutcome(status="rejected", reason="unsupported_projection")
                expected[change.id] = old.model_copy(update={"netWeight": change.grams})
            else:
                del expected[change.id]

        try:
            async with asyncio.timeout(self.limits.operation_timeout_seconds):
                receipt = await self.conditional_write(change, pre)
        except (TimeoutError, httpx.HTTPError):
            return MutationOutcome(status="indeterminate", reason="indeterminate")
        if receipt.status == "rejected":
            return MutationOutcome(status="rejected", reason="rejected")
        uncertain = MutationOutcome(status="indeterminate", reason="verification_mismatch")
        if receipt.status != "applied":
            return MutationOutcome(status="indeterminate", reason="indeterminate")
        key = receipt.spool_id
        if type(key) is not int or not 0 < key < 2**63:
            return uncertain
        if isinstance(change, NewSpool):
            if key in expected:
                return uncertain
            expected[key] = Spool(
                id=key,
                **change.model_dump(exclude={"grams"}),
                colors=None,
                netWeight=change.grams,
                totalNetWeight=change.grams,
                depleted=False,
                status=0,
            )
        elif key != change.id:
            return uncertain

        after = await read_pages(self.read_page, self.scope, self.limits)
        if (
            after.issues
            or after.observed is None
            or after.observed == pre
            or {row.id: row for row in after.rows} != expected
        ):
            return uncertain
        return MutationOutcome(
            status="confirmed",
            locator=NativeRecordIdentity(realm_id=self.scope.realm_id, locator=str(key)),
        )
