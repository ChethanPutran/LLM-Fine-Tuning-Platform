# D01: Product scope and requirements

Purpose: define what the Universal Visual ML Development Platform is, what v1 covers, and the testable functional and non-functional requirements every other design document is measured against.

Status: draft

Related: [00-spec.md](00-spec.md) (source idea), [01-audit.md](01-audit.md) (current state), [d03-feature-breakdown.md](d03-feature-breakdown.md) (features and priorities), [d19-mvp-and-roadmap.md](d19-mvp-and-roadmap.md) (sequencing).

---

## 1. Vision

One environment in which a person can take a machine-learning idea from raw data to a deployed model, working **visually, in code, or both, on the same artefact**, and running the work on a laptop or on a cluster without changing the project.

Three properties set the product apart. Each is a hard requirement, not a feature:

1. **Real architectures, not templates.** The model editor builds arbitrary computational graphs (branching, residuals, subgraphs, custom code). "Pick a model from a dropdown" is not the product.
2. **Code is a first-class citizen.** Every visual model can be exported as readable PyTorch, and existing PyTorch can be imported. Where a construct cannot be drawn, it lives in a custom-code node. It is never silently dropped.
3. **One project scales.** The same project, graph, training recipe and dataset version run on one CPU, one GPU, a multi-GPU server or a Ray cluster. Only the *run spec* changes.

### 1.1 Where we start from

The repository is an LLM text pipeline platform (see [01-audit.md](01-audit.md)). It is **evolved, not rewritten**:

| Today | Becomes |
|---|---|
| Stage pipeline (`core/pipeline/engine/`) with DAG validation, scheduler, pause/resume/stop | The **data/workflow graph** layer (module A and cross-module orchestration) |
| Stage catalog served by `GET /pipelines/stages` (`stage_catalog.py`) | The seed of the **schema-driven component/plugin catalog** ([d18-api-and-plugins.md](d18-api-and-plugins.md)) |
| `core/engines/ml/*` (preprocess, tokenizer, trainer, evaluate, optimize, serving) | The first set of built-in **stages** and the reference "LM" template; no longer the whole product |
| Redis/shared-memory worker pool (`core/pipeline/engine/orchestration/`, `core/pipeline/execution/`) | The **single-node executor**; Ray becomes the distributed executor ([d14-distributed-orchestration.md](d14-distributed-orchestration.md)) |
| `reactflow` v11 already used in `PipelineVisualizer.jsx` | Upgraded to React Flow (xyflow) as the **shared graph editor framework** ([d10-visual-editor.md](d10-visual-editor.md)) |
| In-memory/Redis job state | **Postgres** metadata + **S3-compatible** object storage ([d16-storage-and-experiments.md](d16-storage-and-experiments.md)) |

### 1.2 Core concepts (vocabulary used by all documents)

| Concept | Definition | Defined in |
|---|---|---|
| **Project** | Unit of ownership and sharing. Holds datasets, graphs, recipes, runs, models. | D16 |
| **Dataset version** | Immutable, content-addressed manifest of files/records plus schema and splits. | D11, D16 |
| **Data graph** | DAG of data-processing nodes (sources, transforms, splits, sinks). Evolution of the current pipeline. | D11 |
| **Model graph (MGIR)** | Versioned, JSON-serialisable typed graph IR: op/component nodes with typed ports and symbolic shapes, tensor edges, subgraphs, custom-code nodes. | D09 |
| **Component** | A node type in either graph (built-in or plugin), described by a manifest (ports, params schema, UI hints). | D18 |
| **Training recipe** | Everything about *how* to train: loss, optimizer, scheduler, precision, loop type (standard or custom), callbacks, checkpoint policy, seeds. Independent of architecture. | D13 |
| **Run spec** | Everything about *where* to run: backend (local pool / Ray / KubeRay), resources, parallelism strategy, retries. Independent of recipe. | D13, D14, D15 |
| **Run** | One execution of (model graph version, recipe, dataset version, run spec, environment). Immutable record with metrics, logs, artefacts, lineage. | D16 |
| **Model version** | Registered artefact produced by a run, with lineage, metrics and export formats. | D16 |

