"""The projects home's templates (GET /projects/templates) point at real pages and builder stages."""

from __future__ import annotations

from backend.core.pipeline_engine.stage_catalog import stage_catalog
from backend.core.project_templates import PROJECT_TEMPLATES


def test_templates_have_unique_ids_and_open_an_app_page() -> None:
    assert len({t.id for t in PROJECT_TEMPLATES}) == len(PROJECT_TEMPLATES)
    assert all(t.path.startswith(("/dashboard", "/datasets", "/studio")) for t in PROJECT_TEMPLATES)


def test_builder_prefills_name_catalog_stages() -> None:
    stages = {s["id"] for s in stage_catalog()}
    prefills = [t.prefill.stage for t in PROJECT_TEMPLATES if t.prefill]
    assert prefills and set(prefills) <= stages
