# D02: User personas and primary workflows

Purpose: describe who the platform is for, what each user needs, and the end-to-end workflows that the architecture must support and that serve as acceptance scenarios for v1.

Status: draft

Related: [d01-product-scope-and-requirements.md](d01-product-scope-and-requirements.md) (requirement IDs referenced below), [d03-feature-breakdown.md](d03-feature-breakdown.md), [d10-visual-editor.md](d10-visual-editor.md), [d12-codegen-and-sync.md](d12-codegen-and-sync.md), [d13-training-execution.md](d13-training-execution.md), [d14-distributed-orchestration.md](d14-distributed-orchestration.md).

---

## 1. Personas

The spec asks for a platform where visual and code-based development are "equally important" and that scales "from one laptop to distributed compute clusters". The personas below span both axes: **visual ↔ code** and **laptop ↔ cluster**.

```mermaid
quadrantChart
  title Personas by working style and compute scale
  x-axis Visual first --> Code first
  y-axis Laptop --> Cluster
  quadrant-1 Code + cluster
  quadrant-2 Visual + cluster
  quadrant-3 Visual + laptop
  quadrant-4 Code + laptop
  "P1 Researcher": [0.8, 0.75]
  "P2 Applied ML eng": [0.6, 0.6]
  "P3 Data scientist": [0.35, 0.35]
  "P4 Educator/student": [0.2, 0.15]
  "P5 MLOps/platform": [0.85, 0.9]
  "P6 Domain expert": [0.1, 0.3]
  "P7 Generative tinkerer": [0.4, 0.45]
```

### P1: Maya, ML researcher (code-first, prototyping new architectures)

| | |
|---|---|
| Context | PhD student or industry research scientist. Writes PyTorch daily and has access to a shared 4–8 node GPU cluster through a scheduler such as Slurm or Kubernetes. |
| Goals | Iterate quickly on architectural variants (new attention, SSM hybrids, new normalisation). Run ablations and sweeps. Compare runs precisely. Get a clean, citable, reproducible code release. |
| Pain points | Ablation bookkeeping lives in spreadsheets and branches. Shape bugs only surface after a queue wait. Diagrams for papers are drawn by hand and drift from the code. Moving from 1 GPU to FSDP means rewriting boilerplate. |
| What would win her | Importing her existing module and seeing it as a graph (FR-B-11). Swapping a block visually and getting a diff of the code. Validation that catches shape errors before the queue (FR-C-02). Sweeps over graph-level hyperparameters (FR-E-08). Exported code with no platform lock-in (FR-D-04). |
| Deal-breakers | Being forced into the GUI. Generated code she would be embarrassed to publish. Any hidden "magic" in the training loop. |

### P2: Arjun, applied ML engineer (product team, mixed visual/code)

| | |
|---|---|
| Context | Builds models for production: vision QA on a manufacturing line, document classification. Has a multi-GPU server and cloud budget. |
| Goals | Start from a pretrained backbone, fine-tune on company data, evaluate on slices that matter, register, and deploy an API. Reproducibility matters for audits. |
| Pain points | Glue code across five tools (labeling, notebooks, tracker, registry, serving). Lineage from deployed model back to data is lost. |
| What would win him | Hugging Face/timm import (FR-B-12), recipe templates, error analysis (FR-H-02), registry + Docker deploy (FR-H-04, FR-H-06), lineage (FR-G-06). |
| Deal-breakers | Lack of control over the model head or loss. Inability to export ONNX. Vendor lock-in. |

### P3: Priya, data scientist new to deep learning

