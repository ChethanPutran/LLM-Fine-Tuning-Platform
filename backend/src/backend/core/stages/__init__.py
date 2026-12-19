"""Stage handlers: the adapters between a pipeline node and the engines (core/ml, data_collection, model_studio, ...).

One module per stage. The engine loads `build_node_handlers` by name (`engine/handlers/registry.py`); a stage
module may import the engine and any engine-layer package, which is why they live here and not inside those packages.
"""

from typing import Any

from backend.common.enums import NodeType
from backend.core.engine.handlers.base_handler import BaseHandler


def build_node_handlers() -> dict[str, BaseHandler[Any]]:
    """Create one handler instance per pipeline node type."""
    from backend.core.stages.batch_inference import BatchInferenceHandler
    from backend.core.stages.data_collection import DataCollectionHandler
    from backend.core.stages.data_pipeline import DataPipelineHandler
    from backend.core.stages.deployment import DeploymentHandler
    from backend.core.stages.evaluation import EvaluationHandler
    from backend.core.stages.featurize import FeaturizeHandler
    from backend.core.stages.finetuning import FinetuningHandler
    from backend.core.stages.model_graph import ModelGraphHandler
    from backend.core.stages.optimization import OptimizationHandler
    from backend.core.stages.preprocessing import PreprocessingHandler
    from backend.core.stages.tokenization import TokenizationHandler
    from backend.core.stages.training import TrainingHandler

    return {
        NodeType.DATA_INGESTION.value: DataCollectionHandler(),
        NodeType.DATA_PROCESSING.value: PreprocessingHandler(),
        NodeType.MODEL_TRAINING.value: TrainingHandler(),
        NodeType.MODEL_FINETUNING.value: FinetuningHandler(),
        NodeType.MODEL_EVALUATION.value: EvaluationHandler(),
        NodeType.OPTIMIZATION.value: OptimizationHandler(),
        NodeType.MODEL_DEPLOYMENT.value: DeploymentHandler(),
        NodeType.TOKENIZATION.value: TokenizationHandler(),
        NodeType.FEATURIZE.value: FeaturizeHandler(),
        NodeType.BATCH_INFERENCE.value: BatchInferenceHandler(),
        NodeType.MODEL_GRAPH.value: ModelGraphHandler(),
        NodeType.DATA_PIPELINE.value: DataPipelineHandler(),
    }
