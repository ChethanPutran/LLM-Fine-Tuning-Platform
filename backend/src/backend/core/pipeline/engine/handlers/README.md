# Pipeline handler contract

`base_handler.py` is what every stage handler extends: `BaseHandler`, progress reporting (`_report`, `stage_reporter`) and
the live-update `manager`. `registry.py` maps job types to node types and builds the handler for each node type.

The handlers themselves live in `core/features/stages/` (one module per stage), not here: a handler imports the engine and the
ML or data packages, and the engine must not import them. `registry.build_node_handlers()` loads
`backend.core.features.stages:build_node_handlers` by name; `set_handler_factory()` replaces it.

## Adding a stage handler

1. Add `core/features/stages/<stage>.py` with a `BaseHandler` subclass (thin: resolve defaults and paths, call the engine, report).
2. Register it in `core/features/stages/__init__.py::build_node_handlers` under its `NodeType`.
3. Follow the stage order in `AGENTS.md` section 7 (config model, implementation, artifact resolver, catalog, tests).

Keep handlers small: if one grows, move the logic into the relevant package and keep the handler an adapter.
