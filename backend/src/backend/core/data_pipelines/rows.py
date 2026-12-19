"""The rows a data graph passes between steps, and how an image row becomes pixels.

A row is an id, its non-media values (``fields``) and, for image data, an ``ImageRef``: the source file plus the
operations steps asked for (resize, crop, augment, normalise). Planning a step only records operations, so a preview
and a build share the same plan and pixels are decoded once, when a sample is shown or the dataset is written.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from PIL import Image, ImageEnhance, ImageOps

# ImageNet channel statistics, for the 'imagenet' normalisation recorded in the dataset manifest.
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class StepError(ValueError):
    """A step cannot run with its settings or its input; ``node_id`` and ``field`` say where."""

    def __init__(self, message: str, node_id: str | None = None, field: str | None = None) -> None:
        super().__init__(message)
        self.node_id = node_id
        self.field = field


class RunStopped(RuntimeError):
    """The user stopped the build."""


class PreviewTimeout(RuntimeError):
    """A preview took longer than its time limit."""


@dataclass(frozen=True)
class ImageRef:
    """An image file and the operations to apply to it, in order."""

    path: str
    root: str
    ops: tuple[dict[str, Any], ...] = ()

    def with_op(self, op: dict[str, Any]) -> ImageRef:
        return replace(self, ops=(*self.ops, op))

    def normalisation(self) -> dict[str, Any] | None:
        """The last normalisation asked for (recorded, not applied to the stored 8-bit pixels)."""
        found = [op for op in self.ops if op["op"] == "normalise"]
        return found[-1] if found else None


@dataclass(frozen=True)
class Row:
    id: str
    fields: dict[str, Any] = field(default_factory=dict)
    image: ImageRef | None = None
    variant: str | None = None  # "original" | "augmented" once an augment step saw the row

    def with_fields(self, **values: Any) -> Row:
        return replace(self, fields={**self.fields, **values})


@dataclass
class RunContext:
    """What steps need besides their settings: the project, a dataset lookup and the pause/stop/time check."""

    project_id: str
    dataset_path: Callable[[str], Path]  # dataset id -> its path (raises StepError when unknown here)
    check_path: Callable[[str], Path]  # literal path -> resolved path, refused outside the allowed folders
    checkpoint: Callable[[], None] = lambda: None
    sample_rows: int | None = None  # None: every row (a build)
    seed: int = 0


def seeded(*parts: Any) -> random.Random:
    """A random generator fixed by ``parts`` (row id, copy number, node id), so preview and build agree."""
    return random.Random("\x1f".join(str(p) for p in parts))


def _square_resize(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.Resampling.BILINEAR)


def _center_crop(img: Image.Image, width: int, height: int) -> Image.Image:
    w, h = img.size
    width, height = min(width, w), min(height, h)
    left, top = (w - width) // 2, (h - height) // 2
    return img.crop((left, top, left + width, top + height))


def _augment(img: Image.Image, op: dict[str, Any]) -> Image.Image:
    if op.get("hflip"):
        img = ImageOps.mirror(img)
    if op.get("angle"):
        img = img.rotate(float(op["angle"]), resample=Image.Resampling.BILINEAR)
    for name, enhancer in (
        ("brightness", ImageEnhance.Brightness),
        ("contrast", ImageEnhance.Contrast),
        ("saturation", ImageEnhance.Color),
    ):
        factor = op.get(name)
        if factor is not None and not math.isclose(float(factor), 1.0):
            img = enhancer(img).enhance(float(factor))
    return img


def materialise(ref: ImageRef) -> Image.Image:
    """Decode the image as RGB and apply its operations (normalisation is metadata and is skipped)."""
    with Image.open(ref.path) as src:
        img = src.convert("RGB")
    for op in ref.ops:
        kind = op["op"]
        if kind == "resize":
            img = _square_resize(img, int(op["size"]))
        elif kind == "crop":
            img = _center_crop(img, int(op["width"]), int(op["height"]))
        elif kind == "augment":
            img = _augment(img, op)
    return img


def output_size(ref: ImageRef) -> tuple[int, int]:
    """(width, height) after the operations, reading only the file header."""
    with Image.open(ref.path) as src:
        width, height = src.size
    for op in ref.ops:
        if op["op"] == "resize":
            width = height = int(op["size"])
        elif op["op"] == "crop":
            width, height = min(int(op["width"]), width), min(int(op["height"]), height)
    return width, height
