"""Read-only HueForge diagnostics. No evidence yet for an authoritative snapshot."""

import asyncio
import hashlib
import json
import os
import stat
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from ..config import HueForgeSettings, Limits, RealmDefinition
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
    ProductIdentity,
    ProductMembership,
    Reason,
    Scope,
    WritePrecondition,
)

_PERSONAL = "personal_library.json"
_MAX_BYTES = 16 * 1024 * 1024
_UNSUPPORTED = MutationOutcome(status="rejected", reason="unsupported_operation")


class LibraryUnavailable(Exception):
    """Public errors omit the path, document contents and native exception."""


class _Row(BaseModel):
    model_config = ConfigDict(strict=True, extra="ignore", hide_input_in_errors=True)
    Brand: str
    Name: str
    Type: str
    Color: str
    Owned: bool
    Tags: list[str] = Field(default_factory=list)
    uuid: str
    Transmissivity: object = None

    def membership(self, realm: str) -> ProductMembership:
        if not self.Owned or self.uuid.lower() != "{" + str(UUID(self.uuid)) + "}":
            raise ValueError("unexpected personal record")
        value = self.Transmissivity
        if "Transmissivity" not in self.model_fields_set:
            td = KnowledgeValue(name="td", kind="unknown")
        elif isinstance(value, int | float) and not isinstance(value, bool) and value > 0:
            td = KnowledgeValue(name="td", kind="known", value=value)
        else:
            td = KnowledgeValue(name="td", kind="invalid")
        return ProductMembership(
            native=NativeRecordIdentity(realm_id=realm, locator=self.uuid),
            product=ProductIdentity(),
            managed=False,
            availability="available",
            fields=(
                KnowledgeValue(name="manufacturer", kind="known", value=self.Brand),
                KnowledgeValue(name="name", kind="known", value=self.Name),
                KnowledgeValue(name="material", kind="known", value=self.Type),
                KnowledgeValue(name="color", kind="known", value=self.Color),
                td,
            ),
        )


def _read(root: Path) -> bytes:
    # Resolve every component relative to an already open directory. A path validated
    # at startup may have been replaced by a symlink before this observation.
    with ExitStack() as stack:
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
        parent: int | None = None
        for component in root.parts:
            parent = os.open(component, flags, dir_fd=parent)
            stack.callback(os.close, parent)
        entry = os.stat(_PERSONAL, dir_fd=parent, follow_symlinks=False)
        if not stat.S_ISREG(entry.st_mode) or entry.st_nlink != 1:
            raise ValueError("unsafe library")
        fd = os.open(_PERSONAL, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        stack.callback(os.close, fd)
        before = os.fstat(fd)
        if not os.path.samestat(entry, before) or before.st_size > _MAX_BYTES:
            raise ValueError("unsafe library")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(_MAX_BYTES + 1)
        after = os.stat(_PERSONAL, dir_fd=parent, follow_symlinks=False)
        if (
            len(data) != before.st_size
            or not os.path.samestat(before, after)
            or after.st_nlink != 1
            or before.st_ctime_ns != after.st_ctime_ns
            or before.st_size != after.st_size
        ):
            raise ValueError("unstable library")
        return data


def _unique(items: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("duplicate key")
    return result


def _invalid_number(value: str) -> None:
    raise ValueError("invalid JSON number")


def _inspect(root: Path, scope: Scope, limit: int) -> InventorySnapshot:
    raw = _read(root)
    doc = json.loads(
        raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_number
    )
    rows = doc.get("Filaments") if isinstance(doc, dict) else None
    if not isinstance(rows, list) or len(rows) > limit:
        raise ValueError("invalid library")
    records = tuple(_Row.model_validate(row).membership(scope.realm_id) for row in rows)
    if len({r.native.locator.lower() for r in records}) != len(records):
        raise ValueError("duplicate native identity")
    issues: set[Reason] = set()
    for record in records:
        for prop in record.fields:
            if prop.kind == "invalid":
                issues.add("invalid_property")
            if prop.kind == "unknown":
                issues.add("missing_required_property")
    return InventorySnapshot(
        scope=scope,
        revision=hashlib.sha256(raw).hexdigest(),
        observed_at=datetime.now(UTC),
        complete=False,
        records=records,
        diagnostics=tuple(sorted(issues)),
    )


class HueForgeStrategy:
    def __init__(self, definition: RealmDefinition, limits: Limits | None = None):
        if definition.strategy != "hueforge" or not isinstance(
            definition.settings, HueForgeSettings
        ):
            raise ValueError("expected HueForge settings")
        self._root = definition.settings.filaments_dir
        self._scope = definition.scope
        self._limits = limits or Limits()
        self._generation = 0
        self._access: AccessState = "unavailable"

    async def _inspect(self, timeout: int) -> InventorySnapshot:
        try:
            async with asyncio.timeout(timeout):
                return await asyncio.to_thread(
                    _inspect, self._root, self._scope, self._limits.max_records
                )
        except (OSError, ValueError, RecursionError, OverflowError):
            pass
        raise LibraryUnavailable("personal library unavailable or invalid")

    async def connect(self, credential: SecretStr | None) -> AccessState:
        self._generation += 1
        generation = self._generation
        self._access = "unavailable"
        if credential is not None or os.name != "posix":
            self._access = "unsupported"
        else:
            try:
                await self._inspect(self._limits.connect_timeout_seconds)
            except LibraryUnavailable:
                return "unavailable"
            if generation != self._generation:
                return "unavailable"
            self._access = "ready"
        return self._access

    async def capabilities(self) -> Capabilities:
        return Capabilities(
            scope=self._scope,
            access=self._access,
            operations=frozenset({"read"}),
            granularity="product",
            supported=frozenset({"manufacturer", "name", "material", "color", "td"}),
            required=frozenset({"td"}),
            clearable=frozenset(),
            completeness="unknown",
            write_mode="disabled",
        )

    async def observe(self, scope: Scope) -> InventorySnapshot:
        if self._access != "ready" or scope != self._scope:
            raise LibraryUnavailable("read unavailable")
        generation = self._generation
        result = await self._inspect(
            min(self._limits.operation_timeout_seconds, self._limits.snapshot_timeout_seconds)
        )

        if generation != self._generation:
            raise LibraryUnavailable("read unavailable")
        return result

    async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness:
        try:
            current = await self.observe(snapshot.scope)
        except LibraryUnavailable:
            return "unknown"
        # Equal file content cannot establish that a running host saved its library.
        return "stale" if current.revision != snapshot.revision else "unknown"

    async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
        return _UNSUPPORTED

    async def update(
        self, locator: NativeRecordIdentity, patch: FieldPatch, pre: WritePrecondition
    ) -> MutationOutcome:
        return _UNSUPPORTED

    async def delete(
        self, locator: NativeRecordIdentity, pre: WritePrecondition
    ) -> MutationOutcome:
        return _UNSUPPORTED

    async def close(self) -> None:
        self._generation += 1
        self._access = "unavailable"
