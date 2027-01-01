"""Transient native store for contract and fault injection tests only."""

from datetime import UTC, datetime

from pydantic import SecretStr

from spoolarchy.config import RealmDefinition, Settings
from spoolarchy.models import (
    AccessState,
    Capabilities,
    FieldPatch,
    Freshness,
    InventorySnapshot,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    Operation,
    ProductIdentity,
    ProductMembership,
    Scope,
    Token,
    WritePrecondition,
)
from spoolarchy.registry import Registration, Registry


class FixtureSettings(Settings):
    store: Token

    def scope_token(self) -> str:
        return self.store


class FakeStrategy:
    def __init__(self, definition: RealmDefinition):
        self.scope = definition.scope
        self.caps = Capabilities(
            scope=self.scope,
            access="ready",
            operations=frozenset({"read", "create", "update", "delete"}),
            supported=frozenset({"td", "color", "name"}),
            required=frozenset(),
            clearable=frozenset({"td"}),
            granularity="product",
            completeness="atomic",
            write_mode="conditional",
        )
        self.rows: dict[str, ProductMembership] = {}
        self.version = 0
        self.complete = True
        self.failure: MutationOutcome | None = None
        self.freshness: Freshness = "current"

    async def connect(self, credential: SecretStr | None) -> AccessState:
        return self.caps.access

    async def capabilities(self) -> Capabilities:
        return self.caps

    async def observe(self, scope: Scope) -> InventorySnapshot:
        if scope != self.scope or self.caps.refusal("read"):
            raise PermissionError("read unavailable")
        return InventorySnapshot(
            scope=scope,
            records=tuple(self.rows.values()),
            complete=self.complete,
            observed_at=datetime.now(UTC),
            revision=str(self.version),
        )

    async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness:
        if snapshot.scope != self.scope or snapshot.revision != str(self.version):
            return "stale"
        return self.freshness

    def refuse(
        self,
        op: Operation,
        pre: WritePrecondition,
        locator: NativeRecordIdentity | None = None,
        patch: FieldPatch | None = None,
    ) -> MutationOutcome | None:
        if reason := self.caps.refusal(op):
            return MutationOutcome(status="rejected", reason=reason)
        if (
            pre.scope != self.scope
            or pre.revision != str(self.version)
            or self.freshness != "current"
            or not self.complete
        ):
            return MutationOutcome(status="rejected", reason="stale_snapshot")
        if locator:
            row = self.rows.get(locator.locator)
            if not row or row.native != locator or not row.managed:
                return MutationOutcome(status="rejected", reason="rejected")
        if patch and any(
            f.name not in self.caps.supported
            or (f.kind == "cleared" and f.name not in self.caps.clearable)
            for f in patch.fields
        ):
            return MutationOutcome(status="rejected", reason="unsupported_operation")
        return self.failure

    async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome:
        if result := self.refuse("create", pre, patch=record):
            return result
        if record.unit_key or not self.caps.required <= {
            f.name for f in record.fields if f.kind == "known"
        }:
            return MutationOutcome(status="rejected", reason="unsupported_projection")
        self.version += 1
        native = NativeRecordIdentity(realm_id=self.scope.realm_id, locator=str(self.version))
        self.rows[native.locator] = ProductMembership(
            native=native,
            product=ProductIdentity(key=record.key),
            fields=record.fields,
            availability="unavailable" if record.available is False else "available",
        )
        return MutationOutcome(status="confirmed", locator=native)

    async def update(
        self, locator: NativeRecordIdentity, patch: FieldPatch, pre: WritePrecondition
    ) -> MutationOutcome:
        if result := self.refuse("update", pre, locator, patch):
            return result
        row = self.rows[locator.locator]
        fields = {f.name: f for f in (*row.fields, *patch.fields)}
        state = row.availability
        if patch.available is not None:
            state = "available" if patch.available else "unavailable"
        self.rows[locator.locator] = row.model_copy(
            update={"fields": tuple(fields.values()), "availability": state}
        )
        self.version += 1
        return MutationOutcome(status="confirmed", locator=locator)

    async def delete(
        self, locator: NativeRecordIdentity, pre: WritePrecondition
    ) -> MutationOutcome:
        if result := self.refuse("delete", pre, locator):
            return result
        del self.rows[locator.locator]
        self.version += 1
        return MutationOutcome(status="confirmed", locator=locator)

    async def close(self) -> None:
        self.caps = self.caps.model_copy(update={"access": "unavailable"})


FIXTURES = Registry(fixture=Registration(FixtureSettings, FakeStrategy))
