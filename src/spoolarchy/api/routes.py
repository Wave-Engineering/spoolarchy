"""Authenticated operator routes. The application supplies the admission service."""

from collections import Counter
from datetime import UTC, datetime
from typing import Annotated, Never, cast

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response

from ..core.coordinator import Busy
from ..core.identity import Row, validate_observation
from ..core.service import InventoryService
from ..models import (
    Capabilities,
    FieldPatch,
    InventorySnapshot,
    NativeIntent,
    Operation,
    PhysicalInventoryUnit,
    ReconciliationRun,
    Scope,
    VassalWork,
)
from .schemas import (
    ConnectBody,
    CreateBody,
    PatchBody,
    decode_locator,
    encode_locator,
    revision_token,
    scope_digest,
)

router = APIRouter(prefix="/api/v1")
type Payload = dict[str, object]


def _service(request: Request) -> InventoryService:
    return cast(InventoryService, request.app.state.service)


Service = Annotated[InventoryService, Depends(_service)]
Revision = Annotated[list[str] | None, Header(alias="If-Inventory-Revision")]


def _fail(
    status: int,
    code: str,
    realm_id: str | None = None,
    *,
    outcome: str = "rejected",
    operation: str | None = None,
) -> Never:
    detail: Payload = {
        "code": code,
        "message": code.replace("_", " ").capitalize(),
        "outcome": outcome,
    }
    if realm_id:
        detail["realm_id"] = realm_id
    if operation:
        detail.update(
            operation=operation,
            observed_at=datetime.now(UTC).isoformat(),
            next_observation_required=True,
            reason=code,
        )
    raise HTTPException(status, detail)


def _scope(service: InventoryService, realm_id: str) -> Scope:
    if realm_id not in service.scopes:
        _fail(404, "unknown_realm")
    return service.scopes[realm_id]


def _capabilities(caps: Capabilities) -> Payload:
    return {
        "access": caps.access,
        "operations": sorted(caps.operations),
        "granularity": caps.granularity,
        "supported": sorted(caps.supported),
        "required": sorted(caps.required),
        "clearable": sorted(caps.clearable),
        "completeness": caps.completeness,
        "write_mode": caps.write_mode,
    }


@router.get("/realms")
async def realms(service: Service) -> list[Payload]:
    result: list[Payload] = []
    for realm in service.config.realms:
        try:
            caps = _capabilities(await service.capabilities(realm.id))
        except Busy:
            raise
        except Exception:
            caps = {"access": "unavailable", "operations": []}
        result.append(
            {
                "id": realm.id,
                "strategy": realm.strategy,
                "role": "sovereign" if realm.id == service.config.sovereign_id else "vassal",
                "scope": scope_digest(realm.scope),
                "access": caps["access"],
                "capabilities": caps,
            }
        )
    return result


@router.get("/settings")
async def settings(service: Service) -> Payload:
    return {**service.config.effective(), "realms": await realms(service)}


@router.post("/realms/{realm_id}/connect")
async def connect(service: Service, realm_id: str, body: ConnectBody | None = None) -> Payload:
    _scope(service, realm_id)
    access = await service.connect(realm_id, body.credential if body else None)
    if access == "unsupported":
        _fail(403, "unsupported_operation", realm_id)
    if access != "ready":
        _fail(503, access, realm_id)
    return {"realm_id": realm_id, "access": access}


async def _read(
    service: InventoryService, realm_id: str, operation: Operation = "read"
) -> tuple[InventorySnapshot, Capabilities]:
    _scope(service, realm_id)
    try:
        before = await service.capabilities(realm_id)
    except Busy:
        raise
    except Exception:
        _fail(503, "unavailable", realm_id)
    if operation != "read" and before.refusal(operation) == "unsupported_operation":
        _fail(403, "unsupported_operation", realm_id, operation=operation)
    if before.access != "ready":
        _fail(503, before.access, realm_id)
    try:
        snapshot = await service.observe(realm_id)
        caps = await service.capabilities(realm_id)
    except Busy:
        raise
    except Exception:
        _fail(503, "unavailable", realm_id)
    if not validate_observation(snapshot, caps):
        _fail(
            503,
            snapshot.diagnostics[0] if snapshot.diagnostics else "incomplete_inventory",
            realm_id,
        )
    return snapshot, caps


def _record(scope: Scope, row: Row) -> Payload:
    return {
        "native_id": row.native.locator,
        "locator": encode_locator(scope, row.native),
        "product": {"key": row.product.key, "candidates": sorted(row.product.candidates)},
        "unit_key": row.unit_key if isinstance(row, PhysicalInventoryUnit) else None,
        "managed": row.managed,
        "availability": row.availability,
        "fields": {f.name: f.model_dump(exclude={"name"}, exclude_none=True) for f in row.fields},
    }


def _report(work: VassalWork) -> Payload:
    actions = work.plan.actions if work.plan else ()
    omissions = work.plan.omissions if work.plan else ()
    return {
        "realm_id": work.realm_id,
        "verification": work.verification,
        "reasons": work.reasons,
        "planned": Counter(a.action for a in actions),
        "outcomes": Counter(o.status for o in work.outcomes),
        "actions": [{"action": a.action, "key": a.key, "reason": a.reason} for a in actions],
        "omissions": [f.model_dump() for f in omissions],
    }


