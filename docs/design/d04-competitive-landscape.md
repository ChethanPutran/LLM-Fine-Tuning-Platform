# D04: Competing platforms and their limitations

Purpose: survey existing tools that overlap with the Universal Visual ML Development Platform, state where each falls short of the spec, and derive the positioning and the ideas worth borrowing.

Status: draft

Related: [00-spec.md](00-spec.md), [d01-product-scope-and-requirements.md](d01-product-scope-and-requirements.md), [d08-technology-choices.md](d08-technology-choices.md) (which of these we integrate as components), [d10-visual-editor.md](d10-visual-editor.md), [d12-codegen-and-sync.md](d12-codegen-and-sync.md).

---

## 0. Method and caveats

- The survey is written from working knowledge of these products as of 2026, **without a fresh web review**. Products in this space change ownership, get renamed or are retired often. Statements marked **(verify)** are ones where status, ownership or a specific capability may have changed and should be checked before being quoted externally.
- No version numbers or prices are given on purpose.
- "Overlap" refers to the spec's modules **A** (data), **B** (visual model graph), **C** (validation), **D** (code generation/sync), **E** (training), **F** (compute), **G** (experiments), **H** (evaluation/deployment).
- The **limitation** column judges each product against *this spec*, not against its own goals. Many of these tools are excellent at what they set out to do.

## 1. Landscape at a glance

```mermaid
flowchart TB
  subgraph Viz[Architecture viewers]
    Netron; TB[TensorBoard graph]; ME[Model Explorer]
  end
  subgraph VisDL[Visual DL designers]
    DLS[Deep Learning Studio]; NNC[Sony Neural Network Console]; MDND[MATLAB Deep Network Designer]; DIGITS[NVIDIA DIGITS]; Lobe; PL[PerceptiLabs]; KNIMEK[KNIME Keras nodes]
  end
  subgraph VisWF[Visual workflow / AutoML platforms]
    AzD[Azure ML Designer]; SMC[SageMaker Canvas]; Vertex[Vertex AI AutoML]; KNIME; RM[Altair AI Studio / RapidMiner]; Orange; DR[DataRobot]; H2O; Dataiku; EI[Edge Impulse]
  end
  subgraph NodeGen[Node-graph runtimes]
    Comfy[ComfyUI]; RFW[Roboflow Workflows]
  end
  subgraph Ops[MLOps / tracking / compute]
    WB[Weights & Biases]; MLflow; Kubeflow; Ray; Det[Determined AI]; ClearML; SMS[SageMaker Studio]; LS[Lightning Studio]
  end
  subgraph Decl[Declarative / low-code training]
    AutoTrain[HF AutoTrain]; Ludwig
  end
  subgraph DataTools[Data tooling]
    LabelStudio[Label Studio]; Roboflow
  end
```

The main finding is that **no product in this survey combines a layer-level visual model graph editor, real code generation and import, and a scalable training and compute back end.** Tools that are strong on one of these are weak or absent on the others. The closest precedents are fragments: MATLAB Deep Network Designer (visual design, validation and codegen in a closed ecosystem), ComfyUI (node-graph runtime and ecosystem, inference only) and the MLOps stack (compute and tracking, no design surface).

## 2. Architecture viewers

