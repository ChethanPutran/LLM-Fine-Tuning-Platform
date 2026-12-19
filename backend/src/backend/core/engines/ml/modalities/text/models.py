"""Text-model helpers the neutral optimizer needs: GPT-2 layer swap and a tokenizer-based latency probe."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import torch.nn as nn
    from transformers import PreTrainedTokenizerBase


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


def latency_ms(model: nn.Module, tok: PreTrainedTokenizerBase, runs: int = 5) -> float:
    import torch

    enc = tok("The quick brown fox jumps over the lazy dog " * 4, return_tensors="pt")
    with torch.no_grad():
        model(**enc)
        t = time.perf_counter()
        for _ in range(runs):
            model(**enc)
    return round(1000 * (time.perf_counter() - t) / runs, 2)
