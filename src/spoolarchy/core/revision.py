"""Stable observation identity shared by admission and HTTP conditional requests."""

import hashlib
import json

from ..models import InventorySnapshot, Scope


def _json(value: object) -> bytes:
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def scope_digest(scope: Scope) -> str:
    return hashlib.sha256(_json(["scope-v1", scope.realm_id, scope.token])).hexdigest()


def revision_token(snapshot: InventorySnapshot) -> str:
    """Include provider revision and normalized records. Read time and ordering can vary."""
    if not snapshot.complete or snapshot.diagnostics:
        raise ValueError("inventory revision unavailable")
    digest = hashlib.sha256(
        _json(["inventory-v1", scope_digest(snapshot.scope), snapshot.revision])
    )
    for row in sorted(snapshot.records, key=lambda r: r.native.locator):
        record = row.model_dump(mode="json")
        record["fields"].sort(key=lambda field: field["name"])
        record["product"]["candidates"].sort()
        digest.update(_json(record))
    return digest.hexdigest()
