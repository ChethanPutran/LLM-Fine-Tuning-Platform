"""Hyperparameter sweeps over a training recipe (d21 "Sweeps").

A sweep runs trials as pipeline executions of its recipe with sampled parameters (grid, random, or a TPE "bayesian"
strategy: ``space``), watches their per-epoch objective, stops trials that fall behind the median (``pruner``),
and can be paused, resumed and stopped. ``store`` keeps sweeps and trials (migration 0013), ``runner`` drives one
sweep, ``views`` shapes the contracts, ``service`` is what the routes call, and ``ports`` declares what it needs from
the orchestrator and the recipes.
"""

from backend.core.features.sweeps.models import SweepError, SweepNotFoundError, SweepStateError
from backend.core.features.sweeps.ports import RecipeSource, TrialLauncher
from backend.core.features.sweeps.service import SweepService
from backend.core.features.sweeps.store import SweepStore, get_sweep_store, reset_sweep_store

__all__ = [
    "RecipeSource",
    "SweepError",
    "SweepNotFoundError",
    "SweepService",
    "SweepStateError",
    "SweepStore",
    "TrialLauncher",
    "get_sweep_store",
    "reset_sweep_store",
]