| Product | What it does | Overlap | Limitation vs spec |
|---|---|---|---|
| **Netron** | Open-source viewer for serialised models (ONNX, TFLite, Keras/H5, PyTorch formats, Core ML and many others). Shows nodes, attributes, weights metadata. | B (visualisation), H (inspecting exported artefacts) | **Viewer only.** No editing, no training, no codegen. Works on *serialised* graphs (often lowered, operator-level), so the user's modular structure is frequently lost. No symbolic shapes for dynamic models beyond what the format records. |
| **TensorBoard graph dashboard** | Visualises TF graphs and, via `add_graph`, traced PyTorch graphs. Part of TensorBoard, which also does scalars, histograms, embeddings and profiling. | B (visualisation), G (metrics) | Read-only. PyTorch graph support relies on JIT tracing and is limited. Large graphs become hard to navigate. No link from the graph back to editable code. Tracking is per-log-directory with no projects, registry or lineage. |
| **Google Model Explorer** (AI Edge) **(verify)** | Graph visualiser built for very large models, with hierarchical layer grouping, side-by-side comparison and per-node data overlays. Supports TFLite, TF, JAX/StableHLO, PyTorch exported programs and others. | B (visualisation at scale), C (overlaying per-node data) | Viewer only. Its main value to us is a **UX precedent**: hierarchical collapse of thousands of nodes and per-node data overlays (for example latency or numerical diffs). Both are needed for FR-B-09/10 and NFR-P-01. |
| torchview / torchviz / hiddenlayer (libraries) | Render PyTorch module graphs to images from code | B (visualisation) | Static images; no interaction. |

**Takeaway:** viewers prove there is demand for seeing architectures, and that real models are too big to view flat. Hierarchy-first rendering is mandatory.

## 3. Visual deep-learning designers (layer-level editors)

This category is the closest to Model Studio, and it is mostly a graveyard. Understanding why is the most useful part of this document.

| Product | What it does | Overlap | Limitation vs spec |
|---|---|---|---|
| **Deep Learning Studio** (Deep Cognition) **(verify status)** | Browser/desktop drag-and-drop editor of Keras layers, with training, AutoML-style model suggestions, and deployment. | B, E, H | Tied to Keras/TF layer vocabulary. Limited custom code. Weak path from the visual model to code and back. The product appears to be no longer actively developed. |
| **Sony Neural Network Console** **(verify status)** | Visual DNN designer on Sony's Neural Network Libraries, with structure search, training, evaluation, desktop and cloud editions. | B, C (some shape display), E, H | Locked to the nnabla framework, which has a small ecosystem. Few custom-component paths. Not a PyTorch tool. Good precedent for **shape display on every layer** and for automatic structure search inside a visual editor. |
| **MATLAB Deep Network Designer** (MathWorks) | Visual layer-graph editor inside MATLAB: import pretrained networks, edit, **analyse network** for errors (shape/connection issues reported per layer), train, and **generate MATLAB code** from the designed network. Also ONNX and some TF/PyTorch import/export. | B, C, D, E | Probably the closest functional precedent for B+C+D. But it is proprietary, MATLAB-language and licensed. Its layer vocabulary is MATLAB's. It is not code-first in the Python sense, and distributed training goes through MATLAB's parallel tooling rather than the open ecosystem. Its **"Analyze network" report is a strong reference design for FR-C-08.** |
| **NVIDIA DIGITS** | Web UI for training image classification/detection/segmentation on Caffe/Torch/TF. Model definitions were edited as **text**, not graphs. | A (image datasets), E, G | **Discontinued.** Image tasks only, single-node multi-GPU, no visual graph. It shows that a task-bound GUI does not survive changes in the underlying frameworks. |
| **Lobe** (Microsoft) **(verify)** | Very simple desktop app: label images, train a classifier automatically, export (TF, TFLite, ONNX, Core ML). The early version had a visual layer editor; the released product hid architecture entirely. | A (image labelling), E, H (export) | **Discontinued / no longer developed.** It deliberately removed architecture control and was image classification only. It demonstrates a strong onboarding UX, but the product ended up "AutoML for images" rather than a designer. |
| **PerceptiLabs** **(verify status)** | Visual TF/Keras modelling tool with per-component live previews of outputs during design. | B, B-10 (intermediate outputs), E | Status uncertain (appears inactive). It was TF-bound. Its **live per-node previews** are a good precedent for FR-B-10. |
| **KNIME Deep Learning: Keras integration** | KNIME nodes per Keras layer ("Keras Dense Layer", "Keras Convolution 2D Layer"…) chained in a KNIME workflow, then a learner node trains them. | A, B, E | It is a real layer-level visual designer inside a general workflow tool, but every layer becomes a full KNIME node, so the graphs get very large. The integration depends on a Keras/TF environment of an older generation **(verify current maintenance)**. There is no symbolic shape checking at design time, no residual/subgraph ergonomics comparable to code, and no distributed training. |
| Academic/OSS editors (Fabrik, ENNUI, Barista, NN-SVG for figures) | Research or teaching prototypes of drag-and-drop network design, some with Keras/Caffe export | B, D (export) | Mostly archived. Single framework. No training back end at scale. |

