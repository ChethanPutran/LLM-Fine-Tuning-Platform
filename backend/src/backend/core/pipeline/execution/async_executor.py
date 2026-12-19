"""Facade over the job queue and the pool of execution workers."""

import asyncio
import logging
from collections.abc import Callable
from typing import Any
from uuid import UUID

from backend.common.enums import JobPriority, JobStatus, JobType, NodeType
from backend.common.job_models import BaseJob
from backend.core.engines.runs.models import PipelineNode

from .job_queue import JobQueue
from .ports import EventEmitter
from .resource_manager import ResourceManager
from .worker import Worker

logger = logging.getLogger(__name__)


class AsyncExecutor:
    """
    Async job execution wrapper with worker pool management
    Implements the Facade pattern for the execution layer
    """
    
    def __init__(
        self, pipeline_executor: EventEmitter, resource_manager: ResourceManager, num_workers: int = 4
    ) -> None:
        self.pipeline_executor = pipeline_executor
        self.job_queue = JobQueue()
        self.resource_manager = resource_manager
        self.workers: list[Worker] = []
        self._worker_tasks: list[asyncio.Task[None]] = []
        # Handlers by job type, kept so that workers added by resize() get them too.
        self._handlers: dict[str, Callable[..., Any]] = {}
        self._is_started = False
        
        # Create workers
        for i in range(num_workers):
            worker = Worker(f"worker-{i}", pipeline_executor, self.job_queue, self.resource_manager)

            self.workers.append(worker)

    def register_handler(self, job_type: str, handler: Callable[..., Any]) -> None:
        """Register the handler of a job type on every worker, present and future."""
        self._handlers[job_type] = handler
        for worker in self.workers:
            worker.register_handler(job_type, handler)

    async def resize(self, num_workers: int) -> None:
        """Grow or shrink the pool to ``num_workers`` (PIPELINE_WORKERS changed from the Settings screen).

        A removed worker finishes its current job first (``Worker.stop``, graceful)."""
        if num_workers < 1:
            raise ValueError(f"The worker pool needs at least one worker, not {num_workers}")
        while len(self.workers) < num_workers:
            worker = Worker(f"worker-{len(self.workers)}", self.pipeline_executor, self.job_queue, self.resource_manager)
            for job_type, handler in self._handlers.items():
                worker.register_handler(job_type, handler)
            self.workers.append(worker)
            if self._is_started:
                await worker.start()
        while len(self.workers) > num_workers:
            await self.workers.pop().stop()
        logger.info("Worker pool resized to %d", num_workers)

    async def start(self) -> None:
        """Start all workers"""
        self._is_started = True
        for worker in self.workers:
            await worker.start()
    
    async def stop(self) -> None:
        """Stop all workers"""
        self._is_started = False
        for worker in self.workers:
            await worker.stop()
    
    async def submit_job(
        self,
        node: PipelineNode,
        pipeline_id: UUID,
        execution_id: UUID,
        priority: JobPriority = JobPriority.NORMAL
    ) -> UUID:
        """Submit a job for execution"""
        
        # Map node type to job type
        job_type = self._map_node_type_to_job_type(node.type)
        
        job = BaseJob(
            priority=priority,
            job_type=job_type,
            pipeline_id=pipeline_id,
            node_id=node.id,
            execution_id=execution_id,
            metadata={
                "node_config": node.config.parameters,
                "resource_requirements": node.config.resources
            },
            max_retries=node.config.retry_policy.get("max_retries", 3)
        )
        
        # Add to queue
        await self.job_queue.enqueue(job)
        
        return job.job_id
    
    def _map_node_type_to_job_type(self, node_type: NodeType) -> JobType:
        """Map pipeline node type to job type"""
        mapping = {
            "data_ingestion": JobType.DATA_PROCESSING,
            "data_processing": JobType.DATA_PROCESSING,
            "model_training": JobType.TRAINING,
            "model_evaluation": JobType.EVALUATION,
            "model_deployment": JobType.DEPLOYMENT,
            "batch_inference": JobType.BATCH_INFERENCE,
            "model_graph": JobType.MODEL_GRAPH,
        }
        return mapping.get(node_type.value, JobType.DATA_PROCESSING)
    
    async def cancel_job(self, job_id: UUID) -> bool:
        """Cancel a pending or queued job"""
        return await self.job_queue.cancel_job(job_id)
    
    async def get_queue_status(self) -> dict[str, Any]:
        """Get current queue status"""
        return {
            "queue_size": await self.job_queue.get_queue_size(),
            "resources": await self.resource_manager.get_resource_utilization(),
            "jobs_by_status": {
                status.value: len([j for j in await self.job_queue.list_jobs(status)])
                for status in JobStatus
            }
        }
