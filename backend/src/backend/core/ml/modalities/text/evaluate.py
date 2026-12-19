"""Evaluate a language model on a dataset: loss, perplexity, token accuracy, samples."""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from backend.core.ml.runtime.records import resolve_split

from .corpus import load_texts
from .trainer import generate_samples

if TYPE_CHECKING:
    from transformers import PreTrainedModel, PreTrainedTokenizerBase

logger = logging.getLogger(__name__)

IGNORE_INDEX = -100  # label of positions the loss skips (padding, unmasked tokens)


def load_model_any(model_path: str) -> tuple[PreTrainedModel, PreTrainedTokenizerBase, dict[str, Any]]:
    """Load a model saved by training/fine-tuning (save_pretrained) or by optimization."""
    import json

    import torch
    from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForMaskedLM, AutoTokenizer

    path = Path(model_path)
    tok = AutoTokenizer.from_pretrained(model_path)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token or tok.unk_token
    info_file = path / "optimization.json"
    info = json.loads(info_file.read_text()) if info_file.exists() else {}
    if info.get("format") == "quantized_state_dict":
        from backend.core.ml.optimization.optimize import swap_conv1d

        cfg = AutoConfig.from_pretrained(model_path)
        masked = any(a.endswith("ForMaskedLM") for a in (cfg.architectures or []))
        auto_class: Any = AutoModelForMaskedLM if masked else AutoModelForCausalLM  # from_config is untyped
        model = auto_class.from_config(cfg)
        if info.get("conv1d_as_linear"):
            swap_conv1d(model)
        quantize: Any = torch.ao.quantization.quantize_dynamic  # untyped in torch
        model = quantize(model, set(info.get("layers") or []), dtype=torch.qint8)
        model.load_state_dict(torch.load(path / info["file"], weights_only=True, map_location="cpu"))
    elif info.get("format") == "torch_module":
        # Older optimized models were whole pickled modules (ISS-0003). Only files this platform wrote get here;
        # re-run optimization to get the safe format.
        logger.warning("Loading a pickled model from %s; re-run optimization to replace it", path)
        model = torch.load(path / info["file"], weights_only=False, map_location="cpu")
    else:
        cfg = AutoConfig.from_pretrained(model_path)
        masked = any(a.endswith("ForMaskedLM") for a in (cfg.architectures or []))
        auto = AutoModelForMaskedLM if masked else AutoModelForCausalLM
        model = auto.from_pretrained(model_path)
        if info.get("format") == "half_precision":
            model = model.float()  # CPU kernels for fp16/bf16 are slow or missing
    model.eval()
    return model, tok, info


def evaluate_language_model(
    model_path: str,
    dataset_path: str,
    max_length: int = 128,
    batch_size: int = 8,
    max_batches: int = 50,
    prompts: list[str] | None = None,
    text_field: str | None = None,
    report: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    import torch
    from transformers import DataCollatorForLanguageModeling

    from .trainer import _tokenized_dataset

    report = report or (lambda p, m: None)
    report(5, f"Loading model {model_path}")
    model, tok, info = load_model_any(model_path)
    masked = "MaskedLM" in type(model).__name__
    # Held-out data first: the test split (never trained on), then validation, then everything.
    split = next((s for s in ("test", "validation") if resolve_split(dataset_path, s)), None)
    texts = load_texts(dataset_path, split=split, field=text_field, min_chars=20)
    if not texts and split:
        split = None  # empty validation split: fall back to all data
        texts = load_texts(dataset_path, field=text_field, min_chars=20)
    if not texts:
        raise ValueError(f"No evaluation text in {dataset_path}")
    report(20, f"Evaluating on {len(texts)} texts ({split or 'all data'})")
    ds, _ = _tokenized_dataset(texts, tok, max_length, "masked" if masked else "causal")
    collator = DataCollatorForLanguageModeling(tok, mlm=masked, mlm_probability=0.15)
    torch.manual_seed(0)

    total_loss, total_tokens, correct = 0.0, 0, 0
    started = time.time()
    batches = [ds[i : i + batch_size] for i in range(0, len(ds), batch_size)][:max_batches]
    with torch.no_grad():
        for b, batch in enumerate(batches):
            features = [{"input_ids": ids} for ids in batch["input_ids"]]
            inputs = collator(features)
            out = model(input_ids=inputs["input_ids"], labels=inputs["labels"])
            labels = inputs["labels"]
            logits = out.logits
            if not masked:  # shift for next-token prediction
                logits, labels = logits[:, :-1], labels[:, 1:]
            mask = labels != IGNORE_INDEX
            n = int(mask.sum())
            total_loss += float(out.loss) * n
            total_tokens += n
            correct += int((logits.argmax(-1)[mask] == labels[mask]).sum())
            report(20 + 60 * (b + 1) / len(batches), f"Batch {b + 1}/{len(batches)}")
    seconds = time.time() - started
    loss = total_loss / max(1, total_tokens)
    metrics = {
        "loss": round(loss, 4),
        "perplexity": round(math.exp(min(20, loss)), 2),
        "token_accuracy": round(correct / max(1, total_tokens), 4),
        "evaluated_tokens": total_tokens,
        "tokens_per_second": round(total_tokens / max(seconds, 1e-6), 1),
        "objective": "masked" if masked else "causal",
    }
    samples = []
    if not masked:
        report(85, "Generating samples")
        prompts = prompts or [" ".join(texts[0].split()[:6]), " ".join(texts[-1].split()[:6])]
        samples = generate_samples(model, tok, prompts)
    return {
        "metrics": metrics,
        "samples": samples,
        "model_path": model_path,
        "dataset_path": dataset_path,
        "split": split or "all",
        "model_format": info.get("format", "hf"),
    }
