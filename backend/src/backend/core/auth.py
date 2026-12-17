"""API token authentication (ISS-0001, d17 §3 first slice).

Tokens are random strings handed to people or scripts; the server keeps only their sha256 hashes, in the
``API_TOKENS`` setting (comma separated, ``sha256:<hex>``). When the setting is empty authentication is off, as before,
and the server logs a warning at startup. OIDC sign-in and per-project roles are later steps of d17.

Create a token::

    cd backend && .venv/bin/python -m backend.core.auth

HTTP requests to the API send ``Authorization: Bearer <token>``. Browsers cannot set headers on WebSockets, so they
offer two subprotocols, ``llm-platform.bearer`` and the token (``new WebSocket(url, ["llm-platform.bearer", token])``);
the server accepts with ``llm-platform.bearer``. Unlike a query parameter, this keeps the token out of access logs.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

from fastapi import WebSocket, WebSocketException, status
from starlette.responses import JSONResponse

from backend.core.config import settings

logger = logging.getLogger(__name__)

TOKEN_PREFIX = "lft_"
WS_SUBPROTOCOL = "llm-platform.bearer"
_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")
# Paths under the API prefix that stay open: load balancers and compose health checks call them.
OPEN_PATHS = ("/health",)

Scope = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]


class AuthConfigError(ValueError):
    """``API_TOKENS`` holds something that is not a token hash."""


def hash_token(token: str) -> str:
    return "sha256:" + hashlib.sha256(token.encode()).hexdigest()


def new_token() -> str:
    return TOKEN_PREFIX + secrets.token_urlsafe(32)


def token_hashes(raw: str | None = None) -> list[str]:
    """Parse the configured hashes; a malformed entry is an error (never silently turns authentication off)."""
    raw = settings.API_TOKENS if raw is None else raw
    entries = [e.strip() for e in re.split(r"[,\s]+", raw or "") if e.strip()]
    bad = [e for e in entries if not _HASH.match(e)]
    if bad:
        raise AuthConfigError(
            f"API_TOKENS must list sha256:<64 hex> hashes; {len(bad)} entry(ies) are not. "
            "Create tokens with `python -m backend.core.auth` and put only the hash in the setting."
        )
    return entries


def auth_enabled() -> bool:
    return bool(token_hashes())


def verify(token: str | None) -> bool:
    """True when authentication is off or the token matches a configured hash (constant-time comparison)."""
    hashes = token_hashes()
    if not hashes:
        return True
    if not token:
        return False
    presented = hash_token(token)
    return any(hmac.compare_digest(presented, h) for h in hashes)


def check_configuration() -> None:
    """Called at startup: fail on a malformed setting, warn when authentication is off."""
    if token_hashes():
        logger.info("API authentication is on (%d token(s))", len(token_hashes()))
    else:
        logger.warning(
            "API authentication is OFF (API_TOKENS is empty): anyone who can reach the API can use it. "
            "Keep the port on localhost or set API_TOKENS (see SECURITY.md)."
        )


def _bearer(headers: list[tuple[bytes, bytes]]) -> str | None:
    for name, value in headers:
        if name.lower() == b"authorization":
            scheme, _, token = value.decode("latin-1").partition(" ")
            return token.strip() if scheme.lower() == "bearer" else None
    return None


class TokenAuthMiddleware:
    """Rejects API requests without a valid bearer token. CORS preflight and the open paths pass."""

    def __init__(self, app: ASGIApp, prefix: str) -> None:
        self.app = app
        self.prefix = prefix.rstrip("/")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not self._protected(scope) or verify(_bearer(scope.get("headers", []))):
            await self.app(scope, receive, send)
            return
        response = JSONResponse(
            {"detail": "Authentication required: send a valid API token (Authorization: Bearer <token>)"},
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Bearer"},
        )
        await response(scope, receive, send)

    def _protected(self, scope: Scope) -> bool:
        path: str = scope.get("path", "")
        if scope.get("method") == "OPTIONS" or not path.startswith(self.prefix + "/"):
            return False
        return path[len(self.prefix) :] not in OPEN_PATHS


def _offered_protocols(websocket: WebSocket) -> list[str]:
    raw = websocket.headers.get("sec-websocket-protocol", "")
    return [p.strip() for p in raw.split(",") if p.strip()]


def websocket_subprotocol(websocket: WebSocket) -> str | None:
    """The subprotocol to accept with: ours when the client offered it (browsers fail the handshake otherwise)."""
    return WS_SUBPROTOCOL if WS_SUBPROTOCOL in _offered_protocols(websocket) else None


async def require_websocket_token(websocket: WebSocket) -> None:
    """Router dependency for WebSockets: the token is the subprotocol offered after ``llm-platform.bearer``."""
    offered = _offered_protocols(websocket)
    token = offered[offered.index(WS_SUBPROTOCOL) + 1] if WS_SUBPROTOCOL in offered[:-1] else None
    if not verify(token):
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason="Authentication required")


def main() -> None:
    token = new_token()
    print("New API token (shown once; give it to the user or script that calls the API):")  # noqa: T201 (CLI output)
    print(f"  {token}")  # noqa: T201
    print("Add its hash to backend/.env (comma-separate several):")  # noqa: T201
    print(f"  API_TOKENS={hash_token(token)}")  # noqa: T201


if __name__ == "__main__":
    main()
