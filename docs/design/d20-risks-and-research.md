# D20: Technical challenges, risks and open research questions

Purpose: list what is hard, what could sink the project, and which questions have no known answer, with a concrete experiment to de-risk each.

Status: draft

Related: [00-spec.md](00-spec.md), [01-audit.md](01-audit.md), [d05-technical-feasibility.md](d05-technical-feasibility.md), [d09-graph-ir.md](d09-graph-ir.md), [d10-visual-editor.md](d10-visual-editor.md), [d11-data-pipeline-architecture.md](d11-data-pipeline-architecture.md), [d12-codegen-and-sync.md](d12-codegen-and-sync.md), [d13-training-execution.md](d13-training-execution.md), [d14-distributed-orchestration.md](d14-distributed-orchestration.md), [d15-scheduling-and-recovery.md](d15-scheduling-and-recovery.md), [d16-storage-and-experiments.md](d16-storage-and-experiments.md), [d17-security-and-isolation.md](d17-security-and-isolation.md), [d18-api-and-plugins.md](d18-api-and-plugins.md), [d19-mvp-and-roadmap.md](d19-mvp-and-roadmap.md).

## 1. The shape of the problem

The spec asks for a single environment that is simultaneously a visual graph editor, a code IDE, a data platform, an experiment tracker, a distributed scheduler and a deployment system, and it asks for **no restrictions** on model type, data modality or user code. Each of those exists as a mature product somewhere. The genuinely new parts, and therefore the risky ones, are at the seams:

- between **visual graphs and arbitrary Python** (representation, synchronisation, validation),
- between **graph-level intent and distributed execution** (estimation, parallelism planning, heterogeneous hardware),
- between **openness and safety** (arbitrary code in a shared service),
- between **breadth and a small team** (scope).

The current codebase de-risks the pipeline, orchestration and deployment mechanics for one modality (audit: an eight-stage LM run works end to end). It does not de-risk any of the seams above: Model Studio, validation and codegen are at 0%.

## 2. Major technical challenges

These are hard but have known approaches (**Substantial engineering**):

| Challenge | Why hard | Approach | Doc |
|---|---|---|---|
| A graph IR expressive enough for "any architecture" yet simple enough to edit visually | Control flow, weight sharing, recursion, dynamic shapes, multiple outputs, stateful modules | Hierarchical dataflow IR with subgraphs, typed ports, symbolic shapes, explicit custom-code escape hatch; no general control flow in v0 | d09 |
| Shape and dtype inference for a large component library | Every op needs a rule; broadcasting, `reshape(-1)`, `view`, conv arithmetic, attention masks | Symbolic shape algebra (sympy-like expressions) with per-component rules; fall back to meta-tensor probing | d09 |
| Readable generated code | Naive codegen produces unreadable flat code | Hierarchy-preserving codegen: one class per subgraph, named attributes, formatting with ruff/black | d12 |
| Editor performance with large graphs | 10k+ nodes, live validation on every edit | Collapsed subgraphs by default, virtualised rendering, incremental validation, layout in a web worker | d10 |
| Custom training loops without losing platform features | Platform needs metrics, checkpoints, distributed hooks; user owns the loop | Training program interface with a small runtime API (`log`, `checkpoint`, `should_stop`, `distributed` context) | d13 |
| Multi-modal data at scale | Eight modalities, each with formats, decoders, viewers | Common index + blobs + schema; modality packs; streaming shards | d11 |
| Fault-tolerant distributed runs | Node loss, NCCL hangs, preemption | Ray Train / torchrun elastic, frequent async checkpoints, health watchdogs | d14, d15 |
| Reproducibility records | Code, data, environment, hardware, seeds all matter | Content-addressed datasets and graphs, image digests, lockfiles, recorded hardware | d16 |
| Running untrusted code safely | Arbitrary Python is RCE by design | Isolation tiers, scoped credentials, egress policy, safe weight formats | d17 |
| Stable plugin API | Freeze too early and it is wrong; too late and nobody builds on it | Core components are plugins from day one; external API frozen only in Phase 5 | d18 |

## 3. Risk register

Scales: likelihood and impact are Low / Medium / High.

