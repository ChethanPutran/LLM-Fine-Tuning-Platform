"""Sign-in configuration, the current user, users and API tokens (ISS-0001, d17 §9)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from backend.core import auth, oidc
from backend.core.identity import (
    ENV_ADMIN_SUBJECT,
    MAX_TOKEN_DAYS,
    ROLE_DESCRIPTIONS,
    ROLES,
    IdentityError,
    Principal,
    Role,
    get_identity_store,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


class CreateTokenRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    role: Role | None = Field(None, description="At most the owner's role; default the owner's role")
    expires_days: int | None = Field(90, ge=1, le=MAX_TOKEN_DAYS, description="Empty = never expires")
    user_id: str | None = Field(None, description="Admins only: create the token for this user")


class CreateUserRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    role: Role = "viewer"
    email: str | None = Field(None, max_length=255)


class UpdateUserRequest(BaseModel):
    role: Role | None = None
    disabled: bool | None = None


def _bad_request(exc: IdentityError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


async def _own_user_id(principal: Principal) -> str:
    """The user record behind the caller. The bootstrap admin (API_TOKENS) and the anonymous user get one on demand."""
    if principal.user_id:
        return principal.user_id
    store = get_identity_store()
    subject = ENV_ADMIN_SUBJECT if principal.via in ("env-token", "anonymous") else principal.subject
    user = await store.user_by_subject(subject) or await store.upsert_user(subject, "admin", "admin")
    return str(user["id"])


@router.get("/config")
async def sign_in_config() -> dict[str, Any]:
    """Open: tells the UI whether to ask for a token, offer single sign-on, or neither."""
    try:
        provider = oidc.client_config()
    except (oidc.OidcError, OSError) as exc:
        logger.error("OIDC discovery failed: %s", exc)
        provider = {"enabled": False, "error": "The identity provider could not be reached"}
    return {
        "auth_enabled": auth.auth_enabled(),
        "roles": [{"id": r, "description": ROLE_DESCRIPTIONS[r]} for r in ROLES],
        "oidc": provider,
    }


@router.get("/me")
async def me(principal: Principal = Depends(auth.current_principal)) -> dict[str, Any]:
    return {**principal.to_dict(), "auth_enabled": auth.auth_enabled()}


@router.get("/tokens")
async def list_tokens(
    all_users: bool = False, principal: Principal = Depends(auth.current_principal)
) -> list[dict[str, Any]]:
    if all_users:
        auth.require(principal, "admin")
        return await get_identity_store().list_tokens()
    return await get_identity_store().list_tokens(await _own_user_id(principal))


@router.post("/tokens", status_code=status.HTTP_201_CREATED)
async def create_token(
    body: CreateTokenRequest, principal: Principal = Depends(auth.current_principal)
) -> dict[str, Any]:
    """Returns the token once, in ``token``; only its hash is stored."""
    owner = await _own_user_id(principal)
    if body.user_id and body.user_id != owner:
        auth.require(principal, "admin")
        owner = body.user_id
    try:
        secret, record = await get_identity_store().create_token(owner, body.name, body.role, body.expires_days)
    except IdentityError as exc:
        raise _bad_request(exc) from exc
    logger.info("API token %s (%s) created for user %s by %s", record["id"], record["role"], owner, principal.subject)
    return {**record, "token": secret}


@router.delete("/tokens/{token_id}")
async def revoke_token(token_id: str, principal: Principal = Depends(auth.current_principal)) -> dict[str, Any]:
    store = get_identity_store()
    token = await store.token(token_id)
    if token is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such token")
    if token["user_id"] != await _own_user_id(principal):
        auth.require(principal, "admin")
    record = await store.revoke_token(token_id)
    logger.info("API token %s revoked by %s", token_id, principal.subject)
    return record


@router.get("/users")
async def list_users(principal: Principal = Depends(auth.current_principal)) -> list[dict[str, Any]]:
    auth.require(principal, "admin")
    return await get_identity_store().list_users()


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: CreateUserRequest, principal: Principal = Depends(auth.current_principal)
) -> dict[str, Any]:
    """A local user or service account; it signs in with tokens an admin creates for it."""
    auth.require(principal, "admin")
    try:
        user = await get_identity_store().create_user(body.name, body.role, body.email)
    except IdentityError as exc:
        raise _bad_request(exc) from exc
    logger.info("User %s (%s) created by %s", user["subject"], user["role"], principal.subject)
    return user


@router.patch("/users/{user_id}")
async def update_user(
    user_id: str, body: UpdateUserRequest, principal: Principal = Depends(auth.current_principal)
) -> dict[str, Any]:
    """Change a role or disable a user (their tokens stop working). OIDC users get their role from the provider."""
    auth.require(principal, "admin")
    if user_id == principal.user_id and (body.disabled or (body.role and body.role != "admin")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Admins cannot demote or disable themselves"
        )
    try:
        user = await get_identity_store().update_user(user_id, body.role, body.disabled)
    except IdentityError as exc:
        raise _bad_request(exc) from exc
    logger.info("User %s updated by %s: %s", user_id, principal.subject, body.model_dump(exclude_none=True))
    return user