```mermaid
flowchart LR
  DS[Dataset version] --> RUN
  DG[Data graph] --> DS
  MG[Model graph MGIR] --> RUN
  RC[Training recipe] --> RUN
  RS[Run spec] --> RUN
  RUN[Run] --> MV[Model version]
  RUN --> TR[Tracking: metrics, logs, checkpoints]
  MV --> DEP[Deployment / export]
```

## 2. Scope

### 2.1 In scope (eventual product)

- All eight modules A–H of the spec.
- Data modalities: image, video, audio, text/document, tabular, time-series, graph, 3D/point cloud. These come through a **modality-agnostic dataset abstraction** (typed columns/records with modality-specific loaders and viewers), not through eight separate subsystems.
- Model families: anything expressible in PyTorch. The built-in library covers the spec's list (MLP, CNN, RNN, attention/Transformer, SSM, diffusion, flow matching, GAN/VAE, GNN, point cloud, embeddings, normalisation, activations, losses, math ops). Everything else goes through custom components.
- Execution from a single CPU up to multi-node GPU clusters (DDP, FSDP), with tensor/pipeline parallelism through framework integrations.
- Both visual and code-first entry points.

### 2.2 In scope for v1

v1 is the first release that a team outside this repository could use for real work. The MVP is a subset defined in [d19-mvp-and-roadmap.md](d19-mvp-and-roadmap.md). v1 includes:

- Data Studio: image, text, tabular and time-series modalities. Upload, Hugging Face Hub import, S3 connection, node-based data graph editor, splits, basic augmentation, dataset versioning, basic statistics and leakage checks.
- Model Studio: visual editor for MGIR, a library of about 80–150 core components covering MLP/CNN/RNN/attention/Transformer/normalisation/activation/loss/math, plus GNN (via PyTorch Geometric) and a small set of generative building blocks. Custom-code nodes, reusable subgraphs, shape inspection, `torch.fx` import of traceable modules, Hugging Face model import as an opaque or partially expanded node.
- Validation: shape/dtype/connectivity/config validation with symbolic dimensions; parameter count and activation memory estimates.
- Code generation: graph → readable PyTorch module and standalone project export; one-way "eject" plus round-trip for code that stays inside the generated regions (see D12).
- Training Studio: standard supervised loop plus user-supplied custom loop; single CPU/GPU, multi-GPU DDP and FSDP on one or several nodes via Ray.
- Compute: local pool, user-registered machines and a Ray cluster (KubeRay optional). Resource discovery, scheduling, monitoring, checkpoint-based recovery.
- Experiment management through MLflow behind a platform interface: live metrics, comparison, reproducibility record.
- Evaluation and deployment: task metric packs, model comparison, registry, ONNX/TorchScript/`torch.export` export, Docker API deployment (exists for LMs), batch inference.

### 2.3 Explicit non-goals for v1

| Non-goal | Why | Revisit |
|---|---|---|
| JAX and TensorFlow execution backends | The IR is designed to be backend-neutral, but supporting a second backend doubles the testing surface. PyTorch covers the target users. | After v1, if demand exists (D08) |
| Federated learning | It is a separate problem (non-IID data, client selection, secure aggregation, privacy) and is **not** DDP. It is planned as a separate module, likely built on Flower. | v2 |
| Heterogeneous-hardware synchronous training (mixing GPU generations or GPUs with CPUs in one DDP group) | Open research problem in efficiency; see D20 | Research track |
| Edge-device *training* | Edge is a deployment target only in v1 | Later |
| Full bidirectional sync for arbitrary Python | Not generally solvable. v1 does round-trip within a defined subset, and anything else becomes a custom-code node | Ongoing (D12) |
| A full annotation tool | Integrate with Label Studio (and similar) instead of rebuilding it | v1 ships an integration only |
| AutoML / neural architecture search as a headline feature | Can be built later on top of sweeps | Later |
| Multi-tenant SaaS with billing | v1 targets self-hosted single-organisation installs | Later |
| Video, audio, graph and 3D *Data Studio* tooling at parity with image/text | Loaders and model components exist, but viewers and augmentation are limited | v1.x |
| Hosted cloud GPU provisioning (spinning up instances via cloud APIs) | v1 attaches to existing machines or clusters; provisioning comes later through Ray autoscaler / KubeRay | v1.x |

