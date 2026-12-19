"""Runs the demo areas once, in dependency order; a second run finds the project and changes nothing."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from backend.controllers.recipe_controller import RecipeController
from backend.core.config import settings
from backend.core.labeling.service import LabelingService
from backend.core.labeling.store import get_labeling_store
from backend.dependencies.data import get_background_jobs, get_dataset_store
from backend.seed import data, project, studio, training
from backend.seed.context import SeedContext

logger = logging.getLogger(__name__)


@dataclass
class SeedReport:
    """What a run did: ``already_seeded`` when the demo project was there, else the records made per kind."""

    project_id: str
    already_seeded: bool
    created: dict[str, int] = field(default_factory=dict)


async def seed_demo() -> SeedReport:
    """Create the demo project and fill its areas. Safe to repeat."""
    from backend.api.routes.model_studio import get_model_studio_controller

    identity = project.identity_store()
    user_id = await project.demo_user(identity)
    found = await project.existing_project(identity, user_id)
    if found is not None:
        logger.info("Demo data already present in project %s", found["id"])
        return SeedReport(project_id=str(found["id"]), already_seeded=True)
    datasets = get_dataset_store()
    ctx: SeedContext = await project.create_project(identity, datasets, get_model_studio_controller().store, user_id)
    ctx.count("projects")
    ctx.count("datasets")
    ctx.count("pipelines")
    try:
        training.seed_recipe(ctx, RecipeController())
        await training.seed_sweep(ctx)
        await data.seed_labeling(ctx, LabelingService(get_labeling_store(), datasets, get_background_jobs()))
        await data.seed_connection(ctx)
        await studio.seed_automation(ctx)
    except Exception:
        # A half-made demo would make the next run think it is complete: remove the project so a rerun starts over.
        logger.exception("Seeding failed; removing the half-made demo project %s", ctx.project_id)
        await identity.delete_project(ctx.project_id)
        raise
    logger.info("Demo data created in project %s under %s: %s", ctx.project_id, settings.RUNTIME_PATH, ctx.created)
    return SeedReport(project_id=ctx.project_id, already_seeded=False, created=ctx.created)