| | |
|---|---|
| Context | Strong in pandas, scikit-learn and SQL. Weak in PyTorch. Works on tabular and time-series data. Laptop plus an occasional cloud GPU. |
| Goals | Try neural approaches (MLP, temporal CNN, Transformer for time series) against her gradient-boosting baseline without learning PyTorch internals first. |
| Pain points | Cryptic shape errors. Not knowing which loss or normaliser fits. Data leakage that inflates her results. |
| What would win her | Templates that expand into editable graphs (FR-B-15). Plain-language validation with one-click fixes (FR-C-08). Leakage detection (FR-A-13). Time-based splits (FR-A-09). Side-by-side code that teaches her PyTorch (FR-D-05). |
| Deal-breakers | Needing to configure a cluster. An editor that looks like an IDE before she has achieved anything. |

### P4: Dr. Okafor, educator, and his students

| | |
|---|---|
| Context | Teaches a deep learning course with 60–200 students. A university GPU server and student laptops. |
| Goals | Show how architectures work (shapes flowing through a CNN, attention maps). Let students build and modify models and see the code. Grade reproducible submissions. |
| Pain points | Notebook environment chaos. Students copying architectures they don't understand. GPU contention. |
| What would win him | Live shape annotations and intermediate tensor views (FR-B-09, FR-B-10). Graph ↔ code highlighting. Project bundles for assignments (FR-X-04). Quotas per student (FR-F-04). |
| Deal-breakers | Per-seat cost. Installs too heavy for student laptops (NFR-S-01). |

### P5: Lena, MLOps / platform engineer

| | |
|---|---|
| Context | Runs the team's GPU infrastructure (Kubernetes, maybe Ray) and is responsible for security, cost and uptime. Rarely builds models. |
| Goals | Give researchers self-service compute with quotas. Keep user code sandboxed. Get cost visibility, integration with existing object storage, SSO, and an upgradable deployment. |
| Pain points | Every team brings its own tool. Notebooks running arbitrary code on shared nodes. Idle reserved GPUs. |
| What would win her | Helm/KubeRay install. Executor and storage abstractions that point at her existing infra. Gang scheduling and quotas (FR-F-04). Per-run cost (FR-F-07). Container isolation (NFR-SEC-01). OIDC (FR-X-03). Audit log (NFR-SEC-05). |
| Deal-breakers | Privileged containers. A platform that insists on owning the cluster. No API for automation. |

### P6: Dr. Silva, domain expert with no code (radiologist, agronomist, materials scientist)

| | |
|---|---|
| Context | Owns valuable labelled data and domain knowledge, collaborates with P2 or P3, and does not program. |
| Goals | Upload data, check that labels and splits make sense, train a reasonable baseline, understand where the model fails. |
| Pain points | Depends on engineers for every iteration. Cannot inspect model errors in domain terms. |
| What would win him | Dataset viewer and quality checks (FR-A-11, FR-A-12). Templates. Error analysis with sample viewers (FR-H-02). Annotation integration (FR-A-15). |
| Deal-breakers | Jargon in every message. No guard-rails against leakage. |

### P7: Sam, generative-model tinkerer (ComfyUI-style power user)

| | |
|---|---|
| Context | Hobbyist or creative technologist who already uses node graphs for diffusion inference (ComfyUI) and wants to go further: train LoRAs, small diffusion or flow-matching models, VAEs. |
| Goals | Compose generative pipelines visually. Train custom components. Share graphs. |
| Pain points | Inference-only node tools. Training scripts that are a separate world. |
| What would win him | Diffusion/flow building blocks (FR-B-06). Custom training loops (FR-E-03). Shareable graph files. Plugin components (FR-X-02). |
| Deal-breakers | No GPU-efficient execution. Closed component ecosystem. |

### Persona priority

v1 is designed primarily for **P1, P2 and P3**, because they exercise both the visual and the code path and they pay for compute. **P5** is the gatekeeper for adoption in any organisation, so their requirements (security, install, quotas) are not optional. P4, P6 and P7 are served by the same features with templates and UX polish. None of them gets dedicated subsystems in v1.

## 2. Primary workflows

Each workflow is an acceptance scenario for v1 (see D01 §6). Steps list the module (A–H) and the requirement IDs exercised. The "Today" column says what the current repository can already do for that step, according to [01-audit.md](01-audit.md).