## 3. Functional requirements

Priority: **M** = MVP, **V1** = v1, **L** = later. Difficulty labels follow the README: **S** Straightforward, **E** Substantial engineering, **R** Research. Detailed status and code locations for each feature are in [d03-feature-breakdown.md](d03-feature-breakdown.md).

### A. Data Studio

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-A-01 | Users can upload local files and folders (drag-and-drop, resumable for files > 1 GB) into a project dataset. | M | S |
| FR-A-02 | The system detects modality and schema (image folder, CSV/Parquet columns, JSONL text, audio/video files) and proposes a typed dataset schema that the user can edit. | M | E |
| FR-A-03 | Users can import datasets from the Hugging Face Hub by name/revision. Kaggle, torchvision/torchaudio built-ins and OpenML come later. | M (HF) / V1 | S |
| FR-A-04 | Users can register external storage (S3-compatible, GCS, Azure Blob, local/NFS path) as a read-only or read-write source, with credentials held in the secret store. | V1 | S |
| FR-A-05 | The existing text scrapers (Wikipedia, arXiv, web, Gutenberg, Open Library) remain available as data-graph source nodes. | M | S (exists) |
| FR-A-06 | Users can build a **data graph** visually (source → transform → split → sink) with typed ports, in the same editor framework as the model graph. | M | E |
| FR-A-07 | The transform library covers text (existing `core/engines/ml/modalities/text/preprocess.py` steps), image (resize, crop, normalise, colour), tabular (impute, encode, scale), time-series (window, resample, lag features). | M (text, image, tabular) / V1 | S |
| FR-A-08 | Augmentation nodes for image (torchvision v2 / Albumentations), text and audio. They can run offline (materialised) or online (in the training data loader). | V1 | E |
| FR-A-09 | Train/validation/test split with random, stratified, group-aware and time-based strategies and a fixed seed. | M | S |
| FR-A-10 | Every materialised dataset produces an immutable **dataset version** (content-addressed manifest + schema + split assignments + producing graph version). | M | E |
| FR-A-11 | Dataset viewer: paged sample browser per modality (image grid, text, table, waveform/spectrogram, time-series plot), with column statistics and label distribution. | M (image, text, table) / V1 | E |
| FR-A-12 | Quality checks: missing values, duplicates (exact and near; MinHash exists for text), class imbalance, label-schema violations, corrupt files. | V1 | E |
| FR-A-13 | Leakage detection: exact and near-duplicate overlap across splits, group leakage, temporal leakage for time-based splits, and target-leak heuristics for tabular data. | V1 | E (near-dup on images/audio is R-adjacent) |
| FR-A-14 | Synthetic data generation nodes: parametric generators (tabular/time-series), augmentation-based oversampling, and LLM/diffusion-based generation through a model node. | L | E |
| FR-A-15 | Annotation via integration: export a dataset version to Label Studio (or similar), import annotations back as a new version. | V1 | S |
| FR-A-16 | Data graphs can run as a run (same run abstraction as training) on the local pool or Ray Data. | M (local) / V1 (Ray) | E |
| FR-A-17 | Graph, video and 3D modalities: loaders (PyG datasets, decord/torchvision video, Open3D/trimesh point clouds) and minimal viewers. | L | E |

