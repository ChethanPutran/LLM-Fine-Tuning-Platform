# D05: Technical feasibility assessment

Purpose: classify every module and every hard capability of the spec by difficulty, explain why, name prior art, and say what a small team can realistically ship in 6, 12 and 24 months.

Status: draft

Related: [00-spec.md](00-spec.md), [01-audit.md](01-audit.md), [d06-high-level-architecture.md](d06-high-level-architecture.md), [d08-technology-choices.md](d08-technology-choices.md), [d19-mvp-and-roadmap.md](d19-mvp-and-roadmap.md), [d20-risks-and-research.md](d20-risks-and-research.md).

## 1. Method and labels

Each capability gets one of the three labels from the [README](README.md):

- **Straightforward (S)**: known techniques and maintained libraries exist; the work is integration plus UI.
- **Substantial engineering (E)**: we know how to do it, prior art exists, but it is large, has many edge cases, or needs sustained effort to make robust.
- **Research (R)**: no known general solution; we can ship a restricted version but the general case may not be solvable, or the cost/benefit is unknown.

"Small team" in this document means 3–5 engineers (one frontend-heavy, one ML-systems, one backend/infra, plus one or two generalists), building on the current repository rather than starting over. Estimates assume the architecture in [d06](d06-high-level-architecture.md): PyTorch first, a platform-owned graph IR (MGIR, see [d09](d09-graph-ir.md)), React Flow canvas, Postgres + S3-compatible storage + Redis, Ray for distributed execution.

The current repository is a useful starting point for modules A, E, F, G and H in their **workflow** aspects (a DAG engine with per-step control, a Redis-backed worker pool, a backend-served stage catalog, Docker serving). It gives nothing for modules B, C and D, which are the core of the spec ([01-audit.md](01-audit.md)).

## 2. Feasibility by module

### A. Data Studio: overall **E**

| Capability | Label | Reasoning and prior art |
|---|---|---|
| Upload, import from HF Hub / Kaggle / URLs, connect S3/GCS/Azure | S | `fsspec`, `huggingface_hub`, `datasets`, cloud SDKs. Resumable uploads (tus or S3 multipart) are routine. |
| Per-modality readers (image, audio, video, text, tabular, time series, graph, 3D) | E | Each modality has a good library (Pillow/torchvision, torchaudio/soundfile, PyAV/decord, Arrow/Polars, PyG/DGL, Open3D/trimesh). The work is a common *dataset manifest* abstraction over all of them plus previews and statistics for each. Eight modalities times (read, preview, stats, augment) is a lot of surface. |
| Visual data pipeline editor | E | The current stage DAG engine (`core/pipeline/engine/`) already executes DAGs with typed artifacts (`artifact_resolver.NODE_OUTPUTS`); it needs typed ports, a canvas, and stages for non-text modalities. Prior art: KNIME, Orange, Dataiku, ComfyUI (for the canvas pattern). |
| Cleaning, augmentation, splitting | S per op, E overall | Albumentations, torchvision v2 transforms, audiomentations, nlpaug. Group-aware and time-aware splitting is well known but needs metadata. |
| Annotation and labeling | E (integrate) / E+ (build) | Building a labeling tool for 8 modalities is a product in itself (Label Studio, CVAT). Recommendation: integrate Label Studio / CVAT through a connector plugin, don't build. |
| Synthetic data generation | S for templates, R for "generate a realistic dataset for any task" | Simple generators (sklearn `make_*`, procedural images, LLM-prompted text) are easy. Fidelity and privacy guarantees for arbitrary domains are open research. |
| Dataset versioning | S–E | Content-addressed manifests (hash per file, manifest per version) are well understood (DVC, lakeFS, Delta/Iceberg). The engineering is lineage plumbing, not the hashing. |
| Quality validation | S–E | Great Expectations / Pandera for tabular, cleanlab for label noise, dedup (MinHash already in `core/engines/ml/modalities/text/preprocess.py`). |
| Leakage detection | E (heuristics) / R (general) | Exact and near-duplicate across splits, entity/group overlap and temporal leakage are tractable heuristics. Detecting semantic leakage in general (target encoded in a feature, paraphrase overlap) has no complete solution. |

What makes it hard: breadth. No single piece is novel; the product cost is building a coherent manifest and preview model across eight modalities and keeping datasets that do not fit in memory streamable.

