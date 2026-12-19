"""Metrics shared by every task that predicts a class or a number, on torch tensors (any modality)."""

from __future__ import annotations

from typing import Any


def classification_metrics(logits: Any, y: Any, classes: list[str]) -> tuple[dict[str, Any], dict[str, Any]]:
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


def regression_metrics(out: Any, y: Any) -> dict[str, Any]:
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


def mistakes(logits: Any, y: Any, classes: list[str], ids: list[int], files: list[str] | None) -> list[dict[str, Any]]:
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
