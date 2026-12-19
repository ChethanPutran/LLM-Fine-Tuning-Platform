"""The `model_graph` stage and artifact kind: pin a saved graph revision and train exactly that revision."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from backend.common.enums import NodeType
from backend.common.job_models import ModelGraphJob, TrainingJob
from backend.core.engines.ml.runtime import graph_runtime
from backend.core.engines.model_studio.config import ModelGraphStageConfig
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.pin import parse_graph_ref, pin_model_graph
from backend.core.engines.model_studio.store import GraphNotFoundError, ModelGraphStore
from backend.core.engines.model_studio.templates import get_template
from backend.core.engines.runs.models import Pipeline, PipelineEdge, PipelineNode
from backend.core.pipeline.engine.artifact_resolver import resolve_job_inputs
from backend.core.pipeline.engine.stage_catalog import stage_catalog

FEATURES = 16


def _package(out_features: int) -> ModelPackage:
    template = get_template("mlp_regressor")
    assert template is not None
    data: dict[str, Any] = copy.deepcopy(template["package"])
    head = next(n for n in data["definitions"]["Model"]["nodes"] if n["id"] == "head")
    head["params"]["out_features"] = out_features
    return ModelPackage.model_validate(data)


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModelGraphStore:
    from backend.core.platform.config import settings

    monkeypatch.setattr(settings, "MODEL_STORAGE_PATH", tmp_path / "models")
    monkeypatch.setattr(settings, "DATA_STORAGE_PATH", tmp_path / "data")
    monkeypatch.setattr(settings, "RUNTIME_PATH", tmp_path)
    return ModelGraphStore(tmp_path / "models" / "graphs")


def test_pinning_uses_the_latest_revision_or_the_one_asked_for(store: ModelGraphStore) -> None:
    first = store.create(_package(2))
    second = store.save(first["id"], _package(3))
    assert second["new_revision"]

    latest = pin_model_graph(ModelGraphStageConfig(model_graph=first["id"]), store)
    assert latest["revision"] == second["revision"]
    assert latest["model_graph"] == f"{first['id']}@{second['revision']}"
    assert latest["parameters"] > 0 and latest["warnings"] == 0

    old = pin_model_graph(ModelGraphStageConfig(model_graph=first["id"], graph_revision=first["revision"]), store)
    assert old["revision"] == first["revision"] and old["parameters"] < latest["parameters"]
    assert parse_graph_ref(old["model_graph"]) == (first["id"], first["revision"])


def test_pinning_refuses_missing_and_invalid_graphs(store: ModelGraphStore) -> None:
    with pytest.raises(ValueError, match="Choose a saved Model Studio graph"):
        pin_model_graph(ModelGraphStageConfig(), store)
    with pytest.raises(GraphNotFoundError):
        pin_model_graph(ModelGraphStageConfig(model_graph="mg_000000000000"), store)

    broken = _package(2)
    model = broken.definitions["Model"]
    model.edges = model.edges[:-1]  # the graph output loses its source
    saved = store.create(broken)
    with pytest.raises(ValueError, match="validation error"):
        pin_model_graph(ModelGraphStageConfig(model_graph=saved["id"]), store)


@pytest.mark.asyncio
async def test_a_model_graph_step_feeds_training_the_pinned_revision(store: ModelGraphStore, tmp_path: Path) -> None:
    from backend.core.features.stages.model_graph import ModelGraphHandler
    from backend.core.features.stages.training import TrainingHandler

    saved = store.create(_package(2))
    rng = np.random.default_rng(0)
    x = rng.normal(size=(120, FEATURES)).astype(np.float32)
    frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(FEATURES)])
    frame["label"] = np.where(x[:, 0] > 0, "yes", "no")
    data = tmp_path / "data" / "train.csv"
    data.parent.mkdir(parents=True)
    frame.to_csv(data, index=False)

    pin = ModelGraphJob()
    pin.config.model_graph = saved["id"]
    train = TrainingJob()
    train.train_model_config.model_type = "graph"
    train.config.num_epochs = 1
    train.dataset_config.dataset_path = str(data)

    p = Pipeline(name="graph-to-training")
    p.add_node(PipelineNode(id="pin", name="pin", type=NodeType.MODEL_GRAPH, job=pin))
    p.add_node(PipelineNode(id="train", name="train", type=NodeType.MODEL_TRAINING, job=train))
    p.add_edge(PipelineEdge(source="pin", target="train"))

    pinned = await ModelGraphHandler().execute(pin)
    assert pin.config.results["revision"] == saved["revision"] and "parameters" in pinned["summary"]
    p.nodes["pin"].metadata["output"] = pinned

    store.save(saved["id"], _package(5))  # the design changes after the step pinned it
    assert resolve_job_inputs(train, p, "train") == {"config.graph_artifact": pinned["model_graph"]}

    result = await TrainingHandler().execute(train)
    assert train.config.model_graph == saved["id"] and train.config.graph_revision == saved["revision"]
    trained = graph_runtime.load(result["model_path"])
    assert trained.parameters() == pinned["parameters"]


def test_the_catalog_offers_the_stage_and_the_training_artifact_field() -> None:
    stages = {s["id"]: s for s in stage_catalog()}
    assert stages["model_graph"]["produces"][0]["kind"] == "model_graph"
    training = {f["key"]: f for f in stages["training"]["fields"]}
    assert training["graph_artifact"]["accept"] == ["model_graph"]
    assert not training["model_graph"].get("required")
