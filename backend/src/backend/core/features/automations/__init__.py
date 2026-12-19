"""Automations (d21 "Automations", ISS-0109): rules that fire on a trigger (a schedule, a finished run, a new
dataset version), check conditions and run actions (start a saved pipeline, promote its model if better, notify).

Modules: ``cron`` (schedules), ``catalog`` (types), ``steps`` (checking and texts), ``store`` (tables), ``platform``
(what automations need from the rest of the platform), ``engine`` (triggers, conditions, actions), ``service``
(the API's operations), ``scheduler`` (the loop in the lifespan).
"""

from backend.core.features.automations.engine import Engine
from backend.core.features.automations.platform import Platform
from backend.core.features.automations.scheduler import run_scheduler, tick
from backend.core.features.automations.service import AutomationService
from backend.core.features.automations.steps import AutomationError
from backend.core.features.automations.store import (
    AutomationConflictError,
    AutomationNotFoundError,
    AutomationStore,
    get_automation_store,
    reset_automation_store,
)

__all__ = [
    "AutomationConflictError",
    "AutomationError",
    "AutomationNotFoundError",
    "AutomationService",
    "AutomationStore",
    "Engine",
    "Platform",
    "get_automation_store",
    "reset_automation_store",
    "run_scheduler",
    "tick",
]