### B. Model Studio: overall **E**, with **R** edges

| Capability | Label | Reasoning and prior art |
|---|---|---|
| Drag/drop/connect canvas with parameter panels | S | React Flow, Rete, LiteGraph; ComfyUI and Node-RED show the interaction model works at scale. |
| Component library (MLP, CNN, RNN, attention, SSM, diffusion, flows, GAN/VAE, GNN, point cloud, norms, activations, losses, math) | E | Each component is a wrapper over a PyTorch / PyG / library module plus a shape rule. Several hundred components need shape rules, docs and tests. Composite architectures (diffusion, GAN, VAE) are not single layers; they are **subgraph templates plus a custom training loop**, which links to module E. |
| Branching, merging, residuals, reusable subgraphs | S–E | Natural in a DAG IR. Subgraph definitions with parameters (a "Transformer block" reused N times) need scoping, instancing and versioning. |
| Arbitrary architectures (loops, recurrence over time, data-dependent control flow, weight sharing, dynamic depth) | R for full generality | A dataflow DAG cannot express everything a Python `forward` can. Our answer: structured control-flow nodes (repeat N, scan over sequence dimension, conditional) for common cases, plus **custom-code nodes** for the rest. Prior art: TensorFlow's `cond`/`while_loop`, JAX `lax.scan`, `torch.cond`/`torch.export` control-flow ops. Making them pleasant to edit visually is unproven. |
| Inspect intermediate outputs | E | Requires running the graph on sample data in a sandbox and streaming activations back (hooks). Fine for small models; for large models needs sampling and memory limits. |
| Import existing models | E for torch.fx-traceable / HF models, R for arbitrary code | See section 3.3. |
| Custom components registered in the library | E | A plugin manifest plus sandboxed execution (sections 3.7 and [d18](d18-api-and-plugins.md)). |

What makes it hard: (1) the IR must be expressive enough for real research models without becoming "Python in boxes"; (2) graph sizes: a 32-layer transformer expanded is thousands of nodes, so the editor must collapse subgraphs and never render the expanded graph by default; (3) the UX must stay faster than writing code for an expert, otherwise experts will not use it.

### C. Tensor and graph validation: overall **E**, symbolic shapes partly **R**

| Capability | Label | Reasoning |
|---|---|---|
| Missing inputs, dangling ports, cycles, invalid connections | S | Graph checks; the existing `dag_validator.py` does this for pipelines. |
| Parameter validation (types, ranges, enums) | S | JSON Schema / Pydantic from component manifests. |
| Static shape and dtype inference with concrete dims | S–E | Each op declares a shape rule; propagate in topological order. ONNX shape inference and `torch._meta` / `FakeTensor` do exactly this. |
| Symbolic dims (`batch`, `seq_len`, `H*W/16`) | E | SymPy-style symbolic integers with equality constraints. Prior art: `torch.fx.experimental.symbolic_shapes` (ShapeEnv), ONNX symbolic dims, TVM Relax shape expressions. Hard cases: data-dependent shapes (`nonzero`, masking, ragged batches), divisibility constraints, and giving a *readable* explanation of why two symbols do not unify. |
| Custom-code nodes | E | Cannot be inferred statically. Options: user-declared shape signature, or run under `FakeTensor`/meta device in a sandbox to infer. Both supported. |
| Device compatibility | S–E | Op support tables per backend (CPU/CUDA/MPS/ROCm), dtype support (bf16 on older GPUs). |
| Memory estimation | E (good estimates) / R (accurate for arbitrary graphs) | Parameters + optimizer state + activations is computable for static graphs; activation memory under checkpointing, FSDP, fused kernels and allocator fragmentation is only approximable. Prior art: DeepSpeed and HF Accelerate memory estimators, `torch.cuda.memory` profiling. Present as a range with a "measured" mode (dry run on meta device and one real step). |
| Human-readable explanations and fix suggestions | E | Rule-based messages per check, plus suggestions ("insert Flatten", "set in_features=512"). An LLM assist is optional, not required. |

### D. Code generation and synchronization: overall **E**, bidirectional sync **R** in general

