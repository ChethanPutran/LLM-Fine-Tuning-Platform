"""Project scoping shared by the stores (ISS-0045).

Runs, model graphs and datasets record the project they belong to; anything made before projects existed, or
without one, is in the shared default project.
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

DEFAULT_PROJECT = "default"

# The project of the API request being handled (set by the auth middleware; None outside requests). Jobs created
# while handling a request belong to it (ISS-0046).
request_project: ContextVar[str | None] = ContextVar("request_project", default=None)


def project_of(record: dict[str, Any]) -> str:
    return str(record.get("project_id") or DEFAULT_PROJECT)
