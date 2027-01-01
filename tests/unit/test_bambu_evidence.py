"""Validate synthetic evidence inputs without treating a page as an inventory."""

import json
from pathlib import Path
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

FIXTURES = Path(__file__).parents[1] / "fixtures" / "bambu"


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Spool(Sample):
    id: int
    filamentId: str
    filamentVendor: str
    filamentName: str
    filamentType: str
    color: str
    colors: list[str] | None
    netWeight: int | None
    totalNetWeight: int | None
    depleted: bool


class Page(Sample):
    hits: list[Spool]


class Fault(Sample):
    event: Literal["authorization_required", "page_failed", "timeout"]
    stage: Literal["read", "after_dispatch"]


def test_bambu_fixture_shapes() -> None:
    page = Page.model_validate_json((FIXTURES / "page.json").read_bytes())
    first, second = page.hits
    assert first.id != second.id
    assert first.filamentId == second.filamentId
    assert first.netWeight is None and not first.depleted
    assert second.netWeight == 0 and second.depleted
    assert Page.model_validate_json((FIXTURES / "empty.json").read_bytes()).hits == []
    faults = TypeAdapter(list[Fault]).validate_json((FIXTURES / "faults.json").read_bytes())
    assert {(f.stage, f.event) for f in faults} == {
        ("read", "authorization_required"),
        ("read", "page_failed"),
        ("after_dispatch", "timeout"),
    }
    for invalid in ({}, {"hits": None}, {"hits": [first.model_dump() | {"id": True}]}):
        with pytest.raises(ValidationError):
            Page.model_validate(invalid)


def test_bambu_fixture_contains_no_secrets() -> None:
    # Strict field set plus synthetic literals keep private account, device and free text out.
    assert {p.name for p in FIXTURES.glob("*.json")} == {"page.json", "empty.json", "faults.json"}
    raw = json.loads((FIXTURES / "page.json").read_bytes())
    for index, record in enumerate(Page.model_validate(raw).hits, start=1):
        assert record.id == index
        assert record.filamentId == "TEST-01"
        assert record.filamentVendor == "Example"
        assert record.filamentName == "Synthetic"
        assert record.filamentType == "PLA"
        assert record.color == "#123456"
        assert record.colors in (None, ["#123456"])
