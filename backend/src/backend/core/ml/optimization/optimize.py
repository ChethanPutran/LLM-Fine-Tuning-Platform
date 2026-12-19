"""
Make a trained model smaller / faster for serving:

    quantization     int8 dynamic quantization of Linear layers (CPU inference)
    pruning          L1 magnitude pruning of Linear weights (made permanent)
    half_precision   store weights in bfloat16 (half the size on disk)

Reports size and latency before/after, and perplexity on a dataset if given.
"""

from __future__ import annotations

import json
import logging
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import torch.nn as nn
    from transformers import PreTrainedTokenizerBase
    from transformers.pytorch_utils import Conv1D

logger = logging.getLogger(__name__)

SUPPORTED = ("quantization", "pruning", "half_precision", "onnx")
# Optimizations only graph models have; a language model gets a clear error.
GRAPH_ONLY = ("onnx",)


QUANTIZED_FILE = "weights.quantized.pt"


def swap_conv1d(model: Any) -> None:
    """Replace transformers' Conv1D (GPT-2's transposed Linear) with nn.Linear so dynamic int8 can quantize it."""
    import torch.nn as nn

    try:
        from transformers.pytorch_utils import Conv1D
    except ImportError:
        return
    for module in list(model.modules()):
        for child_name, child in list(module.named_children()):
            if isinstance(child, Conv1D):
                lin = nn.Linear(child.weight.shape[0], child.weight.shape[1])
                lin.weight.data = child.weight.data.t().contiguous()
                lin.bias.data = child.bias.data
                setattr(module, child_name, lin)


def quantizable_layers(model: Any) -> list[str]:
    """Linear layers to quantize. The output head (often tied to the embeddings) stays in full precision:
    quantizing it per-tensor wrecks the vocabulary distribution."""
    import torch.nn as nn

    head = model.get_output_embeddings()
    return [n for n, m in model.named_modules() if isinstance(m, nn.Linear) and m is not head]


def normalize_optimization_type(optimization_type: str) -> str:
    kind = optimization_type.lower().replace("-", "_")
    if kind in ("fp16", "bf16", "half"):
        kind = "half_precision"
    if kind not in SUPPORTED:
        raise ValueError(f"Optimization {optimization_type!r} is not supported; use one of {SUPPORTED}")
    return kind


def _dir_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def _latency_ms(model: nn.Module, tok: PreTrainedTokenizerBase, runs: int = 5) -> float:
    import torch

    enc = tok("The quick brown fox jumps over the lazy dog " * 4, return_tensors="pt")
    with torch.no_grad():
        model(**enc)
        t = time.perf_counter()
        for _ in range(runs):
            model(**enc)
    return round(1000 * (time.perf_counter() - t) / runs, 2)


