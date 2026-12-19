"""Typed jobs for steps that arrive as plain settings (ISS-0191)."""

import pytest

from backend.controllers.pipeline_controller import PipelineController
from backend.core.pipeline_engine.job_builder import BUILDERS, build_job


@pytest.mark.parametrize("stage", sorted(BUILDERS))
def test_every_stage_builds_a_job_from_empty_settings(stage):
    job = build_job(stage, {})
    assert job is not None


def test_training_settings_are_split_like_the_frontend_does():
    job = build_job("training", {"model_type": "graph", "model_name": "m", "dataset_path": "/d", "num_epochs": 2})
    assert job.train_model_config.model_type == "graph"
    assert job.dataset_config.dataset_path == "/d"


def test_unknown_stage_has_no_job():
    assert build_job("custom_node", {"a": 1}) is None


def test_invalid_settings_name_the_step():
    with pytest.raises(ValueError, match="Step 'train' has invalid settings"):
        build_job("training", {"num_epochs": "many"}, "train")


def test_node_without_job_id_gets_a_typed_job():
    controller = PipelineController.__new__(PipelineController)
    job = controller._job_from_node({"type": "model_graph", "config": {}})
    assert job is not None and job.config.allow_warnings is True
    assert controller._job_from_node({"type": "custom_node"}) is None