### B. Model Studio

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-B-01 | Infinite canvas editor for model graphs: drag components from a searchable library, connect typed ports, multi-input/multi-output nodes, undo/redo, copy/paste, auto-layout (ELK). | M | E |
| FR-B-02 | Component parameters are edited in a schema-driven inspector. Expressions referencing graph-level hyperparameters (for example `d_model`, `n_heads`) are allowed. | M | E |
| FR-B-03 | Branching, merging (add, concat, multiply, custom), residual/skip connections, and multiple model outputs are supported. | M | S |
| FR-B-04 | Reusable **subgraphs**: select nodes → "make component"; nest subgraphs; repeat a subgraph N times (for example N Transformer blocks) without copying nodes. | M | E |
| FR-B-05 | Core component library: linear/MLP, conv 1d/2d/3d and transposed, pooling, RNN/GRU/LSTM, embeddings, multi-head attention, Transformer encoder/decoder blocks, normalisation (Batch/Layer/Group/RMS), activations, dropout, reshape/permute/slice/index, elementwise and reduction math, losses. | M | S |
| FR-B-06 | Extended library: SSM blocks (for example S4/Mamba-style via plugin), diffusion building blocks (UNet blocks, noise schedulers, timestep embeddings), flow-matching utilities, GAN/VAE patterns (reparameterisation, discriminators), GNN layers via PyTorch Geometric, point-cloud layers (PointNet-style). | V1 | E |
| FR-B-07 | **Custom-code node**: the user writes a PyTorch `nn.Module` or function in Monaco, declares (or infers by tracing) ports and shapes, and uses it like any component. | M | E |
| FR-B-08 | Register a custom node or subgraph into the project or organisation library, with version and manifest. | V1 | S |
| FR-B-09 | Shape inspection: every edge shows its symbolic shape (for example `[B, T, 512]`) and dtype. Hovering a node shows parameter count and estimated activation memory. | M | E |
| FR-B-10 | Intermediate outputs: run a sample batch through the graph (on a chosen device) and inspect tensors per edge (stats, histogram, image/attention-map preview). | V1 | E |
| FR-B-11 | Import a `torch.nn.Module` that `torch.fx` can trace into MGIR. Untraceable submodules become opaque custom-code nodes, which the user can expand where possible. | V1 | E |
| FR-B-12 | Import Hugging Face Transformers / timm / torchvision models by name: as one opaque pretrained node (M) or expanded to block level (V1). | M (opaque) / V1 | E |
| FR-B-13 | Architecture visualisation: collapsed/expanded hierarchy views, minimap, export to SVG/PNG. | M | S |
| FR-B-14 | Model graphs are versioned. Each save creates an immutable revision, with a visual diff between revisions. | V1 | E |
| FR-B-15 | Templates (ResNet, U-Net, GPT block, ViT, VAE, DCGAN) are starting points that expand into editable graphs, not locked presets. | V1 | S |

### C. Tensor and graph validation

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-C-01 | Validation runs continuously as the user edits (target under 200 ms for graphs ≤ 500 nodes) and before every run. | M | E |
| FR-C-02 | Detects incompatible shapes using symbolic shape propagation, with named symbolic dimensions (batch, sequence length) and constraints. | M | E |
| FR-C-03 | Detects invalid parameter configurations (for example `d_model % n_heads != 0`, kernel larger than input) from component-declared constraints. | M | S |
| FR-C-04 | Detects dtype mismatches (for example float tensors into an embedding index port) and unsupported dtype/device combinations (for example bf16 on hardware without support). | M / V1 | S |
| FR-C-05 | Detects missing required inputs, dangling outputs, cycles (outside explicitly recurrent constructs), and type-incompatible connections at connect time. | M | S |
| FR-C-06 | Flags ops unsupported by the chosen export target (ONNX opset, TorchScript) or backend. | V1 | E |
| FR-C-07 | Estimates parameter memory, activation memory for a given batch/sequence size, optimizer state, and the resulting per-device memory under the chosen parallelism. Results are shown as ranges, with their assumptions. | V1 | E (exact for dynamic graphs is R) |
| FR-C-08 | Every diagnostic has a severity, the affected nodes and ports, a plain-language explanation, and, where possible, one-click fixes (for example "insert Flatten", "set in_features=2048"). | M | E |
| FR-C-09 | Custom-code nodes are validated by tracing with meta tensors (`torch.device("meta")`) / FakeTensor when possible. Otherwise their declared shape contract is trusted and marked "unverified". | V1 | E |
| FR-C-10 | Supports dynamic dimensions, variable sequence lengths (padding/masks, nested/jagged tensors where supported) and data-dependent shapes marked as unknown. | V1 | R for full generality |