### W1: Design a custom CNN visually, validate, train on GPU, compare, deploy (P3, P4, P2)

| # | Step | Module | Req | Today |
|---|---|---|---|---|
| 1 | Create a project; upload an image-folder dataset (class per directory). | A | FR-A-01, A-02 | Upload endpoint for text only, no UI |
| 2 | Open the data graph: source → resize/normalise → stratified split 80/10/10 (seed 42) → materialise. The dataset version `v1` is created. | A | FR-A-06, A-07, A-09, A-10 | Stage list for text; train/val split only |
| 3 | Inspect the image grid and label distribution; quality check flags 37 near-duplicates across train/test and the user removes them, creating `v2`. | A | FR-A-11, A-12, A-13 | Missing |
| 4 | Open Model Studio; start from blank. Drag Input (`[B,3,224,224]`), 4× Conv-BN-ReLU blocks, made into a reusable subgraph and repeated with expressions for channel counts. Then add a residual add, global pool, Linear. | B | FR-B-01–04 | Missing |
| 5 | Validation flags a residual-add shape mismatch (`[B,64,56,56]` vs `[B,128,28,28]`) and offers "insert 1×1 conv with stride 2". The user accepts. | C | FR-C-02, C-08 | Missing |
| 6 | Shapes on every edge; the summary shows 11.2M params and estimated activations of 1.4 GB at batch 64 in bf16. | B, C | FR-B-09, C-07 | Missing |
| 7 | Create a recipe: CrossEntropy, AdamW, cosine schedule, bf16, 30 epochs, early stopping on val accuracy, checkpoint every epoch. | E | FR-E-01 | LM-only fields |
| 8 | Run spec: "local GPU 0". Submit. Live loss/accuracy charts and GPU utilisation stream in. | E, F, G | FR-E-04, F-05, G-02 | CPU only, no live charts |
| 9 | Change the graph (add dropout) and the recipe (lr 3e-4 → 1e-3); run again. Compare runs: overlaid curves, param diff and graph diff. | G | FR-G-03, B-14 | Missing |
| 10 | Evaluate the best run on the test split: confusion matrix and worst-k misclassified images. | H | FR-H-01, H-02 | LM eval only |
| 11 | Register as model version; export ONNX; deploy the Docker API; call `/predict` with an image. | H | FR-H-04–06 | LM Docker deploy exists |

### W2: Import a Hugging Face model and fine-tune it (P2, P6)

1. **A:** Import a dataset from the HF Hub by name (FR-A-03), or upload a CSV of text + label. Split it stratified.
2. **B:** Library → "Pretrained" → search `bert-base`-style or ViT checkpoints. Drop it as an **opaque pretrained node** (FR-B-12). Its ports (`input_ids`, `attention_mask` → `last_hidden_state`, `pooler_output`) are read from the model config.
3. **B:** Attach a classification head visually (Dropout → Linear(num_labels)). Optionally expand the pretrained node to block level to freeze the first N blocks (V1).
4. **E:** Recipe template "fine-tune classifier": LoRA on attention projections (FR-E-07; LoRA exists today for LMs in `core/engines/ml/modalities/text/trainer.py`), lr warmup, mixed precision.
5. **F:** Run on the team multi-GPU server with DDP ×4 through the run spec (FR-E-05).
6. **G/H:** Slice error analysis by a metadata column, compare against a frozen-backbone baseline, register, deploy.

Today the repository can fine-tune named HF *language models* (causal/masked) with full or LoRA training. It cannot attach arbitrary heads, classify, or show the model as a graph.

### W3: Code-first user imports a PyTorch module and never leaves code (P1)

