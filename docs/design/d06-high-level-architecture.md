# D06: High-level architecture

Purpose: define the platform's containers, what each one owns, how they talk (sync, async, events), and how the current repository maps onto them.

Status: draft

This document and [d07](d07-module-architecture.md) and [d08](d08-technology-choices.md) are the authoritative statement of the shared architecture baseline. Other documents refine parts of it: graph IR [d09](d09-graph-ir.md), editor [d10](d10-visual-editor.md), data [d11](d11-data-pipeline-architecture.md), codegen [d12](d12-codegen-and-sync.md), training [d13](d13-training-execution.md), distribution [d14](d14-distributed-orchestration.md), scheduling [d15](d15-scheduling-and-recovery.md), storage [d16](d16-storage-and-experiments.md), security [d17](d17-security-and-isolation.md), API and plugins [d18](d18-api-and-plugins.md).

## 1. Architectural decisions in one page

| # | Decision | Alternatives considered | Why |
|---|---|---|---|
| AD1 | **Evolve** the repository: keep the FastAPI control plane and React frontend; the existing stage pipeline engine becomes the *workflow graph* layer | Rewrite from scratch; adopt an existing platform (ClearML, Kubeflow) and add a UI | The audit shows working, tested orchestration, controls, a worker pool and a stage catalog. A rewrite discards that. Adopting a platform would lock the core abstractions (graphs, runs) to someone else's model. |
| AD2 | **Three separate graph types**: model graph (MGIR), data pipeline graph, workflow graph. One editor framework | One universal graph | The spec requires data graphs and model graphs to be separate (constraint 5). Their semantics differ: tensors vs. datasets vs. jobs. |
| AD3 | **Platform-owned typed IR (MGIR)** stored as versioned JSON; lowered to PyTorch source; `torch.fx`/`torch.export` for import; `torch.export`/ONNX for export | ONNX as the source format; `torch.fx` as the source format | Needs UI metadata, symbolic shapes, subgraphs and custom-code nodes that neither ONNX nor fx represent well (see [d08](d08-technology-choices.md) §2). |
| AD4 | **Architecture ≠ training recipe ≠ run spec** | Single config (what the repo does today) | Spec constraint 6; makes reuse and comparison possible. |
| AD5 | **PyTorch first**; other backends later through MGIR lowering | Multi-backend from day one | Cost; almost all research code is PyTorch. |
| AD6 | **Execution via a run abstraction** with pluggable *backends*: local worker pool (existing), Ray (distributed), Kubernetes via KubeRay (cluster), Flower (federated, later) | Kubernetes only; Slurm only | Must scale from a laptop to a cluster (constraint 10) without forcing Kubernetes on a laptop. |
| AD7 | **Postgres** for metadata, **S3-compatible** store (MinIO locally) for blobs, **Redis** for events, controls and queues | Redis for everything (today); SQLite | Today's run state lives in memory or Redis only and is not durable or queryable ([01-audit.md](01-audit.md)). |
| AD8 | **MLflow behind a platform interface** for tracking and registry | W&B, ClearML, our own | Open source, self-hostable, already a dependency; the interface keeps us able to swap. |
| AD9 | **Plugins** are Python packages with entry points plus a manifest; the UI renders from schemas served by the backend | Code-registered handlers (today); JS plugins | `GET /pipelines/stages` already proves that UI driven by backend-served schemas works. |
| AD10 | **User code never runs in the API process.** It runs in per-run containers (gVisor where possible) | Run in the worker process (today) | Security (constraint 3 implies arbitrary code). |

## 2. System context

```mermaid
flowchart LR
  user([ML engineer / researcher / data scientist])
  admin([Platform admin])
  subgraph platform[Visual ML Platform]
    direction TB
    ui[Web UI]
    cp[Control plane]
    exec[Execution plane]
  end
  idp[(Identity provider: OIDC)]
  hub[(Public sources: HF Hub, Kaggle, URLs)]
  ext[(External storage: S3, GCS, Azure)]
  compute[(Compute: laptop, GPU servers, cloud VMs, Kubernetes, Slurm)]
  reg[(Container registry)]
  targets[(Deployment targets: Docker host, Kubernetes, edge devices)]
  label[(Labeling tools: Label Studio, CVAT)]

  user --> ui
  admin --> ui
  ui <--> cp
  cp --> idp
  cp --> hub
  cp --> ext
  cp --> label
  cp --> exec
  exec --> compute
  exec --> reg
  cp --> targets
```

