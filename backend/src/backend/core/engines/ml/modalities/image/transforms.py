"""Pillow image operations shared by the featurize stage and the data-pipeline image steps.

Pure functions on ``PIL.Image`` objects: a square resize, a centre crop and a seeded augmentation (flip, rotation,
colour jitter). An augmentation is described by an op dict (``{"hflip", "angle", "brightness", ...}``) drawn from a
seeded generator, so the same seed and parts give the same image.
"""

from __future__ import annotations

import math
import random
from typing import Any

from PIL import Image, ImageEnhance, ImageOps

JITTER_ENHANCERS = (
    ("brightness", ImageEnhance.Brightness),
    ("contrast", ImageEnhance.Contrast),
    ("saturation", ImageEnhance.Color),
)


def seeded(*parts: Any) -> random.Random:
    """A random generator fixed by ``parts`` (e.g. row id, copy number, node id)."""
    return random.Random("\x1f".join(str(p) for p in parts))


def square_resize(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.Resampling.BILINEAR)


def center_crop(img: Image.Image, width: int, height: int) -> Image.Image:
    w, h = img.size
    width, height = min(width, w), min(height, h)
    left, top = (w - width) // 2, (h - height) // 2
    return img.crop((left, top, left + width, top + height))


def random_augment_op(
    rng: random.Random, hflip_p: float, rotation_degrees: float, jitter: dict[str, float] | None = None
) -> dict[str, Any]:
    """Draw one augmentation: a flip with probability ``hflip_p``, an angle in +-``rotation_degrees`` and a factor
    around 1 for each jitter name (``brightness``, ``contrast``, ``saturation``) within its amount."""
    op: dict[str, Any] = {
        "op": "augment",
        "hflip": rng.random() < hflip_p,
        "angle": round(rng.uniform(-rotation_degrees, rotation_degrees), 2),
    }
    op.update({name: round(1 + rng.uniform(-amount, amount), 3) for name, amount in (jitter or {}).items()})
    return op


def augment(img: Image.Image, op: dict[str, Any]) -> Image.Image:
    """Apply an op from ``random_augment_op``."""
    if op.get("hflip"):
        img = ImageOps.mirror(img)
    if op.get("angle"):
        img = img.rotate(float(op["angle"]), resample=Image.Resampling.BILINEAR)
    for name, enhancer in JITTER_ENHANCERS:
        factor = op.get(name)
        if factor is not None and not math.isclose(float(factor), 1.0):
            img = enhancer(img).enhance(float(factor))
    return img
