"""The time-series modality, as registered in `backend.core.ml.modalities.MODALITIES`."""

from __future__ import annotations

from backend.core.ml.modalities import Modality

from .windows import make_windows

TIMESERIES = Modality(name="timeseries", label="Time series", featurize=make_windows)
