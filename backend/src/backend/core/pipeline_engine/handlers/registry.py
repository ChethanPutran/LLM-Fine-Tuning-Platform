# backend/core/pipeline_engine/handlers/registry.py
"""
Single place that maps pipeline node types to stage handlers.

Used by the in-process orchestrator and by remote shared-memory pipeline
workers, so both execute a node with exactly the same handler.

The engine does not import the stages: it loads the handler factory by name (STAGE_HANDLER_FACTORY), so the
engine depends on the contract `() -> {node type: BaseHandler}` and `core/stages` depends on the engine, never the
reverse (docs/architecture/module-boundaries.md). Tests and embedders can replace it with `set_handler_factory`.
"""

import importlib
from collections.abc import Callable
from typing import Any

from backend.common.enums import NodeType
from backend.core.pipeline_engine.handlers.base_handler import BaseHandler

STAGE_HANDLER_FACTORY = "backend.core.stages:build_node_handlers"
_factory: Callable[[], dict[str, BaseHandler[Any]]] | None = None

# Job-type names used by the in-process AsyncExecutor workers.
JOB_TYPE_TO_NODE_TYPE: dict[str, str] = {
    "data_collection": NodeType.DATA_INGESTION.value,
    "data_processing": NodeType.DATA_PROCESSING.value,
    "training": NodeType.MODEL_TRAINING.value,
    "finetuning": NodeType.MODEL_FINETUNING.value,
    "evaluation": NodeType.MODEL_EVALUATION.value,
    "optimization": NodeType.OPTIMIZATION.value,
    "deployment": NodeType.MODEL_DEPLOYMENT.value,
    "tokenization": NodeType.TOKENIZATION.value,
    "batch_inference": NodeType.BATCH_INFERENCE.value,
    "model_graph": NodeType.MODEL_GRAPH.value,
    "data_pipeline": NodeType.DATA_PIPELINE.value,
}


def set_handler_factory(factory: Callable[[], dict[str, BaseHandler[Any]]] | None) -> None:
    """Use `factory` instead of the stages package (None restores the default)."""
    global _factory
    _factory = factory


def build_node_handlers() -> dict[str, BaseHandler[Any]]:
    """Create one handler instance per pipeline node type."""
    if _factory is not None:
        return _factory()
    module_name, _, attribute = STAGE_HANDLER_FACTORY.partition(":")
    factory: Callable[[], dict[str, BaseHandler[Any]]] = getattr(importlib.import_module(module_name), attribute)
    return factory()
