# Datasets Module

This module holds the dataset configuration model and the store for uploaded datasets.

## Key Files

- `config.py`: Dataset configuration fields such as path, type, task, batch size, and worker count.
- `store.py`: Uploaded datasets (streamed, size-capped, safe unzip) behind the `/datasets` API.

## Responsibilities

- Accept uploads (streamed, size-capped, safe unzip), list them per project and hand their paths to pipeline steps.
- Loading and splitting for training happen in `core/engines/ml/modalities/text` (corpus, preprocess), not here.

## Extension Points

To accept a new upload format, extend `store.py` and add a test; document any new config fields in `config.py`.

## Notes

The current implementation is intentionally lightweight in places. When adding production dataset support, prefer typed loaders and explicit schemas over ad hoc path or field assumptions.
