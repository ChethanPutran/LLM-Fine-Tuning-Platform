# D19: MVP scope and development roadmap

Purpose: define the first release worth putting in front of users, centred on Model Studio, and a phased plan from today's LLM pipeline to the full platform.

Status: draft

Related: [00-spec.md](00-spec.md), [01-audit.md](01-audit.md), [d01-product-scope-and-requirements.md](d01-product-scope-and-requirements.md), [d05-technical-feasibility.md](d05-technical-feasibility.md), [d09-graph-ir.md](d09-graph-ir.md), [d10-visual-editor.md](d10-visual-editor.md), [d11-data-pipeline-architecture.md](d11-data-pipeline-architecture.md), [d12-codegen-and-sync.md](d12-codegen-and-sync.md), [d13-training-execution.md](d13-training-execution.md), [d14-distributed-orchestration.md](d14-distributed-orchestration.md), [d15-scheduling-and-recovery.md](d15-scheduling-and-recovery.md), [d16-storage-and-experiments.md](d16-storage-and-experiments.md), [d17-security-and-isolation.md](d17-security-and-isolation.md), [d18-api-and-plugins.md](d18-api-and-plugins.md), [d20-risks-and-research.md](d20-risks-and-research.md).

## 1. Where we start

From the audit: a working, tested **text LM pipeline** (collect → clean → tokenize → train/fine-tune → evaluate → optimize → deploy in Docker) with a stage-based pipeline engine, a schema-driven stage builder (`GET /pipelines/stages`), pause/resume/stop controls, Redis-based multi-process orchestration, and a React dashboard. A full eight-stage run completes in about 35 s on CPU.

Module completion estimates from the audit: Data Studio ~20%, **Model Studio 0%**, validation 0%, codegen 0%, Training Studio ~30%, compute ~25%, experiments ~20%, evaluation/deployment ~40%. Foundations that are missing and block almost everything: persistent metadata (job state is in memory/Redis), artifact storage other than local paths, authentication, and a project model.

What carries forward:

| Asset | Reused as |
|---|---|
| Pipeline engine (DAG, scheduler, controls, artifact auto-wiring) | Workflow graph runtime (build dataset → train → evaluate → deploy) |
| Stage catalog served by backend | Seed of the plugin manifest system ([d18](d18-api-and-plugins.md)) |
| Redis orchestration (streams, leases, heartbeats) | Job queue and event bus until/unless replaced by Ray/K8s ([d14](d14-distributed-orchestration.md)) |
| `core/engines/ml` modules | The "LM" training program and text data nodes |
| Docker deployer | First `deployment_target`, generalised beyond `/generate` |
| Frontend dashboard (runs, history, logs) | Run views for all run types |

## 2. MVP definition

### 2.1 Principle

Model Studio is the most important module and the one at 0%. The MVP proves the core loop **draw a real architecture → see shapes validated → get readable PyTorch → train it on real data → see metrics → deploy** for more than text. Everything else is reduced to the minimum needed for that loop to work, built on the existing pipeline instead of beside it.

### 2.2 MVP user story

A developer uploads a folder of labelled images (or a CSV), opens Model Studio, drags a small CNN (Conv → BatchNorm → ReLU → Pool ×3 → Flatten → Linear) with a residual branch, sees each edge annotated with `[B, 64, 56, 56]`-style shapes and a red error with a suggested fix when a Linear's input size does not match, views and downloads the generated `model.py`, picks a recipe (AdamW, cosine schedule, 10 epochs, bf16 if available), trains on one CPU or GPU, watches live loss/accuracy curves, compares two runs, and deploys the model as an HTTP endpoint, all inside a project only their team can see.

### 2.3 In scope

