"""Per-user preferences (D22 §3.5 ``user_preferences``): the onboarding dismissal (ISS-0130) and other per-user flags,
keyed by the caller's subject so they follow the user across browsers."""

from backend.core.tenancy.preferences.store import PreferenceStore, get_preference_store, reset_preference_store

__all__ = ["PreferenceStore", "get_preference_store", "reset_preference_store"]
