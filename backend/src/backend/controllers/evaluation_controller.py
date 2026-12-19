"""Evaluation jobs: request → job → orchestrator."""

import logging
from typing import Any

from backend.common.enums import NodeType
from backend.common.job_models import JobFactory
from backend.controllers.base_controller import BaseController
from backend.core.engines.ml.evaluation.config import EvaluationConfig

logger = logging.getLogger(__name__)


class EvaluationController(BaseController):
    """Model evaluation jobs (perplexity, token accuracy, sample generations)."""
    JOB_TYPE = "evaluation"

    async def add_job(
        self,
        *,
        config: EvaluationConfig,
        user_id: str | None = None,
        tags: list[str] | None = None,
        auto_execute: bool = True,
        **kwargs: Any,
    ) -> dict[str, Any]:
        job = JobFactory.create_evaluation_job(evaluation_config=config, **kwargs)
        metadata = JobFactory.create_job_metadata(
            name="Evaluation",
            node_type=NodeType.MODEL_EVALUATION,
            job=job,
            description=f"Evaluating {config.model_path or 'upstream model'}",
            config={},
            tags=tags or [],
        )
        return await self.register(job, metadata, auto_execute=auto_execute)
