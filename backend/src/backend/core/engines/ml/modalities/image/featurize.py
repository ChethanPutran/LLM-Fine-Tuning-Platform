"""Turn an image folder (``root/<class>/<image>``) into uniform images: every image resized to a square (optionally
grayscale) and saved as PNG under ``output_dir/<class>/``, plus ``augment_copies`` seeded augmented copies of each
(``<name>~aug<k>.png``). The output is again an image folder, so training reads it with the image reader."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from backend.core.engines.ml.modalities.data import DataError

from .data import IMAGE_SUFFIXES, image_files
from .transforms import augment, random_augment_op, seeded, square_resize

OUTPUT_SUFFIX = ".png"
FLIP_PROBABILITY = 0.5  # with flips on, each augmented copy is mirrored with this probability


def _output_name(relative: Path, taken: set[Path]) -> Path:
    """``a/b.jpg`` -> ``a/b.png``; when another source already took that name, keep the old suffix in it."""
    name = relative.with_suffix(OUTPUT_SUFFIX)
    if name in taken:
        name = relative.with_name(f"{relative.stem}-{relative.suffix.lstrip('.').lower()}{OUTPUT_SUFFIX}")
    taken.add(name)
    return name


def resize_images(
    dataset_path: str,
    output_dir: Path,
    *,
    image_size: int = 64,
    grayscale: bool = False,
    augment_copies: int = 0,
    flip: bool = True,
    rotate_degrees: float = 0.0,
    seed: int = 0,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    from PIL import Image, UnidentifiedImageError

    report = report or (lambda p, m: None)
    root = Path(dataset_path)
    if not root.is_dir():
        raise DataError(f"Image folder not found: {root} (a folder of class folders, root/<class>/<image>)")
    items = image_files(root)
    if not items:
        raise DataError(f"No images ({', '.join(sorted(IMAGE_SUFFIXES))}) under {root.name}/<class>/")
    mode = "L" if grayscale else "RGB"
    output_dir.mkdir(parents=True, exist_ok=True)
    taken: set[Path] = set()
    written, skipped = 0, 0
    report(5, f"Resizing {len(items)} images to {image_size} x {image_size}")
    for i, (file, label) in enumerate(items):
        try:
            with Image.open(file) as src:
                img = square_resize(src.convert("RGB"), image_size)
        except (OSError, SyntaxError, ValueError, UnidentifiedImageError):
            skipped += 1
            continue
        relative = file.relative_to(root)
        name = _output_name(relative, taken)
        target = output_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        img.convert(mode).save(target)
        written += 1
        for copy in range(1, augment_copies + 1):
            op = random_augment_op(
                seeded(seed, relative.as_posix(), copy), FLIP_PROBABILITY if flip else 0.0, rotate_degrees
            )
            augment(img, op).convert(mode).save(target.with_name(f"{name.stem}~aug{copy}{OUTPUT_SUFFIX}"))
            written += 1
        if i % 50 == 0 or i == len(items) - 1:
            report(5 + 90 * (i + 1) / len(items), f"{i + 1}/{len(items)} images ({label})")
    if not written:
        raise DataError(f"None of the {len(items)} images under {root.name} could be decoded")
    classes = sorted({label for _, label in items})
    stats = {
        "images": len(items) - skipped,
        "skipped": skipped,
        "written": written,
        "classes": len(classes),
        "class_names": classes,
        "image_size": [1 if grayscale else 3, image_size, image_size],
        "augment_copies": augment_copies,
    }
    return {"output_path": str(output_dir), "stats": stats}
