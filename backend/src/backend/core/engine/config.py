"""Pipeline execution configuration sent with an execute request."""

from typing import Any

from pydantic import BaseModel, Field


class PipelineConfig(BaseModel):
    """Pipeline execution configuration model"""
    pipeline_json: dict[str, Any] = Field(default_factory=dict, description="JSON definition of the pipeline to execute")
    user_id: str | None = Field(default=None, description="ID of the user who initiated the pipeline")
    tags: list[str] = Field(default_factory=list, description="List of tags for categorizing the pipeline job")
