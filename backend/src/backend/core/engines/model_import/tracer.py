"""Record a model's dataflow by running it once on the meta device (no weights, no memory, no arithmetic).

``torch.fx`` cannot trace most Hugging Face models (their forward branches on Python values), so the model is run on
meta tensors instead, with two recorders:

- forward hooks on the *units*: modules that become one node (a library layer with a component, or a module kept
  whole as an external node: one whose class name says attention, or one that owns weights directly, or a leaf with
  no component). Calls inside a unit are not recorded;
- a ``TorchFunctionMode`` that records tensor functions called outside units (a residual ``+``, ``x[:, 0]``).

Each recorded tensor remembers the call that produced it, so every call knows where its tensor inputs come from. A
tensor that no graph input reaches (a position table, a constant mask) is a *constant*: calls on constants only are
dropped, and a call that mixes graph tensors with constants keeps only its graph inputs as edges.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import torch
from torch import nn
from torch.overrides import TorchFunctionMode
from torch.utils._pytree import tree_leaves

from backend.core.engines.model_import.mapping import is_mappable_type

GRAPH_INPUT = -1  # producer index of a graph input


@dataclass
class Source:
    """Where a tensor comes from: a graph input (``call`` = GRAPH_INPUT, ``name``) or output ``index`` of a call."""

    call: int
    index: int = 0
    name: str = ""


@dataclass
class Call:
    """One recorded unit call or tensor function."""

    kind: str  # "module" | "function"
    target: str  # module path, or function name
    module: nn.Module | None
    args: tuple[Any, ...]
    kwargs: dict[str, Any]
    inputs: list[Source]  # graph tensors among the arguments, in order
    tensor_args: int  # all tensor arguments, graph or constant
    outputs: list[torch.Tensor] = field(default_factory=list)
    absorbed: int = 0  # weights of dropped constant-only calls whose results this call uses (a position table)


@dataclass
class Trace:
    calls: list[Call]
    inputs: dict[str, torch.Tensor]
    outputs: dict[str, Source]  # graph output name -> source
    output_tensors: dict[str, torch.Tensor]


def is_unit(module: nn.Module, root: nn.Module) -> bool:
    """Whether a module becomes one node: a library layer, an attention block, or a module that owns weights
    directly. Other modules (containers, a weightless activation class) are looked into."""
    if module is root or isinstance(module, nn.ModuleList | nn.ModuleDict | nn.Sequential):
        return False
    if is_mappable_type(module) or "attention" in type(module).__name__.lower():
        return True
    return any(p is not None for p in module._parameters.values())


class _Recorder(TorchFunctionMode):
    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.calls: list[Call] = []
        self.sources: dict[int, Source] = {}
        self.keep: list[torch.Tensor] = []  # recorded tensors stay alive, so their ids are not reused
        self.constant_weights: dict[int, int] = {}  # constant tensor id -> weights of the calls that made it

    def track(self, tensor: torch.Tensor, source: Source) -> None:
        self.sources[id(tensor)] = source
        self.keep.append(tensor)

    def graph_inputs(self, values: Any) -> tuple[list[Source], int]:
        tensors = [v for v in tree_leaves(values) if isinstance(v, torch.Tensor)]
        return [self.sources[id(t)] for t in tensors if id(t) in self.sources], len(tensors)

    def add(self, call: Call, result: Any) -> None:
        outputs = [t for t in tree_leaves(result) if isinstance(t, torch.Tensor)]
        arguments = [t for t in tree_leaves((call.args, call.kwargs)) if isinstance(t, torch.Tensor)]
        weights = sum(self.constant_weights.get(id(t), 0) for t in arguments if id(t) not in self.sources)
        if call.module is not None:
            weights += sum(p.numel() for p in call.module.parameters()) if not call.inputs else 0
        if not call.inputs:  # only constants in: a constant out, carrying the weights that made it
            for tensor in outputs[:1]:
                if weights:
                    self.constant_weights[id(tensor)] = weights
                    self.keep.append(tensor)
            return
        if not outputs:
            return
        call.absorbed = weights
        index = len(self.calls)
        call.outputs = outputs
        self.calls.append(call)
        for position, tensor in enumerate(outputs):
            self.track(tensor, Source(index, position))

    def __torch_function__(self, func: Any, types: Any, args: tuple[Any, ...] = (), kwargs: Any = None) -> Any:
        kwargs = kwargs or {}
        result = func(*args, **kwargs)
        if self.depth == 0:
            inputs, count = self.graph_inputs((args, kwargs))
            name = getattr(func, "__name__", str(func))
            self.add(Call("function", name, None, args, kwargs, inputs, count), result)
        return result


def record(model: nn.Module, inputs: dict[str, torch.Tensor]) -> Trace:
    """Run ``model(**inputs)`` on meta tensors and return its calls in execution order."""
    recorder = _Recorder()
    pending: dict[int, list[tuple[list[Source], int]]] = {}
    paths = {id(m): name for name, m in model.named_modules()}

    def before(module: nn.Module, args: tuple[Any, ...], kwargs: dict[str, Any]) -> None:
        if recorder.depth == 0:
            pending.setdefault(id(module), []).append(recorder.graph_inputs((args, kwargs)))
        recorder.depth += 1

    def after(module: nn.Module, args: tuple[Any, ...], kwargs: dict[str, Any], result: Any) -> None:
        recorder.depth -= 1
        if recorder.depth == 0:
            sources, count = pending[id(module)].pop()
            call = Call("module", paths[id(module)], module, args, kwargs, sources, count)
            recorder.add(call, result)

    handles = []
    for module in model.modules():
        if is_unit(module, model):
            handles.append(module.register_forward_pre_hook(before, with_kwargs=True))
            handles.append(module.register_forward_hook(after, with_kwargs=True))
    for name, tensor in inputs.items():
        recorder.track(tensor, Source(GRAPH_INPUT, name=name))
    try:
        with recorder, torch.no_grad():
            result = model(**inputs)
    finally:
        for handle in handles:
            handle.remove()
    output_tensors = _named_outputs(result)
    outputs = {name: recorder.sources[id(t)] for name, t in output_tensors.items() if id(t) in recorder.sources}
    return Trace(recorder.calls, inputs, outputs, output_tensors)


def _named_outputs(result: Any) -> dict[str, torch.Tensor]:
    """Graph outputs: a tensor (``out``), the tensors of a dict-like output (Hugging Face ``ModelOutput``) by key, or
    of a tuple (``out1``, ``out2``, ...)."""
    if isinstance(result, torch.Tensor):
        return {"out": result}
    if hasattr(result, "items"):
        return {str(k): v for k, v in result.items() if isinstance(v, torch.Tensor)}
    if isinstance(result, tuple | list):
        return {f"out{i + 1}": v for i, v in enumerate(result) if isinstance(v, torch.Tensor)}
    return {}
