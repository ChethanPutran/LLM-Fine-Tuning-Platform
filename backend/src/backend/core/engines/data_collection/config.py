"""Data collection settings: sources, limits and per-scraper options."""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class BaseConfig(BaseModel):
    """Base configuration for scrapers"""
    num_workers: int = 4
    additional_params: dict[str, Any] | None = None


# Scrapers that can run in one collection job (see sources.py).
AVAILABLE_SOURCES = ("wikipedia", "arxiv", "web", "gutenberg", "openlibrary", "huggingface")

# What the legacy single `source` value expands to when `sources` is empty.
SOURCE_ALIASES = {
    "web": ["wikipedia", "web"],
    "book": ["gutenberg", "openlibrary"],
    "books": ["gutenberg", "openlibrary"],
    "academic": ["arxiv"],
    "all": [s for s in AVAILABLE_SOURCES if s != "huggingface"],  # a dataset import is chosen explicitly
    "huggingface": ["huggingface"],
    "hf": ["huggingface"],
}


class DataCollectionConfig(BaseModel):
    """Data collection configuration model with built-in validation"""
    limit: int = Field(default=100, ge=1, le=10000)
    source: str = Field(default="web", description="Legacy single source; used when `sources` is empty")
    sources: list[str] = Field(
        default_factory=list,
        description=f"Scrapers to run together. Any of: {', '.join(AVAILABLE_SOURCES)}",
    )
    topic: str = Field(default="", description="Topic or query")
    timeout: int = Field(default=15, ge=1, le=120, description="Per-request timeout (seconds)")
    max_depth: int = Field(default=1, ge=1, le=5, description="Web crawl depth (1 = search results only)")
    max_concurrency: int = Field(default=3, ge=1, le=16, description="Parallel requests per scraper")
    requests_per_second: float = Field(default=2.0, gt=0, le=20, description="Rate limit per scraper")
    hf_dataset: str = Field(default="", description="Hugging Face dataset id, e.g. 'stanfordnlp/imdb' (empty = search the Hub for the topic)")
    hf_config: str = Field(default="", description="Dataset configuration (subset); empty = the first one")
    hf_split: str = Field(default="train", description="Split to import")
    hf_text_field: str = Field(default="", description="Column holding the text; empty = the longest text column")
    additional_params: dict[str, Any] = Field(default_factory=dict)
    scraper_config: BaseConfig = Field(description="Configuration for the scraper to use in data collection",
                                       default_factory=BaseConfig)

    @field_validator("sources", mode="before")
    @classmethod
    def _split_sources(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            value = [part for part in value.split(",")]
        return [str(v).strip().lower() for v in value if str(v).strip()]

    def resolved_sources(self) -> list[str]:
        """Scrapers to run: `sources` if given, else expanded from `source`."""
        requested = self.sources or SOURCE_ALIASES.get(self.source.lower(), [self.source.lower()])
        unknown = [s for s in requested if s not in AVAILABLE_SOURCES]
        if unknown:
            raise ValueError(
                f"Unknown data source(s): {', '.join(unknown)}. Available: {', '.join(AVAILABLE_SOURCES)}"
            )
        return list(dict.fromkeys(requested))
