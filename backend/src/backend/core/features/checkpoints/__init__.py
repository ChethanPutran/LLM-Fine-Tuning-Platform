"""Training checkpoints: the project's retention policy, pruning a step's checkpoints by it, and promoting a
checkpoint to a model version.

Modules: ``retention`` (policy and pruning, no engine imports), ``store`` (table ``project_settings``), ``apply`` (the
policy over a training output, for the training handler), ``promote`` (copy, register, lineage) and ``service`` (what
the routes call). Only the pure retention types are re-exported here, so ``run_insights`` can import them without a
cycle.
"""

from backend.core.engines.ml.training.retention import DEFAULT_POLICY, RetentionPolicy, read_ledger

__all__ = ["DEFAULT_POLICY", "RetentionPolicy", "read_ledger"]
