"""ISS-0012: storage locations come from backend/.env; the settings file cannot pretend to change them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.controllers import settings_controller as sc
from backend.core.platform.config import settings


@pytest.fixture
def controller(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> sc.SettingsController:
    monkeypatch.setattr(settings, "USER_CONFIG_PATH", tmp_path / "config")
    monkeypatch.setattr(settings, "BACKUP_DIR", tmp_path / "backups")
    (tmp_path / "config").mkdir()
    # A settings file saved by an older version, with the legacy path keys.
    (tmp_path / "config" / "settings.json").write_text(
        json.dumps(
            {"storage": {"data_path": "./data", "model_path": "./models", "temp_path": "./temp", "max_backups": 3}}
        )
    )
    monkeypatch.setattr(sc.manager, "broadcast_to_all_clients", _noop)
    return sc.SettingsController(orchestrator=None)


async def _noop(*_args: object, **_kwargs: object) -> None:
    return None


@pytest.mark.asyncio
async def test_settings_report_the_real_locations_read_only(controller: sc.SettingsController) -> None:
    got = await controller.get_settings()
    assert got["storage"] == {"max_backups": 3}  # legacy keys dropped on load
    assert got["storage_locations"]["data"] == str(settings.DATA_STORAGE_PATH)
    assert got["storage_locations"]["runtime"] == str(settings.RUNTIME_PATH)

    await controller.update_settings(
        {"storage_locations": {"data": "/elsewhere"}, "storage": {"data_path": "/elsewhere", "max_backups": 5}}
    )
    saved = json.loads(controller.settings_file.read_text())
    assert "storage_locations" not in saved
    assert saved["storage"] == {"max_backups": 5}
    assert (await controller.get_settings())["storage_locations"]["data"] == str(settings.DATA_STORAGE_PATH)


def test_shipped_defaults_have_no_dead_path_keys() -> None:
    defaults = json.loads(Path(settings.DEFAULT_SETTINGS_FILE_PATH).read_text())
    assert not set(sc.LEGACY_STORAGE_KEYS) & set(defaults["storage"])
