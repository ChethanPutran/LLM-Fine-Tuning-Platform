"""Settings of the featurize stage: turn raw data of a modality into what a trainer reads."""

from pydantic import BaseModel, Field


class FeaturizeConfig(BaseModel):
    modality: str = Field(
        default="timeseries", description="Data type to featurize (see ml.modalities; those with a featurizer)"
    )
    dataset_path: str = Field(default="", description="Raw data: a file or folder, or an upstream step's output")
    output_path: str = Field(default="", description="Output folder (empty = under the data folder)")
    # Time series (modality "timeseries"); a new featurizer adds its fields below, and the catalog shows them with
    # showWhen {"modality": [...]}.
    target_column: str = Field(default="", description="Column to predict (empty = the last numeric column)")
    time_column: str = Field(
        default="", description="Column that orders the rows (empty = rows are already in time order)"
    )
    window_size: int = Field(default=24, ge=2, le=4096, description="Past steps each row sees")
    horizon: int = Field(default=1, ge=1, le=1024, description="How many steps after the window to predict")
    stride: int = Field(default=1, ge=1, le=4096, description="Steps between window starts")
