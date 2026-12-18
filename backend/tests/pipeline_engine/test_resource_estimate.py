"""ISS-0005: a step's memory reservation follows its model and batch, not only a fixed figure per stage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.common.enums import NodeType
from backend.common.job_models import EvaluationJob, FinetuningJob, TrainingJob
from backend.core.pipeline_engine.models import NodeConfig, PipelineNode
from backend.core.pipeline_engine.resource_estimate import (
    estimate_memory,
    lm_parameters,
)
from backend.core.pipeline_engine.scheduler import (
    DEFAULT_MEMORY_GB,
    ESTIMATE_KEY,
    node_requirements,
)

GPT2_SMALL = {
    "n_layer": 12,
    "n_embd": 768,
    "vocab_size": 50257,
    "n_positions": 1024,
    "architectures": ["GPT2LMHeadModel"],
}


def _model_dir(tmp_path: Path, config: dict[str, object], weights_mb: int = 0) -> Path:
    path = tmp_path / "model"
    path.mkdir()
    (path / "config.json").write_text(json.dumps(config))
    if weights_mb:
        (path / "model.safetensors").write_bytes(b"\0" * weights_mb * 1024 * 1024)
    return path


def _node(node_type: NodeType, job: object = None, resources: dict[str, object] | None = None) -> PipelineNode:
    config = NodeConfig(resources=resources if resources is not None else {"cpu": 1})
    return PipelineNode(id="n", name="step", type=node_type, job=job, config=config)


def test_gpt2_parameter_count_is_close_to_the_real_one() -> None:
    assert lm_parameters(12, 768, 50257) == pytest.approx(124_439_808, rel=0.01)


def test_full_training_of_a_local_model_reserves_weights_optimizer_and_activations(
    tmp_path: Path,
) -> None:
    job = TrainingJob()
    job.train_model_config.model_path = str(_model_dir(tmp_path, GPT2_SMALL))
    job.config.batch_size, job.config.max_length = 8, 128
    found = estimate_memory(_node(NodeType.MODEL_TRAINING, job))
    assert found is not None
    assert 3.0 < found.memory_gb < 4.5  # 2 GB of fp32 AdamW state, ~1 GB of activations, runtime
    assert "124.4M parameters" in found.basis and "batch 8 x 128 tokens" in found.basis

    job.config.batch_size = 32
    assert estimate_memory(_node(NodeType.MODEL_TRAINING, job)).memory_gb > found.memory_gb + 2


def test_lora_needs_less_than_full_fine_tuning(tmp_path: Path) -> None:
    model = str(_model_dir(tmp_path, GPT2_SMALL))
    job = FinetuningJob()
    job.base_model_config.model_path = model
    lora = estimate_memory(_node(NodeType.MODEL_FINETUNING, job))
    job.config.strategy_type = "full"
    full = estimate_memory(_node(NodeType.MODEL_FINETUNING, job))
    assert lora is not None and full is not None and full.memory_gb > lora.memory_gb + 1


def test_scratch_model_is_estimated_from_its_layer_sizes() -> None:
    job = TrainingJob()
    job.config.init, job.config.n_layer, job.config.n_embd = "scratch", 24, 1024
    found = estimate_memory(_node(NodeType.MODEL_TRAINING, job))
    assert found is not None and found.memory_gb > 5 and "24 layers x 1024 hidden" in found.basis


def test_evaluation_follows_the_weights_on_disk(tmp_path: Path) -> None:
    job = EvaluationJob()
    job.config.model_path = str(_model_dir(tmp_path, GPT2_SMALL, weights_mb=600))
    found = estimate_memory(_node(NodeType.MODEL_EVALUATION, job))
    assert found is not None and 2.0 < found.memory_gb < 2.4


def test_scheduler_uses_the_estimate_but_never_less_than_the_default_and_an_explicit_value_wins(
    tmp_path: Path,
) -> None:
    job = TrainingJob()
    job.train_model_config.model_path = str(_model_dir(tmp_path, GPT2_SMALL))
    node = _node(NodeType.MODEL_TRAINING, job)
    _, memory = node_requirements(node)
    assert memory == node.metadata[ESTIMATE_KEY]["memory_gb"] > DEFAULT_MEMORY_GB["model_training"]

    unknown = _node(NodeType.MODEL_FINETUNING, FinetuningJob())  # a hub name or an upstream model: not known yet
    assert node_requirements(unknown)[1] == DEFAULT_MEMORY_GB["model_finetuning"]

    pinned = _node(NodeType.MODEL_TRAINING, job, resources={"cpu": 2, "memory_gb": 1})
    assert node_requirements(pinned) == (2.0, 1.0)


def test_a_model_wired_from_an_upstream_step_is_estimated_at_admission(tmp_path: Path) -> None:
    from backend.core.pipeline_engine.models import Pipeline, PipelineEdge

    trained = _model_dir(tmp_path, GPT2_SMALL, weights_mb=600)
    train = PipelineNode(
        id="train", name="train", type=NodeType.MODEL_TRAINING, config=NodeConfig(resources={"cpu": 1})
    )
    train.metadata["output"] = {"model_path": str(trained)}  # the upstream step has finished
    evaluate = PipelineNode(
        id="eval",
        name="eval",
        type=NodeType.MODEL_EVALUATION,
        job=EvaluationJob(),
        config=NodeConfig(resources={"cpu": 1}),
    )
    pipeline = Pipeline(name="p")
    pipeline.add_node(train)
    pipeline.add_node(evaluate)
    pipeline.add_edge(PipelineEdge(source="train", target="eval"))

    _, memory = node_requirements(evaluate, pipeline)
    assert 2.0 < memory < 2.4 and "weights" in evaluate.metadata[ESTIMATE_KEY]["basis"]
    alone = _node(NodeType.MODEL_EVALUATION, EvaluationJob())  # without the pipeline: the stage default
    assert node_requirements(alone)[1] == DEFAULT_MEMORY_GB["model_evaluation"]
