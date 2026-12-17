"""Stage building blocks: preprocessing, tokenizer, training, optimization, serving context, wiring."""

import json

import pytest

from backend.common.enums import NodeType
from backend.common.job_models import FinetuningJob, PreprocessingJob, TrainingJob
from backend.core.lm.corpus import load_texts
from backend.core.lm.preprocess import PreprocessOptions, chunk_words, clean_text, preprocess
from backend.core.pipeline_engine.artifact_resolver import ArtifactResolutionError, resolve_job_inputs
from backend.core.pipeline_engine.models import Pipeline, PipelineEdge, PipelineNode

TOPIC_SENTENCES = [
    "Volcanoes form where magma from the mantle reaches the surface of the Earth.",
    "Basaltic eruptions produce fluid lava flows that can travel many kilometres.",
    "Explosive eruptions eject ash and pumice high into the atmosphere.",
    "Stratovolcanoes are built from alternating layers of lava and tephra.",
    "Shield volcanoes have gentle slopes formed by low-viscosity lava.",
    "Volcanic gases include water vapour, carbon dioxide and sulfur dioxide.",
]


@pytest.fixture
def raw_corpus(tmp_path):
    docs = []
    for i in range(12):
        body = " ".join(TOPIC_SENTENCES[(i + k) % len(TOPIC_SENTENCES)] for k in range(8))
        docs.append(
            {
                "id": f"d{i}",
                "content": f"Document {i}. {body} See https://example.org/{i} [12]",
                "metadata": {"title": f"Doc {i}", "scraper": "wikipedia"},
                "source": "wikipedia",
            }
        )
    docs.append(dict(docs[0], id="dup"))  # exact duplicate
    docs.append({"id": "short", "content": "Too short."})  # filtered
    path = tmp_path / "raw.json"
    path.write_text(json.dumps(docs))
    return path


def test_clean_text_keeps_case_and_punctuation_but_drops_urls_and_citations():
    out = clean_text("Mount  Etna erupted[3] in 2021!  See https://x.org now.", PreprocessOptions())
    assert out == "Mount Etna erupted in 2021! See now."


def test_chunk_words_overlaps_and_covers_text():
    text = " ".join(f"w{i}" for i in range(100))
    chunks = chunk_words(text, 40, 10)
    assert [len(c.split()) for c in chunks][:2] == [40, 40]
    assert chunks[1].split()[0] == "w30"
    assert chunks[-1].split()[-1] == "w99"


def test_preprocess_dedupes_filters_and_splits(raw_corpus, tmp_path):
    out = preprocess(
        str(raw_corpus),
        tmp_path / "processed",
        PreprocessOptions(chunk_size_words=30, validation_split=0.2, dedup_threshold=0.95),
    )
    s = out["stats"]
    assert s["input_documents"] == 14
    assert s["too_short"] == 1 and s["exact_duplicates"] == 1
    assert s["train_chunks"] > 0 and s["validation_chunks"] > 0
    train = load_texts(out["output_path"], split="train")
    assert all("https://" not in t and "[12]" not in t for t in train)


def test_tokenizer_trains_and_loads_with_autotokenizer(raw_corpus, tmp_path):
    from transformers import AutoTokenizer

    from backend.core.lm.tokenizer import train_tokenizer

    data = preprocess(str(raw_corpus), tmp_path / "p", PreprocessOptions())["output_path"]
    for kind in ("bpe", "wordpiece", "unigram"):
        out = train_tokenizer(data, tmp_path / f"tok_{kind}", kind, vocab_size=300, min_frequency=1)
        tok = AutoTokenizer.from_pretrained(out["output_path"])
        ids = tok("Volcanoes erupt")["input_ids"]
        assert ids and out["stats"]["vocab_size"] > 50


def test_scratch_training_quantization_and_serving_context(raw_corpus, tmp_path):
    from backend.core.lm.evaluate import evaluate_language_model
    from backend.core.lm.optimize import optimize_model
    from backend.core.lm.serving import build_context
    from backend.core.lm.tokenizer import train_tokenizer
    from backend.core.lm.trainer import LMTrainingParams, RunHooks, train_language_model

    data = preprocess(str(raw_corpus), tmp_path / "p", PreprocessOptions(chunk_size_words=40))["output_path"]
    tok = train_tokenizer(data, tmp_path / "tok", "bpe", vocab_size=400, min_frequency=1)["output_path"]
    messages = []
    stopped_after = {"n": 0}

    def control():
        stopped_after["n"] += 1
        return "stopped" if stopped_after["n"] > 6 else None

    result = train_language_model(
        LMTrainingParams(
            dataset_path=data,
            output_dir=str(tmp_path / "model"),
            init="scratch",
            tokenizer_path=tok,
            n_layer=1,
            n_embd=32,
            n_head=2,
            max_steps=50,
            batch_size=2,
            max_length=32,
            learning_rate=1e-3,
            num_epochs=50,
        ),
        RunHooks(report=lambda p, m, x: messages.append(m), control=control),
    )
    assert result["stopped_early"] is True and result["metrics"]["steps"] < 50
    assert (tmp_path / "model" / "config.json").exists()
    assert any("Step" in m for m in messages)

    ev = evaluate_language_model(result["model_path"], data, max_length=32, max_batches=2)
    assert ev["metrics"]["perplexity"] > 1

    opt = optimize_model(result["model_path"], tmp_path / "q", "quantization")
    assert opt["format"] == "torch_module"
    assert evaluate_language_model(opt["model_path"], data, max_length=32, max_batches=1)["metrics"]["loss"] > 0

    ctx = build_context(opt["model_path"], tmp_path / "ctx")
    dockerfile = (ctx / "Dockerfile").read_text()
    assert "download.pytorch.org/whl/cpu" in dockerfile and "COPY model /app/model" in dockerfile
    assert (ctx / "model" / "model.pt").exists() and (ctx / "server.py").exists()


