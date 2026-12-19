# `backend.core`

The domain logic of Modelwright. API routes and controllers stay thin and call into these packages.

## Layout: one folder per layer

Lowest first. A package may import its own layer and lower ones; `backend/.importlinter` (CI job `architecture`)
rejects upward imports. Put a new package in the folder of the lowest layer it can live in.

| Folder | Layer | What lives here |
|---|---|---|
| [`platform/`](platform/README.md) | L0 | settings, database and migrations, artifact storage, logging, background jobs |
| [`tenancy/`](tenancy/README.md) | L1 | identity and auth, projects, secrets, audit, preferences |
| [`engines/`](engines/README.md) | L2 | ML (`ml`: modalities, tasks, training, serving), Model Studio, data collection, datasets, model import, the run vocabulary |
| [`pipeline/`](pipeline/README.md) | L3 | the pipeline engine: orchestrator, executor, scheduler, run controls, workers, compute, step resources |
| [`features/`](features/README.md) | L4 | stage handlers and everything built on runs: registry, deployment, rollouts, monitoring, sweeps, labeling... |

Delivery (`backend/api`, `controllers`, `dependencies`, `main.py`, `seed`) sits above all of them.
`models/`, `tasks/` and `rag/` are legacy and outside the layers (see their READMEs).

The rules and the reasons are in `docs/architecture/module-boundaries.md`; ownership in
`docs/architecture/team-ownership.md` and `.github/CODEOWNERS`.

## READMEs

Every package has a README.md. Text above the `module-facts` marker is written by hand; the block below it (files,
public interface, dependencies, users, settings, tests) is generated from the code:

```bash
python3 scripts/module_readmes.py           # refresh after moving or adding modules
python3 scripts/module_readmes.py --check   # exit 1 if one is out of date
```
