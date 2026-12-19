"""How a person is shown next to what they did: id, name and avatar initials (ActorRef)."""

from __future__ import annotations

from typing import Any

from backend.core.tenancy.identity.store import Principal


def initials(name: str) -> str:
    """'AK' for 'Asha K', 'CH' for 'Chethan' (first two letters of a single name)."""
    words = [w for w in name.replace(".", " ").split() if w]
    if not words:
        return "?"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[-1][0]).upper()


def actor_ref(user_id: str | None, name: str | None) -> dict[str, Any] | None:
    """An ActorRef, or None when nobody known acted (authentication off, a system event)."""
    if not user_id:
        return None
    shown = name or user_id
    return {"user_id": user_id, "name": shown, "initials": initials(shown)}


def actor_of(principal: Principal) -> dict[str, Any] | None:
    return actor_ref(principal.user_id, principal.name)
