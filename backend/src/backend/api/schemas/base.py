"""Base classes of every API contract: ``Contract`` (a model with an ``EXAMPLE``) and ``Page``."""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict


class Contract(BaseModel):
    """A planned model. ``EXAMPLE`` is a realistic instance: it is validated by the tests, shown in /docs, and is what
    the frontend mocks with until the endpoint is implemented."""

    EXAMPLE: ClassVar[dict[str, Any]] = {}

    model_config = ConfigDict(extra="forbid")

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if cls.EXAMPLE:
            cls.model_config = ConfigDict(**{**cls.model_config, "json_schema_extra": {"examples": [cls.EXAMPLE]}})


class Page[T](BaseModel):
    """One page of a long list: pass ``next_cursor`` back as ``cursor`` for the next one; null means the last page."""

    items: list[T]
    next_cursor: str | None = None
