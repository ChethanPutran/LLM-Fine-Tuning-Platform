# Data Collection Module

This module gathers raw source material for downstream preprocessing and training: several scrapers run in parallel within one collection job.

## Key Files

- `base.py`: The `Document` model every scraper returns.
- `config.py`: Pydantic config models for data collection and the available sources.
- `sources.py`: The scrapers (Wikipedia, arXiv, web, Gutenberg, Open Library, Hugging Face Hub), `SourceScraper` and the polite HTTP client.
- `collector.py`: Runs the selected scrapers in parallel, splits the quota between them and saves the documents.
- `progress.py`: Per-scraper progress reported to the pipeline.

## Flow

1. A controller creates a data collection job with `DataCollectionConfig`.
2. The collector starts one scraper per selected source (`SCRAPER_CLASSES` in `sources.py`).
3. The scrapers collect documents and metadata through `PoliteHttpClient`, calling `checkpoint()` so pause and stop work.
4. Results are persisted under the configured raw data location.
5. The pipeline engine reports job progress and status.

## Extension Points

Add a new source by subclassing `SourceScraper` in `sources.py`, registering it in `SCRAPER_CLASSES`, and adding a test with a fake HTTP client.

## Operational Notes

Network collection goes through `PoliteHttpClient` (rate limits, timeouts, no private addresses). Scrapers return `Document` records with content, metadata, source and timestamp so preprocessing does not need source-specific logic.