### D. Code generation and synchronisation

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-D-01 | Generate a readable, PEP 8-formatted PyTorch `nn.Module` per graph and subgraph, with named submodules matching node names and comments linking back to node IDs. | M | E |
| FR-D-02 | Generated code is deterministic: the same MGIR always produces byte-identical output, so it diffs cleanly in git. | M | S |
| FR-D-03 | Custom-code nodes are emitted verbatim into the generated package. | M | S |
| FR-D-04 | Export a project as a standalone Python project: model package, dataset loading code, training script built from the recipe (plain PyTorch or Lightning Fabric), `pyproject.toml`, lock file, README. It runs without the platform. | V1 | E |
| FR-D-05 | Side-by-side graph and code view, with node↔code highlighting. | V1 | E |
| FR-D-06 | Edits to generated code inside supported regions are parsed back into MGIR (round-trip). Edits outside them convert the affected node to a custom-code node, with the user's confirmation. | V1 | R (general case) / E (restricted subset) |
| FR-D-07 | Import Python source files/packages containing modules (via `torch.fx` tracing plus source capture), per FR-B-11. | V1 | E |
| FR-D-08 | Export to ONNX, TorchScript and `torch.export` ExportedProgram. | V1 | S–E |

### E. Training Studio

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-E-01 | A **training recipe** editor, separate from the model graph: optimizer, LR, scheduler, loss (component or graph output), batch size, epochs/steps, gradient accumulation, mixed precision (fp16/bf16), gradient clipping, checkpoint policy, early stopping, seeds and determinism flags. | M | S |
| FR-E-02 | Every recipe field is actually honoured by the trainer. The current `core/engines/ml/modalities/text/trainer.py` ignores several of them (see audit); that is fixed as part of this requirement. | M | S |
| FR-E-03 | Loop types: standard supervised, LM (existing), and **custom loop**, where the user supplies a `training_step`/`fit` function with access to the model, optimizers, data loaders and logger. This covers GANs, RL-style and multi-optimizer setups. | M (standard, custom) | E |
| FR-E-04 | Single CPU and single GPU execution. | M | S |
| FR-E-05 | Multi-GPU and multi-node data parallel (DDP) and fully sharded (FSDP) through Ray Train launching torchrun-style process groups. | V1 | E |
| FR-E-06 | Tensor and pipeline parallelism via framework integration (for example DeepSpeed, Megatron-style or native PyTorch DTensor/pipelining) for supported model families, not for arbitrary graphs. | L | E / R for automatic partitioning |
| FR-E-07 | Fine-tuning modes for imported pretrained models: full, frozen layers (per node/subgraph), LoRA/PEFT (exists for LMs). | M | S |
| FR-E-08 | Hyperparameter sweeps (grid, random, Bayesian via Optuna/Ray Tune) over recipe and graph-level hyperparameters. | V1 | S |
| FR-E-09 | Pause, resume, stop at step granularity, resuming from the latest checkpoint (pause/stop exists for LMs). | M | E |
| FR-E-10 | Federated learning as a separate module with its own run type (Flower-based), with client simulation first. | L | E |

