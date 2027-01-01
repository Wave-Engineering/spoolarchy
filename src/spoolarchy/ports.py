"""The sole inventory port. Providers own their sessions and native state."""

from typing import Protocol

from pydantic import SecretStr

from .models import (
    AccessState,
    Capabilities,
    FieldPatch,
    Freshness,
    InventorySnapshot,
    MutationOutcome,
    NativeIntent,
    NativeRecordIdentity,
    Scope,
    WritePrecondition,
)


class InventoryStrategy(Protocol):
    async def connect(self, credential: SecretStr | None) -> AccessState: ...
    async def capabilities(self) -> Capabilities: ...
    async def observe(self, scope: Scope) -> InventorySnapshot: ...
    async def check_freshness(self, snapshot: InventorySnapshot) -> Freshness: ...
    async def create(self, record: NativeIntent, pre: WritePrecondition) -> MutationOutcome: ...
    async def update(
        self, locator: NativeRecordIdentity, patch: FieldPatch, pre: WritePrecondition
    ) -> MutationOutcome: ...
    async def delete(
        self, locator: NativeRecordIdentity, pre: WritePrecondition
    ) -> MutationOutcome: ...
    async def close(self) -> None: ...
