"""Read a table into feature and target arrays."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from backend.core.engines.ml.modalities.data import MIN_ROWS, DataError, DataSpec

TABULAR_SUFFIXES = {".csv", ".parquet", ".jsonl", ".json"}
MAX_AUTO_CLASSES = 20  # an integer target with at most this many values is treated as classes


def read_table(path: Path) -> Any:
    """Parquet, JSON / JSONL, TSV by suffix (any case); anything else is read as CSV."""
    import pandas as pd

    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix in (".jsonl", ".json"):
        return pd.read_json(path, lines=suffix == ".jsonl")
    return pd.read_csv(path, sep="\t" if suffix == ".tsv" else ",")


def load_tabular(path: Path, target: str, task: str) -> tuple[np.ndarray, np.ndarray, DataSpec]:
    import pandas as pd

    frame = read_table(path)
    if len(frame) < MIN_ROWS:
        raise DataError(f"{path.name} has {len(frame)} rows; at least {MIN_ROWS} are needed")
    target = target or str(frame.columns[-1])
    if target not in frame.columns:
        raise DataError(f"Target column '{target}' is not in {path.name} (columns: {', '.join(frame.columns)})")
    features = frame.drop(columns=[target])
    non_numeric = [c for c in features.columns if not pd.api.types.is_numeric_dtype(features[c])]
    if non_numeric:
        raise DataError(f"Feature columns must be numeric; encode or drop: {', '.join(map(str, non_numeric[:8]))}")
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
        raise DataError("The feature columns contain missing values; fill or drop them first")
    if task == "classification":
        classes = sorted(y_raw.astype(str).unique().tolist())
        index = {c: i for i, c in enumerate(classes)}
        y = y_raw.astype(str).map(index).to_numpy(dtype=np.int64)
        spec.classes = classes
    else:
        if not pd.api.types.is_numeric_dtype(y_raw):
            raise DataError(f"Regression needs a numeric target; '{target}' is {y_raw.dtype}")
        y = y_raw.to_numpy(dtype=np.float32)
    return x, y, spec


def load_dataset(
    path: Path, target: str, task: str, in_shape: list[int | None]
) -> tuple[np.ndarray, np.ndarray, DataSpec]:
    return load_tabular(path, target, task)


def accepts(path: Path) -> bool:
    return path.suffix.lower() in TABULAR_SUFFIXES and path.exists()