### F. Compute and resource orchestration

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-F-01 | Discover and register compute: local machine, remote machines via an agent (SSH bootstrap), and Ray clusters (including KubeRay). | M (local) / V1 | E |
| FR-F-02 | Inventory per node: CPU cores, RAM, GPUs (model, VRAM, compute capability), disk, network bandwidth estimate, drivers/CUDA version. | M (local) / V1 | S |
| FR-F-03 | Resource estimation per run from validation estimates (FR-C-07) and recipe; suggested batch size/parallelism. | V1 | E |
| FR-F-04 | Queueing and scheduling with priorities, quotas per project, gang scheduling for multi-GPU jobs; allocation and release. | M (single node exists) / V1 | E |
| FR-F-05 | Per-run utilisation monitoring (CPU, RAM, GPU util, VRAM, network) stored as run metrics. | V1 | S |
| FR-F-06 | Failure handling: worker heartbeat, detection of lost workers, automatic restart from last checkpoint with bounded retries, elastic resize where the strategy allows. | V1 | E |
| FR-F-07 | Cost tracking: user-entered hourly rates per node type; cost per run and per project. | V1 | S |
| FR-F-08 | Cloud GPU provisioning through Ray autoscaler / Kubernetes node pools. | L | E |
| FR-F-09 | Edge devices as deployment and inference targets (not training). | L | E |
| FR-F-10 | Heterogeneous training across mixed devices: an experimental, documented feature only. | L | R |

### G. Experiment management

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-G-01 | Every run records metrics, params, logs, system metrics, artefacts and checkpoints through a platform tracking interface (MLflow backend initially). | M | S |
| FR-G-02 | Live loss/metric charts streamed over the existing WebSocket channel. | M | S |
| FR-G-03 | Run comparison: parallel coordinates, overlaid curves, param diff, graph diff. | V1 | E |
| FR-G-04 | **Reproducibility record**: MGIR version hash, recipe, run spec, dataset version hash, container image digest, package lock, git commit (code-first), seeds, hardware. "Re-run" reproduces the run. | M | E |
| FR-G-05 | Checkpoint browser: list, download, resume from, promote to model version, retention policy. | V1 | S |
| FR-G-06 | Lineage graph: dataset version → run → model version → deployment. | V1 | E |

### H. Evaluation and deployment

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-H-01 | Evaluation runs with task metric packs: classification (accuracy, F1, AUROC, confusion matrix), regression, detection/segmentation (mAP, IoU), LM (exists), generation (FID/CLIP score via plugins), forecasting (MAE, MAPE). | M (classification, regression, LM) / V1 | S |
| FR-H-02 | Error analysis: per-sample predictions table, slicing by metadata, worst-k examples, confusion drill-down. | V1 | E |
| FR-H-03 | Model comparison across versions on the same evaluation dataset version. | V1 | S |
| FR-H-04 | Model registry with stages (none / staging / production / archived), lineage and model cards. | V1 | S |
| FR-H-05 | Export: PyTorch state dict + generated code, TorchScript, ONNX, `torch.export`, Hugging Face format for HF-derived models, plus optional quantisation (int8 exists for LMs). | M (state dict, ONNX) / V1 | S–E |
| FR-H-06 | API deployment as a Docker container (exists for LMs) generalised to any registered model with a generated request/response schema. | M | E |
| FR-H-07 | Batch inference over a dataset version, producing a new dataset version of predictions. | V1 | S |
| FR-H-08 | Edge export (ONNX Runtime Mobile, TFLite via conversion, ExecuTorch, TensorRT) where the model's ops allow. | L | E |
| FR-H-09 | Cloud targets (Kubernetes/KServe, SageMaker, Vertex, Azure ML). | L | E |

### X. Cross-cutting

| ID | Requirement | Prio | Diff |
|---|---|---|---|
| FR-X-01 | Everything visible in the UI is available through a versioned REST API and a Python SDK. Code-first users never have to open the UI. | M (API) / V1 (SDK) | E |
| FR-X-02 | Plugin system: Python packages register components, data stages, connectors, metric packs and deployment targets via entry points and a manifest. The UI renders from the backend-served schemas. | V1 (internal use in M) | E |
| FR-X-03 | Authentication (local accounts + OIDC), project-level roles (owner, editor, viewer). | M (auth) / V1 (roles) | S |
| FR-X-04 | Projects can be exported/imported as a bundle (graphs, recipes, dataset manifests, run records). | V1 | S |