def optimize_model(
    input_model_path: str,
    output_dir: Path,
    optimization_type: str = "quantization",
    target_sparsity: float = 0.5,
    dataset_path: str | None = None,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    import torch
    import torch.nn as nn

    from backend.core.ml.modalities.text.evaluate import evaluate_language_model, load_model_any

    report = report or (lambda p, m: None)
    kind = normalize_optimization_type(optimization_type)
    if kind in GRAPH_ONLY:
        raise ValueError(
            f"{kind} export is available for models trained from a Model Studio graph; for language models use "
            "quantization, pruning or half_precision"
        )

    report(5, f"Loading {input_model_path}")
    model, tok, info = load_model_any(input_model_path)
    if info.get("format"):
        raise ValueError(f"{input_model_path} is already optimized ({info['format']})")
    size_before = _dir_size(Path(input_model_path))
    latency_before = _latency_ms(model, tok)
    output_dir.mkdir(parents=True, exist_ok=True)

    report(30, f"Applying {kind}")
    details: dict[str, Any] = {}
    if kind == "quantization":
        swap_conv1d(model)
        names = quantizable_layers(model)
        quantize_dynamic: Callable[..., nn.Module] = torch.ao.quantization.quantize_dynamic  # untyped in torch
        qmodel = quantize_dynamic(model, set(names), dtype=torch.qint8)
        # A state dict, loaded with weights_only=True into a freshly quantized model: no pickled classes (ISS-0003).
        torch.save(qmodel.state_dict(), output_dir / QUANTIZED_FILE)
        tok.save_pretrained(str(output_dir))
        model.config.save_pretrained(str(output_dir))
        out_info = {
            "format": "quantized_state_dict",
            "file": QUANTIZED_FILE,
            "layers": sorted(names),
            "conv1d_as_linear": True,
            "method": "dynamic_int8",
            "torch_version": torch.__version__,
        }
        result_model = qmodel
        details["quantized_layers"] = sum(
            1 for m in qmodel.modules() if "Quantized" in type(m).__name__ or "quantized" in type(m).__module__
        )
    elif kind == "pruning":
        import torch.nn.utils.prune as prune

        layers: list[tuple[nn.Linear | Conv1D, str]] = [(m, "weight") for m in model.modules() if isinstance(m, nn.Linear)]
        try:
            from transformers.pytorch_utils import Conv1D

            layers += [(m, "weight") for m in model.modules() if isinstance(m, Conv1D)]
        except ImportError:
            logger.debug("transformers has no Conv1D; pruning only nn.Linear layers")
        get_output_embeddings: Callable[[], nn.Module | None] = model.get_output_embeddings  # untyped
        head = get_output_embeddings()
        layers = [(m, n) for m, n in layers if m is not head]
        prune.global_unstructured(layers, pruning_method=prune.L1Unstructured, amount=float(target_sparsity))
        remove_reparametrization: Callable[[nn.Module, str], nn.Module] = prune.remove  # untyped in torch
        for m, n in layers:
            remove_reparametrization(m, n)
        zeros = sum(int((m.weight == 0).sum()) for m, _ in layers)
        total = sum(m.weight.numel() for m, _ in layers)
        model.save_pretrained(str(output_dir), safe_serialization=True)
        tok.save_pretrained(str(output_dir))
        out_info = {"format": "pruned", "method": "global_l1_unstructured", "target_sparsity": target_sparsity}
        details["sparsity"] = round(zeros / max(1, total), 4)
        details["pruned_layers"] = len(layers)
        result_model = model
    else:
        model = model.to(torch.bfloat16)
        model.save_pretrained(str(output_dir), safe_serialization=True)
        tok.save_pretrained(str(output_dir))
        out_info = {"format": "half_precision", "dtype": "bfloat16"}
        result_model = model.float()

    (output_dir / "optimization.json").write_text(json.dumps(out_info, indent=2), encoding="utf-8")
    if (Path(input_model_path) / "training_summary.json").exists():
        shutil.copy(Path(input_model_path) / "training_summary.json", output_dir / "source_training_summary.json")

    report(70, "Measuring the optimized model")
    size_after = _dir_size(output_dir)
    latency_after = _latency_ms(result_model, tok)
    metrics = {
        "size_before_mb": round(size_before / 1e6, 2),
        "size_after_mb": round(size_after / 1e6, 2),
        "compression_ratio": round(size_before / max(1, size_after), 2),
        "latency_before_ms": latency_before,
        "latency_after_ms": latency_after,
        "speedup": round(latency_before / max(latency_after, 1e-6), 2),
        **details,
    }
    if dataset_path:
        report(80, "Comparing perplexity before/after")
        try:
            before = evaluate_language_model(input_model_path, dataset_path, max_batches=10)["metrics"]
            after = evaluate_language_model(str(output_dir), dataset_path, max_batches=10)["metrics"]
            metrics["perplexity_before"] = before["perplexity"]
            metrics["perplexity_after"] = after["perplexity"]
        except (OSError, ValueError, RuntimeError, KeyError) as exc:  # missing/unreadable data or model
            logger.warning("Could not compare perplexity: %s", exc)
            metrics["perplexity_note"] = f"could not compare perplexity: {exc}"
    return {
        "model_path": str(output_dir),
        "output_path": str(output_dir),
        "optimization_type": kind,
        "format": out_info["format"],
        "metrics": metrics,
    }
