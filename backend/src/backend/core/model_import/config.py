"""Model import limits and defaults (single source for the API, the analysis and the import job)."""

from pydantic import BaseModel, Field


class ModelImportConfig(BaseModel):
    """How models are analysed and imported (ISS-0109)."""

    analysis_ttl_hours: int = Field(default=24, ge=1, description="How long an analysis can be imported")
    trace_batch: int = Field(default=7, ge=2, description="Batch size of the meta run; stands for the symbol B")
    trace_sequence: int = Field(default=13, ge=2, description="Sequence length of the meta run; stands for T")
    sequence_example: int = Field(default=128, ge=1, description="Example value of T in the graph's estimates")
    image_size: int = Field(default=224, ge=8, description="Image side when the model does not declare one")
    max_config_bytes: int = Field(default=1_000_000, ge=1024, description="Largest config.json read from the Hub")
    max_weights_bytes: int = Field(default=4 * 2**30, ge=2**20, description="Largest weights file downloaded")
    http_timeout_seconds: int = Field(default=30, ge=1, description="Timeout of one Hub request")
    download_timeout_seconds: int = Field(default=3600, ge=10, description="Timeout of a weights download")
    requests_per_second: float = Field(default=2.0, gt=0, description="Rate limit towards the Hub")
    max_unbound_listed: int = Field(default=200, ge=1, description="Unbound weight names returned at most")


MODEL_IMPORT = ModelImportConfig()
