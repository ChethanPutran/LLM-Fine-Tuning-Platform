"""OIDC access-token verification (ISS-0001, d17 §9.1).

The browser signs in at the identity provider with authorization code + PKCE (a public client, see
``frontend/src/services/oidc.js``) and sends the access token as a bearer token. Here the token's signature is checked
against the issuer's published keys (JWKS, found through ``/.well-known/openid-configuration``), together with issuer,
audience and expiry. The user's platform role comes from a claim (``OIDC_ROLE_CLAIM``).
"""

from __future__ import annotations

import json
import logging
import time
import urllib.request
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import jwt

from backend.core.platform.config import settings
from backend.core.tenancy.identity.store import Principal, Role, parse_role, rank

logger = logging.getLogger(__name__)

ALGORITHMS = ["RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512"]
LEEWAY_SECONDS = 30
KEY_REFRESH_SECONDS = 60  # an unknown key id refetches the JWKS at most this often (key rotation)
DISCOVERY_TTL_SECONDS = 3600
FETCH_TIMEOUT_SECONDS = 10

FetchJson = Callable[[str], dict[str, Any]]


class OidcError(ValueError):
    """The token or the provider's configuration is not acceptable."""


def _fetch_json(url: str) -> dict[str, Any]:
    parsed = urlparse(url)
    if parsed.scheme != "https" and parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise OidcError(f"OIDC endpoints must use https (got {url})")
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
        data: dict[str, Any] = json.loads(response.read(1_000_000))
    return data


def claim(claims: dict[str, Any], path: str) -> Any:
    value: Any = claims
    for part in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


def roles_from(value: Any) -> list[Role]:
    if isinstance(value, str):
        items: list[Any] = value.replace(",", " ").split()
    elif isinstance(value, list):
        items = value
    else:
        return []
    return [r for r in (parse_role(str(v)) for v in items) if r is not None]


class OidcVerifier:
    def __init__(
        self,
        issuer: str,
        audience: str,
        role_claim: str = "roles",
        default_role: str = "viewer",
        fetch_json: FetchJson = _fetch_json,
    ) -> None:
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.role_claim = role_claim
        self.default_role = parse_role(default_role) if default_role else None
        self._fetch = fetch_json
        self._discovery: dict[str, Any] | None = None
        self._discovered_at = 0.0
        self._keys: dict[str, Any] = {}
        self._keys_at = 0.0

    def discovery(self) -> dict[str, Any]:
        if self._discovery is None or time.monotonic() - self._discovered_at > DISCOVERY_TTL_SECONDS:
            document = self._fetch(f"{self.issuer}/.well-known/openid-configuration")
            if str(document.get("issuer", "")).rstrip("/") != self.issuer:
                raise OidcError("The provider's discovery document names a different issuer")
            self._discovery, self._discovered_at = document, time.monotonic()
        return self._discovery

    def _key(self, kid: str | None) -> Any:
        if (kid is None or kid not in self._keys) and time.monotonic() - self._keys_at > KEY_REFRESH_SECONDS:
            jwks = jwt.PyJWKSet.from_dict(self._fetch(str(self.discovery()["jwks_uri"])))
            self._keys = {k.key_id or "": k.key for k in jwks.keys}
            self._keys_at = time.monotonic()
        if kid is not None and kid in self._keys:
            return self._keys[kid]
        if kid is None and len(self._keys) == 1:
            return next(iter(self._keys.values()))
        raise OidcError("The token is signed with a key the provider does not publish")

    def verify(self, token: str) -> dict[str, Any]:
        """The token's claims, if its signature, issuer, audience and expiry are valid. Blocking (network)."""
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") not in ALGORITHMS:
                raise OidcError(f"Signature algorithm {header.get('alg')!r} is not accepted")
            claims: dict[str, Any] = jwt.decode(
                token,
                self._key(header.get("kid")),
                algorithms=ALGORITHMS,
                audience=self.audience,
                issuer=self.issuer,
                leeway=LEEWAY_SECONDS,
                options={"require": ["exp", "iss", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise OidcError(f"Invalid token: {exc}") from exc
        return claims

    def principal(self, claims: dict[str, Any]) -> Principal:
        roles = roles_from(claim(claims, self.role_claim))
        role = max(roles, key=rank) if roles else self.default_role
        if role is None:
            raise OidcError(f"The token names no platform role in claim {self.role_claim!r}")
        name = claims.get("preferred_username") or claims.get("name") or claims.get("email") or claims["sub"]
        return Principal(
            subject=f"oidc:{claims['sub']}", name=str(name), role=role, via="oidc", email=claims.get("email")
        )


_verifier: OidcVerifier | None = None


def oidc_enabled() -> bool:
    return bool(settings.OIDC_ISSUER)


def get_verifier() -> OidcVerifier:
    global _verifier
    if _verifier is None or _verifier.issuer != settings.OIDC_ISSUER.rstrip("/"):
        if not settings.OIDC_CLIENT_ID:
            raise OidcError("OIDC_ISSUER is set but OIDC_CLIENT_ID is empty")
        _verifier = OidcVerifier(
            settings.OIDC_ISSUER,
            settings.OIDC_AUDIENCE or settings.OIDC_CLIENT_ID,
            settings.OIDC_ROLE_CLAIM,
            settings.OIDC_DEFAULT_ROLE,
        )
    return _verifier


def client_config() -> dict[str, Any]:
    """What the browser needs to start the sign-in (no secrets: the SPA is a public client)."""
    if not oidc_enabled():
        return {"enabled": False}
    discovery = get_verifier().discovery()
    return {
        "enabled": True,
        "issuer": settings.OIDC_ISSUER.rstrip("/"),
        "client_id": settings.OIDC_CLIENT_ID,
        "scopes": settings.OIDC_SCOPES,
        "authorization_endpoint": discovery.get("authorization_endpoint"),
        "token_endpoint": discovery.get("token_endpoint"),
        "end_session_endpoint": discovery.get("end_session_endpoint"),
    }
