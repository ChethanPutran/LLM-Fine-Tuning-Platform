"""Train a Model Studio graph on tabular data or an image folder (d13 generic supervised program, slice 1).

Plain module: no FastAPI, pipeline-engine or Redis imports. Progress and pause/stop go through ``RunHooks``.

Data:

- **Tabular** (``.csv``, ``.parquet``, ``.jsonl``): numeric feature columns, one target column (``target_column`` or the
  last column). Features are standardised with statistics from the training split.
- **Image folder**: ``root/<class>/<image>``; images are resized to the graph input's ``[C, H, W]`` and scaled to
  ``[0, 1]``. Always classification.

The graph must have one input and one output. Classification uses cross-entropy (output ``[B, classes]``),
regression uses MSE (output ``[B]`` or ``[B, 1]``). The output folder is self-contained: ``model.py`` (generated),
``graph.json`` (the trained revision), ``weights.safetensors`` (best validation epoch), ``spec.json`` (how to turn raw
inputs into tensors and outputs into labels) and ``metrics.json``.
"""

from __future__ import annotations

import json
import logging
import math
import random
import time
import types
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.ml.runtime import graph_runtime
from backend.core.ml.runtime.hooks import RunHooks
from backend.core.model_studio.codegen import generate
from backend.core.model_studio.mgir import ModelPackage, content_hash
from backend.core.model_studio.shapes import INTEGRAL
from backend.core.model_studio.validator import GRAPH_IN, Analysis, analyze

logger = logging.getLogger(__name__)

