"""Preprocessing jobs: request → job → orchestrator."""

import logging
import os
from typing import Any

from backend.common.enums import NodeType
from backend.common.job_models import JobFactory
from backend.config.config_provider import PreprocessingConfig
from backend.controllers.base_controller import BaseController
from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator
from backend.utils.artifact_refs import is_artifact_ref

logger = logging.getLogger(__name__)


class PreprocessingController(BaseController):
    """Controller for preprocessing operations"""
    JOB_TYPE = "data_processing"

    def __init__(self, orchestrator: PipelineOrchestrator) -> None:
        super().__init__(orchestrator)
    
    async def add_job(
        self,
        *,
        config: PreprocessingConfig,
        user_id: str | None = None,
        tags: list[str] | None = None,
        auto_execute: bool = True,
        **kwargs: Any
    ) -> dict[str, Any]:
        """
        Start a preprocessing job
        
        Args:
            input_path: Path to input data
            config: Preprocessing configuration
            output_path: Optional output path
            user_id: User ID
            tags: Optional tags for categorization
        
        Returns:
            Job information
        """
        # Validate input path — unless it's an artifact reference, in which
        # case resolution happens later at execution time.
        # An empty input is filled from the upstream step when the pipeline runs.
        if config.input_path and not is_artifact_ref(config.input_path):
            if not os.path.exists(config.input_path):
                raise ValueError(f"Input path not found: {config.input_path}")

        try:
            job = JobFactory.create_preprocessing_job(
                preprocessing_config=config,
                **kwargs
            )
            metadata = JobFactory.create_job_metadata(
                name="Preprocessing job",
                node_type=NodeType.DATA_PROCESSING,
                job=job,
                description=f"Preprocessing data from {config.input_path}",
                config=config.dict(),
                tags=tags or []
            )
            return await self.register(
                job, metadata,
                message="Preprocessing job created successfully",
                auto_execute=auto_execute,
            )
        except Exception as e:
            logger.error(f"Failed to start preprocessing job: {e}")
            raise
    
  