### Why visual DL designers have historically failed (lessons)

1. **Framework lock-in killed them.** They were tied to Caffe, TF1/Keras or a vendor framework. When the community moved (mostly to PyTorch), the tools stranded their users. **→ Use a platform-owned IR (MGIR) with PyTorch as the first lowering target; do not embed framework objects in the saved graph.**
2. **Visual-only ceilings.** Real research needs custom ops, custom losses and custom loops. Without an escape hatch, users outgrow the tool within weeks. **→ Custom-code nodes and custom training loops in the MVP (FR-B-07, FR-E-03).**
3. **No exit.** If the model cannot leave the tool as clean code, practitioners won't trust it. **→ Deterministic, readable codegen and standalone export (FR-D-01/02/04).**
4. **Graph explosion.** Layer-per-node graphs for modern models (hundreds of blocks) are unusable flat. **→ Subgraphs, repeat blocks and hierarchical collapse (FR-B-04, NFR-P-01).**
5. **Task-bound products became AutoML.** DIGITS and Lobe narrowed to image classification and then lost relevance. **→ Modality-agnostic core with plugin packs (D01, Decision 1).**
6. **The training back end was an afterthought.** Distributed training, tracking and deployment were thin. **→ Reuse Ray/PyTorch Distributed/MLflow instead of building our own.**

## 4. Visual workflow and AutoML platforms

These products offer visual *pipelines* (data → train → score) built from coarse "train model X" blocks. None of them offers a visual *architecture* graph, except KNIME and RapidMiner via deep-learning extensions.

