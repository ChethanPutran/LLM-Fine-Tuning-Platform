"""GET /settings/catalog: the effective configuration, read-only, with no secret values (ISS-0060)."""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.routes import settings as settings_routes
from backend.core.platform.config import settings
from backend.core.platform.settings_catalog import settings_catalog
from backend.core.tenancy.identity.store import Principal


def _fields(sections: list) -> dict:
    return {f.key: f for s in sections for g in s.groups for f in g.fields}


def test_catalog_reports_effective_values_and_hides_secrets() -> None:
    cfg = settings.model_copy(
        update={
            "PIPELINE_WORKERS": 7,
            "REDIS_URL": "redis://:hunter2@redis:6379/0",
            "S3_SECRET_ACCESS_KEY": "very-secret-key",
            "DEPLOY_RUNNER_TOKEN": "",
        }
    )
    sections = settings_catalog(cfg)
    fields = _fields(sections)
    assert len({s.id for s in sections}) == len(sections)
    assert all(hasattr(cfg, key) for key in fields)  # every entry is a real setting
    assert fields["PIPELINE_WORKERS"].value == 7
    assert fields["REDIS_URL"].value == "redis://***@redis:6379/0"
    assert fields["S3_SECRET_ACCESS_KEY"].value is True and fields["DEPLOY_RUNNER_TOKEN"].value is False
    assert fields["RUNTIME_PATH"].value == str(cfg.RUNTIME_PATH)
    dumped = json.dumps([s.model_dump() for s in sections])
    assert "hunter2" not in dumped and "very-secret-key" not in dumped


def test_catalog_needs_the_admin_role() -> None:
    app = FastAPI()
    app.include_router(settings_routes.router, prefix="/api/v1")
    viewer = Principal(subject="v", name="viewer", role="viewer", via="token")
    app.dependency_overrides[settings_routes.auth.current_principal] = lambda: viewer
    with TestClient(app) as client:
        assert client.get("/api/v1/settings/catalog").status_code == 403
    app.dependency_overrides[settings_routes.auth.current_principal] = lambda: Principal(
        subject="a", name="admin", role="admin", via="token"
    )
    with TestClient(app) as client:
        body = client.get("/api/v1/settings/catalog").json()
    assert body[0]["id"] == "general" and body[0]["groups"][0]["fields"][0]["key"] == "APP_NAME"