OBJECTIVE_SUBMODEL = "objective"  # package.submodels key of an optional loss graph (inputs: prediction, target)
OBJECTIVE_INPUTS = 2
TABULAR_SUFFIXES = {".csv", ".parquet", ".jsonl", ".json"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
MAX_AUTO_CLASSES = 20  # an integer target with at most this many values is treated as classes
MIN_ROWS = 4
CLASSES_IN_MESSAGES = 6  # class names quoted in an error message


class GraphTrainingError(ValueError):
    """The graph and the data do not fit together, or the data cannot be read."""


@dataclass
class GraphTrainingParams:
    package: dict[str, Any]
    dataset_path: str
    output_dir: str
    task: str = "auto"  # auto | classification | regression
    target_column: str = ""
    optimizer: str = "adamw"  # adamw | sgd (adafactor is LM-only)
    learning_rate: float = 1e-3
    weight_decay: float = 0.01
    batch_size: int = 32
    num_epochs: int = 10
    max_steps: int = 0  # 0 = epochs decide
    scheduler: str = "cosine"  # cosine | linear | constant
    grad_clip: float = 1.0
    early_stopping_patience: int = 3
    validation_split: float = 0.2
    seed: int = 42
    device: str = "auto"
    resume_from: str = ""  # a checkpoint.pt (or its folder) left by a stopped run


CHECKPOINT_FILE = "checkpoint.pt"


@dataclass
class DataSpec:
    """How raw inputs become tensors and outputs become predictions (saved as spec.json)."""

    kind: str  # tabular | image_folder
    task: str  # classification | regression
    input_name: str
    output_name: str
    classes: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    target: str = ""
    mean: list[float] = field(default_factory=list)
    std: list[float] = field(default_factory=list)
    image_size: list[int] = field(default_factory=list)  # [C, H, W]


# ------------------------------------------------------------------------------------------------------------------
# Data loading
# ------------------------------------------------------------------------------------------------------------------


def _read_table(path: Path) -> Any:
    import pandas as pd

    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix in (".jsonl", ".json"):
        return pd.read_json(path, lines=path.suffix == ".jsonl")
    return pd.read_csv(path)


def _load_tabular(path: Path, target: str, task: str) -> tuple[np.ndarray, np.ndarray, DataSpec]:
    import pandas as pd

    frame = _read_table(path)
    if len(frame) < MIN_ROWS:
        raise GraphTrainingError(f"{path.name} has {len(frame)} rows; at least {MIN_ROWS} are needed")
    target = target or str(frame.columns[-1])
    if target not in frame.columns:
        raise GraphTrainingError(
            f"Target column '{target}' is not in {path.name} (columns: {', '.join(frame.columns)})"
        )
    features = frame.drop(columns=[target])
    non_numeric = [c for c in features.columns if not pd.api.types.is_numeric_dtype(features[c])]
    if non_numeric:
        raise GraphTrainingError(
            f"Feature columns must be numeric; encode or drop: {', '.join(map(str, non_numeric[:8]))}"
        )
    y_raw = frame[target]
    if task == "auto":
        is_class = not pd.api.types.is_numeric_dtype(y_raw) or (
            pd.api.types.is_integer_dtype(y_raw) and y_raw.nunique() <= MAX_AUTO_CLASSES
        )
        task = "classification" if is_class else "regression"
    spec = DataSpec(
        kind="tabular",
        task=task,
        input_name="",
        output_name="",
        target=target,
        features=[str(c) for c in features.columns],
    )
    x = features.to_numpy(dtype=np.float32)
    if np.isnan(x).any():
        raise GraphTrainingError("The feature columns contain missing values; fill or drop them first")
    if task == "classification":
        classes = sorted(y_raw.astype(str).unique().tolist())
        index = {c: i for i, c in enumerate(classes)}
        y = y_raw.astype(str).map(index).to_numpy(dtype=np.int64)
        spec.classes = classes
    else:
        if not pd.api.types.is_numeric_dtype(y_raw):
            raise GraphTrainingError(f"Regression needs a numeric target; '{target}' is {y_raw.dtype}")
        y = y_raw.to_numpy(dtype=np.float32)
    return x, y, spec


def _image_files(root: Path) -> list[tuple[Path, str]]:
    items = []
    for class_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        for f in sorted(class_dir.rglob("*")):
            if f.suffix.lower() in IMAGE_SUFFIXES:
                items.append((f, class_dir.name))
    return items


def _load_images(root: Path, size: tuple[int, int, int]) -> tuple[np.ndarray, np.ndarray, DataSpec]:
    from PIL import Image

    channels, height, width = size
    if channels not in (1, 3):
        raise GraphTrainingError(f"Image graphs need 1 or 3 input channels, the graph input has {channels}")
    items = _image_files(root)
    classes = sorted({c for _, c in items})
    if len(classes) < 2:  # noqa: PLR2004 (classification needs two classes)
        raise GraphTrainingError(f"{root} needs at least two class folders with images (found {len(classes)})")
    index = {c: i for i, c in enumerate(classes)}
    x = np.empty((len(items), channels, height, width), dtype=np.float32)
    for i, (f, _) in enumerate(items):
        with Image.open(f) as img:
            x[i] = graph_runtime.image_array(img, size)
    y = np.array([index[c] for _, c in items], dtype=np.int64)
    spec = DataSpec(
        kind="image_folder",
        task="classification",
        input_name="",
        output_name="",
        classes=classes,
        image_size=[channels, height, width],
    )
    return x, y, spec


def load_dataset(
    path: Path, target: str, task: str, in_shape: list[int | None]
) -> tuple[np.ndarray, np.ndarray, DataSpec]:
    """Read a table or an image folder (images sized to ``in_shape`` ``[B, C, H, W]``)."""
    if path.is_dir():
        if len(in_shape) != 4 or any(d is None for d in in_shape[1:]):  # noqa: PLR2004 ([B, C, H, W])
            raise GraphTrainingError(f"An image folder needs a graph input of [B, C, H, W]; it is {in_shape}")
        return _load_images(path, (int(in_shape[1]), int(in_shape[2]), int(in_shape[3])))  # type: ignore[arg-type]
    if path.suffix.lower() in TABULAR_SUFFIXES and path.exists():
        return _load_tabular(path, target, task)
    raise GraphTrainingError(f"Dataset not found or not supported: {path} (CSV, Parquet, JSONL or an image folder)")


def split_indices(n: int, validation_split: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """(validation, train) row indices; evaluation repeats this to score the held-out rows."""
    order = np.random.RandomState(seed).permutation(n)
    n_val = max(1, int(n * validation_split)) if validation_split > 0 else 0
    return order[:n_val], order[n_val:]


# ------------------------------------------------------------------------------------------------------------------
# Graph / data compatibility
# ------------------------------------------------------------------------------------------------------------------


def _check_graph(a: Analysis) -> tuple[str, str, list[int | None], list[int | None]]:
    if a.errors or a.definition is None:
        raise GraphTrainingError(f"The graph has {len(a.errors)} error(s); open it in Model Studio and fix them first")
    if len(a.definition.inputs) != 1 or len(a.definition.outputs) != 1:
        raise GraphTrainingError("Training needs a graph with exactly one input and one output")
    inp, out = a.definition.inputs[0].name, a.definition.outputs[0].name
    in_type = a.types[(GRAPH_IN, inp)]
    if in_type.dtype not in ("float32", "float64", "float16", "bfloat16"):
        raise GraphTrainingError(f"Graph input '{inp}' is {in_type.dtype}; this trainer feeds float32 features")
    src = a.output_sources[out]
    out_type = a.types[src.key]
    return inp, out, [a.env.concrete(d) for d in in_type.shape], [a.env.concrete(d) for d in out_type.shape]


def _check_fit(spec: DataSpec, in_shape: list[int | None], out_shape: list[int | None], n_features: int) -> None:
    if spec.kind == "tabular":
        if len(in_shape) != 2 or in_shape[1] != n_features:  # noqa: PLR2004 ([B, F])
            raise GraphTrainingError(
                f"The data has {n_features} feature columns, so the graph input must be [B, {n_features}]; "
                f"it is {in_shape}. Set the input shape in Model Studio."
            )
    if spec.task == "classification":
        n = len(spec.classes)
        if not out_shape or out_shape[-1] != n or len(out_shape) != 2:  # noqa: PLR2004 ([B, classes])
            raise GraphTrainingError(
                f"The data has {n} classes ({', '.join(spec.classes[:CLASSES_IN_MESSAGES])}"
                f"{'…' if n > CLASSES_IN_MESSAGES else ''}), so the graph "
                f"output must be [B, {n}]; it is {out_shape}. Set the last layer's output size to {n}."
            )
    elif out_shape not in ([out_shape[0]], [out_shape[0], 1]):
        raise GraphTrainingError(f"Regression needs a graph output of [B] or [B, 1]; it is {out_shape}")


# ------------------------------------------------------------------------------------------------------------------
# Training
# ------------------------------------------------------------------------------------------------------------------


def build_module(a: Analysis) -> tuple[Any, str]:
    source = generate(a)["files"]["model.py"]
    module = types.ModuleType("mgir_trained")
    exec(compile(source, "<mgir:model.py>", "exec"), module.__dict__)  # platform-generated code
    return module, source


@dataclass
class Objective:
    name: str
    source: str
    target_rank: int
    metrics: tuple[str, ...] = ()  # names of outputs after the loss, logged as metrics


def _load_objective(package: ModelPackage, task: str) -> Objective | None:
    """The package's objective graph, checked against the task; None means the default loss."""
    sub = package.submodels.get(OBJECTIVE_SUBMODEL)
    if sub is None:
        return None
    a = analyze(package, definition=sub.definition)
    if a.errors or a.definition is None:
        first = a.errors[0].message if a.errors else "it is missing"
        raise GraphTrainingError(f"The objective graph '{sub.definition}' has errors: {first}")
    d = a.definition
    if len(d.inputs) != OBJECTIVE_INPUTS or not d.outputs:
        raise GraphTrainingError(
            "An objective graph needs two inputs (prediction, target) and outputs: the loss first, then any metrics"
        )
    if a.types[a.output_sources[d.outputs[0].name].key].rank != 0:
        raise GraphTrainingError("The objective must output a scalar: set the loss reduction to mean or sum")
    for extra in d.outputs[1:]:
        if a.types[a.output_sources[extra.name].key].rank != 0:
            raise GraphTrainingError(f"Objective output '{extra.name}' is logged as a metric, so it must be a scalar")
    target = a.types[(GRAPH_IN, d.inputs[1].name)]
    classification = task == "classification"
    if (target.dtype in INTEGRAL) != classification:
        wanted = "int64 class indices" if classification else "float32 values"
        raise GraphTrainingError(
            f"The objective's target input is {target.dtype}, but {task} data gives {wanted}; change its type"
        )
    source = generate(a, factory="build_objective")["files"]["model.py"]
    return Objective(sub.definition, source, target.rank, tuple(o.name for o in d.outputs[1:]))


def _metrics(task: str, logits: Any, targets: Any) -> dict[str, float]:
    import torch

    if task == "classification":
        return {"accuracy": float((logits.argmax(dim=-1) == targets).float().mean())}
    pred = logits.reshape(-1)
    err = pred - targets
    mse = float((err**2).mean())
    var = float(((targets - targets.mean()) ** 2).mean())
    return {
        "mse": mse,
        "mae": float(err.abs().mean()),
        "r2": 1.0 - mse / var if var > 0 else 0.0,
        "rmse": math.sqrt(mse) if mse >= 0 else float(torch.nan),
    }


def train_graph(params: GraphTrainingParams, hooks: RunHooks | None = None) -> dict[str, Any]:
    """Train the graph; returns paths, metrics and history. Honours pause and stop through ``hooks.control``."""
    import torch
    from safetensors.torch import save_file

    hooks = hooks or RunHooks()
    started = time.time()
    random.seed(params.seed)
    np.random.seed(params.seed)
    torch.manual_seed(params.seed)

    package = ModelPackage.model_validate(params.package)
    analysis = analyze(package)
    inp, out, in_shape, out_shape = _check_graph(analysis)

    data_path = Path(params.dataset_path)
    hooks.report(2, f"Reading {data_path.name}", {})
    x, y, spec = load_dataset(data_path, params.target_column, params.task, in_shape)
    if params.task != "auto" and spec.task != params.task:
        raise GraphTrainingError(f"Task is '{params.task}' but this dataset only supports '{spec.task}'")
    spec.input_name, spec.output_name = inp, out
    _check_fit(spec, in_shape, out_shape, x.shape[1] if x.ndim == 2 else 0)  # noqa: PLR2004

    # split
    val_idx, train_idx = split_indices(len(x), params.validation_split, params.seed)
    n_val = len(val_idx)
    if spec.kind == "tabular":
        mean = x[train_idx].mean(axis=0)
        std = x[train_idx].std(axis=0)
        std[std == 0] = 1.0
        x = (x - mean) / std
        spec.mean, spec.std = mean.tolist(), std.tolist()

    device = torch.device("cuda" if params.device != "cpu" and torch.cuda.is_available() else "cpu")
    module, source = build_module(analysis)
    model = module.build_model().to(device)
    n_params = sum(p.numel() for p in model.parameters())
    xt, yt = torch.from_numpy(x), torch.from_numpy(y)
    train_set = torch.utils.data.TensorDataset(xt[train_idx], yt[train_idx])
    loader = torch.utils.data.DataLoader(
        train_set,
        batch_size=params.batch_size,
        shuffle=True,
        generator=torch.Generator().manual_seed(params.seed),
    )
    steps_per_epoch = max(1, len(loader))
    total_steps = steps_per_epoch * params.num_epochs
    if params.max_steps:
        total_steps = min(total_steps, params.max_steps)

    if params.optimizer not in ("adamw", "sgd"):
        raise GraphTrainingError(f"Optimizer {params.optimizer!r} is not supported for graph models; use adamw or sgd")
    if params.scheduler not in ("cosine", "linear", "constant"):
        raise GraphTrainingError(f"Unknown scheduler {params.scheduler!r}; use cosine, linear or constant")
    optimizer: torch.optim.Optimizer
    if params.optimizer == "sgd":
        optimizer = torch.optim.SGD(
            model.parameters(), lr=params.learning_rate, momentum=0.9, weight_decay=params.weight_decay
        )
    else:
        optimizer = torch.optim.AdamW(model.parameters(), lr=params.learning_rate, weight_decay=params.weight_decay)
    scheduler: Any = None
    if params.scheduler == "cosine":
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=total_steps)
    elif params.scheduler == "linear":
        scheduler = torch.optim.lr_scheduler.LambdaLR(
            optimizer, lambda s: max(0.0, 1.0 - s / max(1, total_steps))
        )
    loss_fn = torch.nn.CrossEntropyLoss() if spec.task == "classification" else torch.nn.MSELoss()
    objective = _load_objective(package, spec.task)
    objective_fn: Any = None
    if objective is not None:
        objective_module = types.ModuleType("mgir_objective")
        exec(compile(objective.source, "<mgir:objective.py>", "exec"), objective_module.__dict__)  # generated code
        objective_fn = objective_module.build_objective().to(device)

    def objective_outputs(logits: Any, target: Any) -> tuple[Any, dict[str, Any]]:
        """The loss and, for an objective graph with more outputs, its metrics (d09 §9)."""
        if objective is not None:
            t = target if spec.task == "classification" else target.float()
            if t.dim() < objective.target_rank:
                t = t.unsqueeze(-1)
            out = objective_fn(logits, t)
            if not objective.metrics:
                return out, {}
            return out[0], dict(zip(objective.metrics, out[1:], strict=True))
        if spec.task == "regression":
            return loss_fn(logits.reshape(-1), target.float()), {}
        return loss_fn(logits, target), {}

    def compute_loss(logits: Any, target: Any) -> Any:
        return objective_outputs(logits, target)[0]

    def evaluate(idx: np.ndarray) -> dict[str, float]:
        model.eval()
        outs, losses = [], []
        extra: dict[str, float] = {}
        with torch.no_grad():
            for start in range(0, len(idx), 256):
                bx = xt[idx[start : start + 256]].to(device)
                by = yt[idx[start : start + 256]].to(device)
                logits = model(bx)
                loss, metrics = objective_outputs(logits, by)
                losses.append(float(loss) * len(by))
                for name, value in metrics.items():
                    extra[name] = extra.get(name, 0.0) + float(value) * len(by)
                outs.append(logits.cpu())
        model.train()
        logits = torch.cat(outs)
        result = {"loss": sum(losses) / len(idx), **_metrics(spec.task, logits, yt[idx])}
        result.update({name: total / len(idx) for name, total in extra.items()})
        return result

    stopped = False
    paused_seconds = 0.0

    def check_control() -> bool:
        nonlocal paused_seconds
        signal = hooks.control()
        if signal == "paused":
            hooks.report(5 + 90 * step / total_steps, "Training paused", {})
            t0 = time.time()
            while signal == "paused":
                time.sleep(0.5)
                signal = hooks.control()
            paused_seconds += time.time() - t0
        return signal == "stopped"

    history: list[dict[str, Any]] = []
    best: dict[str, Any] = {"loss": math.inf, "epoch": 0, "state": None}
    since_best = 0
    step = 0
    start_epoch = 1
    early_stopped = False
    revision = content_hash(package)
    out_dir = Path(params.output_dir)
    checkpoint_path = out_dir / CHECKPOINT_FILE

    def save_checkpoint(epoch_done: int, records: list[dict[str, Any]]) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "graph_revision": revision,
                "epoch": epoch_done,
                "step": step,
                "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict() if scheduler else None,
                "best_loss": best["loss"],
                "best_epoch": best["epoch"],
                "best_state": best["state"],
                "since_best": since_best,
                "history": json.dumps(records),
            },
            checkpoint_path,
        )

    resumed_from = ""
    if params.resume_from:
        ckpt_file = Path(params.resume_from)
        if ckpt_file.is_dir():
            ckpt_file = ckpt_file / CHECKPOINT_FILE
        if not ckpt_file.is_file():
            raise GraphTrainingError(f"No checkpoint to resume from at {ckpt_file}")
        ckpt = torch.load(ckpt_file, map_location=device, weights_only=True)
        if ckpt.get("graph_revision") != revision:
            raise GraphTrainingError(
                "The checkpoint was made from a different revision of this graph; train from scratch instead"
            )
        model.load_state_dict(ckpt["model"])
        optimizer.load_state_dict(ckpt["optimizer"])
        if scheduler and ckpt.get("scheduler"):
            scheduler.load_state_dict(ckpt["scheduler"])
        step = int(ckpt["step"])
        start_epoch = int(ckpt["epoch"]) + 1
        since_best = int(ckpt["since_best"])
        history = json.loads(ckpt["history"])
        best = {"loss": float(ckpt["best_loss"]), "epoch": int(ckpt["best_epoch"]), "state": ckpt["best_state"]}
        resumed_from = str(ckpt_file)
        hooks.report(5, f"Resumed from epoch {start_epoch - 1}, step {step}", {})
    model.train()
    hooks.report(5, f"Training {n_params:,} parameters on {len(train_idx)} samples ({device.type})", {})
    for epoch in range(start_epoch, params.num_epochs + 1):
        if step >= total_steps:
            break
        running, seen, batches = 0.0, 0, 0
        for bx, by in loader:
            if check_control():
                stopped = True
                break
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            loss = compute_loss(model(bx), by)
            if not torch.isfinite(loss):
                raise GraphTrainingError(f"The loss became {float(loss)} at step {step}; lower the learning rate")
            loss.backward()
            if params.grad_clip > 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), params.grad_clip)
            optimizer.step()
            if scheduler:
                scheduler.step()
            step += 1
            batches += 1
            running += loss.item() * len(by)
            seen += len(by)
            if step % max(1, steps_per_epoch // 4) == 0:
                hooks.report(
                    5 + 90 * step / total_steps,
                    f"Epoch {epoch} step {step}/{total_steps}",
                    {"train_loss": round(running / max(seen, 1), 5), "step": step},
                )
            if step >= total_steps:
                break
        record: dict[str, Any] = {"epoch": epoch, "train_loss": running / max(seen, 1)}
        if n_val:
            val = evaluate(val_idx)
            record.update({f"val_{k}": v for k, v in val.items()})
        history.append(record)
        monitor = record.get("val_loss", record["train_loss"])
        if monitor < best["loss"]:
            best = {
                "loss": monitor,
                "epoch": epoch,
                "state": {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
            }
            since_best = 0
        else:
            since_best += 1
        hooks.report(
            5 + 90 * step / total_steps,
            _epoch_message(record),
            {"step": step, **{k: round(v, 5) if isinstance(v, float) else v for k, v in record.items()}},
        )
        if stopped:
            # An interrupted epoch counts as not done: a resume repeats it from the current weights.
            partial = batches < steps_per_epoch
            save_checkpoint(epoch - 1 if partial else epoch, history[:-1] if partial else history)
            break
        save_checkpoint(epoch, history)
        if step >= total_steps:
            break
        if params.early_stopping_patience and since_best >= params.early_stopping_patience:
            early_stopped = True
            hooks.report(
                5 + 90 * step / total_steps, f"Early stopping: no validation improvement for {since_best} epochs", {}
            )
            break

    if best["state"] is not None:
        model.load_state_dict(best["state"])
    final = evaluate(val_idx) if n_val else {"loss": history[-1]["train_loss"] if history else math.nan}
    if not stopped:
        checkpoint_path.unlink(missing_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    save_file({k: v.contiguous() for k, v in model.state_dict().items()}, str(out_dir / "weights.safetensors"))
    (out_dir / "model.py").write_text(source)
    (out_dir / "graph.json").write_text(json.dumps(package.model_dump(mode="json"), indent=2))
    (out_dir / "spec.json").write_text(json.dumps(asdict(spec), indent=2))
    if objective is not None:
        (out_dir / "objective.py").write_text(objective.source)
    metrics = {f"val_{k}": v for k, v in final.items()} if n_val else {"train_loss": final["loss"]}
    metrics["train_loss"] = history[-1]["train_loss"] if history else math.nan
    result = {
        "model_path": str(out_dir),
        "model_format": graph_runtime.FORMAT,
        "dataset_path": str(data_path.resolve()),
        "dataset_rows": len(x),
        "validation_split": params.validation_split,
        "seed": params.seed,
        "graph_revision": revision,
        "resumed_from": resumed_from,
        "checkpoint": str(checkpoint_path) if stopped and checkpoint_path.exists() else "",
        "task": spec.task,
        "objective": objective.name if objective else ("cross_entropy" if spec.task == "classification" else "mse"),
        "data_kind": spec.kind,
        "classes": spec.classes,
        "parameters": {"total": n_params},
        "metrics": {k: round(v, 6) if isinstance(v, float) else v for k, v in metrics.items()},
        "best_epoch": best["epoch"],
        "epochs": len(history),
        "steps": step,
        "history": history,
        "stopped_early": stopped,
        "early_stopped": early_stopped,
        "train_samples": len(train_idx),
        "validation_samples": int(n_val),
        "seconds": round(time.time() - started - paused_seconds, 2),
        "device": device.type,
    }
    (out_dir / "metrics.json").write_text(json.dumps(result, indent=2, default=str))
    hooks.report(100, "Training finished" + (" (stopped)" if stopped else ""), result["metrics"])
    return result


def _epoch_message(record: dict[str, Any]) -> str:
    parts = [f"epoch {record['epoch']}", f"train loss {record['train_loss']:.4f}"]
    if "val_loss" in record:
        parts.append(f"val loss {record['val_loss']:.4f}")
    if "val_accuracy" in record:
        parts.append(f"val acc {record['val_accuracy']:.3f}")
    if "val_r2" in record:
        parts.append(f"val R² {record['val_r2']:.3f}")
    return ", ".join(parts)


def load_trained(model_dir: str | Path) -> tuple[Any, dict[str, Any]]:
    """Load a trained graph model (eval mode) and its data spec from ``train_graph``'s output folder."""
    gm = graph_runtime.load(model_dir)
    return gm.model, gm.spec
