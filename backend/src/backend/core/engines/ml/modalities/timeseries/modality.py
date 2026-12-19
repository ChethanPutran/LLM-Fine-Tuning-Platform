"""The time-series modality, as registered in `backend.core.engines.ml.modalities.MODALITIES`."""

from __future__ import annotations

from backend.core.engines.ml.modalities import Modality

from .windows import make_windows

TIMESERIES = Modality(name="timeseries", label="Time series", featurize=make_windows)
