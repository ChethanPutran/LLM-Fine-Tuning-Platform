# Architecture overview (restructuring analysis, 2026-12-19)

Status: **proposal, nothing moved yet.** Figures come from an AST scan of `backend/src/backend` (467 Python files,
about 87k lines) and a listing of `frontend/src` (about 320 files). The scan counts `from backend... import` edges
only; it does not follow relative imports (the code base uses absolute imports) or dynamic imports.

## What exists

| Area | Size | Shape |
|---|---|---|
| `core/` | 308 files, 49.7k lines, 49 packages + 13 loose modules | Already one package per subsystem |
| `api/` | 91 files, 19k lines | Routes and `schemas/`, one module per area |
| `controllers/`, `dependencies/` | 28 files | Glue between routes and core |
| `seed/` | 11 files | Demo data |
| `frontend/src/pages` | 31 page folders, 195 files | One folder per screen, already feature-shaped |
| `backend/tests` | one folder per area | Mirrors core |

## Findings

1. **The folder structure is mostly right.** `core/` is already organised by subsystem and the frontend is already
   organised by screen. A wholesale move would churn about 1,000 files and every import for little gain.
2. **The real problem is the dependency direction, not the folders.** There are 19 mutual (circular) package pairs.
   Almost all run through `core/pipeline_engine`, which is both the kernel (scheduling, run control) and the owner of
   every stage handler, so it imports the whole product, and the product imports it back.
3. **`core/` is flat.** 49 siblings give no signal about which are platform code, which are ML engines and which are
   product features on top of runs.
4. **The platform kernel is not separated.** `config`, `db`, `sql_store`, `exceptions`, `logging_config`,
   `background_jobs` sit loose in `core/` beside `identity`, `auth`, `projects`, `oidc`.
5. **Dead-ish packages.** `core/models`, `core/tasks`, `core/rag`, and the tiny shells `core/finetuning`,
   `core/optimization`, `core/preprocessing`, `core/tokenization`, `core/evaluation` (17 to 350 lines, mostly
   `config.py`). `AGENTS.md` says legacy code stays until asked; this plan does not delete any of it.

## Recommendation

Keep it a **modular monolith** (one deployable API, with the worker and deploy-runner entry points that already
exist). Do it in two steps:

- **Step A (small, safe, high value):** break the cycles by fixing the dependency direction, then enforce it in CI with
  `import-linter`. No files change location except the handlers listed in `migration-map.md`.
- **Step B (optional, mechanical):** group `core/` into layer folders. It only pays off after Step A, because layers
  are meaningless while cycles exist. It is a pure rename plus import rewrite.

Frontend: leave the page-per-feature layout; add an ESLint boundary rule (pages must not import other pages).

See `module-boundaries.md`, `dependency-graph.md`, `migration-map.md`, `team-ownership.md`.
