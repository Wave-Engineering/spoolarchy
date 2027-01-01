"""Immutable, provider-independent inventory and transient reconciliation values."""

import re
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

type Identifier = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$")]
type Token = Annotated[str, Field(pattern=r"^\S+$")]
# Only normalized, documented product evidence qualifies. Never use a native row ID.
type ProductKey = Annotated[str, Field(pattern=r"^[A-Za-z0-9_.-]+:\S+$")]
type Property = Literal["td", "mass_g", "color", "name", "manufacturer", "material"]
type Operation = Literal["read", "create", "update", "delete"]
type AccessState = Literal["ready", "authorization_required", "unavailable", "unsupported"]
type Freshness = Literal["current", "stale", "unknown"]
type Reason = Literal[
    "source_incomplete",
    "target_incomplete",
    "identity_ambiguous",
    "availability_unknown",
    "missing_required_property",
    "invalid_property",
    "unsupported_operation",
    "unsupported_projection",
    "unsafe_write",
    "stale_snapshot",
    "authorization_required",
    "rejected",
    "indeterminate",
    "verification_mismatch",
    "reference_conflict",
]


class Frozen(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", allow_inf_nan=False, hide_input_in_errors=True
    )


class ProductIdentity(Frozen):
    key: ProductKey | None = None
    # No key and no bounded candidates means uncertainty across the whole scope.
    candidates: frozenset[ProductKey] = frozenset()

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if self.key and self.candidates:
            raise ValueError("exact and uncertain evidence conflict")
        return self


class NativeRecordIdentity(Frozen):
    realm_id: Identifier
    locator: Token
    revision: Token | None = None


class KnowledgeValue(Frozen):
    name: Property
    kind: Literal["known", "unknown", "cleared", "invalid"]
    value: str | int | float | None = None
    origin: Literal["native", "source", "local", "reference"] = "native"

    @model_validator(mode="before")
    @classmethod
    def scalar(cls, data: object) -> object:
        if isinstance(data, dict) and isinstance(data.get("value"), bool):
            raise ValueError("boolean is not a property value")
        return data

    @model_validator(mode="after")
    def validate_value(self) -> Self:
        # Adapters retain rejected observations as invalid markers, never as unknown.
        v = self.value
        if self.kind != "known":
            if v is not None:
                raise ValueError("only a known property carries a value")
        elif self.name in ("td", "mass_g"):
            if not isinstance(v, int | float) or v < 0 or (self.name == "td" and v == 0):
                raise ValueError("invalid measurement")
        elif not isinstance(v, str) or not v.strip():
            raise ValueError("missing text")
        elif self.name == "color" and not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
            raise ValueError("invalid color")
        return self


class Fields(Frozen):
    fields: tuple[KnowledgeValue, ...] = ()

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({f.name for f in self.fields}) != len(self.fields):
            raise ValueError("duplicate property")
        return self


class FieldPatch(Fields):
    available: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def writable(self) -> Self:
        if any(f.kind not in ("known", "cleared") for f in self.fields):
            raise ValueError("unknown and invalid properties cannot be written")
        return self


class NativeIntent(FieldPatch):
    key: ProductKey
    unit_key: ProductKey | None = None  # shared unit namespace, never a row locator


class Record(Fields):
    native: NativeRecordIdentity
    product: ProductIdentity
    availability: Literal["available", "unavailable", "unknown"]
    managed: bool = Field(default=True, strict=True)


class PhysicalInventoryUnit(Record):
    unit_key: ProductKey | None = None


class ProductMembership(Record):
    pass


class ReferenceFact(Frozen):
    key: ProductKey
    fact: KnowledgeValue
    catalog: Token

    @model_validator(mode="after")
    def attributable(self) -> Self:
        if self.fact.kind != "known" or self.fact.name == "mass_g":
            raise ValueError("expected a known product property")
        return self


class Scope(Frozen):
    realm_id: Identifier
    token: str = Field(pattern=r"\S", repr=False)


