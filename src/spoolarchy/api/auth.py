"""One operator credential and a bounded same-origin HTTP boundary."""

import hashlib
import hmac
import json
import os
import re
from pathlib import Path

from pydantic import SecretStr
from starlette.datastructures import Headers, MutableHeaders
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from ..config import Server

MAX_REQUEST = 256 * 1024
MAX_RESPONSE = 16 * 1024 * 1024
_TOKEN_LIMIT = 4096


def token_digest(token: SecretStr) -> bytes:
    value = token.get_secret_value()
    if len(value) > _TOKEN_LIMIT or not re.fullmatch(r"[A-Za-z0-9._~+/-]+=*", value):
        raise ValueError("invalid operator token")
    return hashlib.sha256(value.encode("ascii")).digest()


def load_token() -> SecretStr:
    value = os.environ.get("SPOOLARCHY_API_TOKEN")
    path = os.environ.get("SPOOLARCHY_API_TOKEN_FILE")
    if (path is None) == (value is None):
        raise ValueError("exactly one operator token source required")
    if path is not None:
        with Path(path).open("rb") as stream:
            raw = stream.read(_TOKEN_LIMIT + 3)
        value = raw.removesuffix(b"\r\n" if raw.endswith(b"\r\n") else b"\n").decode("ascii")
    token = SecretStr(value or "")
    token_digest(token)
    return token


def failure(status: int, code: str, *, uncertain: bool = False) -> JSONResponse:
    return JSONResponse(
        {
            "code": code,
            "message": code.replace("_", " "),
            "outcome": "indeterminate" if uncertain else "rejected",
            "retryable_read": False,
        },
        status_code=status,
        headers={"WWW-Authenticate": "Bearer"} if status == 401 else None,
    )


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def _bad_constant(raw: str) -> None:
    raise ValueError("invalid JSON number")


def _valid_json(data: bytes) -> bool:
    try:
        json.loads(data.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_bad_constant)
    except (ValueError, RecursionError):
        return False
    return True


def authority(server: Server) -> str:
    # No trusted TLS proxy configuration has been established yet.
    if server.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("loopback listener required")
    host = "[::1]" if server.host == "::1" else server.host
    return host if server.port == 80 else f"{host}:{server.port}"


class OperatorBoundary:
    def __init__(self, app: ASGIApp, *, host: str, digest: bytes):
        self.app = app
        self.host = host
        self.digest = digest

    def _check(self, scope: Scope, headers: Headers) -> JSONResponse | None:
        if headers.getlist("host") != [self.host]:
            return failure(400, "invalid_host")
        if any(h == "forwarded" or h.startswith("x-forwarded-") for h in headers):
            return failure(400, "untrusted_proxy")
        if "origin" in headers and headers.getlist("origin") != [
            f"{scope['scheme']}://{self.host}"
        ]:
            return failure(403, "invalid_origin")
        if scope["path"].startswith("/api") or scope.get("root_path"):
            auth = headers.getlist("authorization")
            scheme, _, credential = auth[0].partition(" ") if len(auth) == 1 else ("", "", "")
            if scheme.lower() != "bearer" or not hmac.compare_digest(
                self.digest, hashlib.sha256(credential.encode("latin1")).digest()
            ):
                return failure(401, "unauthorized")
        if scope["query_string"]:
            return failure(400, "unexpected_query")
        if any(
            len(headers.getlist(h)) > 1
            for h in ("content-type", "content-length", "if-inventory-revision")
        ):
            return failure(400, "ambiguous_header")
        if "transfer-encoding" in headers and "content-length" in headers:
            return failure(400, "ambiguous_header")
        if "content-encoding" in headers:
            return failure(415, "unsupported_encoding")
        length = headers.get("content-length", "0")
        if not re.fullmatch("[0-9]{1,20}", length):
            return failure(400, "invalid_length")
        if int(length) > MAX_REQUEST:
            return failure(413, "request_too_large")
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        error = self._check(scope, headers)
        if error is not None:
            await error(scope, receive, send)
            return
        data = bytearray()
        async for chunk in Request(scope, receive).stream():
            if len(chunk) + len(data) > MAX_REQUEST:
                await failure(413, "request_too_large")(scope, receive, send)
                return
            data.extend(chunk)
        if "content-length" in headers and int(headers["content-length"]) != len(data):
            await failure(400, "invalid_length")(scope, receive, send)
            return
        if data:
            content_type = headers.get("content-type", "").partition(";")[0].strip().lower()
            if (
                scope["method"] not in {"POST", "PATCH"}
                or scope["path"] == "/api/v1/reconciliations"
            ):
                await failure(400, "unexpected_body")(scope, receive, send)
                return
            if content_type != "application/json":
                await failure(415, "unsupported_media_type")(scope, receive, send)
                return
            if not _valid_json(bytes(data)):
                await failure(400, "invalid_json")(scope, receive, send)
                return

        delivered = False

        async def replay() -> Message:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        # This version serves only non-streaming JSON. Do not send headers until
        # the response fits and the handler has returned successfully.
        response: list[Message] = []

        async def bounded(message: Message) -> None:
            if message["type"] == "http.response.start" and not response:
                fields = MutableHeaders(scope=message)
                fields["Cache-Control"] = "no-store"
                fields["X-Content-Type-Options"] = "nosniff"
            elif (
                message["type"] != "http.response.body"
                or len(response) != 1
                or message.get("more_body")
                or len(message.get("body", b"")) > MAX_RESPONSE
            ):
                raise ValueError("unbounded API response")
            response.append(message)

        try:
            await self.app(scope, replay, bounded)
            if len(response) != 2:
                raise ValueError("incomplete response")
        except Exception:
            # Never forward provider or validation details to server exception logs.
            await failure(500, "internal_error", uncertain=True)(scope, receive, send)
            return
        for message in response:
            await send(message)