def _chain(*specs):
    p = Pipeline(name="wiring")
    for node_id, node_type, job in specs:
        p.add_node(PipelineNode(id=node_id, name=node_id, type=node_type, job=job))
    for (a, *_), (b, *_) in zip(specs, specs[1:]):
        p.add_edge(PipelineEdge(source=a, target=b))
    return p


def test_inputs_wire_from_nearest_upstream_outputs_and_refs():
    prep, train, ft = PreprocessingJob(), TrainingJob(), FinetuningJob()
    p = _chain(
        ("collect", NodeType.DATA_INGESTION, None),
        ("prep", NodeType.DATA_PROCESSING, prep),
        ("tok", NodeType.TOKENIZATION, None),
        ("train", NodeType.MODEL_TRAINING, train),
        ("ft", NodeType.MODEL_FINETUNING, ft),
    )
    p.nodes["collect"].metadata["output"] = {"output_path": "/raw.json"}
    assert resolve_job_inputs(prep, p, "prep") == {"config.input_path": "/raw.json"}

    p.nodes["prep"].metadata["output"] = {"output_path": "/processed"}
    p.nodes["tok"].metadata["output"] = {"output_path": "/tok"}
    assert resolve_job_inputs(train, p, "train") == {
        "dataset_config.dataset_path": "/processed",
        "config.tokenizer_path": "/tok",
    }

    p.nodes["train"].metadata["output"] = {"model_path": "/model"}
    ft.dataset_config.dataset_path = "@stage:collect:raw_data"  # explicit ref wins over nearest
    wired = resolve_job_inputs(ft, p, "ft")
    assert wired == {"base_model_config.model_path": "/model", "dataset_config.dataset_path": "/raw.json"}


def test_missing_required_input_has_a_clear_error():
    train = TrainingJob()
    p = _chain(("train", NodeType.MODEL_TRAINING, train))
    with pytest.raises(ArtifactResolutionError, match="connect a step that produces data"):
        resolve_job_inputs(train, p, "train")


def test_literal_paths_are_kept():
    prep = PreprocessingJob()
    prep.config.input_path = "/my/data.jsonl"
    p = _chain(("prep", NodeType.DATA_PROCESSING, prep))
    assert resolve_job_inputs(prep, p, "prep") == {}
    assert prep.config.input_path == "/my/data.jsonl"


def test_stopped_lm_run_keeps_a_checkpoint_and_resumes(raw_corpus, tmp_path):
    from backend.core.lm.tokenizer import train_tokenizer
    from backend.core.lm.trainer import LMTrainingParams, RunHooks, latest_checkpoint, train_language_model

    data = preprocess(str(raw_corpus), tmp_path / "p", PreprocessOptions(chunk_size_words=40))["output_path"]
    tok = train_tokenizer(data, tmp_path / "tok", "bpe", vocab_size=400, min_frequency=1)["output_path"]

    def params(out, **extra):
        return LMTrainingParams(
            dataset_path=data, output_dir=str(tmp_path / out), init="scratch", tokenizer_path=tok,
            n_layer=1, n_embd=32, n_head=2, max_steps=12, batch_size=2, max_length=32, learning_rate=1e-3,
            num_epochs=50, optimizer="sgd", scheduler="cosine", mixed_precision="fp16", **extra,
        )

    calls = {"n": 0}

    def control():
        calls["n"] += 1
        return "stopped" if calls["n"] > 5 else None

    first = train_language_model(params("a"), RunHooks(control=control))
    assert first["stopped_early"] is True
    checkpoint = latest_checkpoint(tmp_path / "a")
    assert checkpoint is not None and first["checkpoint"] == str(checkpoint)
    assert first["precision_note"]  # fp16 on CPU falls back to fp32 and says so

    second = train_language_model(params("b", resume_from=str(tmp_path / "a")))
    assert second["resumed_from"] == str(checkpoint)
    assert second["stopped_early"] is False and second["metrics"]["steps"] == 12

    with pytest.raises(ValueError, match="No checkpoint"):
        train_language_model(params("c", resume_from=str(tmp_path / "p")))