1. `pip install <platform-sdk>`; `platform login`.
2. In her own repo: `from platform_sdk import import_module; g = import_module(MyHybridSSM(cfg), example_inputs=...)`. `torch.fx` traces it into MGIR. Untraceable submodules (data-dependent control flow) become opaque custom-code nodes with captured source (FR-B-11, FR-D-07). The import report lists which ones.
3. `g.validate(dims={"B": 8, "T": "dynamic"})` returns diagnostics as Python objects (FR-C-*). Within the import subset, symbolic shapes are inferred with FakeTensor.
4. `run = platform.submit(graph=g, recipe="recipes/pretrain.yaml", dataset="ds:tokens@v3", run_spec={"backend": "ray", "gpus": 16, "strategy": "fsdp"})` (FR-X-01, FR-E-05).
5. She opens the web UI only to look at the run comparison and graph rendering for her paper figure (FR-B-13). Optionally she edits a block visually and pulls the regenerated code back with `platform pull`. The diff is limited to the changed module thanks to deterministic codegen (FR-D-02).

Acceptance: steps 1–4 complete without opening the browser.

### W4: Distributed training on a team cluster with failure recovery (P1, P5)

1. **P5 setup:** Install the platform via Helm. Register an existing KubeRay cluster (or let the platform deploy one) and an S3 bucket. Configure OIDC, project quotas (for example 16 GPUs for the research team) and hourly cost rates per GPU type (FR-F-01, F-04, F-07, X-03).
2. **P1:** Choose run spec "cluster: research, 2 nodes × 8 GPUs, FSDP full-shard, bf16, checkpoint every 1,000 steps to S3".
3. **F:** The scheduler checks quota and the resource estimate (FR-F-03). Gang-schedules 16 GPU workers via Ray Train, which sets up the PyTorch process group.
4. **G:** Live metrics plus per-GPU utilisation. The cost meter accrues.
5. **Failure:** a node is pre-empted at step 7,400. The heartbeat is lost, Ray marks the workers failed, and the platform retries (attempt 2/3). It reacquires 16 GPUs (or waits) and resumes from the step-7,000 checkpoint (FR-F-06, NFR-F-01). The run timeline shows the gap and the re-run steps.
6. **G:** The run record shows both attempts, total GPU-hours and cost.

### W5: Build a data pipeline for time-series forecasting with leakage protection (P3)

1. **A:** Connect a Postgres table export or S3 Parquet path (FR-A-04). Schema detection marks `timestamp`, `store_id` and numeric columns.
2. **A:** Data graph: resample hourly → impute → lag/rolling features → **time-based split** (train < 2025-07, val < 2025-10, test after) → window into sequences (FR-A-07, A-09).
3. **A:** The leakage check warns that a rolling feature uses a centred window and therefore looks into the future. A suggested fix switches it to trailing (FR-A-13).
4. **B:** Template "temporal Transformer" expands into an editable graph. The user swaps the attention block for a GRU to compare.
5. **E/G:** Sweep over `d_model` ∈ {64, 128}, layers ∈ {2, 4} with Optuna on the local machine (FR-E-08). A parallel-coordinates comparison follows.
6. **H:** Evaluate MAE/MAPE by `store_id`. Batch-inference the next quarter into a predictions dataset version (FR-H-07).

### W6: Train a small diffusion model with a custom training loop (P7, P1)

1. **A:** Import an image dataset; online augmentation (random flip) in the loader.
2. **B:** Build a U-Net from the down/up-block library components with skip connections across the "U". Add a timestep-embedding component and a noise-scheduler component (FR-B-06).
3. **B:** Write a custom-code node for a novel attention variant in Monaco. Shapes are inferred by meta-tensor tracing (FR-B-07, C-09).
4. **E:** Choose the **custom loop** recipe type. In Monaco, write `training_step(batch, model, sched, ctx)`: sample t, add noise, predict ε, MSE loss. Use an EMA callback from the library (FR-E-03).
5. **E/F:** Run on 2 GPUs DDP. Sample grids are logged as image artefacts each epoch (FR-G-01).
6. **D:** Export the standalone project. The generated `train.py` contains her custom loop verbatim (FR-D-04).