class WritePrecondition(Frozen):
    scope: Scope
    revision: Token


class InventorySnapshot(WritePrecondition):
    records: tuple[PhysicalInventoryUnit | ProductMembership, ...]
    complete: bool = Field(strict=True)
    observed_at: datetime
    diagnostics: tuple[Reason, ...] = ()

    @model_validator(mode="after")
    def scoped(self) -> Self:
        if any(r.native.realm_id != self.scope.realm_id for r in self.records):
            raise ValueError("foreign locator")
        if len({r.native.locator for r in self.records}) != len(self.records):
            raise ValueError("duplicate locator")
        return self

    @property
    def precondition(self) -> WritePrecondition:
        return WritePrecondition(scope=self.scope, revision=self.revision)


class Capabilities(Frozen):
    scope: Scope
    access: AccessState
    operations: frozenset[Operation]
    granularity: Literal["product", "unit"]
    supported: frozenset[Property]
    required: frozenset[Property]
    clearable: frozenset[Property]
    completeness: Literal["unknown", "atomic", "verified_pages"]
    write_mode: Literal["disabled", "conditional", "exclusive"]

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if not (self.required | self.clearable) <= self.supported:
            raise ValueError("undeclared property")
        if self.granularity == "product" and "mass_g" in self.supported:
            raise ValueError("mass belongs to a physical unit")
        return self

    def refusal(self, operation: Operation) -> Reason | None:
        if operation not in self.operations or self.access == "unsupported":
            return "unsupported_operation"
        if self.access != "ready":
            return "authorization_required"
        if operation != "read" and (
            self.write_mode == "disabled"
            or self.completeness == "unknown"
            or "read" not in self.operations
        ):
            return "unsafe_write"
        return None


class Finding(Frozen):
    key: ProductKey | None
    reason: Reason
    property_name: Property | None = None


class Mutation(Frozen):
    action: Literal["create", "update", "delete", "noop", "hold"]
    key: ProductKey | None
    locator: NativeRecordIdentity | None = None
    intent: NativeIntent | None = None
    patch: FieldPatch | None = None
    reason: Reason | None = None

    @model_validator(mode="after")
    def shape(self) -> Self:
        if (self.action == "create") != (self.intent is not None) or (self.action == "update") != (
            self.patch is not None
        ):
            raise ValueError("incorrect mutation payload")
        if (self.action in ("update", "delete", "noop")) != (self.locator is not None):
            raise ValueError("incorrect mutation locator")
        if (self.action == "hold") != (self.reason is not None):
            raise ValueError("hold requires reason")
        if self.action != "hold" and not self.key or self.intent and self.intent.key != self.key:
            raise ValueError("incorrect mutation key")
        return self


class MutationPlan(Frozen):
    source: WritePrecondition
    target: WritePrecondition
    actions: tuple[Mutation, ...]
    omissions: tuple[Finding, ...] = ()

    @model_validator(mode="after")
    def scoped(self) -> Self:
        realm = self.target.scope.realm_id
        if realm == self.source.scope.realm_id or any(
            a.locator and a.locator.realm_id != realm for a in self.actions
        ):
            raise ValueError("invalid plan scope")
        return self


class MutationOutcome(Frozen):
    status: Literal["confirmed", "rejected", "indeterminate"]
    reason: Reason | None = None
    locator: NativeRecordIdentity | None = None


class VassalWork(Frozen):
    realm_id: Identifier
    plan: MutationPlan | None = None
    outcomes: tuple[MutationOutcome, ...] = ()
    verification: Literal["pending", "verified", "incomplete"] = "pending"
    reasons: tuple[Reason, ...] = ()


class ReconciliationRun(Frozen):
    run_id: UUID
    started_at: datetime
    finished_at: datetime | None = None
    state: Literal[
        "pending", "running", "validating", "valid", "blocked", "complete", "incomplete"
    ]
    source: InventorySnapshot | None = None
    work: tuple[VassalWork, ...] = ()
    reasons: tuple[Reason, ...] = ()
