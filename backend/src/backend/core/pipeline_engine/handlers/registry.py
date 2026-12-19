# backend/core/pipeline_engine/handlers/registry.py
"""
Single place that maps pipeline node types to stage handlers.

Used by the in-process orchestrator and by remote shared-memory pipeline
workers, so both execute a node with exactly the same handler.
"""

from typing import Any

from backend.common.enums import NodeType
from backend.core.pipeline_engine.handlers.base_handler import BaseHandler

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


def build_node_handlers() -> dict[str, BaseHandler[Any]]:
    """Create one handler instance per pipeline node type."""
    from backend.core.pipeline_engine.handlers.batch_inference_handler import BatchInferenceHandler
    from backend.core.pipeline_engine.handlers.data_collection_handler import DataCollectionHandler
    from backend.core.pipeline_engine.handlers.data_pipeline_handler import DataPipelineHandler
    from backend.core.pipeline_engine.handlers.deployment_handler import DeploymentHandler
    from backend.core.pipeline_engine.handlers.evaluation_handler import EvaluationHandler
    from backend.core.pipeline_engine.handlers.finetuning_handler import FinetuningHandler
    from backend.core.pipeline_engine.handlers.model_graph_handler import ModelGraphHandler
    from backend.core.pipeline_engine.handlers.optimization_handler import OptimizationHandler
    from backend.core.pipeline_engine.handlers.preprocessing_handler import PreprocessingHandler
    from backend.core.pipeline_engine.handlers.tokenization_handler import TokenizationHandler
    from backend.core.pipeline_engine.handlers.training_handler import TrainingHandler

    return {
        NodeType.DATA_INGESTION.value: DataCollectionHandler(),
        NodeType.DATA_PROCESSING.value: PreprocessingHandler(),
        NodeType.MODEL_TRAINING.value: TrainingHandler(),
        NodeType.MODEL_FINETUNING.value: FinetuningHandler(),
        NodeType.MODEL_EVALUATION.value: EvaluationHandler(),
        NodeType.OPTIMIZATION.value: OptimizationHandler(),
        NodeType.MODEL_DEPLOYMENT.value: DeploymentHandler(),
        NodeType.TOKENIZATION.value: TokenizationHandler(),
        NodeType.BATCH_INFERENCE.value: BatchInferenceHandler(),
        NodeType.MODEL_GRAPH.value: ModelGraphHandler(),
        NodeType.DATA_PIPELINE.value: DataPipelineHandler(),
    }
