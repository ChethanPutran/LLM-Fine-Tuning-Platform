"""Model Graph steps: request → job → orchestrator."""

import logging
from typing import Any

from backend.common.enums import NodeType
from backend.common.job_models import JobFactory
from backend.controllers.base_controller import BaseController
from backend.core.engines.model_studio.config import ModelGraphStageConfig

logger = logging.getLogger(__name__)


class ModelGraphController(BaseController):
    """A saved Model Studio graph pinned at one revision."""
    JOB_TYPE = "model_graph"

    async def add_job(
        self,
        *,
        config: ModelGraphStageConfig | None = None,
        user_id: str | None = None,
        tags: list[str] | None = None,
        auto_execute: bool = True,
        **kwargs: Any,
    ) -> dict[str, Any]:
        config = config or ModelGraphStageConfig()
        job = JobFactory.create_model_graph_job(model_graph_config=config, **kwargs)
        metadata = JobFactory.create_job_metadata(
            name="Model graph",
            node_type=NodeType.MODEL_GRAPH,
            job=job,
            description=f"Pinning {config.model_graph or 'a model graph'}",
            config={},
            tags=tags or [],
        )
        result: dict[str, Any] = await self.register(job, metadata, auto_execute=auto_execute)
        return result