def _run(run: ReconciliationRun | None) -> Payload | None:
    if not run:
        return None
    return {
        "run_id": str(run.run_id),
        "state": run.state,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
        "reasons": run.reasons,
        "source_validated": bool(run.source and run.source.complete),
        "work": [_report(w) for w in run.work],
    }


@router.get("/realms/{realm_id}/inventory")
async def inventory(service: Service, realm_id: str, response: Response) -> Payload:
    snapshot, caps = await _read(service, realm_id)
    try:
        records = [_record(snapshot.scope, r) for r in snapshot.records]
    except ValueError:
        _fail(503, "invalid_native_identity", realm_id)
    result: Payload = {
        "realm_id": realm_id,
        "scope": scope_digest(snapshot.scope),
        "observed_at": snapshot.observed_at,
        "complete": True,
        "status": "ready",
        "records": records,
        "capabilities": _capabilities(caps),
        "diagnostics": snapshot.diagnostics,
    }
    if realm_id == service.config.sovereign_id:
        response.headers["Inventory-Revision"] = revision_token(snapshot)
    else:
        latest = service.latest
        work = next((w for w in latest.work if w.realm_id == realm_id), None) if latest else None
        result["comparison"] = {
            "status": "stale" if work and work.plan else "unknown",
            "observed_at": latest.finished_at if latest else None,
            "report": _report(work) if work else None,
        }
    return result


@router.get("/sovereign/inventory")
async def sovereign_inventory(service: Service, response: Response) -> Payload:
    return await inventory(service, service.config.sovereign_id, response)


async def _mutate(
    service: Service,
    operation: Operation,
    revision: list[str] | None,
    change: NativeIntent | FieldPatch | None,
    token: str | None = None,
) -> Payload:
    realm_id = service.config.sovereign_id
    if not revision:
        _fail(428, "revision_required", realm_id, operation=operation)
    if len(revision) != 1 or not revision[0].strip() or "," in revision[0]:
        _fail(422, "invalid_revision", realm_id, operation=operation)
    try:
        native = decode_locator(service.scopes[realm_id], token) if token is not None else None
    except ValueError:
        _fail(422, "invalid_locator", realm_id, operation=operation)
    snapshot, _ = await _read(service, realm_id, operation)
    if revision[0] != revision_token(snapshot):
        _fail(409, "stale_snapshot", realm_id, operation=operation)
    if native and not any(r.managed and r.native == native for r in snapshot.records):
        _fail(404, "unknown_locator", realm_id, operation=operation)
    # The service obtains admission and verifies scope, revision and membership again.
    result = await service.mutate(
        change, snapshot.precondition, native, expected_snapshot=snapshot
    )
    if result.status != "confirmed" or not result.locator:
        code = result.reason or result.status
        status = {
            "unsupported_operation": 403,
            "stale_snapshot": 409,
            "unsafe_write": 409,
            "unsupported_projection": 422,
            "invalid_property": 422,
            "missing_required_property": 422,
            "authorization_required": 503,
            "source_incomplete": 503,
        }.get(code, 502)
        if result.status == "indeterminate":
            status = 504
        _fail(status, code, realm_id, outcome=result.status, operation=operation)
    try:
        locator = encode_locator(snapshot.scope, result.locator)
    except ValueError:
        _fail(502, "invalid_native_identity", realm_id, outcome="confirmed", operation=operation)
    return {
        "operation": operation,
        "outcome": result.status,
        "realm_id": realm_id,
        "locator": locator,
        "native_id": result.locator.locator,
        "reason": result.reason,
        "observed_at": datetime.now(UTC),
        "next_observation_required": True,
    }


@router.post("/sovereign/inventory", status_code=201)
async def create(service: Service, body: CreateBody, revision: Revision = None) -> Payload:
    return await _mutate(service, "create", revision, body.intent())


@router.patch("/sovereign/inventory/{locator}")
async def update(
    service: Service, locator: str, body: PatchBody, revision: Revision = None
) -> Payload:
    return await _mutate(service, "update", revision, body.patch(), locator)


@router.delete("/sovereign/inventory/{locator}")
async def delete(service: Service, locator: str, revision: Revision = None) -> Payload:
    return await _mutate(service, "delete", revision, None, locator)


@router.post("/reconciliations", status_code=202)
async def reconcile(service: Service) -> Payload:
    run_id, pending = await service.request_run()
    return {
        "disposition": "coalesced" if pending else "admitted",
        "active_run_id": str(run_id),
        "pending": pending,
    }


@router.get("/reconciliations/current")
async def current(service: Service) -> Payload:
    return {
        "pending": service.coordinator.pending,
        "current": _run(service.current),
        "latest": _run(service.latest),
    }


@router.get("/openapi.json")
async def openapi(request: Request) -> Payload:
    return cast(Payload, request.app.openapi())