| Product | What it does | Overlap | Limitation vs spec |
|---|---|---|---|
| **Azure ML Designer** | Drag-and-drop pipeline canvas in Azure Machine Learning. Prebuilt components (data prep, classic ML algorithms, some DL for images/text), custom components via Python/R script blocks, publishes pipelines/endpoints. | A, E (coarse), H | Components are coarse ("Train Model", "DenseNet") rather than layers, so there is no architecture design. Azure-only. The classic designer generation has been deprecated in favour of a component-based v2 **(verify)**. Its **pipeline canvas plus component registry** is a mature precedent for our data-graph layer. |
| **Amazon SageMaker Canvas** | No-code AutoML for business analysts: tabular, time-series and some CV/NLP prediction, plus generative-AI features. | A (data prep), H | Hides the model entirely. It is the anti-persona of D02. |
| **Amazon SageMaker Studio** (incl. Pipelines, Experiments, Model Registry, training jobs) | IDE and managed services for the whole lifecycle. Managed distributed training (data/model-parallel libraries), HPO, registry, endpoints. A visual pipeline editor has been added to SageMaker Pipelines **(verify)**. | E, F, G, H | AWS-only and largely code/notebook-centric. No visual architecture editor. Strong precedent for the **run spec vs training script** separation (the estimator/job abstraction) and for managed checkpoint-to-S3 recovery on spot instances. |
| **Google Vertex AI** (AutoML, custom training, Pipelines, Experiments, Model Registry, Workbench) | AutoML across tabular/image/text/video. Custom container training (including distributed). Pipelines built on Kubeflow Pipelines SDK. | A, E, F, G, H | GCP-only. AutoML is a black box and custom training is code-only. Pipelines are code-defined DAGs with visualisation, not authoring. |
| **KNIME Analytics Platform** | Open-source desktop visual workflow tool with thousands of nodes for ETL, classic ML, text, image (via extensions) and Python/R script nodes. Commercial server/hub for scheduling and collaboration. | A (strong), E (classic ML), H (some deployment) | Excellent for data graphs; deep learning is a side extension (see §3). Execution is mostly single-machine desktop or server, and GPU clusters are not first-class. Its **node configuration dialogs, port types (table, model, image), per-node caching and re-execution** are strong precedents for FR-A-06 and the data-graph engine. |
| **Altair AI Studio (formerly RapidMiner)** **(verify naming)** | Visual process designer for data prep and ML, with operators, AutoML, and a deep-learning extension (layer operators, historically on DL4J). | A, E | Same pattern as KNIME: a strong visual data/ML workflow, while DL is an extension on a JVM back end outside the PyTorch ecosystem. Commercial. |
| **Orange** (University of Ljubljana) | Open-source visual programming for data analysis and teaching. Widgets for visualisation, classic ML, add-ons for text, image embeddings and more. | A (viz, exploration), E (classic) | Educational/exploratory. The "Neural Network" widget is a scikit-learn MLP; there is no DL architecture design and no GPU or cluster execution. Its **interactive, linked visualisations of data** are a precedent for FR-A-11 and the P4 persona. |
| **DataRobot**, **H2O.ai** (H2O-3, Driverless AI) | Enterprise AutoML for tabular/time-series (plus text and images to varying degrees), explainability, MLOps and deployment. H2O-3 is open source. | A (feature engineering), E (AutoML), G, H | The model is chosen and tuned by the system, so there is no architecture authoring. Strong on governance, explainability and deployment monitoring. Commercial (except H2O-3). |
| **Dataiku** | Enterprise visual data-science platform ("flow" of datasets and recipes), with visual ML, code recipes and deployment. | A, E (AutoML-ish), H | No layer-level DL design. A strong precedent for **"flow" as a lineage view of datasets and the recipes that produce them**, which maps directly onto our dataset versions and data graphs. |
| **Edge Impulse** **(verify ownership, reported acquired by Qualcomm)** | Embedded/edge ML: data capture, "impulse" design (processing block → learning block), training, and deployment to microcontrollers and edge accelerators. Expert mode allows editing Keras code. | A (sensor/time-series/audio/image), B (limited), E, H (edge, strong) | Edge-focused. Model blocks are templated, with code editing in an expert mode rather than a graph. It is a **good precedent for edge export with on-device latency/memory estimates** (FR-H-08, FR-C-07). |

**Takeaway:** visual *pipeline* editing for data and classic ML is a solved problem with mature UX (KNIME, Azure Designer, Dataiku). Our data graph should copy their conventions: typed ports, cached per-node results, re-run from a node, lineage views. Coarse "train model" nodes do not satisfy the spec, though.

## 5. Node-graph runtimes for generative models

| Product | What it does | Overlap | Limitation vs spec |
|---|---|---|---|
| **ComfyUI** | Open-source node-graph UI and runtime for diffusion (and increasingly video/audio/3D) **inference**. Nodes are Python classes declaring typed inputs/outputs. Workflows are JSON, embedded in output images. An execution engine re-runs only the nodes whose inputs changed. A very large third-party custom-node ecosystem, with a node manager/registry. | B (node graphs over model components), D (JSON graph format), plugin ecosystem, A (generation) | Nodes are **coarse** (load checkpoint, sample, VAE decode), not tensor-level layers. There is no shape/type validation beyond port types and no architecture authoring. It is inference-first: training is possible only through third-party nodes. Single machine, no cluster scheduling, no experiment tracking. **Custom nodes run arbitrary Python in the host process**, and the ecosystem has seen malicious or compromised custom-node packages **(verify specific incidents)**. This is exactly the risk NFR-SEC-01 must avoid. |
| **Roboflow Workflows** | Node-based builder for computer-vision inference pipelines (detect → crop → classify → logic → output), deployable through Roboflow's inference server. | B-like composition (inference), H | Inference composition over pretrained models, not architecture design or training. CV only. |
| LLM-app builders (Langflow, Flowise, n8n-style) | Node graphs composing LLM calls, tools, retrieval | Adjacent only | Compose hosted APIs; no training or architecture. Listed so the distinction is explicit. |

