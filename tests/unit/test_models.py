from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from spoolarchy.models import (
    FieldPatch,
    InventorySnapshot,
    KnowledgeValue,
    NativeRecordIdentity,
    ProductIdentity,
    ProductMembership,
    Scope,
)


def test_knowledge_invalid_clear_unknown() -> None:
    clear = KnowledgeValue(name="td", kind="cleared")
    unknown = KnowledgeValue(name="td", kind="unknown")
    invalid = KnowledgeValue(name="td", kind="invalid")
    assert len({clear, unknown, invalid}) == 3
    assert FieldPatch(fields=(clear,)) != FieldPatch()
    assert KnowledgeValue(name="mass_g", kind="known", value=0).value == 0
    for marker in (invalid, unknown):
        with pytest.raises(ValidationError):
            FieldPatch(fields=(marker,))
    for bad in (True, 0, -1, "2", None, float("inf"), float("nan")):
        with pytest.raises(ValidationError):
            KnowledgeValue.model_validate({"name": "td", "kind": "known", "value": bad})
    a = NativeRecordIdentity(realm_id="a", locator="same")
    b = NativeRecordIdentity(realm_id="b", locator="same")
    assert a != b
    record = ProductMembership(
        native=a, product=ProductIdentity(key="brand:X"), availability="available"
    )
    for realm, rows in (("b", (record,)), ("a", (record, record))):
        with pytest.raises(ValidationError):
            InventorySnapshot(
                scope=Scope(realm_id=realm, token="scope"),
                records=rows,
                revision="1",
                complete=True,
                observed_at=datetime.now(UTC),
            )