| Capability | Label | Reasoning |
|---|---|---|
| Graph → readable PyTorch `nn.Module` source | E | Template- and AST-based generation (`libcst` / Python `ast`), with names from the graph, subgraphs as submodules. Prior art: Keras functional → code tools, Netron (viewing only), torch.fx `GraphModule.code` (readable but flat). The repo has a pipeline-level `code_generator.py` that emits a script driving the engine; this is not model codegen and does not transfer. |
| Export standalone Python project | S once codegen exists | Cookiecutter-like template: model, data loaders, training recipe, `pyproject.toml`, lockfile. |
| Import compatible modules (code → graph) | E | `torch.fx` symbolic tracing or `torch.export` give a graph for traceable modules; map ATen/module calls to library components, collapse known submodules (keep `nn.Module` hierarchy as subgraphs), and wrap the rest as custom-code nodes. |
| Edit generated code and reflect changes back to the graph | R in general, E for a constrained subset | See section 3.3. |

### E. Training Studio: overall **E**

| Capability | Label | Reasoning |
|---|---|---|
| Optimizer, LR, schedulers, batch size, epochs, accumulation, AMP, clipping, checkpointing, early stopping, seeds | S | All standard PyTorch. The audit notes these fields already exist in `core/engines/ml/training/config.py` but `core/engines/ml/modalities/text/trainer.py` ignores most of them; the work is a framework-neutral "training recipe" object and a runtime that honours it. |
| Custom training loops (GAN, diffusion, RL-style, contrastive, meta-learning) | E | Must be a first-class *loop* abstraction: step functions with named models/optimizers, not a single `loss.backward()`. Prior art: Lightning `LightningModule.training_step`, Lightning Fabric, HF Accelerate, Composer. Visual editing of the loop itself: E for a block-structured "step graph", R if it should be as general as code. |
| Single CPU / single GPU | S | Exists for CPU. |
| Multi-GPU DDP and FSDP (FSDP2) | E | Well supported by PyTorch and Ray Train; the work is launching, data sharding, checkpoint layout (`torch.distributed.checkpoint`), and debugging UX. |
| Tensor and pipeline parallelism | E for supported model families, R for arbitrary user graphs | TP/PP require knowing how to split *this* model (Megatron-LM, DeepSpeed, `torch.distributed.tensor` / DTensor, PiPPy now in `torch.distributed.pipelining`). For arbitrary MGIR graphs, automatic sharding plans are a research topic (Alpa, GSPMD, nnScaler). Ship as: user-annotated sharding on graph nodes for known patterns (linear, attention, embedding), no automatic planner. |
| Federated learning | E (via Flower) | Separate module; see section 3.5. |

### F. Compute and distributed orchestration: overall **E**, heterogeneous training **R**

| Capability | Label | Reasoning |
|---|---|---|
| Local worker pool, discovery of CPU/RAM | S | Exists (`core/pipeline/execution/resource_manager.py`, `core/pipeline/engine/orchestration/`). |
| GPU discovery and VRAM tracking | S | NVML (`pynvml`), `torch.cuda`, Ray resource detection. |
| Remote machines joining as workers ("bring your own node") | E | Agent process that registers with the control plane, authenticates, reports resources and pulls work. The existing Redis Streams worker (`engine/orchestration/worker.py`) is a prototype of this. |
| Cluster backends (Kubernetes via KubeRay, Slurm) | E | Integrations exist; the engineering is multi-tenancy, images, storage mounts and quota. |
| Cloud GPU provisioning | E | SkyPilot-style provisioning or Ray autoscaler; cost tracking from provider pricing APIs. |
| Scheduling, allocation, quotas, preemption | E | Single-cluster gang scheduling is solved (Kueue, Volcano, Ray placement groups); a multi-backend global scheduler is real work. |
| Failure handling and checkpoint-based recovery | E | Elastic restarts (torchrun elastic, Ray Train fault tolerance) plus a run state machine that resumes from the latest checkpoint. |
| Cost tracking | S–E | Metering GPU-seconds per run is easy; accurate cloud billing reconciliation is fiddly. |
| Edge devices as training workers | R (useful training), E (as inference targets) | Phones/Jetsons can serve or run small federated clients; synchronous training across them is not practical. |

### G. Experiment management: overall **S–E**

