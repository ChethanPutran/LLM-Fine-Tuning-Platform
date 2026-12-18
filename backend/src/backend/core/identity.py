"""Users, roles and personal API tokens (ISS-0001, d17 §9).

Roles are platform-wide and ordered: ``viewer`` reads, ``developer`` creates and runs, ``maintainer`` also deploys,
``admin`` also manages users, tokens of others and settings. Per-project roles wait for a project model (ISS-0045).

Tokens are random ``lft_`` strings shown once; the store keeps their sha256 hash. A token carries a role no higher
than its owner's, and the effective role is the lower of the two when it is used, so demoting or disabling a user
also limits their tokens. The tables live in the run-history database (``RUN_STORE_URL``), migration 0003.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from sqlalchemy import Boolean, DateTime, ForeignKey, String, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

logger = logging.getLogger(__name__)

Role = Literal["viewer", "developer", "maintainer", "admin"]
ROLES: tuple[Role, ...] = ("viewer", "developer", "maintainer", "admin")
Action = Literal["read", "write", "run", "deploy", "admin"]
ACTION_ROLE: dict[Action, Role] = {
    "read": "viewer",
    "write": "developer",
    "run": "developer",
    "deploy": "maintainer",
    "admin": "admin",
}
ROLE_DESCRIPTIONS: dict[Role, str] = {
    "viewer": "reads everything",
    "developer": "also creates, edits and runs",
    "maintainer": "also deploys",
    "admin": "also manages users, tokens and settings",
}
ROLE_PREFIX = "llm-platform:"
MAX_TOKEN_DAYS = 3650
LAST_USED_EVERY = timedelta(minutes=1)  # how often a token's last_used_at is written


class IdentityError(ValueError):
    """A request to the identity store that cannot be honoured (unknown role, user, token)."""


def rank(role: str) -> int:
    return ROLES.index(role) if role in ROLES else -1


def parse_role(value: str) -> Role | None:
    value = value.strip().lower().removeprefix(ROLE_PREFIX)
    return value if value in ROLES else None


def lower_role(a: Role, b: Role) -> Role:
    return a if rank(a) <= rank(b) else b


@dataclass(frozen=True)
class Principal:
    """Who is calling. ``via``: anonymous (auth off), env-token (``API_TOKENS``), token (stored) or oidc."""

    subject: str
    name: str
    role: Role
    via: Literal["anonymous", "env-token", "token", "oidc"]
    user_id: str | None = None
    token_id: str | None = None
    email: str | None = None

    def can(self, action: Action) -> bool:
        return rank(self.role) >= rank(ACTION_ROLE[action])

    def to_dict(self) -> dict[str, Any]:
        return {
            "subject": self.subject,
            "name": self.name,
            "role": self.role,
            "via": self.via,
            "user_id": self.user_id,
            "email": self.email,
        }


ANONYMOUS = Principal(subject="anonymous", name="Local user", role="admin", via="anonymous")
ENV_ADMIN_SUBJECT = "local:admin"
ENV_ADMIN = Principal(subject=ENV_ADMIN_SUBJECT, name="admin", role="admin", via="env-token")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    subject: Mapped[str] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(32))
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    token_hash: Mapped[str] = mapped_column(String(80), unique=True)
    prefix: Mapped[str] = mapped_column(String(16))
    role: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


def _aware(value: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; everything here is UTC."""
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _iso(value: datetime | None) -> str | None:
    value = _aware(value)
    return value.isoformat() if value else None


def user_dict(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "subject": user.subject,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "disabled": user.disabled,
        "created_at": _iso(user.created_at),
        "last_seen_at": _iso(user.last_seen_at),
    }


def token_dict(token: ApiToken) -> dict[str, Any]:
    now = datetime.now(UTC)
    expires = _aware(token.expires_at)
    state = "revoked" if token.revoked_at else "expired" if expires and expires <= now else "active"
    return {
        "id": token.id,
        "user_id": token.user_id,
        "name": token.name,
        "prefix": token.prefix,
        "role": token.role,
        "state": state,
        "created_at": _iso(token.created_at),
        "expires_at": _iso(token.expires_at),
        "last_used_at": _iso(token.last_used_at),
        "revoked_at": _iso(token.revoked_at),
    }


