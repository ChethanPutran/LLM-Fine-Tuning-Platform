"""The text modality, as registered in `backend.core.engines.ml.modalities.MODALITIES`."""

from __future__ import annotations

from typing import Any

from backend.core.engines.ml.modalities import Modality

from .evaluate import evaluate_language_model, load_model_any
from .models import latency_ms, swap_conv1d


def _evaluate(model_path: str, dataset_path: str, max_batches: int = 10) -> dict[str, Any]:
    return evaluate_language_model(model_path, dataset_path, max_batches=max_batches)


TEXT = Modality(
    name="text",
    label="Text",
    load_model=load_model_any,
    probe_latency_ms=latency_ms,
    prepare_for_quantization=swap_conv1d,
    evaluate=_evaluate,
    comparison_metric="perplexity",
)
