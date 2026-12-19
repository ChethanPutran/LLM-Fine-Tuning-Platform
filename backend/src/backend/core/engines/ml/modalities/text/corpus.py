"""Text view of the record readers: which field of a record is its text. The readers live in `core.ml.runtime.records`."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from backend.core.engines.ml.runtime.records import (  # noqa: F401  (re-exported: the public surface of this module)
    DATA_SUFFIXES,
    SPLIT_FILES,
    CorpusError,
    load_records,
    resolve_split,
    write_jsonl,
)

TEXT_FIELDS = ("content_clean", "content", "text", "body", "document")


def text_of(record: dict[str, Any], field: str | None = None) -> str:
    """The text of one record: `field` if given, else the first known text field."""
    if field and isinstance(record.get(field), str):
        return cast(str, record[field])
    for key in TEXT_FIELDS:
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def load_texts(path: str | Path, split: str | None = None, field: str | None = None, min_chars: int = 1) -> list[str]:
    texts = [text_of(r, field).strip() for r in load_records(path, split)]
    return [t for t in texts if len(t) >= min_chars]
