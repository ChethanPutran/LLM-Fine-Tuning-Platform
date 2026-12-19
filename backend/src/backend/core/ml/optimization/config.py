
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class OptimizationConfig(BaseModel):
    """Model optimization configuration model"""
    optimization_type: str = Field(default="quantization", description="Type of optimization (quantization, pruning, distillation)")
    additional_params: Dict[str, Any] = Field(default_factory=dict, description="Additional parameters for model optimization")
    metrics: Dict[str, Any] = Field(default_factory=dict)
    original_size: Optional[int] = Field(default=None)
    optimized_size: Optional[int] = Field(default=None)
    compression_ratio: Optional[float] = Field(default=None)
    input_model_path: str = Field(default="")
    target_sparsity: float = Field(default=0.5, ge=0, le=0.95, description="Fraction of weights to prune (pruning)")
    dataset_path: str = Field(default="", description="Optional data to compare perplexity before/after")
    output_model_path: Optional[str] = Field(default=None)