### 3.1 Technical

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| T1 | MGIR design proves inadequate after the editor, codegen and validator are built on it (e.g. cannot express weight sharing or loops), forcing a rewrite | M | H | Spike MGIR v0 against 15 diverse reference architectures (ResNet, U-Net, Transformer enc/dec, Mamba block, GAN pair, VAE, GNN message passing, PointNet, diffusion U-Net with timestep embedding) before freezing; version the IR schema from day one with migrations; keep custom-code nodes as a universal escape hatch |
| T2 | Shape inference coverage too low: users hit "unknown shape" constantly | M | H | Probe-based fallback on meta tensors; track the fraction of edges with fully known shapes as a product metric; prioritise rules by usage |
| T3 | Editor UX feels slower than writing code for experienced users, so they abandon it | H | H | Code panel and SDK from the start; keyboard-first editing, templates, subgraph library; usability tests with ML engineers each sprint in Phase 1 |
| T4 | Bidirectional code↔graph sync never becomes reliable | H | M | Product does not depend on it: one-way codegen + import + custom-code blocks; sync limited to marked regions (Q1) |
| T5 | Memory/time estimates are wrong enough to mislead scheduling (OOMs or idle GPUs) | M | M | Present as ranges; calibrate with a short profiling run before large jobs; learn correction factors from history (Q5) |
| T6 | Distributed features (FSDP, TP, PP) work for templates but break on user graphs | H | M | Support parallelism only for blocks with known strategies (Transformer layers via existing libraries); FSDP wrapping policies by subgraph; clear "unsupported" diagnostics (Q4) |
| T7 | Framework churn (PyTorch export APIs, FSDP1→FSDP2, torchdata changes, Ray API changes) breaks integrations | H | M | Thin adapter layers; pin and test runtime images per framework version; budget one upgrade sprint per half year |
| T8 | Data loading bottlenecks GPUs for media datasets | M | M | Shard materialisation, DALI/GPU decode option, loader benchmarks in CI |
| T9 | Redis-based orchestration (current branch) and Ray overlap, creating two schedulers | M | M | Decide early (d14): Redis for control/events, Ray or K8s for placement; do not grow the Redis scheduler into a cluster manager |
| T10 | Postgres/object-store migration breaks today's working LM pipeline | M | M | Existing tests as gate; v1 adapters; migrate stage by stage |

### 3.2 Product

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| P1 | "Universal" scope dilutes quality: many features at 60% instead of a few at 95% | H | H | Model Studio-first MVP with strict exit criteria; component packs added only with tests and reference projects (d19) |
| P2 | Target users unclear: researchers want code, beginners want templates, teams want MLOps | M | H | Personas in d02; MVP optimised for "ML engineer who knows PyTorch and wants faster architecture iteration + reproducibility" |
| P3 | Competing tools (notebooks + Lightning + W&B/MLflow; low-code AutoML platforms) are "good enough" | H | M | Differentiate on validated visual architecture design + readable code export + integrated data-to-deploy lineage (d04) |
| P4 | Lock-in fear: users will not adopt a tool that owns their model definition | M | H | Exported projects are plain PyTorch with no platform dependency; MGIR spec is open; import from code |
| P5 | Visual graphs for very large models become unusable (Q6) | M | M | Hierarchy, semantic zoom, search/navigation, "code view" as first-class |

### 3.3 Security

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| S1 | Container escape or GPU driver exploit from user code in shared clusters | M | H | Isolation tier per deployment mode; dedicated nodes for untrusted GPU tenants (d17) |
| S2 | Pickle-based RCE through imported or platform-produced checkpoints (the current optimizer writes whole-module pickles) | H | H | safetensors default, loads only in sandboxes, scan + convert on import (d17 F5) |
| S3 | Secrets leakage (current `.env` is copied into images because there is no `.dockerignore`) | H | H | Phase 0 fixes; secret store; file-mounted, log-redacted secrets |
| S4 | Malicious or compromised plugins | M | H | Manifests only in control plane; signing; trust levels; sandboxed execution |
| S5 | Data privacy breach (PII in scraped or uploaded data) | M | H | Classification, PII detection, egress restrictions, audit logs |
| S6 | Unauthenticated control plane exposed on a network (current state) | H (today) | H | Auth before any shared deployment (Phase 0 exit criterion) |