### Why ComfyUI matters most

ComfyUI is the strongest evidence that **a node-graph UI over real ML components can build a large, active community**, provided that:

1. **The node contract is tiny and Pythonic.** A class with `INPUT_TYPES`, `RETURN_TYPES` and a function. Anyone can write one. Our plugin manifest (FR-X-02, [d18-api-and-plugins.md](d18-api-and-plugins.md)) should be just as small to write, with JSON-schema params and typed ports generated from Python type hints where possible.
2. **Graphs are portable files.** JSON workflows are shared everywhere (even inside PNG metadata). MGIR must be a stable, self-describing JSON document with component version pins (D09), and "share this graph" must be one action.
3. **Incremental execution** (only re-execute changed nodes) makes iteration feel instant. We should apply the same caching by input hash to data graphs and to intermediate-output inspection (FR-B-10).
4. **A missing-node resolver** (install the custom nodes a shared workflow needs) solves the "it works on my machine" problem for graphs. MGIR should record the plugin package and version of every component it uses.

What we do **differently**: layer-level components with symbolic shape validation; training (not only inference) as the core loop; execution in sandboxed workers rather than the host process; distributed compute; tracking and lineage.

## 6. MLOps, experiment tracking and compute platforms

These products provide modules E, F, G and H as infrastructure. They are mostly **candidates to integrate**, not to compete with.

