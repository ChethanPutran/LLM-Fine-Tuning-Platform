"""Disk size of a stored file or folder."""

from __future__ import annotations

from pathlib import Path

MAX_SIZE_SCAN_FILES = 10_000  # a folder with more files is measured on its first files only


def folder_size(path: Path) -> int | None:
    """Bytes of a file or folder; None when it is not on this machine."""
    if path.is_file():
        return path.stat().st_size
    if not path.is_dir():
        return None
    total = 0
    for i, file in enumerate(path.rglob("*")):
        if i >= MAX_SIZE_SCAN_FILES:
            break
        if file.is_file() and not file.is_symlink():
            total += file.stat().st_size
    return total