MLflow (already a dependency in `backend/pyproject.toml`, flag `use_mlflow` unconnected) covers params, metrics, artifacts, model registry. Live loss graphs over WebSocket (the repo already has `/ws/executions/{id}`), GPU/CPU monitoring per run (NVML sampled by the worker), comparison tables, and reproducibility records (graph version, recipe, dataset manifest hash, image digest, git SHA, seed) are each **S**; making the lineage complete and trustworthy across all modules is **E**. Bit-exact reproducibility on GPUs is **R**-adjacent (non-deterministic kernels); we promise "re-runnable with the same inputs", and deterministic mode as an opt-in.

### H. Evaluation and deployment: overall **E**

| Capability | Label | Reasoning |
|---|---|---|
| Task-specific metrics, model comparison | S per task, E overall | torchmetrics, `evaluate`, scikit-learn. A metric is a plugin component. |
| Error analysis (slices, confusion, worst examples) | E | Needs per-example prediction storage and a slicing UI. |
| Registry | S | MLflow Model Registry behind a platform interface. |
| Export formats (TorchScript is deprecated in favour of `torch.export`; ONNX; ExecuTorch; TensorRT; Core ML) | E | Export works for well-behaved graphs; failures on custom ops and dynamic control flow are frequent. MGIR knows which nodes are exportable, which turns export failures into validation errors early. |
| API deployment, batch inference | S–E | Extends `core/engines/ml/serving/deploy.py` (Docker FastAPI server). Batch inference is a run type on the execution engine. |
| Edge deployment | E | ExecuTorch, ONNX Runtime Mobile, TFLite/LiteRT, Core ML; per-target quantization and op coverage. |

## 3. Hard capabilities

### 3.1 Visual graph editing of arbitrary architectures: **E** (bounded) / **R** (fully general)

- **Prior art:** Deep Learning Studio and Nvidia DIGITS (discontinued), Lobe (shut down), Sony Neural Network Console, KNIME deep learning, Netron (view only), ComfyUI (inference workflows, very successful), Ludwig and Keras functional API (declarative, not visual), PyTorch's `torch.fx` graph.
- **Why it is hard:** visual DAG editors historically lose to code once models exceed about 50 meaningful nodes or need control flow. Real models need repetition (N identical blocks with or without weight sharing), scans over time, conditionals, and parameterised subgraphs.
- **Approach:**
  - hierarchical subgraphs, collapsed by default;
  - `Repeat`, `Scan` and `Cond` structural nodes with explicit semantics in MGIR;
  - custom-code nodes as an escape hatch;
  - "code view" always one click away.
- **Feasible goal:** any model whose `forward` is a static dataflow graph, plus structured loops, plus opaque code islands. That covers CNNs, transformers, U-Nets, most GNNs and SSM blocks. It does not cover models whose structure depends on input values, other than through code islands.

### 3.2 Shape inference with symbolic dimensions: **E**, with **R** corners

- **Prior art:**
  - ONNX shape inference;
  - PyTorch `ShapeEnv` / `torch.export` dynamic shapes (`Dim`);
  - JAX `jax.eval_shape` with symbolic shapes (`jax.export.symbolic_shape`);
  - TVM Relax;
  - TensorFlow `TensorShape` with `None`.
- **Approach:**
  - each component's shape rule is an expression over input shape symbols and parameters, evaluated with a small symbolic integer library (SymPy or our own linear-arithmetic core);
  - constraints (`a == b`, `a % 16 == 0`) are collected and checked;
  - unresolved constraints become warnings rather than errors.
- **Hard parts:**
  - data-dependent output shapes (boolean masking, `nonzero`, top-k with dynamic k);
  - ragged and nested tensors;
  - graph tensors with variable node/edge counts;
  - explaining failures in user terms;
  - keeping hundreds of shape rules consistent with actual PyTorch behaviour. Mitigation: a CI harness that checks every rule against `torch` on meta tensors with random shapes.

### 3.3 Bidirectional code ↔ graph synchronization: **R** in general, **E** for a defined subset

- **Prior art:**
  - round-trip editors in other domains: LabVIEW (graph is source), Simulink (graph is source, codegen one-way), Unreal Blueprints (graph is source), Enso/Luna (a language designed for dual representation);
  - in ML, there is no widely used tool that round-trips arbitrary PyTorch.