### 3.4 Team and scope

| # | Risk | L | I | Mitigation |
|---|---|---|---|---|
| R1 | Team too small for the full roadmap (~550 engineer-weeks) | H | H | Phase gates; Phase 6 optional; grow to 7 at Phase 2; integrate rather than build (Label Studio, MLflow, Ray, Flower) |
| R2 | Key-person risk on MGIR/codegen knowledge | M | H | Written spec, pair ownership, conformance test suite |
| R3 | Research items absorb engineering time | H | M | Time-boxed experiments with go/no-go criteria (section 4) |
| R4 | GPU and cluster access cost for testing distributed features | M | M | Cloud credits, spot instances, small-scale emulation (multi-process on one node) for most CI |
| R5 | Legacy code and technical debt (unused packages, lint errors listed in the audit) slow work | M | L | Delete in Phase 0 |

## 4. Open research questions

Each question: why it is open, prior art, and an experiment with a decision criterion. Items labelled **Research** in other documents are collected here.

### Q1. Faithful bidirectional synchronisation between code and graph for arbitrary Python

- **Why open**: Python is Turing-complete and dynamic; `forward` can contain data-dependent control flow, side effects, monkey-patching, external calls. A graph captures one trace or one static structure. Round-tripping must also preserve user formatting, comments and naming, which a graph does not store. Concurrent edits on both sides need merge semantics.
- **Prior art**: torch.fx symbolic tracing (fails on data-dependent control flow; produces flat graphs, though leaf modules preserve hierarchy); TorchDynamo/`torch.export` (sound capture with guards and graph breaks; export produces a functional ATen-level graph, too low-level for visual editing); visual tools with one-way export (e.g. ONNX-based viewers like Netron are read-only); projectional editors and lenses (bidirectional transformation research, e.g. Boomerang-style lenses); LibCST for formatting-preserving code edits; "region markers" in GUI builders.
- **Proposed position**: one-way codegen plus import, with sync supported only for a defined **structural subset**: module constructor arguments, submodule composition, and `forward` bodies consisting of straight-line calls of known components. Everything else becomes a custom-code node whose body is edited as text.
- **Experiment**: take 50 real `nn.Module` classes from torchvision, timm and HF (stratified by complexity). For each: import with fx-based hierarchical import; classify into fully structural / partially structural / opaque; apply 10 scripted edits on the code side (rename layer, change channels, add residual, insert norm) via LibCST and 10 on the graph side; measure round-trip fidelity (AST-equivalence after normalisation, numerical equivalence, preserved comments). **Go** for region-based sync if ≥ 80% of modules are at least partially structural and ≥ 95% of scripted edits round-trip; otherwise keep sync at "regenerate with markers".

### Q2. General shape inference with dynamic and data-dependent shapes

- **Why open**: shapes can depend on data values (`nonzero`, boolean masking, variable-length sequences, ragged batches, dynamic routing in MoE), on runtime configuration, or on custom code with no declared rule. Static inference is undecidable in general; symbolic inference needs constraint solving (e.g. `H` must be divisible by 32 for a U-Net).
- **Prior art**: PyTorch symbolic shapes in `torch.export`/Dynamo (SymInt with guards and constraints, `Dim` specifications), ONNX shape inference, JAX abstract evaluation (`jax.eval_shape`), TVM Relax symbolic shapes, TensorFlow's partial shapes; shape-typed languages (Dex, research on dependent types for tensors); jaxtyping-style annotations.
- **Proposed position**: symbolic dimensions with constraints in MGIR; per-component rules; meta-tensor probing for custom code with several concrete bindings to *guess* symbolic relations; data-dependent dimensions represented as fresh unknowns with bounds (`N ≤ max_points`).
- **Experiment**: build the shape engine for the MVP library and run it on the 15 reference architectures (T1) plus 50 imported modules. Metrics: fraction of edges with fully symbolic shapes, fraction with bounded unknowns, false-positive errors (rejecting valid graphs), false negatives (accepting graphs that crash at runtime) measured by running each graph on random inputs across 5 shape bindings. **Target**: zero false positives, < 2% false negatives; if probing-based relation guessing is wrong more than 5% of the time, require declared rules for custom code.

