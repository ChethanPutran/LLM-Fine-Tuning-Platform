"""Batch inference stage: a stored model over a dataset, predictions as JSONL (TODO "Batch inference stage")."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from backend.common.enums import NodeType
from backend.common.job_models import BatchInferenceJob
from backend.core.engines.ml.inference.batch import BatchInferenceError, run_batch_inference
from backend.core.engines.ml.inference.config import BatchInferenceConfig
from backend.core.engines.ml.runtime.hooks import RunHooks
from backend.core.engines.model_studio.templates import get_template
from backend.core.engines.model_studio.trainer import GraphTrainingParams, train_graph

OPTIONS = BatchInferenceConfig().model_dump(
    include={"max_rows", "batch_size", "top_k", "prompt_words", "max_new_tokens", "temperature", "text_field"}
)


def _package(template: str, out_features: int) -> dict[str, Any]:
    found = get_template(template)
    assert found is not None
    package = copy.deepcopy(found["package"])
    head = next(n for n in package["definitions"]["Model"]["nodes"] if n["id"] == "head")
    head["params"]["out_features"] = out_features
    return package


@pytest.fixture(scope="module")
def tabular(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    root = tmp_path_factory.mktemp("tab")
    x = np.random.default_rng(0).normal(size=(120, 16)).astype(np.float32)
    frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(16)])
    frame["label"] = np.where(x[:, 0] > 0, "yes", "no")
    frame.to_csv(root / "d.csv", index=False)
    train_graph(
        GraphTrainingParams(
            package=_package("mlp_regressor", 2),
            dataset_path=str(root / "d.csv"),
            output_dir=str(root / "m"),
            num_epochs=2,
        )
    )
    return root / "m", root / "d.csv"


@pytest.fixture(scope="module")
def tiny_lm(tmp_path_factory: pytest.TempPathFactory) -> Path:
    import torch
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    from transformers import GPT2Config, GPT2LMHeadModel, PreTrainedTokenizerFast

    root = tmp_path_factory.mktemp("lm")
    tok_model = Tokenizer(models.BPE(unk_token="<unk>"))
    tok_model.pre_tokenizer = pre_tokenizers.Whitespace()
    tok_model.train_from_iterator(
        ["volcanoes erupt lava and ash"] * 20, trainers.BpeTrainer(vocab_size=60, special_tokens=["<unk>", "<eos>"])
    )
    tok = PreTrainedTokenizerFast(tokenizer_object=tok_model, unk_token="<unk>", eos_token="<eos>", pad_token="<eos>")
    torch.manual_seed(0)
    GPT2LMHeadModel(GPT2Config(vocab_size=len(tok), n_layer=1, n_embd=16, n_head=2, n_positions=128)).save_pretrained(
        root / "m"
    )
    tok.save_pretrained(root / "m")
    return root / "m"


def _lines(path: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def test_graph_model_predicts_every_table_row(tabular: tuple[Path, Path], tmp_path: Path) -> None:
    model, data = tabular
    reports: list[float] = []
    result = run_batch_inference(
        str(model),
        str(data),
        tmp_path / "out",
        {**OPTIONS, "batch_size": 50},
        RunHooks(report=lambda p, m, x: reports.append(p or 0)),
    )
    rows = _lines(result["output_path"])
    assert result["rows"] == result["rows_available"] == 120 == len(rows)
    assert [r["row"] for r in rows] == list(range(120))
    assert rows[0]["label"] in {"yes", "no"} and len(rows[0]["top"]) == 2
    assert result["stopped"] is False and reports[-1] == 100
    assert json.loads((tmp_path / "out" / "summary.json").read_text())["rows"] == 120


def test_max_rows_and_stop_keep_partial_output(tabular: tuple[Path, Path], tmp_path: Path) -> None:
    model, data = tabular
    assert run_batch_inference(str(model), str(data), tmp_path / "a", {**OPTIONS, "max_rows": 10})["rows"] == 10
    calls = {"n": 0}

    def control() -> str | None:
        calls["n"] += 1
        return "stopped" if calls["n"] > 2 else None

    result = run_batch_inference(
        str(model), str(data), tmp_path / "b", {**OPTIONS, "batch_size": 16}, RunHooks(control=control)
    )
    assert result["stopped"] is True and result["rows"] == 32 == len(_lines(result["output_path"]))


def test_missing_features_and_wrong_input_kind_are_explained(tabular: tuple[Path, Path], tmp_path: Path) -> None:
    model, data = tabular
    pd.read_csv(data).drop(columns=["f3"]).to_csv(tmp_path / "less.csv", index=False)
    with pytest.raises(BatchInferenceError, match="f3"):
        run_batch_inference(str(model), str(tmp_path / "less.csv"), tmp_path / "o", OPTIONS)
    with pytest.raises(BatchInferenceError, match="table rows"):
        run_batch_inference(str(model), str(tmp_path), tmp_path / "o", OPTIONS)


def test_image_model_predicts_each_file(tmp_path: Path) -> None:
    rng = np.random.default_rng(1)
    for name, channel in (("red", 0), ("blue", 2)):
        (tmp_path / "imgs" / name).mkdir(parents=True)
        for i in range(4):
            arr = rng.integers(0, 60, size=(16, 16, 3), dtype=np.uint8)
            arr[..., channel] = 220
            Image.fromarray(arr).save(tmp_path / "imgs" / name / f"{i}.png")
    train_graph(
        GraphTrainingParams(
            package=_package("small_resnet_cnn", 2),
            dataset_path=str(tmp_path / "imgs"),
            output_dir=str(tmp_path / "m"),
            batch_size=4,
            num_epochs=1,
        )
    )
    result = run_batch_inference(str(tmp_path / "m"), str(tmp_path / "imgs"), tmp_path / "out", OPTIONS)
    rows = _lines(result["output_path"])
    assert result["rows"] == 8 and rows[0]["file"] == "blue/0.png" and rows[0]["label"] in {"red", "blue"}


def test_language_model_continues_each_text_greedily(tiny_lm: Path, tmp_path: Path) -> None:
    texts = tmp_path / "texts.jsonl"
    texts.write_text("\n".join(json.dumps({"text": f"volcanoes erupt lava {i} and ash"}) for i in range(5)))
    opts = {**OPTIONS, "batch_size": 2, "max_new_tokens": 4, "prompt_words": 2}
    first = run_batch_inference(str(tiny_lm), str(texts), tmp_path / "a", opts)
    second = run_batch_inference(str(tiny_lm), str(texts), tmp_path / "b", opts)
    rows = _lines(first["output_path"])
    assert first["rows"] == 5 and rows[0]["prompt"] == "volcanoes erupt" and "completion" in rows[0]
    assert rows == _lines(second["output_path"])  # temperature 0 repeats exactly


@pytest.mark.asyncio
async def test_handler_wires_inputs_and_reports_a_summary(
    tabular: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from backend.core.pipeline.engine.handlers.registry import build_node_handlers
    from backend.core.platform.config import settings

    monkeypatch.setattr(settings, "DATA_STORAGE_PATH", tmp_path)
    job = BatchInferenceJob(config=BatchInferenceConfig(model_path=str(tabular[0]), dataset_path=str(tabular[1])))
    result = await build_node_handlers()[NodeType.BATCH_INFERENCE.value].execute(job)
    assert result["summary"].startswith("120 of 120 predictions")
    assert Path(result["output_path"]).is_relative_to(tmp_path / "predictions")
    assert job.config.results["rows"] == 120


def test_inputs_wire_from_upstream_and_the_catalog_lists_the_stage() -> None:
    from backend.core.pipeline.engine.artifact_resolver import INPUT_FIELDS, NODE_OUTPUTS
    from backend.core.pipeline.engine.stage_catalog import stage_catalog

    assert {f for f, _, _ in INPUT_FIELDS["batch_inference"]} == {"config.model_path", "config.dataset_path"}
    assert NODE_OUTPUTS["batch_inference"] == {"predictions": "output_path"}
    stage = next(s for s in stage_catalog() if s["id"] == "batch_inference")
    fields = {f["key"]: f for f in stage["fields"] + stage["advancedFields"]}
    assert fields["max_rows"]["default"] == 1000 and fields["batch_size"]["max"] == 1024
    assert fields["temperature"]["default"] == 0.0