## 4. Non-functional requirements

### 4.1 Performance

| ID | Requirement |
|---|---|
| NFR-P-01 | Canvas stays interactive (≥ 50 fps pan/zoom) with 500 visible nodes. Graphs up to 5,000 nodes are usable through collapsing subgraphs. |
| NFR-P-02 | Incremental validation under 200 ms p95 for ≤ 500 nodes; full validation under 2 s for 5,000 nodes. |
| NFR-P-03 | Code generation under 1 s for ≤ 500 nodes. |
| NFR-P-04 | Generated code trains within 5% of the throughput of an equivalent hand-written PyTorch model on the same hardware. `torch.compile` is optional and must work on generated code. |
| NFR-P-05 | Platform overhead per run start (scheduling + environment ready, excluding image pull and data download) under 10 s on a warm cluster. |
| NFR-P-06 | Live metric latency from training process to chart under 2 s. |

### 4.2 Scale

| ID | Requirement |
|---|---|
| NFR-S-01 | Runs on one laptop with `docker compose` (API, frontend, Postgres, Redis, MinIO, local worker), with no Kubernetes required. |
| NFR-S-02 | Scales to at least 64 GPUs across 8+ nodes for a single run, and to hundreds of concurrent runs per installation, without control-plane redesign. |
| NFR-S-03 | Datasets up to tens of TB are referenced in object storage and streamed. The control plane never copies them. |
| NFR-S-04 | Metric ingestion of at least 10k points/s per installation. |

### 4.3 Reproducibility

| ID | Requirement |
|---|---|
| NFR-R-01 | Every run is fully specified by immutable, content-hashed inputs (FR-G-04). Mutable references ("latest") are resolved to hashes at submission. |
| NFR-R-02 | Execution environments are container images pinned by digest. Custom components carry their dependency specs. |
| NFR-R-03 | Re-running a run with determinism flags on the same hardware class reproduces metrics bit-for-bit where PyTorch supports it, and within documented tolerance otherwise. |
| NFR-R-04 | MGIR has a schema version and migrations. Old graphs always load. |

### 4.4 Reliability and fault tolerance

| ID | Requirement |
|---|---|
| NFR-F-01 | Loss of a worker during a run causes at most the work since the last checkpoint to be lost. Retry is automatic up to a configured limit. |
| NFR-F-02 | Control-plane restart does not kill running jobs; state is reconciled from Postgres and the executor. (Today state lives in memory/Redis; see audit.) |
| NFR-F-03 | Graph editor autosaves; no edit is lost on browser crash. |

### 4.5 Security

| ID | Requirement |
|---|---|
| NFR-SEC-01 | User code (custom nodes, custom loops, imported modules, plugins not on an allow-list) **never** runs in the API process. It runs in isolated containers (gVisor/Firecracker considered, see D17), with resource limits and default-deny network egress. |
| NFR-SEC-02 | All API endpoints require authentication. (Today there is none; see audit.) |
| NFR-SEC-03 | Secrets (storage credentials, HF tokens, cloud keys) live in a secret store and are injected into runs on demand; they are never written to logs, MGIR or exported projects. |
| NFR-SEC-04 | Imported model files are loaded safely (`safetensors` preferred; `torch.load(weights_only=True)`; pickle-based formats only inside the sandbox). |
| NFR-SEC-05 | Audit log of who ran what, on which data, with which code. |

### 4.6 Extensibility

