"""Read-only inventory port over injected Bambu page receipts. No native login."""

import hashlib
import json
import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import SecretStr

from ..config import Limits
from ..models import (
    AccessState,
    Capabilities,
    FieldPatch,
    Freshness,
    InventorySnapshot,
    KnowledgeValue,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    PhysicalInventoryUnit,
    ProductIdentity,
    Reason,
    Scope,
    WritePrecondition,
)
from .bambu_cloud import PageReceipt, ReadPage, Spool, read_pages


def _text(name: Literal["manufacturer", "name", "material"], value: str) -> KnowledgeValue:
    if not value.strip():
        return KnowledgeValue(name=name, kind="unknown")
    return KnowledgeValue(name=name, kind="known", value=value)


def _rgb(raw: str) -> str | None:
    match = re.fullmatch(r"#?([0-9A-Fa-f]{6})(?:[Ff]{2})?", raw)
    return "#" + match[1].upper() if match else None


def _color(row: Spool) -> KnowledgeValue:
    if not row.color and not row.colors:
        return KnowledgeValue(name="color", kind="unknown")
    rgb = _rgb(row.color)
    if not rgb or (row.colors and (len(row.colors) != 1 or _rgb(row.colors[0]) != rgb)):
        # The common scalar cannot express a palette or conflicting native evidence.
        return KnowledgeValue(name="color", kind="invalid")
    return KnowledgeValue(name="color", kind="known", value=rgb)


def _unit(scope: Scope, row: Spool) -> PhysicalInventoryUnit:
    availability: Literal["unknown", "available", "unavailable"] = "unknown"
    if row.depleted and row.netWeight == 0:
        availability = "unavailable"
    elif (
        not row.needs_info
        and not row.depleted
        and row.netWeight
        and (row.totalNetWeight is None or row.netWeight <= row.totalNetWeight)
    ):
        availability = "available"
    return PhysicalInventoryUnit(
        native=NativeRecordIdentity(realm_id=scope.realm_id, locator=str(row.id)),
        product=ProductIdentity(),
        availability=availability,
        fields=(
            row.mass,
            _text("manufacturer", row.filamentVendor),
            _text("material", row.filamentType),
            _text("name", row.filamentName),
            _color(row),
        ),
    )


def _revision(observed: WritePrecondition, rows: list[Spool]) -> str:
    # Bind the attested revision to all evidence, including unmapped fields.
    # JSON escapes embedded newlines so each sorted row has a distinct boundary.
    digest = hashlib.sha256(json.dumps(observed.model_dump(), sort_keys=True).encode())
    for row in rows:
        evidence = [row.model_dump(), row._extra_digest.hex()]
        digest.update(b"\n")
        digest.update(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode())
    return digest.hexdigest()


class _ConnectionChanged(Exception):
    pass


class BambuCloudStrategy:
    """The caller owns the authorized reader. Only counted, attested reads can complete."""

    def __init__(self, scope: Scope, limits: Limits, read_page: ReadPage | None = None) -> None:
        self._scope = scope
        self._limits = limits
        self._read: ReadPage | None = read_page
        self._access: AccessState = "unavailable"
        self._generation = 0
        self._verified = False

    async def connect(self, credential: SecretStr | None) -> AccessState:
        self._generation += 1
        self._verified = False
        if self._read is None:
            self._access = "unavailable"
        elif credential is not None:
            self._access = "unsupported"
        else:
            self._access = "ready"
        return self._access

    async def capabilities(self) -> Capabilities:
        return Capabilities(
            scope=self._scope,
            access=self._access,
            operations=frozenset({"read"}),
            granularity="unit",
            supported=frozenset({"material", "manufacturer", "color", "name", "mass_g"}),
            required=frozenset(),
            clearable=frozenset(),
            completeness="verified_pages" if self._verified else "unknown",
            write_mode="disabled",
        )

    def _failure(self, reason: Reason) -> InventorySnapshot:
        return InventorySnapshot(
            scope=self._scope,
            revision="unverified",
            complete=False,
            records=(),
            observed_at=datetime.now(UTC),
            diagnostics=(reason,),
        )

    async def observe(self, scope: Scope) -> InventorySnapshot:
        if scope != self._scope:
            raise PermissionError("foreign scope")
        self._verified = False
        if self._access == "authorization_required":
            return self._failure("authorization_required")
        if self._access != "ready" or self._read is None:
            return self._failure("unsupported_operation")

        generation, read = self._generation, self._read

        async def read_current(offset: int, limit: int) -> PageReceipt:
            receipt = await read(offset, limit)
            if generation != self._generation or self._access != "ready":
                raise _ConnectionChanged
            return receipt

        try:
            result = await read_pages(read_current, scope, self._limits)
        except _ConnectionChanged:
            return self._failure("rejected")
        if generation != self._generation or self._access != "ready":
            return self._failure("rejected")
        if "authorization_required" in result.issues:
            self._access = "authorization_required"
            return self._failure("authorization_required")
        if result.issues or result.observed is None:
            # Never return another account's unverified rows through the inventory port.
            return self._failure("verification_mismatch")

        rows = sorted(result.rows, key=lambda r: r.id)
        snapshot = InventorySnapshot(
            scope=scope,
            observed_at=datetime.now(UTC),
            revision=_revision(result.observed, rows),
            records=tuple(_unit(scope, r) for r in rows),
            complete=True,
        )
        self._verified = True
        return snapshot

    async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness:
        if snapshot.scope != self._scope:
            return "stale"
        if not snapshot.complete or snapshot.diagnostics:
            return "unknown"
        latest = await self.observe(self._scope)
        if not latest.complete:
            return "unknown"
        if latest.revision != snapshot.revision or latest.records != snapshot.records:
            return "stale"
        return "current"

    async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
        return MutationOutcome(status="rejected", reason="unsupported_operation")

    async def update(
        self, locator: NativeRecordIdentity, patch: FieldPatch, pre: WritePrecondition
    ) -> MutationOutcome:
        return MutationOutcome(status="rejected", reason="unsupported_operation")

    async def delete(
        self, locator: NativeRecordIdentity, pre: WritePrecondition
    ) -> MutationOutcome:
        return MutationOutcome(status="rejected", reason="unsupported_operation")

    async def close(self) -> None:
        self._generation += 1
        self._read = None
        self._access = "unavailable"
        self._verified = False