| Area | MVP content |
|---|---|
| Foundations | Postgres metadata, MinIO/S3 artifacts, OIDC login + API tokens, org/project model with simple roles, hardened containers for jobs, `/api/v2` for the new resources, SSE events (Phase 0) |
| Model Studio | xyflow canvas with ELK auto-layout, palette, parameter panel from manifests, multi-input/multi-output nodes, branching/merging/residuals, reusable subgraphs (create from selection, expand/collapse), undo/redo, MGIR v0 storage and versioning |
| Component library subset (~50 items) | Linear/MLP; Conv1d/2d, ConvTranspose2d, pooling (max/avg/adaptive); RNN, GRU, LSTM; Embedding; MultiheadAttention and a Transformer encoder/decoder block (as subgraphs); LayerNorm, BatchNorm, GroupNorm, RMSNorm; Dropout; activations (ReLU, GELU, SiLU, Tanh, Sigmoid, Softmax); tensor ops (add, mul, matmul, concat, split, reshape, permute, flatten, slice, mean); losses (CrossEntropy, BCEWithLogits, MSE, L1, Huber); Input/Output nodes |
| Validation | Symbolic shape and dtype inference for all library components, missing-input and cycle detection, parameter validation, explanations with fix suggestions, parameter count and rough activation-memory estimate ([d09](d09-graph-ir.md)) |
| Custom code | Custom-code node (user writes an `nn.Module` with declared port shapes); shapes discovered by a sandboxed meta-tensor probe; no graph extraction from that code |
| Codegen | One-way MGIR → readable PyTorch `nn.Module` + standalone project export (model, training script, requirements) ([d12](d12-codegen-and-sync.md)); edits to generated code are **not** synced back in the MVP |
| Data | Upload (presigned) of ImageFolder, CSV/Parquet tabular, and existing text datasets; schema inference; random/stratified train/val/test split; basic profiling (class balance, sizes); dataset versions as content-addressed manifests (minimal form of [d11](d11-data-pipeline-architecture.md)) |
| Training | Recipe separate from architecture; **generic supervised training program** (classification and regression; image and tabular; text via the existing LM program); optimizer and scheduler choice, AMP, gradient clipping, accumulation, checkpointing and early stopping actually wired (today these fields are ignored, `save_strategy="no"`); single CPU and single GPU |
| Experiments | Live loss and metric charts, run comparison table, reproducibility record (graph version, dataset version, recipe, seed, image digest, package lock); MLflow behind the platform tracking interface |
| Evaluation | Accuracy, precision/recall/F1, confusion matrix, MSE/MAE/R², per-class errors with sample browser |
| Deployment | Existing Docker deployer generalised: generic model server loading safetensors weights + generated module, `/predict` endpoint, API key |
| Workflow | The existing pipeline builder becomes the workflow view with new step types: `build_dataset`, `train(model graph, recipe)`, `evaluate`, `deploy` |

### 2.4 Out of scope for the MVP (and where it lands)

| Out | Phase |
|---|---|
| Code → graph import (torch.fx) and bidirectional sync | 5 |
| Multi-GPU, multi-node, FSDP, tensor/pipeline parallelism | 2 (single-node multi-GPU), 4 |
| SSM, diffusion, flow matching, GAN/VAE, GNN, point-cloud component families | 2–5, added as component packs |
| Custom training loops beyond the supervised program (GAN, diffusion, RL) | 2 (program plugin API), later packs |
| Video, audio, time-series, graph, 3D data | 3 |
| Data graph editor, augmentation nodes, annotation, leakage detection | 3 |
| Third-party plugins and marketplace | 5 |
| Federated learning, heterogeneous training, edge and cloud deployment targets | 6 |
| Real-time collaborative editing | Later |
| JAX/TensorFlow backends | Later, via MGIR |

### 2.5 MVP exit criteria

