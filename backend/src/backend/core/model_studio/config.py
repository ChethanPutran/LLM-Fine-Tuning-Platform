"""Model Studio limits and defaults (single source for the API and the validator)."""

from pydantic import BaseModel, Field

MGIR_VERSION = "0.1.0"
GENERATOR_VERSION = "0.1.0"


class ModelStudioConfig(BaseModel):
    """Limits applied to every model graph the API accepts."""

    max_nodes: int = Field(default=2000, ge=1, description="Largest graph the validator accepts")
    max_edges: int = Field(default=8000, ge=1, description="Most edges in one definition")
    default_batch_example: int = Field(default=8, ge=1, description="Example value for the batch symbol B")
    param_bytes: int = Field(default=4, description="Bytes per parameter for estimates (fp32)")
    adam_state_bytes: int = Field(default=8, description="Optimizer state bytes per parameter (AdamW, fp32 m and v)")
    max_dry_run_elements: int = Field(
        default=50_000_000,
        ge=1,
        description="Largest single activation (elements) the CPU dry-run fallback will allocate",
    )


MODEL_STUDIO = ModelStudioConfig()