| Product | What it does | Overlap | Limitation vs spec | Integrate? |
|---|---|---|---|---|
| **Weights & Biases** **(verify: reported acquisition by CoreWeave)** | Hosted (and self-hosted) experiment tracking, sweeps, artifacts with lineage, model registry, reports, LLM tooling; a Launch feature for queueing jobs to compute | G (best in class UX), E (sweeps), H (registry) | No model design and no data graph. Compute orchestration is thin. Commercial, with SaaS as the primary deployment. | Optional tracking backend behind the platform interface (as an alternative to MLflow) |
| **MLflow** | Open-source tracking, model registry, model packaging ("flavors"), evaluation, serving; recent releases emphasise GenAI/LLM tooling | G, H | UI is basic for comparison at scale. No compute scheduling or design surface. | **Yes: initial tracking and registry backend** (baseline) |
| **Kubeflow** | Kubernetes-native ML toolkit: Pipelines (DAGs of containers), training operators for PyTorch/TF/MPI jobs, Katib (HPO), notebooks, KServe for serving | E, F, G (partial), H | Heavy to operate; Kubernetes-only. Pipelines are authored in code (SDK), and the UI visualises them. No model design. | Partially: KServe as a serving target (FR-H-09); the training-operator ideas inform D14. Not the core executor (we pick Ray + KubeRay) |
| **Ray** (Core, Data, Train, Tune, Serve; Anyscale commercial) | General distributed runtime. Ray Train wraps PyTorch DDP/FSDP (and others) with fault-tolerant worker groups and checkpointing. Ray Tune for HPO, Ray Data for streaming preprocessing, Ray Serve for serving. KubeRay for Kubernetes. | E, F (strong), A (Ray Data), H (Serve) | Infrastructure, not a product UI. The Ray dashboard is operational, not ML-workflow oriented. | **Yes: distributed executor** (baseline) |
| **Determined AI** **(verify: acquired by HPE; open-source status may have changed)** | Open-source training platform: cluster scheduler with gang scheduling, distributed training, fault tolerance via checkpoints, adaptive HPO, experiment tracking, a model registry | E, F, G | Code-first (trial API), no visual design. Its future as an independent OSS project is uncertain. | Borrow ideas: gang scheduling, preemption-aware checkpointing, **adaptive HPO (ASHA)** and resource pools. Not a dependency |
| **ClearML** | Open-source + commercial: experiment tracking with auto-logging, orchestration (agents pulling from queues onto any machine), data management (versioned datasets), pipelines, serving | A (dataset versioning), F, G, H | No model design. The UI is functional but dense. | Borrow ideas: the **agent-on-any-machine plus queue** model fits FR-F-01 (registering remote desktops). Possible alternative tracker |
| **SageMaker Studio / Vertex AI** (see §4) | Managed lifecycle | E, F, G, H | Cloud lock-in | Later deployment/compute targets (FR-H-09, FR-F-08) |
| **Lightning AI Studio** (Lightning AI) | Cloud development environments ("Studios") with attachable GPUs, multi-node training jobs, apps; from the makers of PyTorch Lightning and Fabric | E, F | It is a code environment: no graph design, no data graph. Commercial cloud. | Borrow: **Lightning Fabric** as an optional generated-loop style (FR-D-04); the "switch the GPU under a live environment" UX |
| **Hugging Face AutoTrain** **(verify maintenance status)** | No-code/low-code fine-tuning of Hub models for common tasks (text classification, LLM SFT/DPO, image classification, tabular…) via UI or CLI config, on HF Spaces or locally | A (Hub datasets), E (fine-tuning), H (push to Hub) | Fixed task templates; no architecture editing; limited distributed control. | Borrow: **task-template recipes** over Hub models (W2), and Hub import/export conventions |
| **Ludwig** (LF AI & Data; originally Uber, commercialised by Predibase) | Declarative YAML config describing input features → encoders → combiner → decoders → outputs; trains multimodal models; LLM fine-tuning support; Ray backend for distributed training | B (declarative architecture), E, F (via Ray) | Configuration, not a graph. Architecture freedom is bounded by the encoder/combiner/decoder pattern. No visual editor. | Borrow: **typed input/output feature schema** that automatically picks preprocessing and the head. This is a good default for templates and for the dataset-schema → model-port binding |
| PyTorch Lightning / Fabric, Hugging Face Accelerate | Libraries that remove training-loop boilerplate and abstract devices/strategies | E | Libraries, not platforms | Candidates for the generated training-loop runtime ([d13-training-execution.md](d13-training-execution.md)) |

## 7. Data tooling

| Product | What it does | Overlap | Limitation vs spec | Integrate? |
|---|---|---|---|---|
| **Label Studio** (HumanSignal; OSS + enterprise) | Multimodal annotation (image, text, audio, video, time-series) with configurable labelling interfaces, ML-backend pre-labelling and an API | A (annotation) | Annotation only | **Yes: FR-A-15** annotation integration |
| **Roboflow** | Computer-vision dataset management: upload, annotate, preprocess/augment, version (dataset versions with augmentation recipes), train (hosted), deploy (inference server, edge); Universe of public datasets | A (strong, CV only), E (hosted), H | CV only and SaaS-centric. Architecture is chosen from a list. | Borrow: **dataset version = source + preprocessing + augmentation recipe + split**, shown as an immutable artefact with a health check report. This matches FR-A-10/12 closely |
| lakeFS, DVC, Delta/Iceberg tables | Data versioning (git-like branches over object storage; content-addressed files tracked in git; table formats with time travel) | A (versioning) | Infrastructure | Considered in D11/D16 as alternatives to our content-addressed manifests |
| Great Expectations, Deepchecks, Cleanlab-style tools | Data validation rules, ML-specific checks (leakage, drift), label-error detection | A (quality, leakage) | Libraries | Candidates to wrap as quality-check nodes (FR-A-12/13) |

## 8. Capability matrix

