"""One coordinator per FastAPI lifespan."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.resources import files

from fastapi import FastAPI, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPBearer
from pydantic import SecretStr
from starlette.exceptions import HTTPException

from ..config import RuntimeConfig
from ..core.coordinator import Busy
from ..core.service import InventoryService
from ..registry import Registry
from .auth import MAX_RESPONSE, OperatorBoundary, authority, failure, token_digest
from .routes import router

_UI_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; "
        "script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; connect-src 'self'"
    ),
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


def _asset(filename: str, media_type: str) -> Response:
    # Filenames are constants. Never use URL components to resolve package resources.
    with files("spoolarchy").joinpath("web", filename).open("rb") as stream:
        content = stream.read(MAX_RESPONSE + 1)
    if len(content) > MAX_RESPONSE:
        raise HTTPException(500)
    return Response(content, media_type=media_type, headers=_UI_HEADERS)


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

    @app.get("/", include_in_schema=False)
    def index() -> Response:
        return _asset("index.html", "text/html")

    @app.get("/app.js", include_in_schema=False)
    def script() -> Response:
        return _asset("app.js", "text/javascript")

    @app.get("/style.css", include_in_schema=False)
    def stylesheet() -> Response:
        return _asset("style.css", "text/css")

    @app.get("/brand/tokens.css", include_in_schema=False)
    def tokens() -> Response:
        return _asset("brand/tokens.css", "text/css")

    @app.get("/fonts/Outfit-variable.woff2", include_in_schema=False)
    def outfit() -> Response:
        return _asset("fonts/Outfit-variable.woff2", "font/woff2")

    @app.get("/fonts/PlusJakartaSans-variable.woff2", include_in_schema=False)
    def plus_jakarta_sans() -> Response:
        return _asset("fonts/PlusJakartaSans-variable.woff2", "font/woff2")

    @app.get("/fonts/JetBrainsMono-variable.woff2", include_in_schema=False)
    def jetbrains_mono() -> Response:
        return _asset("fonts/JetBrainsMono-variable.woff2", "font/woff2")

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
