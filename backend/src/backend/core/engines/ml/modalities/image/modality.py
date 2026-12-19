"""The image modality, as registered in `backend.core.engines.ml.modalities.MODALITIES`."""

from __future__ import annotations

from backend.core.engines.ml.modalities import Modality

from .data import accepts, load_dataset

IMAGE = Modality(name="image", label="Image", accepts=accepts, load_dataset=load_dataset)
