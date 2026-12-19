"""The image modality, as registered in `backend.core.engines.ml.modalities.MODALITIES`."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from backend.core.engines.ml.modalities import Modality
from backend.core.engines.ml.modalities.featurize_config import FeaturizeConfig

from .data import accepts, load_dataset
from .featurize import resize_images


def featurize(
    dataset_path: str,
    output_dir: Path,
    config: FeaturizeConfig,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """The featurize stage for an image folder: uniform square images, optionally augmented (see `featurize.py`)."""
    result = resize_images(
        dataset_path,
        output_dir,
        image_size=config.image_size,
        grayscale=config.grayscale,
        augment_copies=config.augment_copies,
        flip=config.flip,
        rotate_degrees=config.rotate_degrees,
        seed=config.seed,
        report=report,
    )
    st = result["stats"]
    extra = f" with {st['augment_copies']} augmented copies each" if st["augment_copies"] else ""
    result["summary"] = (
        f"{st['images']} images in {st['classes']} classes at {st['image_size'][1]} x {st['image_size'][2]}{extra}"
    )
    return result


IMAGE = Modality(name="image", label="Image", accepts=accepts, load_dataset=load_dataset, featurize=featurize)
