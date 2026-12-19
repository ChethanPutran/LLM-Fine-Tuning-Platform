"""Turn a series into supervised rows: the last ``window_size`` values of every numeric column predict the target
``horizon`` steps after the window. The output is a plain table (``<column>__t-<k>`` features and a ``target`` column),
so training reads it with the tabular reader."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.engines.ml.modalities.data import MIN_ROWS, DataError
from backend.core.engines.ml.modalities.tabular.data import read_table

OUTPUT_FILE = "windows.csv"
TARGET = "target"


def make_windows(
    dataset_path: str,
    output_dir: Path,
    *,
    target_column: str = "",
    time_column: str = "",
    window_size: int = 24,
    horizon: int = 1,
    stride: int = 1,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    import pandas as pd

    report = report or (lambda p, m: None)
    path = Path(dataset_path)
    if not path.is_file():
        raise DataError(f"Time series not found: {path} (a CSV, Parquet or JSONL file)")
    report(10, f"Reading {path.name}")
    frame = read_table(path)
    if time_column:
        if time_column not in frame.columns:
            raise DataError(
                f"Time column '{time_column}' is not in {path.name} (columns: {', '.join(map(str, frame.columns))})"
            )
        frame = frame.sort_values(time_column, kind="stable")
        frame = frame.drop(columns=[time_column])
    numeric = [str(c) for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]
    if not numeric:
        raise DataError(f"{path.name} has no numeric columns to build windows from")
    target = target_column or numeric[-1]
    if target not in numeric:
        raise DataError(
            f"Target column '{target}' is not a numeric column of {path.name} (numeric: {', '.join(numeric)})"
        )
    values = frame[numeric].to_numpy(dtype=np.float32)
    if np.isnan(values).any():
        raise DataError("The series contains missing values; fill or drop them first")
    n = len(values)
    needed = window_size + horizon + MIN_ROWS - 1
    if n < needed:
        raise DataError(
            f"{path.name} has {n} rows; a window of {window_size} and a horizon of {horizon} need at least {needed}"
        )

    report(40, "Building windows")
    starts = np.arange(0, n - window_size - horizon + 1, stride)
    windows = np.lib.stride_tricks.sliding_window_view(values, window_size, axis=0)  # [n - w + 1, columns, w]
    features = windows[starts].reshape(len(starts), -1)
    names = [f"{c}__t-{window_size - 1 - k}" for c in numeric for k in range(window_size)]
    labels = values[starts + window_size - 1 + horizon, numeric.index(target)]
    out = pd.DataFrame(features, columns=names)
    out[TARGET] = labels
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / OUTPUT_FILE
    out.to_csv(out_path, index=False)
    report(95, f"Wrote {len(out)} windows")
    return {
        "output_path": str(out_path),
        "stats": {
            "rows": len(out),
            "features": len(names),
            "window_size": window_size,
            "horizon": horizon,
            "stride": stride,
            "target_column": target,
            "columns": numeric,
        },
    }
