"""
Wire each step's inputs to what earlier steps produced.

Before a step runs, every input field of its job is resolved:

* ``@stage:<stage_id>:<output>``  the named output of that step
* empty                           the nearest upstream step that produced
                                  the right kind of artifact (data, tokenizer,
                                  model), so a plain chain just works
* anything else                   a literal path / model name, kept as is
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from backend.utils.artifact_refs import parse_artifact_ref

logger = logging.getLogger(__name__)

# What each node type produces: kind -> key in the step's result.
NODE_OUTPUTS: Dict[str, Dict[str, str]] = {
    "data_ingestion": {"data": "output_path", "raw_data": "output_path"},
    "data_processing": {"data": "output_path", "clean_data": "output_path"},
    "tokenization": {"tokenizer": "output_path"},
    "model_training": {"model": "model_path", "data": "dataset_path"},
    "model_finetuning": {"model": "model_path", "finetuned_model": "model_path"},
    "optimization": {"model": "model_path", "optimized_model": "model_path"},
    "model_evaluation": {"report": "report_path"},
    "model_deployment": {"endpoint": "endpoint"},
}

# Builder output names (pipelineStages.js `produces[].kind`) -> generic kind.
KIND_ALIASES = {"raw_data": "data", "clean_data": "data", "finetuned_model": "model",
                "optimized_model": "model"}

# Input fields per job type: (attribute path on the job, kind, required)
INPUT_FIELDS: Dict[str, List[Tuple[str, str, bool]]] = {
    "data_processing": [("config.input_path", "data", True)],
    "tokenization": [("config.dataset_path", "data", True)],
    "training": [("dataset_config.dataset_path", "data", True),
                 ("config.tokenizer_path", "tokenizer", False)],
    "finetuning": [("base_model_config.model_path", "model", False),
                   ("dataset_config.dataset_path", "data", True)],
    "optimization": [("config.input_model_path", "model", True),
                     ("config.dataset_path", "data", False)],
    "evaluation": [("config.model_path", "model", True), ("config.dataset_path", "data", True)],
    "deployment": [("config.model_path", "model", True)],
}

# Kept for callers that still import it (pipelineStages.js produces keys).
STAGE_OUTPUT_KEYS = {
    "data_collection": {"raw_data": "output_path"},
    "preprocessing": {"clean_data": "output_path"},
    "tokenization": {"tokenizer": "output_path"},
    "training": {"model": "model_path"},
    "finetuning": {"finetuned_model": "model_path"},
    "optimization": {"optimized_model": "model_path"},
    "deployment": {"endpoint": "endpoint"},
}


class ArtifactResolutionError(ValueError):
    pass


def _get(obj: Any, path: str) -> Any:
    for part in path.split("."):
        obj = getattr(obj, part, None) if not isinstance(obj, dict) else obj.get(part)
        if obj is None:
            return None
    return obj


def _set(obj: Any, path: str, value: Any) -> None:
    *parents, last = path.split(".")
    for part in parents:
        obj = getattr(obj, part)
    setattr(obj, last, value)


def _node_type(node) -> str:
    return getattr(node.type, "value", str(node.type))


def _output_of(node, kind: str) -> Optional[str]:
    result = (node.metadata or {}).get("output") or {}
    if not isinstance(result, dict):
        return None
    outputs = NODE_OUTPUTS.get(_node_type(node), {})
    key = outputs.get(kind) or outputs.get(KIND_ALIASES.get(kind, kind))
    value = result.get(key) if key else None
    return value if isinstance(value, str) and value else None


def _ancestors_nearest_first(pipeline, node_id: str) -> List[str]:
    seen, order, frontier = set(), [], [node_id]
    while frontier:
        nxt = []
        for nid in frontier:
            for dep in pipeline.get_dependencies(nid):
                if dep not in seen:
                    seen.add(dep)
                    order.append(dep)
                    nxt.append(dep)
        frontier = nxt
    return order


def resolve_job_inputs(job: Any, pipeline, node_id: str) -> Dict[str, str]:
    """Fill the job's input fields in place; returns {field: value} that were set."""
    job_type = getattr(getattr(job, "job_type", None), "value", getattr(job, "job_type", None))
    fields = INPUT_FIELDS.get(job_type or "", [])
    ancestors = _ancestors_nearest_first(pipeline, node_id)
    resolved: Dict[str, str] = {}
    for path, kind, required in fields:
        try:
            current = _get(job, path)
        except Exception:
            continue
        ref = parse_artifact_ref(current)
        value: Optional[str] = None
        if ref:
            source = pipeline.nodes.get(ref.stage_id)
            if source is not None:
                value = _output_of(source, ref.output_key) or _output_of(source, kind)
                if value is None:
                    raise ArtifactResolutionError(
                        f"Input '{path}' refers to step '{source.name}', which has no "
                        f"'{ref.output_key}' output (has it finished?)")
            else:
                logger.info("Reference %s is not part of this pipeline; using the nearest upstream %s",
                            current, kind)
        elif current:
            continue  # literal path or model name
        if value is None:
            for anc in ancestors:
                value = _output_of(pipeline.nodes[anc], kind)
                if value:
                    break
        if value is None:
            if required:
                raise ArtifactResolutionError(
                    f"No input for '{path}': connect a step that produces {kind} before this one, "
                    f"or set a path in its settings")
            continue
        _set(job, path, value)
        resolved[path] = value
    return resolved


def resolve_artifact_refs(config: Dict[str, Any], stage_configs: Dict[str, Any],
                          node_outputs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Resolve refs in a plain dict from {stage_id: outputs} (single-stage runs)."""
    out = {}
    for key, value in config.items():
        ref = parse_artifact_ref(value)
        if not ref:
            out[key] = value
            continue
        upstream = node_outputs.get(ref.stage_id) or {}
        for k in ("model_path", "output_path", "endpoint"):
            if k in upstream:
                out[key] = upstream[k]
                break
        else:
            raise ArtifactResolutionError(f"Cannot resolve {value!r}: step {ref.stage_id!r} has no output yet")
    return out
