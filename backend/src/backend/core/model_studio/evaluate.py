"""Evaluate a model trained from a Model Studio graph on a table or an image folder.

When the dataset is the one the model was trained on (same resolved path and row count), only the held-out
validation rows are scored, using the training split's seed; otherwise every row is scored.

For classifiers the result also lists every wrong prediction (``mistakes``: sample id, image file or row, true and
predicted class, confidence), most confident first, which the evaluation step stores beside its report.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.model_studio import graph_runtime
from backend.core.model_studio.trainer import (
    TABULAR_SUFFIXES,
    GraphTrainingError,
    _image_files,
    _read_table,
    split_indices,
)

SAMPLES = 5


def _tabular(gm: graph_runtime.GraphModel, path: Path) -> tuple[np.ndarray, list[Any]]:
    frame = _read_table(path)
    features, target = list(gm.spec.get("features") or []), gm.spec.get("target") or ""
    missing = [c for c in [*features, target] if c not in frame.columns]
    if missing:
        raise GraphTrainingError(
            f"{path.name} lacks column(s) the model was trained with: {', '.join(map(str, missing[:8]))}"
        )
    x = gm.tabular_array(frame[features].to_numpy(dtype=np.float32).tolist())
    return x, frame[target].tolist()


def _images(gm: graph_runtime.GraphModel, root: Path) -> tuple[np.ndarray, list[Any], list[str]]:
    """The images, their labels and their paths relative to ``root``."""
    from PIL import Image

    items = _image_files(root)
    if not items:
        raise GraphTrainingError(f"{root} has no class folders with images")
    images = []
    for f, _ in items:
        with Image.open(f) as img:
            images.append(graph_runtime.image_array(img, gm.spec["image_size"]))
    return np.stack(images), [label for _, label in items], [f.relative_to(root).as_posix() for f, _ in items]


def _targets(gm: graph_runtime.GraphModel, labels: list[Any]) -> np.ndarray:
    if gm.task != "classification":
        try:
            return np.asarray(labels, dtype=np.float32)
        except (TypeError, ValueError) as exc:
            raise GraphTrainingError(f"Regression needs a numeric target: {exc}") from exc
    index = {c: i for i, c in enumerate(gm.classes)}
    unknown = sorted({str(v) for v in labels} - index.keys())
    if unknown:
        raise GraphTrainingError(
            f"Labels the model was not trained on: {', '.join(unknown[:8])} (it knows {', '.join(gm.classes[:8])})"
        )
    return np.asarray([index[str(v)] for v in labels], dtype=np.int64)


def _classification_metrics(logits: Any, y: Any, classes: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
    import torch

    loss = float(torch.nn.functional.cross_entropy(logits, y))
    pred = logits.argmax(dim=-1)
    n = len(classes)
    confusion = torch.zeros(n, n, dtype=torch.long)
    confusion.index_put_((y, pred), torch.ones_like(y), accumulate=True)
    per_class, f1s = {}, []
    for i, name in enumerate(classes):
        tp = int(confusion[i, i])
        predicted, actual = int(confusion[:, i].sum()), int(confusion[i].sum())
        precision = tp / predicted if predicted else 0.0
        recall = tp / actual if actual else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": actual,
        }
        if actual:
            f1s.append(f1)
    metrics = {
        "loss": round(loss, 5),
        "accuracy": round(float((pred == y).float().mean()), 4),
        "macro_f1": round(sum(f1s) / max(1, len(f1s)), 4),
    }
    return metrics, {"per_class": per_class, "confusion_matrix": {"labels": classes, "matrix": confusion.tolist()}}


def _regression_metrics(out: Any, y: Any) -> dict[str, Any]:
    pred = out.reshape(len(out), -1)[:, 0]
    err = pred - y
    mse = float((err**2).mean())
    var = float(((y - y.mean()) ** 2).mean())
    return {
        "loss": round(mse, 6),
        "mse": round(mse, 6),
        "rmse": round(mse**0.5, 6),
        "mae": round(float(err.abs().mean()), 6),
        "r2": round(1.0 - mse / var, 4) if var > 0 else 0.0,
    }


def _mistakes(logits: Any, y: Any, classes: list[str], ids: list[int], files: list[str] | None) -> list[dict[str, Any]]:
    """Wrong predictions, most confident first: what the Evaluation screen's 'hardest mistakes' lists."""
    probs = logits.softmax(dim=-1)
    confidence, pred = probs.max(dim=-1)
    wrong = (pred != y).nonzero().flatten().tolist()
    found = [
        {
            "sample_id": str(ids[i]),
            "file": files[i] if files else None,
            "true_class": classes[int(y[i])],
            "predicted_class": classes[int(pred[i])],
            "confidence": round(float(confidence[i]), 4),
        }
        for i in wrong
    ]
    return sorted(found, key=lambda m: -float(m["confidence"]))