### Q3. Efficient distributed training across heterogeneous hardware

- **Why open**: synchronous data parallelism runs at the speed of the slowest worker; mixed GPU generations have different memory, throughput and numeric support (bf16, FP8); consumer networks are orders of magnitude slower than NVLink/InfiniBand. Load-balancing (uneven batch shares), asynchronous or local-SGD methods trade convergence for throughput in ways that depend on model and data.
- **Prior art**: uneven micro-batch allocation and heterogeneity-aware planners in research systems (e.g. work on heterogeneous pipeline/data parallel placement); local SGD / DiLoCo-style low-communication training, which reported competitive results with infrequent synchronisation; decentralised training efforts over the internet (e.g. Hivemind, and later open distributed-training projects); gradient compression (PowerSGD); asynchronous SGD's staleness problems. Claims in this area evolve quickly; re-check the state of the art before committing.
- **Proposed position**: officially support **homogeneous groups** (DDP/FSDP within a group of identical GPUs); support heterogeneity via (a) placing different jobs on different hardware (scheduler), (b) weighted per-worker batch sizes for DDP with gradient re-weighting, and (c) an experimental low-communication mode (local-SGD/DiLoCo-style) for slow networks.
- **Experiment**: on a testbed of 2 fast GPUs + 2 older GPUs (+ one CPU node), on 1 Gbit/s Ethernet vs a local NVLink pair, train a ResNet-50 and a 350M Transformer with: homogeneous subset only, naive DDP across all, weighted batch DDP, local SGD with H ∈ {8, 32, 128}. Measure time-to-target-loss and final quality. **Go** for weighted-batch DDP if it beats "fast subset only" by ≥ 20% time-to-target; productise local SGD only if it reaches within 1% of baseline quality on both models.

### Q4. Automatic parallelism planning from a model graph

- **Why open**: choosing a combination of data, tensor, pipeline, sequence and expert parallelism plus sharding and activation checkpointing is a combinatorial search over a cost model that depends on hardware topology, memory and kernel performance. Even production systems mostly rely on hand-written strategies for known architectures.
- **Prior art**: Alpa (automated inter- and intra-operator parallelism via ILP and DP), FlexFlow/Unity (search over parallelisation strategies), GSPMD and XLA sharding propagation, PyTorch DTensor and its sharding propagation, Megatron-LM's manual but well-tuned recipes, DeepSpeed autotuning, nnScaler and similar research systems. Alpa-like systems are not maintained as general products as of the last check; verify.
- **Proposed position**: MGIR carries enough metadata (subgraph boundaries, repeated block structure, parameter/activation estimates) to make **rule-based plans** for known patterns: FSDP wrapping per repeated block, activation checkpointing per block, tensor parallel for recognised attention/MLP blocks using DTensor plans, pipeline stages at repeated-block boundaries. Searching beyond that is research.
- **Experiment**: implement the rule-based planner for Transformer-family graphs built in the canvas; compare throughput and memory with hand-tuned configurations (FSDP2 + TP from PyTorch reference recipes) at 1B and 7B scale on 8 and 16 GPUs. **Go** for productising if within 15% of hand-tuned throughput; consider an ILP-based search (Alpa-style) only if rule-based plans are > 30% worse on important user models.

### Q5. Accurate memory (and time) estimation before execution

- **Why open**: peak memory depends on allocator behaviour and fragmentation, kernel workspace (cuDNN/cuBLAS algorithm choice), activation lifetimes under autograd, mixed precision casts, optimizer state, `torch.compile` fusion, data-dependent shapes, communication buffers (NCCL, FSDP prefetch). Analytical formulas are routinely off by large factors for real models.
- **Prior art**: analytical calculators for Transformers (params + optimizer + activations formulas from Megatron papers), DeepSpeed's memory estimators, PyTorch's memory snapshot tooling and `FakeTensor`-based tracing, research on learned memory predictors (e.g. DNNMem-style estimators reporting double-digit relative errors), `torch.cuda.max_memory_allocated` profiling runs.
- **Proposed position**: three tiers: (1) analytical estimate from MGIR (params, gradients, optimizer, activation lower bound) for instant feedback; (2) FakeTensor/meta-device trace of one training step to compute activation lifetimes more precisely; (3) a short real profiling run (a few steps at target batch size on the target device) before large jobs. Display ranges and the tier used.
- **Experiment**: for 30 models × 3 batch sizes × 2 precisions on 2 GPU types, compare tiers 1 and 2 with measured peak (`max_memory_reserved`). **Target**: tier 2 within ±15% for 80% of cases; if not reached, the scheduler relies on tier 3 profiling plus a learned correction factor per component family.