Legend: ● strong, ◐ partial, ○ absent. This is our judgement, not vendor claims.

| Capability | Netron / Model Explorer | MATLAB DND | KNIME | Azure Designer | ComfyUI | W&B / MLflow | Ray | Ludwig | Roboflow | **This platform (target)** |
|---|---|---|---|---|---|---|---|---|---|---|
| Layer-level visual architecture editing | ○ | ● | ◐ | ○ | ○ | ○ | ○ | ○ | ○ | ● |
| Arbitrary custom code in graph | ○ | ◐ | ◐ | ◐ | ● | ○ | n/a | ◐ | ○ | ● |
| Design-time shape validation with fixes | ○ | ● | ○ | ○ | ○ | ○ | ○ | ◐ | ○ | ● |
| Readable code generation / export | ○ | ● (MATLAB) | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ● (PyTorch) |
| Import existing code to graph | ◐ (view) | ◐ | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (fx subset + opaque) |
| Visual data pipelines | ○ | ○ | ● | ● | ◐ | ○ | ○ | ○ | ◐ | ● |
| Multimodal datasets | n/a | ● | ● | ◐ | ◐ | n/a | ● | ● | ○ (CV) | ● (via packs) |
| Distributed multi-node training | ○ | ◐ | ○ | ◐ | ○ | ○ | ● | ● | ○ | ● (via Ray) |
| Experiment tracking & comparison | ○ | ◐ | ◐ | ◐ | ○ | ● | ◐ | ◐ | ◐ | ● (via MLflow) |
| Registry & deployment | ○ | ◐ | ◐ | ● | ○ | ● | ● (Serve) | ◐ | ● | ● |
| Open source / self-hostable | ● | ○ | ● (core) | ○ | ● | ● (MLflow) / ◐ | ● | ● | ○ | ● |

## 9. Positioning and differentiation

### 9.1 Positioning statement

*For ML practitioners who build their own models, the platform is an open, self-hostable environment in which a model is a versioned graph that can be edited visually or as PyTorch code. That same graph is validated before it runs, trained from one laptop to a Ray cluster, and tracked from dataset version to deployment. Viewers stop at looking, AutoML tools hide the model, and MLOps stacks start only after the code exists; this platform covers all of those steps in one place.*

### 9.2 Differentiators (what nobody in this survey combines)

| # | Differentiator | Closest competitor and gap |
|---|---|---|
| 1 | **Layer-level visual design over an open, framework-neutral IR with PyTorch lowering** | MATLAB DND (closed, MATLAB); KNIME Keras (dated, no shapes) |
| 2 | **Design-time symbolic shape/dtype/memory validation with explanations and fixes** | MATLAB "Analyze network"; nothing open-source in the PyTorch world at graph-editor level |
| 3 | **Code parity**: deterministic readable codegen, standalone export, `torch.fx` import, custom-code nodes as an honest boundary | No visual tool does this for PyTorch |
| 4 | **One run abstraction** across data graphs, training, sweeps, evaluation and batch inference, with full reproducibility records | ClearML/Determined have parts of this for code-first users only |
| 5 | **Same project from laptop to cluster** by swapping the run spec (local pool → Ray → KubeRay) | SageMaker/Vertex (cloud-locked); Ray (no product layer) |
| 6 | **Open plugin ecosystem with a ComfyUI-simple contract, but sandboxed** | ComfyUI (unsandboxed, inference only) |

### 9.3 Where we deliberately do **not** compete

- **AutoML for business users** (DataRobot, H2O Driverless, SageMaker Canvas, Vertex AutoML): an AutoML template can come later, but it is not the identity of the product.
- **Annotation tooling** (Label Studio, Roboflow annotate): integrate.
- **Tracking UI depth** (W&B): be good enough on top of MLflow; let users plug in W&B if they prefer.
- **Cluster management** (Kubernetes, Ray, Slurm): attach to existing clusters; do not become a scheduler for arbitrary non-ML workloads.
- **Frontier-scale training stacks** (Megatron/DeepSpeed hand-tuned setups): integrate as strategies for known model families, without promising automatic parallelisation of arbitrary graphs (see D03 E18).

