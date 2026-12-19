"""The stored upload of a bundle import must lie inside the imports folder (CodeQL py/path-injection)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from backend.core.features.bundles.archive import BundleImportError
from backend.core.features.bundles.imports import ImportConflictError, check_applicable, imports_root, stored_bundle


def _record(path: Path) -> dict[str, object]:
    return {
        "import_id": "bi_test",
        "status": "previewed",
        "expires_at": datetime.now(UTC) + timedelta(hours=1),
        "signature_valid": True,
        "hashes_valid": True,
        "items": [],
        "file_path": str(path),
    }


def test_a_bundle_inside_the_imports_folder_is_accepted() -> None:
    inside = imports_root() / "bi_test" / "upload.mwbundle"
    assert stored_bundle(_record(inside)) == inside.resolve()


def test_a_bundle_outside_the_imports_folder_is_refused(tmp_path: Path) -> None:
    with pytest.raises(BundleImportError):
        stored_bundle(_record(tmp_path / "elsewhere.mwbundle"))


def test_a_path_that_climbs_out_of_the_folder_is_refused() -> None:
    sneaky = imports_root() / "bi_test" / ".." / ".." / "secret.mwbundle"
    with pytest.raises(BundleImportError):
        stored_bundle(_record(sneaky))


def test_apply_is_refused_for_a_bundle_outside_the_folder(tmp_path: Path) -> None:
    with pytest.raises(ImportConflictError):
        check_applicable(_record(tmp_path / "elsewhere.mwbundle"), {}, {})
