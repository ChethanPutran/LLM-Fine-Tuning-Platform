"""Request models of the settings routes (contracts from docs/design/d21, Settings)."""

from __future__ import annotations

from typing import Any, ClassVar

from backend.api.schemas.base import Contract
from backend.core.platform.runtime_settings import RuntimeSettingsUpdate


class RuntimeSettingsPatch(RuntimeSettingsUpdate, Contract):
    """Body of ``PATCH /settings/runtime``: the editable settings to change. The fields and their limits are those of
    ``RuntimeSettingsUpdate`` (core/platform/runtime_settings.py); any other key is refused (422)."""

    EXAMPLE: ClassVar[dict[str, Any]] = {"MAX_UPLOAD_MB": 2048, "SCRAPER_MAX_REQUESTS_PER_SECOND": 1.5}