1. Five reference architectures built in the canvas by someone who did not build the editor, each in under 15 minutes: MLP regressor (tabular), small CNN with residuals (CIFAR-10-like), ResNet-18 from subgraphs, LSTM sequence classifier, a small Transformer encoder classifier.
2. Shape validation catches 100% of a seeded test set of 50 broken graphs, with a correct node/port highlighted and a useful suggestion in at least 80% (judged by reviewers).
3. Generated code for all five passes `ruff`, matches a hand-written reference module numerically (same weights → same outputs within tolerance), and trains outside the platform from the exported project.
4. A CIFAR-10 small CNN reaches the expected accuracy band for its architecture on one GPU, with resumable checkpoints (kill the job mid-epoch, resume, reach the same final metric within noise).
5. Every run is reproducible from its record: re-running with the same record on the same hardware gives identical metrics with deterministic mode on.
6. The existing LM pipeline still works end to end through the new workflow runtime (regression suite from today's tests).
7. Security baseline from [d17](d17-security-and-isolation.md) F1–F12 closed; two users in different projects cannot see each other's resources (automated test).

## 3. Team assumptions

Estimates assume a **core team of 5 engineers** for Phases 0–1, growing to 7 from Phase 2 (section 4 summary), plus part-time design and product:

- 1 frontend-heavy (canvas, React),
- 1 full-stack (API, frontend integration),
- 1 ML systems (MGIR, shape inference, codegen, training programs),
- 1 backend/infra (Postgres, object store, auth, runners, CI),
- 1 distributed/ML infra (from Phase 2 on GPU, Ray, scheduling; earlier on runners and data).

Effort is in **engineer-weeks (ew)** of focused work, including tests and docs, excluding holidays. Calendar durations assume ~80% availability. With 3 engineers multiply calendar time by roughly 1.7; beyond 8 engineers coordination cost erodes the gain. Estimates are ±40% until Phase 1 retrospective calibrates them.

## 4. Phases

### Phase 0: Foundations

- **Goals**: turn the single-user local tool into a multi-user service skeleton without breaking the LM pipeline.
- **Deliverables**:
  - Postgres schema for orgs, projects, users, runs, steps, artifacts, dataset versions, graph documents (Alembic migrations); job state moved out of memory.
  - MinIO (local) / S3 object store; artifacts referenced by URI; LM stages read/write through it.
  - OIDC login (bundled Keycloak or Authentik for self-host), API tokens, RBAC helper used by all routes; WebSocket/SSE authenticated.
  - Runner agent that launches each step in a hardened container (non-root, read-only rootfs, dropped capabilities, limits); API process loses Docker socket access.
  - Security fixes F1–F12 from d17 (remove `/settings/env`, `.dockerignore`, rotate keys, safetensors for quantized models, no literal host paths, Redis auth, upload limits, SSRF blocking, image hygiene).
  - `/api/v2` skeleton (projects, runs, artifacts, events via SSE); v1 kept as adapters.
  - CI: unit/integration tests in containers, image builds with SBOM and scanning.
  - Delete or quarantine legacy packages listed in the audit (`core/models`, `core/features/training/trainer.py`, `core/rag`, `core/tasks`, `old/`, legacy scraper).
- **Exit criteria**: today's eight-stage LM pipeline runs end to end via v2 in containers, from a logged-in user, with artifacts in MinIO and runs in Postgres; restart of the API loses nothing; isolation test (project A cannot read project B) passes.
- **Effort**: ~45 ew (≈ 11 calendar weeks with 5 people; the MGIR v0 spike starts here).
- **Dependencies**: none.
- **Risks**: scope creep into a full platform rewrite; migration breaking the working pipeline (mitigate with the existing test suite as a gate).

### Phase 1: Model Studio MVP

- **Goals**: the MVP in section 2.
- **Deliverables**: MGIR v0 spec + validator ([d09](d09-graph-ir.md)); canvas ([d10](d10-visual-editor.md)); ~50 components as core plugin manifests ([d18](d18-api-and-plugins.md)); shape/dtype inference with diagnostics; custom-code node with sandboxed meta-tensor probe; codegen and project export ([d12](d12-codegen-and-sync.md)); minimal dataset abstraction for image folders and tables ([d11](d11-data-pipeline-architecture.md)); generic supervised training program; recipe editor; evaluation metrics; generic model server; workflow steps `build_dataset`, `train`, `evaluate`, `deploy`.
- **Exit criteria**: section 2.5.
- **Effort**: ~100 ew (≈ 25 calendar weeks with 5 people). Split: MGIR + validation 22, canvas 26, components 12, codegen 12, data minimal 8, training program + recipes 10, evaluation + serving 6, integration/testing 4.
- **Dependencies**: Phase 0 (storage, auth, runners). MGIR design must freeze its v0 core in the first 4 weeks.
- **Risks**: editor performance and UX polish absorbing all the time; shape inference coverage for awkward ops (reshape with `-1`, dynamic sequence lengths); MGIR churn forcing rewrites (see [d20](d20-risks-and-research.md)).

### Phase 2: Training Studio, experiment tracking, GPU

- **Goals**: make training configurable, observable and reliable on real GPUs.
- **Deliverables**: full recipe options (optimizers incl. param groups, schedulers, AMP fp16/bf16, clipping, accumulation, EMA, early stopping, checkpoint policies, seeds/determinism); **training program plugin API** for custom loops, with programs for supervised, GAN, VAE, diffusion (denoising objective) and the existing LM programs ([d13](d13-training-execution.md)); single-node multi-GPU DDP (Ray Train or `torchrun`); GPU discovery and per-run GPU/CPU monitoring; MLflow integration complete (metrics, params, artifacts, model registry with aliases); run comparison and hyperparameter parallel-coordinates view; simple sweeps (grid/random; Optuna later); checkpoint browser and resume-from-checkpoint; component packs: SSM (Mamba-style blocks as custom-code-backed components), diffusion U-Net blocks, GAN/VAE templates.
- **Exit criteria**: a GAN and a diffusion model train with their own programs; a 4-GPU DDP run scales to ≥3.2× single-GPU throughput on a ResNet-50-size model; killing a worker and resuming from checkpoint works; experiments are comparable across 20+ runs in the UI.
- **Effort**: ~70 ew.
- **Dependencies**: Phase 1 (MGIR, codegen, recipes); access to GPU machines (budget item).
- **Risks**: GPU environment variety (drivers, CUDA versions); determinism claims across GPUs (see d20).

### Phase 3: Data Studio multi-modal and versioning

- **Goals**: spec module A beyond the MVP minimum.
- **Deliverables**: full dataset model (index + blobs + schema) for image, video, audio, text/documents, tabular, time-series, graph and point cloud ([d11](d11-data-pipeline-architecture.md)); connectors (HF Hub, Kaggle, OpenML, torchvision/torchaudio, S3/GCS/Azure, scrapers migrated); data graph editor on the shared canvas framework with source/transform/filter/augment/split/label/validate/sink nodes, lazy execution, content-hash caching and sample preview; augmentation nodes; split strategies (group, time, k-fold); profiling and multi-modal browsing; embedding view; validation and leakage checks (cross-split duplicates with perceptual hashing, group/temporal leakage, label leakage heuristics); Label Studio integration; streaming loaders (WebDataset/MDS) with resumable state; dataset lineage and diff; text pipeline migrated to data-graph template.
- **Exit criteria**: one reference project per modality goes upload/import → data graph → versioned dataset → model graph → trained model; leakage checks find seeded duplicates and group leaks in test datasets; a 1 TB streaming dataset trains without local copy.
- **Effort**: ~90 ew.
- **Dependencies**: Phase 0 storage; Phase 1 canvas framework. Can overlap with Phase 2 (different engineers).
- **Risks**: breadth (eight modalities); media decoding performance; Label Studio integration friction.

### Phase 4: Distributed training, scheduling and recovery

- **Goals**: scale from one machine to clusters.
- **Deliverables**: Ray cluster integration (local, SSH-provisioned hosts, KubeRay on Kubernetes) ([d14](d14-distributed-orchestration.md)); multi-node DDP and FSDP2; tensor and pipeline parallelism via existing libraries for supported model families (not arbitrary graphs); resource estimation from MGIR (params, activations, optimizer state) feeding the scheduler; quotas, priorities, preemption, gang scheduling (e.g. Kueue or Ray autoscaler) ([d15](d15-scheduling-and-recovery.md)); failure detection and automatic restart from checkpoints (elastic where supported); cost tracking per run; compute pool UI (discovered CPUs/GPUs/RAM/VRAM/network).
- **Exit criteria**: a 2-node × 8-GPU FSDP run trains a 1B-parameter Transformer built in the canvas; killing a node mid-run results in automatic resume with < 1 checkpoint interval of lost work; scheduler respects project quotas under contention; cost report per run within 10% of cloud billing.
- **Effort**: ~80 ew.
- **Dependencies**: Phase 2 (programs, checkpoints, GPU); Kubernetes environment for KubeRay.
- **Risks**: cluster access cost; NCCL/network debugging time; parallelism planning becomes a research sink (d20).

### Phase 5: Code ↔ graph synchronisation, import, plugins

- **Goals**: make code-first and visual users equal (spec constraint 4) and open the platform to extension.
- **Deliverables**: torch.fx / `torch.export`-based import of existing `nn.Module`s into MGIR with hierarchy recovery (modules → subgraphs) and custom-code fallback nodes; round-trip of generated code with region markers and three-way merge of user edits (limited, documented subset) ([d12](d12-codegen-and-sync.md)); import of HF/timm models as graphs; ONNX and `torch.export` exporters; public plugin API (`platform_plugin`), plugin build service, trust levels and signing; SDK and CLI 1.0; plugin docs and templates.
- **Exit criteria**: 30 popular torchvision/timm/HF architectures import, render, re-generate and match original outputs; a user edits generated code within supported regions and the graph updates; three external plugins (a layer pack, a connector, a training program) installed without platform changes.
- **Effort**: ~75 ew.
- **Dependencies**: Phase 1 MGIR stable; Phase 0 security (sandboxed validation service).
- **Risks**: bidirectional sync is partly research (d20); plugin API frozen too early or too late.

### Phase 6: Federated, heterogeneous, cloud and edge

- **Goals**: the remaining spec breadth.
- **Deliverables**: federated learning via Flower as a separate run type with its own topology (server, clients, strategies), secure aggregation option, client simulation; heterogeneous-cluster experiments (mixed GPU generations, CPU+GPU) with clear support boundaries; cloud deployment targets (Kubernetes/KServe, one or two managed endpoints), batch inference jobs, edge export (ONNX Runtime, ExecuTorch, TensorRT where supported) with on-device benchmark; edge device registration as compute/deploy targets; cost-aware scheduling across clouds.
- **Exit criteria**: a federated run across 10 simulated and 2 real clients converges on a reference task; a model deploys to Kubernetes with autoscaling and to an edge device with measured latency; heterogeneous training report states where it beats homogeneous-subset training and where it does not.
- **Effort**: ~90 ew (heterogeneous training portions are research-bounded and time-boxed).
- **Dependencies**: Phases 2–4.
- **Risks**: research outcomes (heterogeneous efficiency, FL with heterogeneous models); hardware lab cost.

### Summary

Calendar weeks = effort ÷ (engineers × 0.8). Five engineers give 4 ew per week; seven give 5.6.

| Phase | Effort (ew) | Team | Calendar | Ends at month (from start) |
|---|---|---|---|---|
| 0 Foundations | 45 | 5 | ~11 weeks | 2.5 |
| 1 Model Studio MVP | 100 | 5 | ~25 weeks | 8.5 |
| 2 Training + tracking + GPU | 70 | 7 (shared with 3) | ~29 weeks for 2 and 3 together | 15 |
| 3 Data Studio multi-modal (parallel with 2) | 90 | | | 15 |
| 4 Distributed + scheduling | 80 | 7 | ~14 weeks | 18 |
| 5 Code↔graph, import, plugins | 75 | 7 | ~13 weeks | 21 |
| 6 Federated, heterogeneous, cloud/edge | 90 | 7 | ~16 weeks | 25 |
| **Total** | **~550** | | **~108 weeks** | **~2 years** |

The plan assumes the team grows from 5 to 7 at the start of Phase 2 (a data engineer for Phase 3 and a second distributed/infra engineer). **With 5 engineers throughout, the same scope takes about 32 months**; that, or cutting Phase 6, is the main lever for schedule negotiation. The Phase 5 import spike overlaps Phase 4.

```mermaid
gantt
  title Roadmap (5 engineers, 7 from Phase 2; calendar estimates)
  dateFormat  YYYY-MM-DD
  axisFormat  %b %Y
  section Foundations
  Phase 0 Foundations                 :p0, 2027-01-11, 11w
  MGIR v0 spike                       :spike, 2027-02-15, 4w
  section Model Studio
  Phase 1 Model Studio MVP            :p1, after p0, 25w
  MVP release                         :milestone, m1, after p1, 0d
  section Training
  Phase 2 Training, tracking, GPU     :p2, after p1, 26w
  section Data
  Phase 3 Data Studio multi-modal     :p3, after p1, 29w
  section Scale
  Phase 4 Distributed and scheduling  :p4, after p3, 14w
  section Openness
  Code import spike                   :imp, after p2, 6w
  Phase 5 Code-graph sync and plugins :p5, after p4, 13w
  section Breadth
  Phase 6 Federated, heterogeneous, edge :p6, after p5, 16w
```

## 5. Cross-cutting work in every phase

- **Documentation and examples**: one reference project per new capability.
- **Regression suite**: today's LM pipeline tests plus each phase's exit-criteria tests remain in CI.
- **Performance budgets**: canvas interactive with 2,000 nodes (Phase 1), 20,000 nodes with collapsing (Phase 5); API p95 latencies.
- **Security reviews** at each phase boundary against [d17](d17-security-and-isolation.md).
- **Research time-boxes**: each research item in [d20](d20-risks-and-research.md) gets an explicit experiment and a stop/continue decision rather than open-ended effort.

## 6. Alternatives considered for sequencing

| Option | For | Against | Verdict |
|---|---|---|---|
| **Model Studio first (recommended)** | Most differentiated, 0% today, validates MGIR early, which everything else depends on | Data side stays thin for ~8 months | Chosen; minimal dataset support included |
| Data Studio first | Builds on existing data strengths | Competes with mature data tools; does not test the riskiest assumptions | Rejected |
| Distributed first | Infrastructure is the existing branch's theme | Scales a product that does not exist yet | Rejected |
| Skip Phase 0, build the editor on the current in-memory backend | Faster demo | Re-plumbing later costs more; no auth means no shared deployment | Rejected; a demo branch can prototype the canvas during Phase 0 |
| Code ↔ graph sync in the MVP | Spec treats code and visual as equal | Highest research risk; would delay the MVP indefinitely | One-way codegen + custom-code nodes in MVP; sync in Phase 5 |

## 7. Capability classification of MVP items

| Item | Class |
|---|---|
| Postgres, MinIO, OIDC, RBAC, runner containers | Straightforward |
| Canvas with subgraphs, ELK layout, undo/redo | Substantial engineering |
| MGIR v0 and versioning | Substantial engineering |
| Shape inference for library components with symbolic dims | Substantial engineering |
| Shape discovery for custom-code nodes by probing | Straightforward (probe) / Research (general static inference) |
| One-way codegen to readable modules | Substantial engineering |
| Generic supervised training program, recipes, metrics | Straightforward |
| Activation-memory estimate | Substantial engineering (accuracy is Research, d20) |
| Generic model server | Straightforward |

## 8. Decisions other documents should reflect

- The MVP is single-node (CPU or one GPU), image + tabular + existing text, one-way codegen, custom-code nodes with probed shapes, no import.
- Phase 0 is mandatory before Model Studio ships: Postgres, object store, auth, project model, containerised runners and the d17 fixes.
- The existing pipeline becomes the workflow layer; `train` takes a model graph version + recipe + dataset version.
- Component families beyond the MVP subset arrive as packs through the plugin system, which forces the plugin manifest to be real from Phase 1 (core components are plugins from day one, even before third-party plugins are allowed).
