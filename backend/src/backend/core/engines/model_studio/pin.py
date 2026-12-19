"""Pin a saved model graph revision for a pipeline (the `model_graph` stage and artifact kind, d10 §14 item 2)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from backend.core.engines.model_studio.config import ModelGraphStageConfig
from backend.core.engines.model_studio.mgir import ModelPackage, content_hash
from backend.core.engines.model_studio.store import ModelGraphStore
from backend.core.engines.model_studio.validator import analyze

logger = logging.getLogger(__name__)

REF_SEPARATOR = "@"


def graph_ref(graph_id: str, revision: str) -> str:
    """The artifact value: ``mg_<id>@sha256:<hex>``."""
    return f"{graph_id}{REF_SEPARATOR}{revision}"


def parse_graph_ref(value: str) -> tuple[str, str]:
    """``mg_x@sha256:..`` -> (graph id, revision); a bare id -> (id, "")."""
    graph_id, _, revision = value.partition(REF_SEPARATOR)
    return graph_id, revision


def pin_model_graph(config: ModelGraphStageConfig, store: ModelGraphStore) -> dict[str, Any]:
    """Load the chosen revision, validate it and return the pinned reference with a summary."""
    if not config.model_graph:
        raise ValueError("Choose a saved Model Studio graph (model_graph)")
    graph_id, ref_revision = parse_graph_ref(config.model_graph)
    revision = config.graph_revision or ref_revision
    if revision:
        data = store.revision(graph_id, revision)
    else:
        saved = store.get(graph_id)
        data, revision = saved["package"], saved["revision"]
    package = ModelPackage.model_validate(data)
    digest = content_hash(package)
    if digest != revision:
        raise ValueError(f"Revision {revision} of '{graph_id}' does not match its content ({digest})")
    analysis = analyze(package)
    errors = analysis.errors
    warnings = [d for d in analysis.diagnostics if d.severity == "warning"]
    if errors:
        listed = "; ".join(f"{d.code} {d.message}" for d in errors[:5])
        raise ValueError(f"Graph '{package.name}' has {len(errors)} validation error(s): {listed}")
    if warnings and not config.allow_warnings:
        listed = "; ".join(f"{d.code} {d.message}" for d in warnings[:5])
        raise ValueError(
            f"Graph '{package.name}' has {len(warnings)} warning(s) and warnings are not allowed: {listed}"
        )
    parameters = sum(analysis.param_counts.values())
    logger.info("Pinned model graph %s at %s (%d parameters)", graph_id, revision, parameters)
    return {
        "model_graph": graph_ref(graph_id, revision),
        "graph_id": graph_id,
        "revision": revision,
        "name": package.name,
        "parameters": parameters,
        "warnings": len(warnings),
    }


def default_store() -> ModelGraphStore:
    from backend.core.platform.config import settings

    return ModelGraphStore(Path(settings.MODEL_STORAGE_PATH) / "graphs")