- **Why the general case is unsolvable in practice:** Python `forward` methods mix tensor dataflow with arbitrary control flow, side effects, Python data structures and calls into third-party code. Tracing (fx/export) loses the source structure (comments, names, loops become unrolled ops). Parsing source (AST) keeps structure but cannot know tensor semantics.
- **Feasible design** (detail in [d12](d12-codegen-and-sync.md)):
  - **The MGIR graph is the source of truth.** Generated code carries stable node IDs in structured regions.
  - Edits inside **custom-code nodes** and inside generated parameter literals (layer sizes, activation choice) round-trip.
  - Edits that change structure in a recognised pattern (a call to a known component inside the `forward` region) are parsed back with `libcst`.
  - Anything else turns the edited region into a custom-code node, which is lossless but opaque, and the user is told so.
  - **Import** of external code is a one-way, best-effort operation (fx/export + pattern matching).
- **Research question:** how large the round-trippable subset can be before the generated code stops being idiomatic. Treat as a stretch goal with a measurable target (for example, 90% of edits made in a user study round-trip without being turned into opaque nodes).

### 3.4 Heterogeneous distributed training: **R**

- **Scope:** training one model synchronously across devices with different speeds, memory sizes and network links (for example, an A100 server plus two consumer GPUs plus a laptop over Wi-Fi).
- **Prior art:**
  - heterogeneity-aware schedulers and planners: Gavel, Sia, Whale, Metis, HetPipe, AMP;
  - Hivemind / Petals and decentralized SGD for volunteer compute;
  - DiLoCo and related low-communication methods (local SGD with infrequent synchronisation).
- **What is hard:**
  - synchronous DDP runs at the speed of the slowest worker;
  - all-reduce over slow links dominates step time;
  - mixed GPU generations differ in dtype support and numerics;
  - NCCL requires homogeneous-enough setups, and Gloo is slow;
  - failures are frequent on consumer machines.
- **Recommended stance:**
  1. Support **heterogeneous clusters at the job level**: different jobs go to different hardware. This is **E**, and it is what most users need.
  2. Support **homogeneous groups within a job**: DDP/FSDP only across matched devices with fast interconnect. Validation warns when the run spec mixes them.
  3. Offer **asynchronous/low-communication training** (local SGD / DiLoCo-style outer optimizer) as an experimental recipe for weakly connected heterogeneous workers. This is **R**: it converges for some workloads, but quality trade-offs are workload-specific.
  4. Do not promise automatic uneven partitioning (unequal batch sizes or pipeline stages per device); leave it as a research item in [d20](d20-risks-and-research.md).

### 3.5 Federated learning: **E** (with Flower), privacy features **E–R**

- **Not the same as DDP**, as the spec requires:
  - data never leaves clients;
  - clients are intermittently available;
  - aggregation happens per round (FedAvg, FedProx, FedOpt);
  - clients are non-IID;
  - the trust model differs.
- **Prior art:** Flower, NVIDIA FLARE, FedML, PySyft, TensorFlow Federated (see [d08](d08-technology-choices.md) for status caveats).
- **Approach:** a separate run type, "federated run": the same model graph and recipe, plus a federation spec (strategy, rounds, client selection, client data binding), executed by a Flower server inside a platform job, with clients that are platform agents on remote nodes or external Flower clients.
- **Difficulty:**
  - the basic version is **E**;
  - secure aggregation and differential privacy exist in Flower and Opacus, but tuning them and making the guarantees meaningful is **E–R**;
  - cross-device FL on phones is out of scope for the first 24 months.

### 3.6 Multi-modal data studio: **E**

Covered in module A. The decisive design choices:

- **One manifest format with modality-specific schemas.** Arrow/Parquet tables of samples, with large blobs referenced by object-store URIs.
- **Streaming loaders.** WebDataset/MosaicML Streaming-style shards, or Ray Data.

The hard parts are scale (video and 3D), preview rendering in the browser (video thumbnails, point-cloud viewers such as three.js / potree, audio waveforms), and label schemas for each task type (boxes, masks, keypoints, spans, time segments). None is research; all are substantial.

### 3.7 Sandboxed custom code: **E**

