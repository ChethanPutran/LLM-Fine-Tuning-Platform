"""Importing a Hugging Face dataset into ``core/engines/datasets``: the Parquet files of one config and the chosen splits.

The files the dataset viewer lists are downloaded through the polite HTTP client into a staging folder, then stored
with ``DatasetStore.create`` as a table dataset ``<name>/<split>/<file>.parquet`` (a new dataset, or the next version
of the project's dataset with that name). The upload size cap applies before anything is downloaded. Progress is the
share of bytes downloaded; a stopped job removes its staging folder.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
from pathlib import Path
from typing import Any

from backend.core.engines.datasets.store import DatasetStore, DatasetTooLargeError, safe_filename
from backend.core.features.data_sources import hub
from backend.core.platform.background_jobs import Progress

logger = logging.getLogger(__name__)

STAGING = ".imports"


async def import_dataset(
    http: hub.HubHttp,
    store: DatasetStore,
    ref: str,
    config: str | None,
    splits: list[str],
    name: str,
    project_id: str,
    progress: Progress,
) -> dict[str, Any]:
    """Download and store the dataset; returns the new dataset's metadata (with ``version``)."""
    files = await hub.parquet_files(http, ref, config, splits)
    total = sum(f.size for f in files)
    if total > store.max_bytes:
        raise DatasetTooLargeError(
            f"{ref} is {total / 2**20:.0f} MB of Parquet files; the dataset limit is {store.max_bytes // 2**20} MB"
        )
    staging = store.root / STAGING / progress.job_id
    folder_name = safe_filename(Path(name).stem or name)
    try:
        done_before = 0
        for index, f in enumerate(files, start=1):
            target = staging / folder_name / safe_filename(f.split) / safe_filename(f.filename)
            base = done_before

            async def on_progress(done: int, _total: int | None, base: int = base, index: int = index) -> None:
                if base + done > store.max_bytes:  # the listed sizes were wrong: stop mid-file
                    raise DatasetTooLargeError(f"The download grew past the {store.max_bytes // 2**20} MB limit")
                share = (base + done) / total if total else index / len(files)
                progress.update(95.0 * share, f"Downloading file {index}/{len(files)} ({(base + done) / 2**20:.0f} MB)")

            progress.update(95.0 * done_before / total if total else 0.0, f"Downloading file {index}/{len(files)}")
            await http.download(f.url, target, on_progress)
            done_before += target.stat().st_size
            if done_before > store.max_bytes:
                raise DatasetTooLargeError(f"The download grew past the {store.max_bytes // 2**20} MB limit")
        progress.update(96.0, "Storing the dataset")

        def build(folder: Path) -> Path:
            return Path(shutil.move(str(staging / folder_name), str(folder / folder_name)))

        provenance = {
            "imported_from": {
                "provider": "huggingface",
                "ref": ref,
                "config": files[0].config,
                "splits": sorted({f.split for f in files}),
            }
        }
        meta = await asyncio.to_thread(store.create, name, project_id, build, provenance)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    logger.info("Imported %s (%s) as dataset %s %s", ref, files[0].config, meta["id"], meta.get("version"))
    return meta
