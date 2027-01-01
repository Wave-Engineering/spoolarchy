from datetime import UTC, datetime

from spoolarchy.config import Alias
from spoolarchy.core.identity import Row, assess_identity
from spoolarchy.core.plan import plan
from spoolarchy.core.projection import project
from spoolarchy.models import (
    Capabilities,
    InventorySnapshot,
    KnowledgeValue,
    MutationPlan,
    NativeRecordIdentity,
    PhysicalInventoryUnit,
    ProductIdentity,
    ProductMembership,
    ReferenceFact,
    Scope,
)


def td(n: float) -> KnowledgeValue:
    return KnowledgeValue(name="td", kind="known", value=n)


def row(
    realm: str,
    key: str,
    *fields: KnowledgeValue,
    locator: str | None = None,
    unit: str | None = None,
) -> Row:
    native = NativeRecordIdentity(realm_id=realm, locator=locator or unit or key)
    identity = ProductIdentity(key=key)
    if unit:
        return PhysicalInventoryUnit(
            native=native, product=identity, fields=fields, availability="available", unit_key=unit
        )
    return ProductMembership(
        native=native, product=identity, fields=fields, availability="available"
    )


def snap(realm: str, *rows: Row, complete: bool = True) -> InventorySnapshot:
    return InventorySnapshot(
        scope=Scope(realm_id=realm, token=f"scope-{realm}"),
        records=rows,
        revision="1",
        observed_at=datetime(2027, 1, 1, tzinfo=UTC),
        complete=complete,
    )


CAPS = Capabilities(
    scope=snap("b").scope,
    access="ready",
    completeness="atomic",
    operations=frozenset({"read", "create", "update", "delete"}),
    granularity="product",
    supported=frozenset({"td", "name", "color"}),
    required=frozenset({"td"}),
    clearable=frozenset({"td"}),
    write_mode="conditional",
)


def decide(
    source: InventorySnapshot,
    target: InventorySnapshot,
    caps: Capabilities = CAPS,
    refs: tuple[ReferenceFact, ...] = (),
    aliases: tuple[Alias, ...] = (),
) -> MutationPlan:
    assessment = assess_identity(source, target, aliases)
    projection = project(source, target, caps, refs, assessment)
    return plan(projection, target, assessment)
