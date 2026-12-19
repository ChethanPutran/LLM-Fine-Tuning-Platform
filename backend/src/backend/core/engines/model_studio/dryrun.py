"""Dry-run (d09 §13): build the generated module and run one forward pass to confirm the static shapes.

The code that runs is produced by ``codegen`` from the core component templates only (node ids are restricted
identifiers and parameters are type-checked literals), never user-written source, so it runs in the API process.
Custom-code nodes, when they arrive, need the sandboxed runner described in d17.

The pass runs on the ``meta`` device first (no memory, no compute). Some kernels have no meta implementation; for
those it falls back to a CPU run when every activation is small enough (``max_dry_run_elements``).
"""

from __future__ import annotations

import logging
import time
import types
from typing import Any

from backend.core.engines.model_studio.codegen import generate
from backend.core.engines.model_studio.config import MODEL_STUDIO, ModelStudioConfig
from backend.core.engines.model_studio.validator import GRAPH_IN, Analysis

logger = logging.getLogger(__name__)

# Errors a forward pass of a generated module can raise for a graph the static checks missed.
_FORWARD_ERRORS = (RuntimeError, NotImplementedError, ValueError, TypeError, IndexError)

_TORCH_DTYPES = {
    "float32": "float32",
    "float16": "float16",
    "bfloat16": "bfloat16",
    "float64": "float64",
    "int64": "int64",
    "int32": "int32",
    "int8": "int8",
    "uint8": "uint8",
    "bool": "bool",
}


def dry_run(a: Analysis, config: ModelStudioConfig = MODEL_STUDIO) -> dict[str, Any]:
    """Return ``{"ok", "device", "outputs": {name: shape}, "mismatches": [...], "error", "seconds"}``."""
    import torch

    started = time.perf_counter()
    code = generate(a)
    module = types.ModuleType("mgir_generated")
    exec(compile(code["files"]["model.py"], "<mgir:model.py>", "exec"), module.__dict__)

    shapes: dict[str, list[int]] = {}
    for (node, port), t in a.types.items():
        if node != GRAPH_IN:
            continue
        dims = [a.env.concrete(d) for d in t.shape]
        if any(d is None for d in dims):
            return {
                "ok": False,
                "error": f"Input '{port}' has a dimension without an example value; set an example for its symbol",
                "seconds": 0.0,
            }
        shapes[port] = [int(d) for d in dims if d is not None]

    def run(device: str) -> Any:
        with torch.device(device), torch.no_grad():
            model = module.build_model().eval()
            inputs = []
            for p in a.definition.inputs if a.definition else []:
                dtype = getattr(torch, _TORCH_DTYPES[a.types[(GRAPH_IN, p.name)].dtype])
                inputs.append(torch.zeros(shapes[p.name], dtype=dtype))
            return model(*inputs)

    device = "meta"
    try:
        result = run("meta")
    except (NotImplementedError, RuntimeError) as meta_exc:
        largest = max((a.env.numel(t) or 0) for t in a.types.values()) if a.types else 0
        if largest > config.max_dry_run_elements:
            return {
                "ok": False,
                "device": "meta",
                "error": f"Meta run failed ({meta_exc}); the CPU fallback was "
                f"skipped because an activation has {largest:,} elements",
                "seconds": time.perf_counter() - started,
            }
        logger.debug("Meta dry-run failed (%s); retrying on CPU", meta_exc)
        device = "cpu"
        try:
            result = run("cpu")
        except _FORWARD_ERRORS as exc:
            return {
                "ok": False,
                "device": device,
                "error": f"{type(exc).__name__}: {exc}",
                "seconds": time.perf_counter() - started,
            }
    except (ValueError, TypeError, IndexError) as exc:
        return {
            "ok": False,
            "device": device,
            "error": f"{type(exc).__name__}: {exc}",
            "seconds": time.perf_counter() - started,
        }

    results = result if isinstance(result, tuple) else (result,)
    outputs: dict[str, list[int]] = {}
    mismatches = []
    for p, tensor in zip(a.definition.outputs if a.definition else [], results, strict=False):
        actual = list(tensor.shape)
        outputs[p.name] = actual
        src = a.output_sources.get(p.name)
        static = a.types.get(src.key) if src else None
        expected = [a.env.concrete(d) for d in static.shape] if static else None
        if expected is not None and expected != actual:
            mismatches.append({"output": p.name, "static": expected, "actual": actual})
    return {
        "ok": not mismatches,
        "device": device,
        "outputs": outputs,
        "mismatches": mismatches,
        "seconds": round(time.perf_counter() - started, 3),
    }
