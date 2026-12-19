# Module boundaries

Layers, lowest first. A module may import only from its own layer or a lower one. Upward needs go through a registry
(plugin hook) or a contract in `platform`.

## L0 `platform`: shared kernel (small on purpose)
`core/config`, `core/database` (Base, Alembic history, URL), `core/db`, `core/sql_store`, `core/exceptions`, `core/logging_config`, `core/background_jobs`,
`core/settings_catalog`, `core/storage`, `common/enums`, `utils`.
Rule: contains no product concepts (no "model", "dataset", "deployment"). Anything product-specific stays out.

## L1 `tenancy`: who is acting, in which project
`core/identity` (store, auth, oidc), `core/projects`, `core/project_templates`, `core/secrets`, `core/audit`,
`core/preferences`.
`auth <-> identity` is merged into one package, `store` below `auth` and `oidc`. The upward imports into the engine are gone
(the shared SQL foundation moved to `core/database`).

## L2 `engines`: ML implementations, pure libraries
| Module | Purpose | Notes |
|---|---|---|
| `core/lm` | corpus, preprocess, tokenizer, trainer, evaluate, optimize, serving for language models | |
| `core/model_studio` | graph IR, components, validator, codegen, graph trainer/eval/optimize | `lm <-> model_studio` is circular (see item 3) |
| `core/data_collection` | scrapers, polite HTTP, collector | |
| `core/datasets`, `core/model_import` | data and model ingestion | |
| `core/ml/inference` | batch inference over a stored model | moved from `core/inference` |
Rule: engines never import `pipeline_engine`, `api`, `controllers`. They report progress through `RunHooks`
(already the case for `lm`).

## L3 `engine`: pipeline kernel
`core/pipeline_engine` (orchestrator, executor, scheduler, control, artifact_resolver, stage_catalog, run_store),
`core/shared_memory_orchestration`, `core/execution` (workers, job queue; sees the executor only through `ports.EventEmitter`),
`core/compute`; `core/runs` (the pipeline/node/edge vocabulary, no logic) is imported by all of them.
Rule: never imports `core/stages` or `core/shared_memory_orchestration` (loaded by name, `plugins.py`); `handlers/registry.py` loads the stage handler factory by name, so the engine depends on
the contract `() -> {node type: BaseHandler}`. Public surface: `PipelineOrchestrator`, `controls`, `BaseHandler`,
`set_handler_factory`, the job/run models.

## L4 `features`: things built on runs and artifacts
`core/stages` (one stage handler per module: the adapters between a node and the engines), `core/registry`, `core/checkpoints`, `core/deployment`, `core/workspace` (overview, search, notifications, sidebar), `core/samples`, `core/labeling`, `core/inference` (batch job history), `core/rollouts`, `core/monitoring`, `core/sweeps`,
`core/automations`, `core/bundles`, `core/step_resources`, `core/reports`, `core/data_pipelines`, `core/data_sources`,
`core/training` (estimates), stage config shells.
Rule: may import L0 to L3. They must not import each other's private modules; today `rollouts` imports
`deployment`, `lm`, `monitoring`, `registry` and `monitoring` imports `deployment`, `evaluation`: acceptable
direction, keep it one way.

## L5 `delivery`
`api/routes`, `api/schemas`, `controllers`, `dependencies`, `main.py`, `seed`.
Rule: nothing below imports upward. `api/schemas` is a contract layer and may be imported by anyone (item 6).

## Frontend
`pages/<Feature>` own their screens; `components/`, `hooks/`, `services/api.jsx`, `utils/` are shared. Rules: a page
never imports another page; shared code never imports a page; backend data and option lists stay backend-driven
(`CLAUDE.md`).

## How the rules are enforced

`backend/.importlinter` holds one contract per layer (forbidden upward imports) plus "`core.ml` stays free of Model Studio
and the engine". CI job `architecture` runs `lint-imports`. The `ignored_imports` lines are the known violations: delete a
line when you fix it, never add one. Packages not listed in a layer (`core/models`, `core/tasks`, `core/rag`, legacy)
are unconstrained.