## 3. Container diagram

```mermaid
flowchart TB
  subgraph FE[Frontend shell: React + MUI + React Flow + Monaco]
    DS[Data Studio]
    MS[Model Studio]
    TS[Training Studio]
    EX[Experiments]
    DEP[Eval / Deploy]
  end

  subgraph CP[Control plane: FastAPI, stateless, N replicas]
    GW[API gateway layer: auth, REST, WebSocket]
    PRJ[Projects and access]
    GE[Graph engine: MGIR store, shape inference, validation, codegen]
    DE[Data engine: datasets, manifests, connectors, data graphs]
    WF[Workflow engine: evolved engine]
    RM[Run manager: run specs, state machine]
    SCH[Resource scheduler: inventory, placement, quotas]
    TR[Tracking and registry facade]
    PR[Plugin registry]
    EV[Event bus adapter + outbox relay]
  end

  subgraph ST[Storage]
    PG[(Postgres: metadata, lineage)]
    OS[(Object store: S3 / MinIO)]
    RD[(Redis: streams, controls, caches)]
    MLF[(MLflow server, backed by Postgres + object store)]
  end

  subgraph XP[Execution plane]
    LP[Local backend: worker pool via Redis Streams]
    RAY[Ray backend: Ray cluster / KubeRay]
    FL[Federated backend: Flower server, later]
    AG[Node agents on remote machines]
    SB[Run sandboxes: containers, gVisor; platform_runtime inside]
    VAL[Validation sandboxes: warm pool for custom-code shape inference]
  end

  FE <-->|REST + WebSocket| GW
  GW --> PRJ & GE & DE & WF & RM & TR & PR
  GE & DE & WF & RM & PRJ & PR --> PG
  DE --> OS
  RM --> SCH
  SCH --> LP & RAY & FL
  LP --> AG
  AG --> SB
  RAY --> SB
  SB -->|metrics, logs, events| RD
  SB -->|checkpoints, artifacts| OS
  SB -->|params, metrics| MLF
  GE --> VAL
  EV <--> RD
  EV --> GW
  TR --> MLF
```

The control plane is **one deployable FastAPI application** organised as internal modules with explicit interfaces, not microservices. It is stateless: all state is in Postgres, Redis or the object store, so it can run as N replicas. Splitting a module into its own service later, such as the graph engine for CPU-heavy validation, is possible because modules only call each other through the Python interfaces listed in §4 and through events.

### 3.1 Deployment profiles

| Profile | What runs | For |
|---|---|---|
| **Laptop** | `docker compose`: api, frontend, postgres, minio, redis, mlflow, 1–N local workers. Sandboxes are plain Docker containers (runc), with gVisor optional | Individual users. This is the default `docker compose up`. |
| **Team server** | Same, plus node agents on other machines, gVisor enforced, Ray head on the GPU server | Small labs |
| **Cluster** | Helm chart: control plane on Kubernetes, KubeRay operator, Kueue for quota, external Postgres/S3 | Organisations |

The existing `docker-compose.yml` (redis, coordinator, worker, api) is the seed of the laptop profile.

## 4. Component responsibilities and interface contracts

"Owns" means: the only component that writes the named data. Everything else reads through the owner's interface or subscribes to its events.

