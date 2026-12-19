"""Plug-ins the engine loads by name, so it does not import the packages that implement them.

The engine sits below the stages and the Redis backend in the dependency order (docs/architecture/module-boundaries.md);
it depends on the contract (a handler factory, a `NodeDispatcher`) and loads the implementation from a "module:attribute"
string. The names are constants next to the code that uses them.
"""

from __future__ import annotations

import importlib
from typing import Any, Protocol


class NodeDispatcher(Protocol):
    """Runs a node's handler somewhere else (the Redis-backed workers) and returns its result."""

    async def start(self) -> None: ...

    async def stop(self) -> None: ...

    async def dispatch(self, node_type: str, job: Any) -> Any: ...


def load_named(spec: str) -> Any:
    """The attribute `spec` names, as "package.module:attribute"."""
    module_name, _, attribute = spec.partition(":")
    return getattr(importlib.import_module(module_name), attribute)
