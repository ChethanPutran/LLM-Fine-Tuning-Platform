"""Project scoping shared by the stores (ISS-0045).

Runs, model graphs and datasets record the project they belong to; anything made before projects existed, or
without one, is in the shared default project.
"""

from __future__ import annotations

from typing import Any

DEFAULT_PROJECT = "default"


def project_of(record: dict[str, Any]) -> str:
    return str(record.get("project_id") or DEFAULT_PROJECT)
