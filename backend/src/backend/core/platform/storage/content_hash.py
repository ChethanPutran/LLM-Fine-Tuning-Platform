"""Content hashes of step inputs (ISS-0093): sha256 of a file, or of a folder's relative paths and file hashes.

A file is read in chunks, so a multi-gigabyte model never sits in memory. A folder's hash covers its regular files
sorted by relative POSIX path, one ``<path>\\0<file sha256>\\n`` line each, so it does not depend on the order the
file system lists them and changes when a file is added, removed, renamed or edited. Symbolic links are skipped, as
``sizes.folder_size`` does, so a link cannot pull in files from outside the folder.

File hashes are cached in memory by (real path, size, modification time in ns), so a dataset or model read by every
run of a pipeline is hashed once per process until it changes. The functions block; call them in a thread.
"""

from __future__ import annotations

import hashlib
import logging
import os
import threading
from collections import OrderedDict
from pathlib import Path

logger = logging.getLogger(__name__)

HASH_CHUNK_BYTES = 1024 * 1024
MAX_CACHED_FILES = 100_000  # oldest entries are dropped past this; each entry is about 200 bytes

_FileKey = tuple[str, int, int]
_cache: OrderedDict[_FileKey, str] = OrderedDict()
_cache_lock = threading.Lock()


def _file_key(path: Path) -> _FileKey:
    stat = path.stat()
    return (os.path.realpath(path), stat.st_size, stat.st_mtime_ns)


def _hash_file_uncached(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(HASH_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def file_sha256(path: Path) -> str:
    """Hex sha256 of a file's bytes, from the cache when its path, size and modification time are unchanged."""
    key = _file_key(path)
    with _cache_lock:
        cached = _cache.get(key)
        if cached is not None:
            _cache.move_to_end(key)
            return cached
    value = _hash_file_uncached(path)
    with _cache_lock:
        _cache[key] = value
        while len(_cache) > MAX_CACHED_FILES:
            _cache.popitem(last=False)
    return value


def folder_sha256(path: Path) -> str:
    """Hex sha256 over the folder's regular files: sorted relative paths and their file hashes."""
    files = sorted(
        (file.relative_to(path).as_posix(), file)
        for file in path.rglob("*")
        if file.is_file() and not file.is_symlink()
    )
    digest = hashlib.sha256()
    for relative, file in files:
        digest.update(f"{relative}\0{file_sha256(file)}\n".encode())
    return digest.hexdigest()


def content_sha256(path: Path) -> str | None:
    """Hex sha256 of a file or folder; None when nothing is at ``path`` on this machine."""
    if path.is_file():
        return file_sha256(path)
    if path.is_dir():
        return folder_sha256(path)
    return None


def clear_cache() -> None:
    """Forget every cached file hash (tests)."""
    with _cache_lock:
        _cache.clear()
