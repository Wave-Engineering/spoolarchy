"""One coordinator per FastAPI lifespan."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from pydantic import SecretStr
from starlette.exceptions import HTTPException

from ..config import RuntimeConfig
from ..core.coordinator import Busy
from ..core.service import InventoryService
from ..registry import Registry
from .auth import OperatorBoundary, authority, failure, token_digest
from .routes import router


def create_app(
    config: RuntimeConfig, token: SecretStr, registry: Registry | None = None
) -> FastAPI:
    digest = token_digest(token)
    host = authority(config.server)
    if registry is None:
        from ..runtime import runtime_registry

        registry = runtime_registry(config)

    activation = registry

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        service = InventoryService(config, activation)
        app.state.service = service
        try:
            await service.start()
            yield
        finally:
            await service.close()
            del app.state.service

    app = FastAPI(
        title="Spoolarchy",
        version="1",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
    )
    app.add_middleware(OperatorBoundary, host=host, digest=digest)
    # The ASGI boundary authenticates before parsing. Advertise that policy in OpenAPI.
    app.include_router(router, dependencies=[Security(HTTPBearer(auto_error=False))])

    @app.get("/healthz", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict):
            return JSONResponse(exc.detail, status_code=exc.status_code)
        return failure(exc.status_code, "request_rejected")

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return failure(422, "invalid_request")

    @app.exception_handler(Busy)
    async def busy(request: Request, exc: Busy) -> JSONResponse:
        return failure(409, "busy")

    return app
