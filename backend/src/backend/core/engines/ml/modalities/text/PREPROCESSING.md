# Preprocessing Module

This package holds `config.py`: `PreprocessingConfig`, the single source of the preprocessing stage's defaults and limits
(cleaning, deduplication threshold, output format and path). The stage catalog builds the UI fields from it.

The work itself is done by `core/engines/ml/modalities/text/preprocess.py`, called from the pipeline's preprocessing handler. The earlier Spark
implementation was never wired into the pipeline and was removed (ISS-0008).

Add a new option to `PreprocessingConfig` and implement it in `core/engines/ml/modalities/text/preprocess.py`; the frontend needs no change.
