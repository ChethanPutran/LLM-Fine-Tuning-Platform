"""The import sources (tabs of the Import model screen) and whether this server can use them."""

from __future__ import annotations

import importlib.util
from typing import Any

PYTHON_FILE_REASON = (
    "Importing a Python file means running its code, which needs the sandboxed runner (ISS-0122); it is not "
    "available yet"
)
ISOLATION_NOTE = (
    "The model is built on the meta device: no weights are loaded and nothing is computed. Models that need their "
    "own code (trust_remote_code) are refused; that code is never run on this server."
)

# id -> label, input kind, placeholder, the package it needs, whether it can ask for remote code.
_SOURCES: list[dict[str, Any]] = [
    {
        "id": "torchvision",
        "label": "torchvision",
        "input": "model_id",
        "placeholder": "resnet18",
        "package": "torchvision",
    },
    {"id": "timm", "label": "timm", "input": "model_id", "placeholder": "vit_tiny_patch16_224", "package": "timm"},
    {
        "id": "huggingface",
        "label": "Hugging Face",
        "input": "model_id",
        "placeholder": "google/vit-base-patch16-224",
        "package": "transformers",
        "supports_remote_code": True,
    },
    {"id": "python_file", "label": "Python file", "input": "file", "placeholder": None, "package": None},
]


def _installed(package: str) -> bool:
    return importlib.util.find_spec(package) is not None


def import_sources() -> list[dict[str, Any]]:
    """Every source with ``enabled`` and, when it cannot be used here, why."""
    out = []
    for source in _SOURCES:
        package = source["package"]
        if package is None:
            enabled, reason = False, PYTHON_FILE_REASON
        elif _installed(package):
            enabled, reason = True, None
        else:
            enabled, reason = False, f"The {package} package is not installed on this server"
        out.append(
            {
                "id": source["id"],
                "label": source["label"],
                "input": source["input"],
                "placeholder": source["placeholder"],
                "enabled": enabled,
                "disabled_reason": reason,
                "supports_remote_code": bool(source.get("supports_remote_code")),
                "sandbox_note": ISOLATION_NOTE,
            }
        )
    return out


def source(source_id: str) -> dict[str, Any] | None:
    """One source as ``import_sources`` lists it, or None."""
    return next((s for s in import_sources() if s["id"] == source_id), None)
