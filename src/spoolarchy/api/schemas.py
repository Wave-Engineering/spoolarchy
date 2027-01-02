"""Operator request types and stateless, Realm-scoped inventory tokens."""

import base64
import json
import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from pydantic.json_schema import SkipJsonSchema

from ..core.revision import _json
from ..core.revision import revision_token as revision_token
from ..core.revision import scope_digest as scope_digest
from ..models import (
    FieldPatch,
    KnowledgeValue,
    NativeIntent,
    NativeRecordIdentity,
    ProductKey,
    Property,
    Scope,
)


class _Body(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", hide_input_in_errors=True, allow_inf_nan=False
    )


class ConnectBody(_Body):
    credential: SecretStr | SkipJsonSchema[None] = Field(
        default_factory=lambda: None, exclude=True, repr=False
    )

    @model_validator(mode="after")
    def valid_credential(self) -> Self:
        if "credential" in self.model_fields_set and (
            self.credential is None or not self.credential.get_secret_value().strip()
        ):
            raise ValueError("invalid credential")
        return self


class Known(_Body):
    kind: Literal["known"]
    value: str | int | float


class Cleared(_Body):
    kind: Literal["cleared"]


class _Changes(_Body):
    fields: dict[Property, Annotated[Known | Cleared, Field(discriminator="kind")]] = Field(
        default_factory=dict
    )
    available: bool | SkipJsonSchema[None] = Field(default_factory=lambda: None)

    def _values(self) -> tuple[KnowledgeValue, ...]:
        return tuple(
            KnowledgeValue(
                name=name, kind=op.kind, value=op.value if isinstance(op, Known) else None
            )
            for name, op in self.fields.items()
        )

    @model_validator(mode="after")
    def validate_changes(self) -> Self:
        if "available" in self.model_fields_set and self.available is None:
            raise ValueError("omit an unchanged availability")
        self._values()  # Enforce property-specific types and ranges during request validation.
        return self


class CreateBody(_Changes):
    key: ProductKey
    unit_key: ProductKey | SkipJsonSchema[None] = Field(default_factory=lambda: None)

    @model_validator(mode="after")
    def validate_unit(self) -> Self:
        if "unit_key" in self.model_fields_set and self.unit_key is None:
            raise ValueError("omit an unspecified unit key")
        return self

    def intent(self) -> NativeIntent:
        return NativeIntent(
            key=self.key, unit_key=self.unit_key, fields=self._values(), available=self.available
        )


class PatchBody(_Changes):
    @model_validator(mode="after")
    def nonempty(self) -> Self:
        if not self.fields and self.available is None:
            raise ValueError("missing patch")
        return self

    def patch(self) -> FieldPatch:
        return FieldPatch(fields=self._values(), available=self.available)


def encode_locator(scope: Scope, native: NativeRecordIdentity) -> str:
    """A reversible public record handle. Authorization requires a fresh inventory check."""
    key = native.locator
    if (
        native.realm_id != scope.realm_id
        or key in (".", "..")
        or re.search(r"[/\\%\x00-\x1f\x7f]", key)
    ):
        raise ValueError("invalid locator")
    raw = _json([scope_digest(scope), key, native.revision])
    token = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    if len(token) > 2048:
        raise ValueError("invalid locator")
    return token


def decode_locator(scope: Scope, token: str) -> NativeRecordIdentity:
    if re.fullmatch(r"[A-Za-z0-9_-]{1,2048}", token):
        try:
            raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
            payload = json.loads(raw.decode("utf-8"))
            if isinstance(payload, list) and len(payload) == 3:
                native = NativeRecordIdentity(
                    realm_id=scope.realm_id, locator=payload[1], revision=payload[2]
                )
                # Re-encoding also checks the scope digest and rejects ambiguous encodings.
                if encode_locator(scope, native) == token:
                    return native
        except (ValueError, RecursionError):
            pass
    raise ValueError("invalid locator")