### W7: Reproduce and audit a production model (P5, P2)

1. Open the deployed model version in the registry and view its lineage: deployment ← model v7 ← run #412 ← dataset `defects@v5` ← data graph rev 12 ← raw upload set (FR-G-06).
2. The run record shows the MGIR hash, recipe, image digest, package lock, seeds and hardware (FR-G-04).
3. Click **Re-run** on the same hardware class with determinism on. Metrics match within tolerance (NFR-R-03).
4. Export an audit bundle for compliance (FR-X-04, NFR-SEC-05).

### W8: Classroom: explore and modify a Transformer (P4)

1. The instructor publishes a project bundle containing a GPT-style decoder graph (subgraph "Block" × 6), a tiny text dataset version (from the existing scraper + tokenizer stages) and a CPU-friendly recipe.
2. Students import the bundle (FR-X-04). They hover edges to see `[B, T, d_model]`. They run one batch and open the attention-map preview on the attention node (FR-B-10).
3. Assignment: replace LayerNorm with RMSNorm and add rotary embeddings via a library component. Validation guides fixes.
4. Each student runs on the shared GPU server within a per-student quota (FR-F-04). The instructor compares all student runs in one comparison view.

This workflow also preserves the existing LM pipeline: collect → clean → tokenize → train becomes a template project rather than the whole product.

### W9 (later): Federated learning across sites (P2, P5)

Kept separate from W4 deliberately: the spec says federated learning and DDP are not interchangeable.

1. A **federated run** type (FR-E-10): the same model graph and recipe, plus a federated strategy (FedAvg/FedProx), client selection and rounds.
2. Site agents (Flower clients) run inside each hospital's network. Data never leaves the site. Only model updates are sent, optionally with secure aggregation or differential privacy.
3. Development starts in simulation mode (N simulated clients on one machine) before connecting real sites.

## 3. Cross-workflow observations (inputs to architecture)

| Observation | Consequence | Owning doc |
|---|---|---|
| Every workflow ends in a **run** with the same anatomy (graph rev + recipe + dataset version + run spec + image). Data graphs, training, evaluation, sweeps and batch inference all produce runs. | One run abstraction and one tracking interface across modules. | D13, D16 |
| W3 and W6 require the same object to be edited as code or visually. | MGIR is the source of truth; codegen is deterministic; custom-code nodes are the escape hatch. | D09, D12 |
| W1 step 5 and W5 step 3 depend on **explanations plus fixes**, not just errors. | Validators return structured diagnostics with fix actions that the UI can apply. | D09, D10 |
| W4 and W7 depend on immutable, hashed inputs. | Content-addressed dataset manifests, image digests, MGIR hashes. | D11, D16 |
| W2 and W3 need to mix pretrained/opaque components with native ones. | MGIR has an "opaque module" node kind with declared ports and optional expansion. | D09 |
| W4 (P5) needs the platform to attach to existing infrastructure. | Executor and storage are pluggable interfaces, not owned infrastructure. | D06, D14 |
| W6 and W7 run arbitrary user code. | All execution happens in sandboxed worker containers, never in the API process. | D17 |
| W8 turns the existing LM pipeline into a template. | Current stages are kept as data-graph and training components, so nothing is lost in the evolution. | D07, D11 |

## 4. Anti-personas (who v1 is not for)

- **Business analysts wanting no-ML-knowledge AutoML predictions** on spreadsheets. SageMaker Canvas / DataRobot-style tools serve them better, and AutoML is a non-goal for v1 (D01 §2.3).
- **Teams training frontier-scale models (thousands of GPUs)**. They need hand-tuned Megatron/DeepSpeed stacks. The platform targets up to tens of GPUs per run in v1 (NFR-S-02).
- **Pure inference / app builders** composing hosted APIs. Workflow tools for LLM apps fit them better.