### 9.4 Risks the landscape reveals

| Risk | Evidence | Mitigation |
|---|---|---|
| Visual DL designers have repeatedly failed commercially | DIGITS, Lobe, Deep Learning Studio, PerceptiLabs: inactive or discontinued **(verify individually)** | Code parity and an escape hatch from day one. Target practitioners (P1–P3), not "no-code DL for everyone". Open source and self-hosted to avoid dependence on a single vendor. |
| Users already have a tracker or cluster | W&B/MLflow/Ray are entrenched | Integrate behind interfaces; never require replacing them |
| Graph explosion for modern architectures | Model Explorer exists precisely because of this | Hierarchy, repeat blocks, opaque pretrained nodes; performance budgets NFR-P-01 |
| Plugin ecosystem security | ComfyUI custom-node incidents **(verify)** | Sandboxed execution, signed/allow-listed plugins, manifests declaring dependencies ([d17-security-and-isolation.md](d17-security-and-isolation.md)) |
| Framework churn | TF1/Caffe-era tools stranded users | Platform-owned MGIR; PyTorch first; lowering layer isolates the framework (D09) |

## 10. What to borrow, by module

| Module | Borrow | From |
|---|---|---|
| A Data Studio | Typed ports, per-node cached results, re-execute from a node, configuration dialogs | KNIME |
| A | Dataset version = source + preprocessing + augmentation + split, with a health-check report | Roboflow |
| A | "Flow" lineage view of datasets and the recipes that produce them | Dataiku |
| A | Annotation round-trip via API | Label Studio |
| B Model Studio | Tiny node contract, JSON workflows that are easy to share, missing-plugin resolver, incremental execution | ComfyUI |
| B | Hierarchical collapse of large graphs, per-node data overlays, side-by-side graph comparison | Model Explorer, Netron |
| B | Live per-node output previews while designing | PerceptiLabs, Sony NNC |
| C Validation | Per-layer analysis report with errors, warnings and activation sizes | MATLAB Deep Network Designer |
| D Codegen | "Generate code from designed network" as a first-class action, plus import of pretrained networks into the editor | MATLAB DND |
| E Training | Typed feature schema → automatic preprocessing and head selection, used for templates | Ludwig |
| E | Task-template recipes over Hub models | HF AutoTrain |
| E/F | Fault-tolerant worker groups, checkpoint-based restart, Tune for sweeps | Ray Train / Tune |
| F | Gang scheduling, resource pools, preemption-aware checkpointing, adaptive HPO | Determined AI |
| F | Agents on arbitrary machines pulling from queues | ClearML |
| F | Estimator/job abstraction separating script from compute; checkpoint-to-object-store for spot recovery | SageMaker training jobs |
| G | Comparison UX (parallel coordinates, grouped runs, reports) | Weights & Biases |
| G/H | Open tracking + registry APIs | MLflow |
| H | Edge deployment with on-device latency/memory estimates | Edge Impulse |
| H | Serving on Kubernetes | KServe / Ray Serve |

## 11. Open questions for review

1. Should the project's first public positioning lead with **Model Studio** (differentiator, but a category with a weak history) or with **"PyTorch projects from laptop to cluster with lineage"** (less novel, easier adoption)? The D19 MVP should make this explicit.
2. Is MLflow sufficient as the tracking UI for P1, or do researchers expect W&B-level comparison on day one? This decides how much G-module UI we build.
3. Should MGIR interoperate with ComfyUI workflows (for example by importing a ComfyUI graph as an inference data graph) to tap that community? This is low cost if the data-graph node contract is similar, but it is not in v1 scope.
4. Re-verify every **(verify)** item before this document is used outside the team.
