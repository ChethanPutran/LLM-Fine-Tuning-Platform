# Team ownership (proposed)

Ownership is by layer and feature; "owner" is a team role, not a person. Review rule: changes to a module need
the owner's review; changes to the contract of a lower layer need the owners of every consumer.

| Team | Owns | Public interface | May depend on |
|---|---|---|---|
| Platform | `config`, `db`, `sql_store`, `storage`, `background_jobs`, `exceptions`, scripts, CI, docker | settings, DB session, store helpers | nothing internal |
| Identity and tenancy | `identity`, `auth`, `oidc`, `projects`, `secrets`, `audit`, `workspace` | `current_project`, `require(action)`, secret resolver | Platform |
| Data | `data_collection`, `datasets`, `data_sources`, `data_pipelines`, `samples`, `labeling` | dataset/artifact records, scraper registry | Platform, Tenancy |
| LM and training | `lm`, `training`, stage config shells, `checkpoints`, `sweeps` | `RunHooks`, trainer entry points | Platform, Runs contracts |
| Model Studio | `model_studio`, `model_import` | MGIR, `/model-studio/*` | Platform, LM (until item 3 lands) |
| Pipeline engine | `pipeline_engine`, `shared_memory_orchestration`, `execution`, `compute`, `runs` contracts | `PipelineOrchestrator`, handler registry, run controls | Platform |
| Serving and release | `deployment`, `inference`, `registry`, `rollouts`, `monitoring`, `bundles` | deploy/rollout APIs, registry records | Platform, Runs, Engines |
| API and delivery | `api`, `controllers`, `dependencies`, `seed`, `main.py` | OpenAPI | everything below |
| Frontend | `frontend/` | `services/api.jsx` only | the OpenAPI contract |

CODEOWNERS (to add with Step A):
```
/backend/src/backend/core/pipeline_engine/  @org/engine
/backend/src/backend/core/lm/               @org/lm
/frontend/                                  @org/frontend
```
(Replace the team handles; the repo has none today.)
