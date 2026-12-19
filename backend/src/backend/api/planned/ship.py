"""Planned contracts: ship screens (docs/design/d21-screen-api-contracts.md).

Every ship route is implemented: monitoring and alerts (``api/schemas/monitoring.py``), rollouts
(``api/schemas/rollouts.py``) and the PDF exports. The empty router stays so a new planned ship route has a home.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()