| ID | Requirement |
|---|---|
| NFR-E-01 | Adding a component, data transform, connector, metric pack or deployment target requires **no frontend change**: the UI renders from backend-served manifests (extending the existing `GET /pipelines/stages` approach). |
| NFR-E-02 | The execution backend (local pool, Ray, KubeRay) is behind an executor interface. The ML framework is behind the lowering/codegen interface, so a JAX backend could be added without touching the editor. |
| NFR-E-03 | Public APIs and the MGIR schema are versioned with a deprecation policy. |

### 4.7 Usability

| ID | Requirement |
|---|---|
| NFR-U-01 | A user who knows PyTorch can build, validate and train a small CNN on an image-folder dataset within 15 minutes of first login, without documentation. |
| NFR-U-02 | All error messages (validation, run failures) name the node/field responsible and suggest a fix where possible. |
| NFR-U-03 | Keyboard-driven editing (command palette, quick-add) for expert users. |

## 5. Key scope decisions

### Decision 1: how universal is "universal" in v1?

| Option | Pros | Cons |
|---|---|---|
| a. All eight modalities and all model families at parity | Matches the spec literally | Huge surface; nothing gets finished; testing burden |
| b. **Universal core, prioritised packs** (recommended) | The IR, editor, validation and runtime are modality-agnostic from day one. Built-in packs ship for image/text/tabular/time-series first; others arrive via the same plugin mechanism | Some modalities feel thin in v1 |
| c. Narrow product (for example vision only) | Fast | Contradicts constraint 1 of the spec; painting into a corner |

Recommendation: **b**. The tests of universality are the **custom-code node** and the **plugin manifest**. If a user can build any PyTorch model and any data transform through them, the core is universal even when the built-in library is not.

### Decision 2: what does "bidirectional sync" promise?

| Option | Pros | Cons |
|---|---|---|
| a. Full round-trip for arbitrary Python | Ideal UX | Not achievable in general (dynamic control flow, side effects, metaprogramming) |
| b. **Graph is the source of truth; code round-trips within a defined subset; everything else becomes custom-code nodes** (recommended) | Honest and predictable. It matches the spec's own caveat | Users must learn where the boundary lies |
| c. One-way generation only | Simple | Fails "visual and code equally important" |

Recommendation: **b**. Detailed in [d12-codegen-and-sync.md](d12-codegen-and-sync.md).

### Decision 3: build or integrate for annotation, tracking and orchestration?

Recommendation: **integrate** (Label Studio, MLflow, Ray/KubeRay) behind platform interfaces, and build only what differentiates: the graph IR, editor, validation, codegen and the unified run model. See [d04-competitive-landscape.md](d04-competitive-landscape.md) §6 and [d08-technology-choices.md](d08-technology-choices.md).

### Decision 4: deployment model for v1

| Option | Pros | Cons |
|---|---|---|
| a. **Self-hosted** (docker compose → Helm) (recommended) | Users keep their data and GPUs; it matches the current repo | Operational burden on users |
| b. Hosted SaaS | Easiest onboarding | Multi-tenancy, billing and isolation become v1 blockers |

Recommendation: **a**, with the security posture (sandboxing, auth) designed so that SaaS remains possible later.

## 6. Success criteria for v1

1. The eight reference workflows in [d02-personas-and-workflows.md](d02-personas-and-workflows.md) complete end to end without writing code outside custom-code nodes, except the code-first workflow (which must complete without opening the canvas).
2. A ResNet-50, a GPT-2-small-class decoder, a U-Net diffusion denoiser and a 2-layer GCN can each be built visually, validated, exported to standalone code and trained (DDP on ≥ 2 GPUs for the first two). The exported code passes a numerical-equivalence test against the platform's run.
3. `torch.fx` import succeeds on at least 80% of a curated torchvision/timm model list (graph or graph + opaque nodes) with no silent loss.
4. Killing a worker mid-run on a 2-node DDP job resumes from the last checkpoint automatically.
5. Every run in the registry can be re-run from its reproducibility record.
6. The current LM pipeline (collect → … → deploy) still works as a template, so the existing functionality does not regress.