def evaluate_graph_model(
    model_path: str,
    dataset_path: str,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    import torch

    report = report or (lambda p, m: None)
    report(5, f"Loading graph model {model_path}")
    gm = graph_runtime.load(model_path)
    path = Path(dataset_path)
    report(15, f"Reading {path.name}")
    files: list[str] | None = None
    if path.is_dir():
        x, labels, files = _images(gm, path)
    elif path.suffix.lower() in TABULAR_SUFFIXES and path.is_file():
        x, labels = _tabular(gm, path)
    else:
        raise GraphTrainingError(f"Dataset not found or not supported: {path} (CSV, Parquet, JSONL or an image folder)")

    trained = graph_runtime.training_metrics(model_path)
    split = "all"
    ids = list(range(len(x)))  # a sample's id: its row number, or its image's place in the folder listing
    if trained.get("dataset_path") == str(path.resolve()) and trained.get("dataset_rows") == len(x):
        val_idx, _ = split_indices(len(x), float(trained.get("validation_split", 0)), int(trained.get("seed", 0)))
        if len(val_idx):
            x, labels, split = x[val_idx], [labels[i] for i in val_idx], "validation"
            ids = [int(i) for i in val_idx]
            files = [files[i] for i in ids] if files else None
    y = torch.from_numpy(_targets(gm, labels))

    report(30, f"Scoring {len(x)} {'images' if gm.kind == 'image_folder' else 'rows'} ({split})")
    started = time.perf_counter()
    out = gm.forward(x)
    seconds = time.perf_counter() - started
    details: dict[str, Any] = {}
    if gm.task == "classification":
        metrics, details = _classification_metrics(out, y, gm.classes)
        details["mistakes"] = _mistakes(out, y, gm.classes, ids, files)
    else:
        metrics = _regression_metrics(out, y)
    metrics.update({"evaluated_samples": len(x), "samples_per_second": round(len(x) / max(seconds, 1e-6), 1)})

    report(90, "Collecting sample predictions")
    shown = gm.predictions(out[:SAMPLES])
    samples = [
        {"target": labels[i] if gm.task == "classification" else float(y[i]), **shown[i]} for i in range(len(shown))
    ]
    return {
        "metrics": metrics,
        **details,
        "samples": samples,
        "task": gm.task,
        "classes": gm.classes,
        "model_path": model_path,
        "dataset_path": dataset_path,
        "split": split,
        "model_format": graph_runtime.FORMAT,
        "optimization": gm.info.get("format"),
    }


def headline(result: dict[str, Any]) -> str:
    """One line for the run summary."""
    m = result["metrics"]
    where = f"{m['evaluated_samples']} {result['split']} samples"
    if result["task"] == "classification":
        return f"accuracy {m['accuracy']}, macro F1 {m['macro_f1']} on {where}"
    return f"R² {m['r2']}, RMSE {m['rmse']} on {where}"