### Q6. Visual representation of very large models

- **Why open**: modern models have thousands of operations and hundreds of repeated blocks; flat node-link diagrams become unreadable and slow. Users need overview and detail simultaneously, plus the ability to edit one block and apply it to all repeats.
- **Prior art**: TensorBoard graph view (hierarchical grouping by name scope, series collapsing), Netron, Google's Model Explorer (hierarchical layers, designed for large graphs), Zetane, compound-graph layout research, ELK hierarchical layout; Figma-style component/instance semantics for repeated blocks.
- **Proposed position**: hierarchy is the primary navigation (subgraphs collapsed by default), repeated blocks rendered as a single "×N" node with instance semantics, semantic zoom, search and breadcrumb navigation, minimap, and a synced code/outline tree.
- **Experiment**: import a 7B-class Transformer and a large U-Net into the editor; measure render frame time, layout time and memory in the browser at 1k/10k/50k primitive operations; run a task-based usability study (find the attention block in layer 17, change its head count for all layers, locate a shape error) against reading the code. **Target**: interaction ≥ 30 fps at 10k nodes with collapsing; task completion faster than code reading for at least 3 of 5 tasks.

### Q7. Federated learning with heterogeneous models and clients

- **Why open**: classical FL (FedAvg) assumes one model architecture; real clients differ in compute, memory and data distribution (non-IID). Heterogeneous-architecture FL uses knowledge distillation, partial sub-model training or prototype sharing, with weaker convergence guarantees and privacy questions about what is shared.
- **Prior art**: FedAvg, FedProx (heterogeneity-robust objective), SCAFFOLD (drift correction), HeteroFL and FjORD (width-scaled sub-models), FedDF/FedMD (distillation-based), Flower framework support for custom strategies, secure aggregation protocols, DP-SGD in FL.
- **Proposed position**: FL is a **separate run type** via Flower with same-architecture FedAvg/FedProx first; heterogeneous models supported as an experimental strategy using width-scaled sub-models derived from one MGIR graph (MGIR can generate consistent sub-models by scaling channel parameters).
- **Experiment**: simulate 100 clients with Dirichlet non-IID splits on CIFAR-10 and a text task; compare FedAvg, FedProx, HeteroFL-style width scaling with 3 client capacity tiers. Measure accuracy vs centralised, rounds to target, communication volume. **Go** for productising width-scaled heterogeneity if within 3 points of same-architecture FL at matched compute.

### Q8. Reproducibility across hardware and non-determinism

- **Why open**: bitwise reproducibility requires deterministic kernels (some CUDA ops have no deterministic implementation or are slower), identical library versions, identical hardware (different GPUs use different kernels and reduction orders), fixed data order across workers and restarts, and controlled parallelism (NCCL reduction order). Across hardware, only statistical reproducibility is realistic.
- **Prior art**: `torch.use_deterministic_algorithms(True)`, `CUBLAS_WORKSPACE_CONFIG`, seed management in Lightning (`seed_everything`), deterministic data loader seeding; MLflow/DVC lineage; research and practitioner reports on variance across seeds and hardware.
- **Proposed position**: define three levels and record which one a run achieved: **L1 bitwise** (same hardware type, same image, deterministic mode, same world size), **L2 numerically close** (same hardware type, non-deterministic kernels allowed; metrics within tolerance), **L3 statistically reproducible** (different hardware; metrics within the seed-variance band, which the platform can estimate by running k seeds).
- **Experiment**: for 5 reference models, run 5 seeds × 3 GPU types × deterministic on/off × resumed-vs-uninterrupted; measure metric spread and throughput cost of deterministic mode. Use the results to set default tolerances for L2/L3 and to decide whether deterministic mode is default for small jobs (if throughput cost < 10%).

