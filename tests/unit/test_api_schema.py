"""Stateless API identities, scope-wide revisions and explicit mutation bodies."""

import base64
import json
import re
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from spoolarchy.api.schemas import (
    ConnectBody,
    CreateBody,
    PatchBody,
    decode_locator,
    encode_locator,
    revision_token,
    scope_digest,
)
from spoolarchy.models import KnowledgeValue, NativeRecordIdentity, Scope
from tests.fixtures.inventory import row, snap, td

SCOPE = Scope(realm_id="cloud", token="private-account")


def test_api_schema_patch() -> None:
    payload = {"fields": {"td": {"kind": "known", "value": 2.5}, "name": {"kind": "cleared"}}}
    patch = PatchBody.model_validate(payload).patch()
    assert patch.fields == (td(2.5), KnowledgeValue(name="name", kind="cleared"))
    assert patch.available is None
    assert PatchBody(available=False).patch().available is False
    create = CreateBody.model_validate(
        {"key": "maker:123", "unit_key": "series:abc", "available": True, **payload}
    ).intent()
    assert create.key == "maker:123" and create.unit_key == "series:abc"
    assert create.available and create.fields == patch.fields
    assert CreateBody(key="maker:123").intent().fields == ()


def test_refuse_ambiguous_or_invalid_input() -> None:
    for invalid in (
        {},
        {"fields": {}},
        {"available": None},
        {"available": 0},
        {"fields": None},
        {"available": True, "locator": "row"},
        {"fields": {"td": None}},
        {"fields": {"unrecognized": {"kind": "cleared"}}},
        {"fields": {"td": {"kind": "unknown"}}},
        {"fields": {"td": {"kind": "cleared", "value": None}}},
        {"fields": {"td": {"kind": "known", "value": 1, "origin": "source"}}},
        {"fields": {"color": {"kind": "known", "value": "blue"}}},
        {"fields": {"mass_g": {"kind": "known", "value": -1}}},
        *(
            {"fields": {"td": {"kind": "known", "value": value}}}
            for value in (None, False, 0, -1, "2", float("nan"), float("inf"))
        ),
    ):
        with pytest.raises(ValidationError):
            PatchBody.model_validate(invalid)
    for invalid in (
        {"key": "invalid"},
        {"key": "sku:x", "unit_key": None},
        {"key": "sku:x", "id": "chosen"},
        {"key": "sku:x", "available": None},
    ):
        with pytest.raises(ValidationError):
            CreateBody.model_validate(invalid)
    assert '"type": "null"' not in json.dumps(PatchBody.model_json_schema())


def test_credential_is_input_only() -> None:
    body = ConnectBody.model_validate({"credential": "private"})
    assert body.credential and body.credential.get_secret_value() == "private"
    assert body.model_dump() == {} and "private" not in repr(body)
    assert ConnectBody().credential is None
    for payload in ({"credential": None}, {"credential": "  "}, {"password": "private"}):
        with pytest.raises(ValidationError) as exc:
            ConnectBody.model_validate(payload)
        assert "private" not in str(exc.value)


@pytest.mark.parametrize(
    "key", ["9007199254740993", "000012", "{00000000-0000-4000-8000-000000000001}", "test:あ"]
)
def test_scope_bound_locator(key: str) -> None:
    native = NativeRecordIdentity(realm_id="cloud", locator=key, revision="v1")
    token = encode_locator(SCOPE, native)
    assert re.fullmatch(r"[a-zA-Z0-9_-]{1,2048}", token)
    assert SCOPE.token.encode() not in base64.urlsafe_b64decode(token + "===")
    assert decode_locator(SCOPE, token) == native
    for other in (
        Scope(realm_id="vassal", token=SCOPE.token),
        Scope(realm_id="cloud", token="other"),
    ):
        with pytest.raises(ValueError):
            decode_locator(other, token)
    with pytest.raises(ValueError):
        encode_locator(Scope(realm_id="other", token="test"), native)
    for bad in ("", "..", "%2f", token + "=", token + "/", "A", "YQ", "A" * 2049):
        with pytest.raises(ValueError):
            decode_locator(SCOPE, bad)


def test_refuse_traversal_even_inside_encoded_locator() -> None:
    for bad in (".", "..", "/etc", "../a", r"a\b", "%2E%2E", "a\x00b", "x" * 2048):
        raw = json.dumps([scope_digest(SCOPE), bad, None], separators=(",", ":")).encode()
        token = base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
        with pytest.raises(ValueError):
            decode_locator(SCOPE, token)


def test_scope_revision_tracks_all_rows_but_ignores_read_order_and_time() -> None:
    a = row("cloud", "sku:a", td(2), KnowledgeValue(name="name", kind="known", value="A"))
    b = row("cloud", "sku:b", td(5))
    original = snap("cloud", a, b)
    token = revision_token(original)
    reordered = snap("cloud", b, a.model_copy(update={"fields": tuple(reversed(a.fields))}))
    assert revision_token(reordered.model_copy(update={"observed_at": datetime.now(UTC)})) == token
    for changed in (
        snap("cloud", a),
        snap("cloud", a, row("cloud", "sku:b", td(6))),
        snap("cloud", a, b.model_copy(update={"availability": "unknown"})),
        original.model_copy(update={"scope": SCOPE}),
        original.model_copy(update={"revision": "changed"}),
    ):
        assert revision_token(changed) != token
    for bad in (
        snap("cloud", complete=False),
        original.model_copy(update={"diagnostics": ("rejected",)}),
    ):
        with pytest.raises(ValueError):
            revision_token(bad)