- **Need:** users run arbitrary Python (custom nodes, custom loops, plugins, data transforms). The current system runs everything in the API or worker processes and has no authentication ([01-audit.md](01-audit.md)).
- **Prior art:** Jupyter Enterprise Gateway, Kaggle kernels, Google Colab (gVisor), AWS Lambda (Firecracker), Modal (gVisor), E2B (Firecracker).
- **Approach** (detail in [d17](d17-security-and-isolation.md)):
  - per-run containers with no API credentials;
  - scoped object-store tokens;
  - network egress policy;
  - resource limits;
  - gVisor where GPU passthrough allows.
- **What is hard:**
  - GPU access inside strong sandboxes (gVisor has `nvproxy` GPU support with a limited set of supported drivers; Firecracker has no general GPU passthrough; Kata supports passthrough via VFIO);
  - fast interactive shape inference on custom code (needs warm sandbox pools);
  - dependency management for user code (per-project images built from a lockfile).
- **Labels:** single-tenant self-hosted is **S–E**; multi-tenant hosted with GPUs is **E**, with operational risk.

## 4. Feasibility matrix

| Area | Label | Main difficulty | Reuse from current repo | Key prior art |
|---|---|---|---|---|
| A Data Studio (core: upload, import, manifests, versioning) | S–E | Breadth across modalities | `core/engines/ml/modalities/text/preprocess.py`, data collection scrapers, `/preprocessing/upload` | DVC, lakeFS, HF datasets, Ray Data |
| A Labeling | E (integrate) | Product breadth | none | Label Studio, CVAT |
| A Leakage detection | E / R | Semantic leakage | MinHash dedup | cleanlab, Deepchecks |
| B Canvas and component library | E | Hundreds of components with shape rules | `reactflow` already a frontend dependency (`PipelineVisualizer.jsx`) | ComfyUI, Neural Network Console |
| B Arbitrary architectures | R (general) | Control flow, dynamic structure | none | torch.cond, lax.scan |
| C Structural validation | S | none | `dag_validator.py` | ONNX checker |
| C Symbolic shape inference | E (R corners) | Data-dependent shapes, explanations | none | ShapeEnv, ONNX, TVM Relax |
| C Memory estimation | E / R | Activation and allocator behaviour | fixed per-job memory figures in the scheduler | DeepSpeed estimator |
| D Graph → code | E | Readable, idiomatic output | none (pipeline `code_generator.py` is unrelated) | fx codegen, libcst |
| D Code → graph import | E | Mapping traced ops back to components | none | torch.fx, torch.export |
| D Bidirectional sync | R (general) / E (subset) | Unrestricted Python | none | LabVIEW, Enso |
| E Recipes, AMP, checkpoints, early stopping | S | none | `core/engines/ml/modalities/text/trainer.py`, `core/engines/ml/training/config.py` | Lightning, Accelerate |
| E Custom loops | E | Abstraction design | none | Lightning, Fabric, Composer |
| E DDP/FSDP | E | Launch, checkpoint layout, debugging | none | Ray Train, torchrun |
| E TP/PP for arbitrary graphs | R | Automatic sharding | none | Megatron, DTensor, Alpa |
| E Federated | E | Separate runtime and trust model | none | Flower, NVFlare |
| F Local and remote worker pool | S–E | Auth, agent lifecycle | `engine/orchestration/` (streams, leases, heartbeats) | Ray, Celery |
| F Cluster backends and cloud provisioning | E | Multi-tenancy, images, quota | none | KubeRay, Kueue, SkyPilot |
| F Failure recovery | E | Checkpoint plus elastic restart semantics | pause/stop controls (`control.py`), retry handler | torchrun elastic, Ray Train |
| F Heterogeneous single-job training | R | Stragglers, slow links | none | DiLoCo, Hivemind, HetPipe |
| G Tracking, registry, live metrics | S–E | Complete lineage | WebSocket progress, MLflow dependency | MLflow, W&B |
| H Eval, export, serving | E | Export of custom ops; edge targets | `core/engines/ml/modalities/text/evaluate.py`, `optimize.py`, `serving.py` | torch.export, ONNX, ExecuTorch, Triton |
| Plugin system | E | Stable contracts, versioning | `GET /pipelines/stages`, handler registry | VS Code extensions, ComfyUI custom nodes, Airflow providers |
| Sandboxing | E | GPU inside strong isolation | none | gVisor, Firecracker, Kata |
| Multi-backend (JAX, TF) via IR | E per backend, R for parity | Op semantics differ; custom code is PyTorch | none | ONNX, StableHLO, Keras 3 |