### Q9. Validation of arbitrary custom code nodes

- **Why open**: the spec asks for validation of dtype, device and memory issues, but custom code is opaque. Static analysis of Python tensor code is incomplete; probing only tests the inputs tried.
- **Prior art**: jaxtyping/beartype runtime checks, `torch.export` guards, property-based testing (Hypothesis), FakeTensor propagation.
- **Experiment**: for 100 custom modules from public repos, compare (a) declared signature + probing on 5 bindings, (b) FakeTensor tracing, (c) Hypothesis-generated shapes, against crash rates at real training. Decide which combination becomes the default validation for custom nodes.

### Q10. Leakage detection beyond declared metadata

- **Why open**: leakage through inferred groups (same patient, speaker, scene captured differently), semantic near-duplicates, or features derived from future data cannot be found from metadata alone; embedding similarity thresholds are domain-dependent.
- **Prior art**: perceptual hashing, embedding-based dedup (e.g. SemDeDup-style), cleanlab's data issue detection, benchmark contamination studies for LLMs.
- **Experiment**: seed known group and near-duplicate leaks into 4 datasets (medical images, speech, text, tabular time series); measure precision/recall of hash-based, embedding-based and metadata-based detectors at several thresholds; ship defaults per modality with documented recall.

## 5. Experiment schedule

| Question | When (phase, see d19) | Time-box |
|---|---|---|
| T1 MGIR spike (15 architectures) | Phase 0 | 4 weeks, 1–2 engineers |
| Q2 shape inference | Phase 1 | Built as product; evaluation 2 weeks |
| Q6 large-graph visualisation | Phase 1 (perf), Phase 5 (import of large models) | 2 + 3 weeks |
| Q5 memory estimation | Phase 2 | 3 weeks |
| Q8 reproducibility levels | Phase 2 | 2 weeks |
| Q9 custom code validation | Phase 2 | 2 weeks |
| Q10 leakage detection | Phase 3 | 3 weeks |
| Q4 parallelism planning | Phase 4 | 6 weeks |
| Q1 code↔graph sync | Phase 4 (spike), Phase 5 (product) | 6 weeks spike |
| Q3 heterogeneous training | Phase 6 | 6 weeks |
| Q7 heterogeneous FL | Phase 6 | 4 weeks |

Each experiment ends with a short written result (setup, numbers, decision) added to this folder, and the decision updates the relevant design document.

## 6. Classification summary

| Item | Class |
|---|---|
| Graph IR, shape rules for a known library, codegen, editor, training programs, data model, fault tolerance, reproducibility records, isolation | Substantial engineering |
| Code↔graph sync for arbitrary Python (Q1) | Research |
| Shape inference with data-dependent shapes and opaque custom code (Q2, Q9) | Research (partial solutions are engineering) |
| Heterogeneous distributed training efficiency (Q3) | Research |
| Automatic parallelism planning beyond rule-based patterns (Q4) | Research |
| Accurate pre-execution memory estimation (Q5) | Research (bounded estimates are engineering) |
| Very large model visualisation (Q6) | Substantial engineering with research-grade UX questions |
| Federated learning with heterogeneous models (Q7) | Research |
| Cross-hardware bitwise reproducibility (Q8) | Not achievable in general; statistical reproducibility is engineering |
| Inferred-group and semantic leakage detection (Q10) | Research |

## 7. What would change the plan

- If the MGIR spike (T1) fails on more than 3 of 15 reference architectures without custom-code nodes, the IR needs control-flow and weight-sharing constructs before Phase 1 starts; add 4–6 weeks.
- If Q1 shows most real modules are opaque, drop code→graph sync from the roadmap and invest in import-as-custom-code plus better code views instead.
- If Q4 shows rule-based plans are far from hand-tuned, restrict large-scale parallelism to curated templates (e.g. Transformer families) and say so in the product.
- If security isolation for GPU multi-tenancy (S1) cannot be achieved within budget, the SaaS offering is limited to dedicated-node tenancy and the self-hosted product becomes the primary distribution.
