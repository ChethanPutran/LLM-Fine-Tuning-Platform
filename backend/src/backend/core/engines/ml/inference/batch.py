"""Run a stored model over a dataset and write one JSON line per input to ``predictions.jsonl``.

    graph model, table     each row's prediction (class with top-k scores, or a value), keyed by row number
    graph model, images    each image file's prediction, keyed by its path inside the folder
    language model         a continuation of the first ``prompt_words`` words of each text (causal models only)

Pause waits and stop keeps the predictions written so far (``stopped: true`` in the summary). Plain functions: no
FastAPI or pipeline-engine imports; progress and control come through ``RunHooks``.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import Any, TextIO, cast

from backend.core.engines.ml.runtime import graph_runtime
from backend.core.engines.ml.runtime.hooks import RunHooks

logger = logging.getLogger(__name__)

PREDICTIONS_FILE = "predictions.jsonl"
TABLE_SUFFIXES = {".csv": "csv", ".tsv": "csv", ".parquet": "parquet", ".jsonl": "json", ".json": "json"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


class BatchInferenceError(ValueError):
    """Inputs the model cannot run on, explained."""


def _wait_or_stop(hooks: RunHooks) -> bool:
    """True when the user stopped the step; waits while it is paused."""
    signal = hooks.control()
    while signal == "paused":
        time.sleep(0.5)
        signal = hooks.control()
    return signal == "stopped"


def _batches(n: int, size: int) -> Iterator[tuple[int, int]]:
    for start in range(0, n, size):
        yield start, min(n, start + size)


def _read_table(path: Path) -> Any:
    import pandas as pd

    kind = TABLE_SUFFIXES.get(path.suffix.lower())
    if kind == "csv":
        return pd.read_csv(path, sep="\t" if path.suffix.lower() == ".tsv" else ",")
    if kind == "parquet":
        return pd.read_parquet(path)
    if kind == "json":
        return pd.read_json(path, lines=path.suffix.lower() == ".jsonl")
    raise BatchInferenceError(f"{path.name} is not a table (CSV, TSV, Parquet, JSON or JSONL)")


def _graph_rows(gm: graph_runtime.GraphModel, path: Path, limit: int) -> tuple[list[Any], list[dict[str, Any]]]:
    frame = _read_table(path)
    features = list(gm.spec.get("features") or [])
    missing = [f for f in features if f not in frame.columns]
    if missing:
        raise BatchInferenceError(f"The data is missing feature column(s) the model needs: {', '.join(missing[:8])}")
    if limit:
        frame = frame.head(limit)
    rows = frame[features].to_numpy().tolist()
    keys = [{"row": int(i)} for i in range(len(rows))]
    return rows, keys


def _image_files(folder: Path, limit: int) -> list[Path]:
    files = sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
    if not files:
        raise BatchInferenceError(f"No images (PNG, JPEG, BMP, GIF, WebP) under {folder}")
    return files[:limit] if limit else files


def _write(out: TextIO, keys: Sequence[dict[str, Any]], predictions: Sequence[dict[str, Any]]) -> None:
    for key, pred in zip(keys, predictions, strict=True):
        out.write(json.dumps({**key, **pred}, ensure_ascii=False) + "\n")


def _run_graph(
    model_path: Path, data: Path, out: TextIO, cfg: dict[str, Any], hooks: RunHooks
) -> tuple[int, int, bool]:
    from PIL import Image

    gm = graph_runtime.load(model_path)
    limit, size, top_k = int(cfg["max_rows"]), int(cfg["batch_size"]), int(cfg["top_k"])
    if gm.kind == "image_folder":
        if not data.is_dir():
            raise BatchInferenceError("This model takes images: point the step at a folder of images")
        files = _image_files(data, limit)
        total = len(files)
        done = 0
        for start, end in _batches(total, size):
            if _wait_or_stop(hooks):
                return done, total, True
            chunk = files[start:end]
            images = []
            for f in chunk:
                with Image.open(f) as img:
                    images.append(img.copy())
            _write(out, [{"file": str(f.relative_to(data))} for f in chunk], gm.predict_images(images, top_k))
            done = end
            hooks.report(10 + 85 * done / total, f"{done}/{total} images", {"rows": done, "rows_available": total})
        return done, total, False
    if data.is_dir():
        raise BatchInferenceError("This model takes table rows: point the step at a CSV, Parquet or JSONL file")
    rows, keys = _graph_rows(gm, data, limit)
    total = len(rows)
    done = 0
    for start, end in _batches(total, size):
        if _wait_or_stop(hooks):
            return done, total, True
        try:
            preds = gm.predict_rows(rows[start:end], top_k)
        except graph_runtime.GraphInputError as exc:
            raise BatchInferenceError(f"Rows {start}-{end - 1}: {exc}") from exc
        _write(out, keys[start:end], preds)
        done = end
        hooks.report(10 + 85 * done / total, f"{done}/{total} rows", {"rows": done, "rows_available": total})
    return done, total, False


def _run_language_model(
    model_path: Path, data: Path, out: TextIO, cfg: dict[str, Any], hooks: RunHooks
) -> tuple[int, int, bool]:
    import torch

    from backend.core.engines.ml.modalities.text.corpus import load_texts
    from backend.core.engines.ml.modalities.text.evaluate import load_model_any
    from backend.core.engines.ml.runtime.records import resolve_split

    model, tok, _ = load_model_any(str(model_path))
    if "MaskedLM" in type(model).__name__:
        raise BatchInferenceError("This is a masked language model; batch generation needs a causal model")
    split = "test" if resolve_split(data, "test") else None
    texts = load_texts(data, split=split, field=cfg.get("text_field") or None)
    if cfg["max_rows"]:
        texts = texts[: int(cfg["max_rows"])]
    if not texts:
        raise BatchInferenceError(f"No texts found in {data}")
    tok.padding_side = "left"  # generation continues from the right edge of each prompt
    # generate comes from GenerationMixin, which PreTrainedModel does not declare
    generate = cast(Callable[..., torch.Tensor], model.generate)
    sample = float(cfg["temperature"]) > 0
    total, done = len(texts), 0
    for start, end in _batches(total, int(cfg["batch_size"])):
        if _wait_or_stop(hooks):
            return done, total, True
        prompts = [" ".join(t.split()[: int(cfg["prompt_words"])]) for t in texts[start:end]]
        enc = tok(prompts, return_tensors="pt", padding=True)
        with torch.no_grad():
            gen = generate(
                **enc,
                max_new_tokens=int(cfg["max_new_tokens"]),
                do_sample=sample,
                **({"temperature": float(cfg["temperature"]), "top_p": 0.9} if sample else {}),
                pad_token_id=tok.pad_token_id,
            )
        width = enc["input_ids"].shape[1]
        completions = [cast(str, tok.decode(g[width:], skip_special_tokens=True)).strip() for g in gen]
        _write(
            out,
            [{"row": i} for i in range(start, end)],
            [{"prompt": p, "completion": c} for p, c in zip(prompts, completions, strict=True)],
        )
        done = end
        hooks.report(10 + 85 * done / total, f"{done}/{total} prompts", {"rows": done, "rows_available": total})
    return done, total, False


def run_batch_inference(
    model_path: str, dataset_path: str, output_dir: Path, cfg: dict[str, Any], hooks: RunHooks | None = None
) -> dict[str, Any]:
    """Predict for every input (up to ``max_rows``); returns a summary with ``output_path``."""
    hooks = hooks or RunHooks()
    model, data = Path(model_path), Path(dataset_path)
    if not model.is_dir():
        raise BatchInferenceError(f"Model folder not found: {model_path}")
    if not data.exists():
        raise BatchInferenceError(f"Dataset not found: {dataset_path}")
    graph = graph_runtime.is_graph_model(model)
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / PREDICTIONS_FILE
    hooks.report(5, f"Loading {'graph' if graph else 'language'} model", {})
    started = time.time()
    with out_file.open("w", encoding="utf-8") as out:
        runner = _run_graph if graph else _run_language_model
        done, total, stopped = runner(model, data, out, cfg, hooks)
    seconds = round(time.time() - started, 2)
    summary = {
        "output_path": str(out_file),
        "predictions_path": str(out_file),
        "model_path": str(model),
        "dataset_path": str(data),
        "model_kind": "graph" if graph else "language_model",
        "rows": done,
        "rows_available": total,
        "stopped": stopped,
        "seconds": seconds,
        "rows_per_second": round(done / seconds, 2) if seconds else None,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    hooks.report(100, f"Wrote {done} predictions" + (" (stopped)" if stopped else ""), {"rows": done})
    return summary
