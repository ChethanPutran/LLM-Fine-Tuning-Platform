"""Limits of data-pipeline previews and the config of a build job (the single source of these numbers)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

DEFAULT_SAMPLE_ROWS = 200
MAX_SAMPLE_ROWS = 1000
# Samples a preview returns with pictures (the design shows a row of eight).
PREVIEW_SAMPLES_SHOWN = 8
# A preview stops with an error after this long; it runs on a sample, so this is generous.
PREVIEW_TIME_LIMIT_SECONDS = 60.0
# How long a cached preview (its result and files) is kept.
PREVIEW_TTL_SECONDS = 24 * 3600
# Longest side of a preview's before/after files, and the size of the inline thumbnail.
PREVIEW_FILE_MAX_SIDE = 512
THUMBNAIL_SIZE = (92, 70)
# A label whose count is below this share of the largest label's is reported as rare.
RARE_CLASS_SHARE = 0.2


class DataPipelineBuildConfig(BaseModel):
    """What a build job runs: one saved revision of a data pipeline, in its project."""

    pipeline_id: str = Field(default="", description="the data pipeline (pipeline_definitions.id, kind 'data')")
    pipeline_name: str = Field(default="")
    revision: int = Field(default=0, ge=0)
    project_id: str = Field(default="")
    document: dict[str, Any] = Field(default_factory=dict, description="the document at that revision")
    results: dict[str, Any] | None = Field(default=None, description="set when the build finished")
