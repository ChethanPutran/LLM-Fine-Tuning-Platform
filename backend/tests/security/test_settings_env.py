"""ISS-0022: the API can no longer change the server's environment, and the env listing hides URL credentials."""

from __future__ import annotations

from backend.api.routes.settings import router
from backend.controllers.settings_controller import mask_url_credentials


def test_env_can_only_be_read() -> None:
    methods = {m for r in router.routes if getattr(r, "path", "").endswith("/env") for m in r.methods}
    assert methods == {"GET"}


def test_url_credentials_are_masked() -> None:
    assert mask_url_credentials("redis://:s3cret@redis:6379/0") == "redis://***@redis:6379/0"
    assert mask_url_credentials("postgresql://app:pw@db/llm") == "postgresql://***@db/llm"
    assert mask_url_credentials("redis://localhost:6379/0") == "redis://localhost:6379/0"
    assert mask_url_credentials("/app/var/data") == "/app/var/data"