## 5. What a small team can realistically build

These views are consistent with the roadmap in [d19](d19-mvp-and-roadmap.md); that document holds the authoritative milestone list.

### 6 months: "Visual PyTorch for single-node work"

- **Foundations:**
  - Postgres metadata (projects, graphs, datasets, runs);
  - MinIO object store;
  - authentication on the API (OIDC, single org);
  - Redis kept for events and controls.
- **MGIR v1:**
  - about 80–120 core components (linear, conv1d/2d/3d, pooling, norms, activations, embedding, attention/MHA, transformer block, LSTM/GRU, reshape/concat/add/math ops, common losses);
  - subgraphs;
  - concrete and symbolic shape inference for those components;
  - structural validation with readable errors.
- **Model Studio v1:** React Flow canvas with ELK layout, parameter panel from schemas, shape annotations on edges, collapsible subgraphs, a read-only Monaco code pane.
- **Codegen v1:** graph → `nn.Module` source; export a standalone project; custom-code nodes with user-declared shapes.
- **Training v1:**
  - a framework-neutral training recipe (standard supervised loop plus a user step-function hook);
  - single CPU/GPU through the existing worker pool, executed in a container;
  - checkpoints to the object store;
  - live metrics;
  - MLflow logging.
- **Data v1:** image, text and tabular datasets; upload and HF import; manifests with content hashes; train/val/test split; previews. The existing text pipeline becomes a set of data-graph stages.
- **Not in scope:** distributed training, federated learning, bidirectional sync, labeling, edge.

### 12 months: "Team tool, multi-GPU, round-trip for the common cases"

- Distributed execution:
  - Ray backend;
  - DDP and FSDP on a single node and multi-node (homogeneous);
  - KubeRay optional;
  - elastic restart from checkpoint;
  - per-run GPU monitoring;
  - quotas.
- Import from code via torch.fx / torch.export for traceable modules and HF models; editable generated code with round-trip for parameter edits and custom-code regions.
- Plugin system v1 (entry points plus manifest); user component library; sandboxed custom code with gVisor on CPU and on supported GPUs.
- Custom training loops as named step functions (GAN, diffusion templates).
- Audio, time series and graph data; augmentation stages; quality checks; leakage heuristics; Label Studio connector.
- Evaluation suites per task; registry; ONNX and `torch.export` export; Docker and Kubernetes deployment; batch inference.
- Experiment comparison UI and a reproducibility record.

### 24 months: "Universal-ish"

- Video and 3D data; streaming shards at scale; dataset diffing.
- Structured control-flow nodes (`Repeat`, `Scan`, `Cond`) with visual editing; a larger component library contributed by plugins; activation inspection on sample batches.
- Annotated tensor parallelism and pipeline parallelism for supported patterns; cost tracking; cloud provisioning (SkyPilot or the Ray autoscaler).
- Federated runs via Flower (cross-silo); experimental low-communication training for heterogeneous workers.
- Edge export (ExecuTorch, ONNX Runtime Mobile) with on-device benchmarking.
- A JAX lowering for a subset of MGIR, as a proof that the IR is backend-neutral (optional).
- **Still research after 24 months:**
  - fully general bidirectional sync;
  - automatic sharding of arbitrary graphs;
  - accurate memory prediction for arbitrary graphs;
  - synchronous training across strongly heterogeneous hardware.

## 6. Conclusions

1. Nothing in the spec is infeasible if scoped. The truly open problems are narrow:
   - general bidirectional sync;
   - heterogeneous synchronous training;
   - automatic parallelism for arbitrary graphs;
   - precise memory prediction;
   - semantic leakage detection.
   Each gets a restricted, shippable version.
2. The schedule risk is **breadth** (modalities, components, export targets), not depth. The plugin system is the main mitigation: the core team builds contracts and a reference set of components, and the long tail comes from plugins.
3. The biggest single technical bet is **MGIR plus shape inference**. Modules B, C, D, E and H all depend on it, so it is built first and tested hardest ([d09](d09-graph-ir.md)).
4. The current repository saves most of the effort on workflow orchestration, worker pools, run controls and serving. It saves almost nothing on modules B, C and D.