| Component | Owns | Sync interface (called by) | Async: emits | Async: consumes |
|---|---|---|---|---|
| **API gateway** | Nothing persistent; sessions via OIDC tokens | REST `/api/v1/*`, WebSocket `/ws/*` (frontend) | none | All `*.changed`/progress events, fanned out to subscribed sockets |
| **Projects and access** | `org`, `user`, `project`, `membership`, API tokens | `get_project`, `check_access(principal, resource, action)` | `project.created` | none |
| **Graph engine** | `graph`, `graph_version` (MGIR documents), component catalog snapshot, validation reports | `create/update/commit graph`, `validate(graph_version) → report` (sync for small graphs, <500 ms target; async job for custom-code inference), `generate_code(graph_version) → source bundle`, `import_module(source, entry) → graph` (async) | `graph.version_committed`, `graph.validated` | `plugin.installed` (refresh catalog) |
| **Data engine** | `dataset`, `dataset_version` (manifest URIs + hashes), `connector`, data-graph definitions, dataset profiles | `register/import dataset`, `preview`, `profile`, `get_manifest(version)`, data-graph CRUD | `dataset.version_created`, `dataset.profiled` | `run.succeeded` for data-graph runs (to register output versions) |
| **Workflow engine** (evolved `engine`) | Workflow/data-graph *executions*: node states, retries, artifact wiring between steps | `start_execution(graph, params)`, `control(execution, scope, action)` (pause/resume/stop, today's `RunControls`) | `execution.node_state_changed`, `execution.finished` | `run.state_changed` for nodes that are runs |
| **Run manager** | `run`, `run_spec`, `training_recipe`, run state machine, `checkpoint` index | `submit_run(spec) → run_id` (sync, returns immediately), `get_run`, `control_run(action)`, `resume_from(checkpoint)` | `run.submitted`, `run.state_changed`, `run.checkpoint_saved` | `sched.allocated`, `sched.preempted`, `worker.lost`, runtime events from sandboxes |
| **Resource scheduler** | `compute_pool`, `node` inventory, `allocation`, quotas, cost meters | `estimate(spec) → resources`, `quote(spec)` (sync) | `sched.allocated`, `sched.released`, `sched.preempted`, `node.joined`/`node.lost` | `run.submitted`, `run.state_changed`, agent heartbeats |
| **Execution backends** (local, Ray, Kubernetes, Flower) | Their own native state (Ray jobs, pods); mapped back to run IDs | `launch(allocation, run_spec) → handle`, `signal(handle, action)`, `status(handle)` (internal, called by the scheduler and run manager) | `backend.launched`, `backend.exited(code)` | none |
| **Sandboxes / `platform_runtime`** | Nothing durable; write checkpoints and artifacts to the object store with scoped credentials | Reads the run bundle (generated code, recipe, manifest URIs) | `runtime.metric`, `runtime.log`, `runtime.progress`, `runtime.checkpoint` (to Redis streams); MLflow API calls | Control keys (pause/stop) polled from Redis, as today's `control.py` does |
| **Tracking and registry facade** | `model_version` links (platform ↔ MLflow IDs), lineage edges | `log_*`, `compare(runs)`, `register_model(run, artifact)`, `promote(stage)` | `model.registered`, `model.promoted` | `run.succeeded` (auto-log the final record) |
| **Plugin registry** | `plugin`, `plugin_version`, component/stage/connector manifests | `list_components(kind)`, `get_schema(id)`; this generalises `GET /pipelines/stages` | `plugin.installed`, `plugin.disabled` | none |
| **Deployment service** (module H) | `deployment`, `endpoint`, batch-inference jobs | `deploy(model_version, target)`, `undeploy` | `deployment.state_changed` | `model.promoted` (optional auto-deploy) |

### 4.1 Communication rules

1. **Frontend → control plane:** REST for commands and queries; one multiplexed WebSocket per client for events. The repo has `/ws/client/{id}`, `/ws/executions/{id}` and `/ws/jobs/{id}`; these are kept and extended with topic subscription.
2. **Commands are sync, work is async.** Any operation that can take more than about 1 s (training, import, profiling, custom-code shape inference) returns a resource ID immediately, and its progress arrives as events.
3. **Events:**
   - Redis Streams, one stream per domain (`ev.graph`, `ev.data`, `ev.run`, `ev.sched`), plus two high-volume streams per run, `run:{id}:metrics` and `run:{id}:events`, that carry the `runtime.*` events ([d13](d13-training-execution.md) §10, [d14](d14-distributed-orchestration.md)), consumer groups per subscriber;
   - at-least-once delivery, so consumers are idempotent and keyed by `event_id`;
   - this reuses the streams/consumer-group/lease machinery in `core/pipeline/engine/orchestration/shared_memory.py`;
   - state changes are written to Postgres and to an `outbox` table in one transaction, and a relay publishes them, so the database and the events never disagree.
4. **Envelope:** every event has the same envelope:

   ```json
   {"event_id": "uuid", "type": "run.state_changed", "version": 1,
    "occurred_at": "2026-12-17T10:00:00Z", "project_id": "…",
    "subject": {"kind": "run", "id": "…"}, "data": {"from": "queued", "to": "running"},
    "trace_id": "…"}
   ```

5. **Controls** (pause/resume/stop) stay on the existing `RunControls` design: a Redis hash read by running code at safe points. The scopes are generalised from `execution/node/scraper` to `execution/node/run/worker`.
6. **Bulk data never goes through the control plane.** Sandboxes read and write the object store directly with short-lived, prefix-scoped credentials (STS or MinIO policies), and the API hands out pre-signed URLs to the browser for uploads and previews.
7. **Execution plane → control plane** uses only Redis streams (events, metrics, logs), the object store, and a narrow authenticated *runtime API* (`/api/v1/runtime/*`: fetch run bundle, report final status). Sandboxes hold no database credentials.

## 5. Core objects and how they compose

```mermaid
erDiagram
  PROJECT ||--o{ GRAPH : contains
  GRAPH ||--o{ GRAPH_VERSION : "immutable versions"
  PROJECT ||--o{ DATASET : contains
  DATASET ||--o{ DATASET_VERSION : "content-addressed"
  PROJECT ||--o{ TRAINING_RECIPE : contains
  RUN_SPEC }o--|| GRAPH_VERSION : "model (kind=model)"
  RUN_SPEC }o--o{ DATASET_VERSION : inputs
  RUN_SPEC }o--o| TRAINING_RECIPE : "recipe version"
  RUN_SPEC }o--|| COMPUTE_SPEC : resources
  RUN_SPEC }o--|| ENVIRONMENT : "image digest + lockfile"
  RUN ||--|| RUN_SPEC : "frozen at submit"
  RUN ||--o{ CHECKPOINT : produces
  RUN ||--o{ ARTIFACT : produces
  ARTIFACT ||--o| MODEL_VERSION : "registered as"
  MODEL_VERSION ||--o{ DEPLOYMENT : "deployed as"
```

- **GraphVersion**: an immutable MGIR document with `kind ∈ {model, data, workflow}`, a content hash, and the plugin/component versions it uses.
- **TrainingRecipe**: the loop type (`supervised`, `custom_steps`, `federated`), optimizers, schedulers, losses (references to graph outputs), precision, accumulation, clipping, checkpoint and early-stopping policy, seed, and callbacks.
- **ComputeSpec**: what the run needs: `{accelerator: "gpu", count: 8, min_vram_gb: 40, nodes: 2, strategy: "fsdp", interconnect: "same_node|any", spot_ok: true}`. It says nothing about which machine.
- **RunSpec**: the full, frozen tuple. A run is reproducible from its RunSpec plus the referenced immutable objects. That is the reproducibility contract.

## 6. Mapping the current repository

| Current | Role in the target | Action |
|---|---|---|
| `backend/src/backend/main.py`, FastAPI app, CORS, routers | Control plane application shell | **Reuse.** Add auth middleware and new routers. Remove the commented Spark/DB initialisation stubs. |
| `api/routes/{data_collection,preprocessing,tokenization,training,finetuning,optimization,evaluation,deployment}.py`: per-stage `add/execute/status/jobs` | Legacy stage APIs | **Keep, then deprecate.** New resource APIs (`/projects`, `/graphs`, `/datasets`, `/runs`) replace them; the stage routes become thin wrappers until the frontend migrates. |
| `api/routes/pipeline.py` (`/pipelines/*`, `/pipelines/stages`, node controls, settings patch) | Workflow engine API | **Refactor** into `/workflows` and `/executions`; `GET /pipelines/stages` becomes `GET /api/v2/components?kind=workflow_step`, served by the plugin registry ([d18](d18-api-and-plugins.md)). |
| `api/websocket.py` | Gateway WebSocket | **Reuse**, add topic subscription and an event-bus feed. |
| `core/pipeline/engine/` (models, builder, optimizer, dag_validator, scheduler, executor, orchestrator, state_manager, control, artifact_resolver, retry_handler, stage_catalog, handlers/) | Workflow engine | **Refactor and keep.** Nodes get typed ports (replacing `artifact_resolver`'s kind inference by convention); state moves from Redis-only (`state_manager.py`) to Postgres; handlers become plugin-provided stages; training nodes submit *runs* to the run manager instead of training in-process. |
| `core/pipeline/engine/code_generator.py` | none | **Retire** (generates engine-driving scripts, not model code). Model codegen is new (`codegen/`). |
| `core/pipeline/engine/orchestration/` (Redis Streams tasks, leases, heartbeats, coordinator, `pipeline_bridge`) | Local execution backend + event bus primitives + node agent prototype | **Reuse and extend.** It becomes the "local" execution backend, and its stream and lease primitives back the event bus. Workers gain container launching. |
| `core/pipeline/execution/` (`resource_manager`, `job_queue`, `distributed_coordinator`, `async_executor`) | Scheduler inventory | **Refactor**: keep psutil/GPU discovery as the agent's resource probe (needs GPU verification); fold or delete the rest. |
| `core/engines/ml/` (corpus, preprocess, tokenizer, trainer, evaluate, optimize, serving) | Text-modality plugin: data stages, LM training template, LM eval, quantize/prune optimisation, Docker serving | **Repackage** as the first-party `text-lm` plugin. Keep the working code; adapt it to stage and run contracts. |
| `core/engines/data_collection/` scrapers | Data engine connectors ("web/text sources") | **Repackage** as a connector plugin. |
| `core/models/` (BART, BERT, GPT, ViT, VLM classes), `core/features/training/trainer.py`, `core/rag/`, `core/tasks/`, `old/` | Not used by live paths | **Delete or archive.** Mine `core/engines/ml/training/config.py` for recipe fields; mine `core/models` only as test fixtures for fx import. |
| `core/features/deployment/onnx.py` (legacy, untested) | none | **Replace** with an export service using `torch.export` / ONNX dynamo export. |
| Frontend `pages/Dashboard/*` (builder, runs, history, active jobs, logs) | Workflow/Runs area of the new shell | **Reuse** the runs, history and logs tabs; replace the stage-list builder with the shared canvas (React Flow is already a dependency, used in `PipelineVisualizer.jsx`). |
| `docker-compose.yml` | Laptop profile | **Extend** with postgres, minio, mlflow, frontend. |
| MLflow dependency, `use_mlflow` flag | Tracking facade | **Connect.** |

## 7. Request flow: design model → validate → train → deploy

### 7.1 Design and validate

```mermaid
sequenceDiagram
  autonumber
  participant UI as Model Studio (browser)
  participant API as Control plane
  participant GE as Graph engine
  participant PR as Plugin registry
  participant VS as Validation sandbox
  participant PG as Postgres
  UI->>API: GET /catalog/components
  API->>PR: list_components(model)
  PR-->>UI: manifests (ports, params JSON Schema, shape rule refs, UI hints)
  Note over UI: user drags nodes; local edits buffered
  UI->>API: PATCH /graphs/{id}/draft (JSON-Patch ops, base_rev)
  API->>GE: apply_patch
  GE->>GE: structural + param + shape inference (pure Python, in process)
  GE-->>UI: 200 {rev, diagnostics[], inferred_shapes{}}
  opt graph has custom-code nodes without declared shapes
    GE->>VS: infer(node code, input meta tensors)
    VS-->>GE: output shapes or error
    GE-->>UI: WS graph.validated (diagnostics update)
  end
  UI->>API: POST /graphs/{id}/commit {message}
  API->>GE: commit → immutable graph_version (content hash)
  GE->>PG: insert graph_version + outbox(graph.version_committed)
  API-->>UI: 201 {graph_version_id}
```

Built-in components run their shape rules in the API process: they are platform code. User code runs only in the validation sandbox pool, never in the API.

### 7.2 Train

```mermaid
sequenceDiagram
  autonumber
  participant UI as Training Studio
  participant API as Control plane
  participant RM as Run manager
  participant GE as Graph engine
  participant SCH as Scheduler
  participant BE as Backend (local or Ray)
  participant SB as Sandbox + platform_runtime
  participant OS as Object store
  participant RD as Redis streams
  participant ML as MLflow
  UI->>API: POST /runs {graph_version, recipe_version, dataset_versions, compute_spec}
  API->>RM: submit_run
  RM->>GE: validate(graph_version, recipe, compute) incl. device + memory estimate
  RM->>GE: generate_code(graph_version) → bundle (cached by hash)
  RM->>OS: put run bundle (code, recipe, manifest refs, env lock)
  RM->>RM: run = queued; outbox run.submitted
  API-->>UI: 202 {run_id}
  SCH->>SCH: on run.submitted: place (gang) on pool/nodes
  SCH->>BE: launch(allocation, run_spec)
  BE->>SB: start containers (N ranks), scoped creds
  SB->>OS: fetch bundle, stream dataset shards
  loop each step / interval
    SB->>RD: runtime.metric / runtime.log / runtime.progress
    SB->>ML: log_metrics (batched)
    SB->>RD: poll controls (pause/stop)
  end
  SB->>OS: checkpoint (torch.distributed.checkpoint layout)
  SB->>RD: runtime.checkpoint
  RD-->>RM: run.checkpoint_saved recorded
  RD-->>UI: WS live loss curve, GPU util
  SB->>API: POST /runtime/runs/{id}/complete {status, final metrics, artifact uris}
  RM->>RM: run = succeeded; outbox run.state_changed
  SCH->>SCH: release allocation
```

Failure path:

1. A worker is lost: the backend reports `backend.exited` or a missed heartbeat, and the scheduler emits `worker.lost`.
2. The run manager moves the run to `recovering`.
3. If `recipe.fault_tolerance.max_restarts` is not exhausted, the scheduler re-places the run, and the runtime resumes from the latest checkpoint listed in the run's checkpoint index.
4. Otherwise the run goes to `failed`.

See [d15](d15-scheduling-and-recovery.md).

### 7.3 Evaluate, register and deploy

```mermaid
sequenceDiagram
  autonumber
  participant UI as Eval / Deploy
  participant API as Control plane
  participant RM as Run manager
  participant TR as Tracking/registry
  participant DEP as Deployment service
  participant TGT as Target (Docker / K8s / edge)
  UI->>API: POST /runs {kind: evaluation, model: run artifact, eval_suite, dataset_version}
  API->>RM: submit (same path as training, different runtime entrypoint)
  RM-->>UI: events → per-slice metrics, worst examples stored as artifacts
  UI->>API: POST /models {from_run, artifact: "model"}
  API->>TR: register_model → model_version (MLflow + platform lineage row)
  UI->>API: POST /models/{id}/versions/{v}/export {format: onnx | torch_export | executorch}
  API->>RM: submit export run → artifact
  UI->>API: POST /deployments {model_version, target, resources}
  API->>DEP: deploy
  DEP->>TGT: build/pull serving image (generalised core/engines/ml/serving/deploy.py), start
  DEP-->>UI: WS deployment.state_changed {endpoint}
```

Export, evaluation and batch inference are all **runs**: one scheduler, one sandboxing path, one lineage model.

## 8. Cross-cutting concerns

- **Identity and tenancy:** OIDC login (Keycloak locally); every row carries `project_id`; `check_access` lives in one place. Service-to-service calls from sandboxes use run-scoped tokens that expire with the run.
- **Observability:** OpenTelemetry traces across API → run manager → backend, with `trace_id` in events; structured logs; Prometheus metrics for the control plane and node exporters/DCGM for GPUs.
- **Versioning:** graphs, recipes, datasets, plugins and environments are immutable once referenced by a run. Drafts are mutable.
- **Config:** today's `core/platform/config.py` settings stay, split by component. Secrets come from the environment or a secret store, never from `.env` committed alongside code (the audit flags `backend/.env`).
- **Backward compatibility:** the existing text pipeline keeps working throughout the migration. It becomes a workflow template made of `text-lm` plugin stages.

## 9. Open questions

1. Whether the graph engine needs to become a separate service early, because shape inference on large graphs is CPU-heavy in the request path. The proposed answer is no, until profiling says otherwise.
2. Collaborative real-time editing (CRDT, e.g. Yjs) versus optimistic JSON-Patch with revision checks. The baseline is JSON-Patch; see [d10](d10-visual-editor.md).
3. Whether to make Ray the *only* backend, with the local worker pool being "Ray on one node". The baseline keeps the existing pool for the zero-dependency laptop case and for data/workflow steps; this is revisited after the 12-month milestone ([d14](d14-distributed-orchestration.md)).