class IdentityStore:
    """Async store of users and tokens; the schema is migrated on first use."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._engine: AsyncEngine = create_async_engine(url, future=True)
        self._session = async_sessionmaker(self._engine, expire_on_commit=False)
        self._ready = False
        self._lock = asyncio.Lock()

    async def ready(self) -> None:
        if self._ready:
            return
        async with self._lock:
            if not self._ready:
                from backend.core.pipeline_engine.run_store import migrate

                async with self._engine.begin() as conn:
                    await conn.run_sync(migrate)
                self._ready = True

    async def close(self) -> None:
        await self._engine.dispose()

    # --- users -----------------------------------------------------------------------------------------------------

    async def upsert_user(self, subject: str, name: str, role: Role, email: str | None = None) -> dict[str, Any]:
        """Create the user or refresh name, email and role (OIDC: the identity provider is authoritative)."""
        await self.ready()
        now = datetime.now(UTC)
        async with self._session() as session, session.begin():
            user = (await session.execute(select(User).where(User.subject == subject))).scalar_one_or_none()
            if user is None:
                user = User(id=str(uuid.uuid4()), subject=subject, created_at=now, disabled=False)
                session.add(user)
            user.name, user.email, user.role, user.last_seen_at = name, email, role, now
        return user_dict(user)

    async def create_user(self, name: str, role: Role, email: str | None = None) -> dict[str, Any]:
        """A local user or service account, signing in with tokens only."""
        if parse_role(role) is None:
            raise IdentityError(f"Unknown role {role!r}; choose one of {', '.join(ROLES)}")
        subject = f"local:{name.strip().lower()}"
        if not name.strip():
            raise IdentityError("A user needs a name")
        if await self.user_by_subject(subject) is not None:
            raise IdentityError(f"A user named {name!r} already exists")
        return await self.upsert_user(subject, name.strip(), role, email)

    async def user_by_subject(self, subject: str) -> dict[str, Any] | None:
        await self.ready()
        async with self._session() as session:
            user = (await session.execute(select(User).where(User.subject == subject))).scalar_one_or_none()
        return user_dict(user) if user else None

    async def user(self, user_id: str) -> dict[str, Any] | None:
        await self.ready()
        async with self._session() as session:
            user = await session.get(User, user_id)
        return user_dict(user) if user else None

    async def list_users(self) -> list[dict[str, Any]]:
        await self.ready()
        async with self._session() as session:
            users = (await session.execute(select(User).order_by(User.created_at))).scalars().all()
        return [user_dict(u) for u in users]

    async def update_user(self, user_id: str, role: Role | None = None, disabled: bool | None = None) -> dict[str, Any]:
        await self.ready()
        if role is not None and parse_role(role) is None:
            raise IdentityError(f"Unknown role {role!r}; choose one of {', '.join(ROLES)}")
        async with self._session() as session, session.begin():
            user = await session.get(User, user_id)
            if user is None:
                raise IdentityError(f"No user {user_id}")
            if role is not None:
                user.role = role
            if disabled is not None:
                user.disabled = disabled
        return user_dict(user)

    # --- tokens ----------------------------------------------------------------------------------------------------

    async def create_token(
        self, user_id: str, name: str, role: Role | None = None, expires_days: int | None = None
    ) -> tuple[str, dict[str, Any]]:
        """Returns the token (shown once) and its record. ``role`` defaults to, and may not exceed, the owner's."""
        from backend.core.auth import hash_token, new_token

        await self.ready()
        async with self._session() as session, session.begin():
            user = await session.get(User, user_id)
            if user is None or user.disabled:
                raise IdentityError("Tokens can only be created for an existing, enabled user")
            owner_role = parse_role(user.role) or "viewer"
            wanted = parse_role(role) if role else owner_role
            if wanted is None:
                raise IdentityError(f"Unknown role {role!r}; choose one of {', '.join(ROLES)}")
            if rank(wanted) > rank(owner_role):
                raise IdentityError(f"A token cannot have a higher role ({wanted}) than its owner ({owner_role})")
            if expires_days is not None and not 1 <= expires_days <= MAX_TOKEN_DAYS:
                raise IdentityError(f"expires_days must be between 1 and {MAX_TOKEN_DAYS}")
            secret = new_token()
            now = datetime.now(UTC)
            token = ApiToken(
                id=str(uuid.uuid4()),
                user_id=user.id,
                name=name.strip() or "token",
                token_hash=hash_token(secret),
                prefix=secret[:10],
                role=wanted,
                created_at=now,
                expires_at=now + timedelta(days=expires_days) if expires_days else None,
            )
            session.add(token)
        return secret, token_dict(token)

    async def list_tokens(self, user_id: str | None = None) -> list[dict[str, Any]]:
        await self.ready()
        query = select(ApiToken).order_by(ApiToken.created_at.desc())
        if user_id is not None:
            query = query.where(ApiToken.user_id == user_id)
        async with self._session() as session:
            tokens = (await session.execute(query)).scalars().all()
        return [token_dict(t) for t in tokens]

    async def token(self, token_id: str) -> dict[str, Any] | None:
        await self.ready()
        async with self._session() as session:
            token = await session.get(ApiToken, token_id)
        return token_dict(token) if token else None

    async def revoke_token(self, token_id: str) -> dict[str, Any]:
        await self.ready()
        async with self._session() as session, session.begin():
            token = await session.get(ApiToken, token_id)
            if token is None:
                raise IdentityError(f"No token {token_id}")
            if token.revoked_at is None:
                token.revoked_at = datetime.now(UTC)
        return token_dict(token)

    async def principal_for_token_hash(self, token_hash: str) -> Principal | None:
        """The principal a stored token stands for, or None (unknown, revoked, expired, or the owner is disabled)."""
        await self.ready()
        now = datetime.now(UTC)
        async with self._session() as session, session.begin():
            row = (
                await session.execute(
                    select(ApiToken, User)
                    .join(User, User.id == ApiToken.user_id)
                    .where(ApiToken.token_hash == token_hash)
                )
            ).one_or_none()
            if row is None:
                return None
            token, user = row
            expires = _aware(token.expires_at)
            if token.revoked_at is not None or (expires and expires <= now) or user.disabled:
                return None
            owner_role, token_role = parse_role(user.role), parse_role(token.role)
            if owner_role is None or token_role is None:
                return None
            last = _aware(token.last_used_at)
            if last is None or now - last >= LAST_USED_EVERY:
                token.last_used_at = now
                user.last_seen_at = now
        return Principal(
            subject=user.subject,
            name=user.name,
            role=lower_role(owner_role, token_role),
            via="token",
            user_id=user.id,
            token_id=token.id,
            email=user.email,
        )


_store: IdentityStore | None = None


def get_identity_store() -> IdentityStore:
    global _store
    if _store is None:
        from backend.core.pipeline_engine.run_store import default_url

        _store = IdentityStore(default_url())
    return _store


async def reset_identity_store() -> None:
    """Tests: drop the cached store so the next call reads the settings again."""
    global _store
    if _store is not None:
        await _store.close()
    _store = None
