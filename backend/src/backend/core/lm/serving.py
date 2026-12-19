"""
Deploy a model as a Docker container serving HTTP:

    GET  /health      {"status": "ok"}
    GET  /info        model details (architecture, parameters, optimization)
    POST /generate    {"prompt", "max_new_tokens", "temperature", "top_p"} (causal models)
    POST /fill-mask   {"text"} with the tokenizer's mask token (masked models)
    POST /predict     {"inputs": [rows]} or {"images": [base64]} (models trained from a Model Studio graph)

The image pins the same torch/transformers versions as this backend, so models
saved here (including int8 state dicts) load identically inside it.
The dependency layer comes first in the Dockerfile, so Docker caches it and
later deployments only copy the model.
"""

from __future__ import annotations

import http.client
import json
import logging
import shutil
import socket
import time
import urllib.request
from collections.abc import Callable
from http import HTTPStatus
from pathlib import Path
from typing import Any, cast

from backend.core.lm.serving_metrics import server_metrics_source
from backend.core.model_studio import graph_runtime

logger = logging.getLogger(__name__)

LABEL = "llm-platform.deployment"
ROLE_LABEL = f"{LABEL}.role"  # "candidate" on a rollout's candidate containers
VERSION_LABEL = f"{LABEL}.version"  # registry version a candidate container serves
CONTAINER_PORT = 8000
BUILD_LOG_INTERVAL_SECONDS = 5  # report a build log line at least this often
RESTART_TIMEOUT_SECONDS = 10  # how long a container may take to stop before Docker kills it

SERVER_PY = r"""
import json, os, time
from pathlib import Path

import torch
import server_metrics
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForMaskedLM, AutoTokenizer

MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/app/model"))
torch.set_num_threads(int(os.environ.get("NUM_THREADS", "2")))

tok = AutoTokenizer.from_pretrained(MODEL_DIR)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token or tok.unk_token
info_path = MODEL_DIR / "optimization.json"
info = json.loads(info_path.read_text()) if info_path.exists() else {}
if info.get("format") == "quantized_state_dict":
    # Rebuild the architecture, quantize the same layers, then load the int8 state dict without unpickling code.
    cfg = AutoConfig.from_pretrained(MODEL_DIR)
    masked = any(a.endswith("ForMaskedLM") for a in (cfg.architectures or []))
    model = (AutoModelForMaskedLM if masked else AutoModelForCausalLM).from_config(cfg)
    if info.get("conv1d_as_linear"):
        from transformers.pytorch_utils import Conv1D
        for module in list(model.modules()):
            for child_name, child in list(module.named_children()):
                if isinstance(child, Conv1D):
                    lin = torch.nn.Linear(child.weight.shape[0], child.weight.shape[1])
                    setattr(module, child_name, lin)
    model = torch.ao.quantization.quantize_dynamic(model, set(info.get("layers") or []), dtype=torch.qint8)
    model.load_state_dict(torch.load(MODEL_DIR / info["file"], weights_only=True, map_location="cpu"))
elif info.get("format") == "torch_module":  # older platform output (a pickled module)
    model = torch.load(MODEL_DIR / info["file"], weights_only=False, map_location="cpu")
else:
    cfg = AutoConfig.from_pretrained(MODEL_DIR)
    masked = any(a.endswith("ForMaskedLM") for a in (cfg.architectures or []))
    model = (AutoModelForMaskedLM if masked else AutoModelForCausalLM).from_pretrained(MODEL_DIR)
    if info.get("format") == "half_precision":
        model = model.float()
model.eval()
MASKED = "MaskedLM" in type(model).__name__
STARTED = time.time()
summary_path = MODEL_DIR / "training_summary.json"
if not summary_path.exists():
    summary_path = MODEL_DIR / "source_training_summary.json"
SUMMARY = json.loads(summary_path.read_text()) if summary_path.exists() else {}

app = FastAPI(title="Modelwright model server")
server_metrics.install(app)  # request counters, GET /metrics and the rollout traffic split

# Optional API key (ISS-0024): set API_KEY in the container to require it on every route but /health.
_API_KEY = os.environ.get("API_KEY", "")


@app.middleware("http")
async def require_api_key(request, call_next):
    if _API_KEY and request.url.path != "/health":
        import hmac

        given = request.headers.get("x-api-key") or request.headers.get("authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(given.encode(), _API_KEY.encode()):
            from fastapi.responses import JSONResponse

            return JSONResponse({"detail": "Missing or wrong API key"}, status_code=401)
    return await call_next(request)


class GenerateRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 50
    temperature: float = 0.8
    top_p: float = 0.9
    repetition_penalty: float = 1.3


class FillMaskRequest(BaseModel):
    text: str
    top_k: int = 5


@app.get("/health")
def health():
    return {"status": "ok", "uptime_seconds": round(time.time() - STARTED, 1)}


@app.get("/info")
def model_info():
    return {
        "architecture": type(model).__name__,
        "objective": "masked" if MASKED else "causal",
        "parameters": sum(p.numel() for p in model.parameters()),
        "optimization": info or None,
        "base_model": SUMMARY.get("base_model"),
        "metrics": SUMMARY.get("metrics"),
        "endpoints": ["/fill-mask"] if MASKED else ["/generate"],
    }


@app.post("/generate")
def generate(req: GenerateRequest):
    if MASKED:
        raise HTTPException(400, "This is a masked language model; use /fill-mask")
    enc = tok(req.prompt, return_tensors="pt")
    t = time.time()
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=min(req.max_new_tokens, 512), do_sample=req.temperature > 0,
                             temperature=max(req.temperature, 1e-3), top_p=req.top_p,
                             repetition_penalty=req.repetition_penalty, no_repeat_ngram_size=3,
                             pad_token_id=tok.pad_token_id)
    new = out[0][enc["input_ids"].shape[1]:]
    return {"prompt": req.prompt, "completion": tok.decode(new, skip_special_tokens=True),
            "text": tok.decode(out[0], skip_special_tokens=True), "tokens": int(new.shape[0]),
            "seconds": round(time.time() - t, 3)}


@app.post("/fill-mask")
def fill_mask(req: FillMaskRequest):
    if not MASKED:
        raise HTTPException(400, "This is a causal language model; use /generate")
    if tok.mask_token not in req.text:
        raise HTTPException(400, f"Put {tok.mask_token} in the text")
    enc = tok(req.text, return_tensors="pt")
    with torch.no_grad():
        logits = model(**enc).logits
    pos = (enc["input_ids"][0] == tok.mask_token_id).nonzero()[0, 0]
    top = logits[0, pos].softmax(-1).topk(req.top_k)
    return {"predictions": [{"token": tok.decode([int(i)]).strip(), "score": round(float(s), 4)}
                            for s, i in zip(top.values, top.indices)]}
"""

DOCKERFILE = """FROM python:3.12-slim
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN pip install torch=={torch} --index-url https://download.pytorch.org/whl/cpu \\
 && pip install transformers=={transformers} safetensors fastapi==0.* "uvicorn[standard]"==0.*
WORKDIR /app
COPY server.py server_metrics.py /app/
COPY model /app/model
RUN useradd --create-home --uid 10001 model
USER model
EXPOSE {port}
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:{port}/health')"
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "{port}"]
"""


# Server for a Model Studio graph model; graph_runtime.py is copied next to it (same preprocessing as evaluation).
GRAPH_SERVER_PY = r"""
import base64, binascii, io, os, time
from pathlib import Path
from typing import Any

import torch
from fastapi import FastAPI, HTTPException
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

import graph_runtime
import server_metrics

MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/app/model"))
MAX_ROWS = int(os.environ.get("MAX_ROWS", "1024"))
MAX_IMAGES = int(os.environ.get("MAX_IMAGES", "64"))
torch.set_num_threads(int(os.environ.get("NUM_THREADS", "2")))

gm = graph_runtime.load(MODEL_DIR)
TRAINED = graph_runtime.training_metrics(MODEL_DIR)
STARTED = time.time()
app = FastAPI(title="Modelwright graph model server")
server_metrics.install(app)  # request counters, GET /metrics and the rollout traffic split

# Optional API key (ISS-0024): set API_KEY in the container to require it on every route but /health.
_API_KEY = os.environ.get("API_KEY", "")


@app.middleware("http")
async def require_api_key(request, call_next):
    if _API_KEY and request.url.path != "/health":
        import hmac

        given = request.headers.get("x-api-key") or request.headers.get("authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(given.encode(), _API_KEY.encode()):
            from fastapi.responses import JSONResponse

            return JSONResponse({"detail": "Missing or wrong API key"}, status_code=401)
    return await call_next(request)


class PredictRequest(BaseModel):
    inputs: list[Any] = Field(default_factory=list, description="table rows: objects keyed by feature, or lists")
    images: list[str] = Field(default_factory=list, description="base64-encoded image files")
    top_k: int = Field(3, ge=1, le=20)


@app.get("/health")
def health():
    return {"status": "ok", "uptime_seconds": round(time.time() - STARTED, 1)}


@app.get("/info")
def model_info():
    return {
        "model_format": graph_runtime.FORMAT,
        "task": gm.task,
        "input": gm.kind,
        "features": gm.spec.get("features") or None,
        "image_size": gm.spec.get("image_size") or None,
        "classes": gm.classes or None,
        "parameters": gm.parameters(),
        "optimization": gm.info or None,
        "metrics": TRAINED.get("metrics"),
        "endpoints": ["/predict"],
    }


@app.post("/predict")
def predict(req: PredictRequest):
    try:
        if gm.kind == "image_folder":
            if not req.images or len(req.images) > MAX_IMAGES:
                raise HTTPException(400, f"Send 1 to {MAX_IMAGES} base64 images in 'images'")
            images = [Image.open(io.BytesIO(base64.b64decode(b, validate=True))) for b in req.images]
            preds = gm.predict_images(images, req.top_k)
        else:
            if not req.inputs or len(req.inputs) > MAX_ROWS:
                raise HTTPException(400, f"Send 1 to {MAX_ROWS} rows in 'inputs'")
            preds = gm.predict_rows(req.inputs, req.top_k)
    except (graph_runtime.GraphInputError, binascii.Error, UnidentifiedImageError) as exc:
        raise HTTPException(400, str(exc)) from exc
    server_metrics.METRICS.count_classes([p["label"] for p in preds if isinstance(p, dict) and "label" in p])
    return {"predictions": preds}
"""

GRAPH_DOCKERFILE = """FROM python:3.12-slim
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN pip install torch=={torch} --index-url https://download.pytorch.org/whl/cpu \\
 && pip install numpy safetensors pillow fastapi==0.* "uvicorn[standard]"==0.*{extra_packages}
WORKDIR /app
COPY graph_runtime.py server.py server_metrics.py /app/
COPY model /app/model
RUN useradd --create-home --uid 10001 model
USER model
EXPOSE {port}
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:{port}/health')"
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "{port}"]
"""


class DeploymentError(RuntimeError):
    pass


def _client() -> Any:
    """A connected Docker client (docker SDK objects are untyped)."""
    try:
        import docker

        client = docker.from_env()
        client.ping()
        return client
    except Exception as exc:
        raise DeploymentError(
            f"Docker is not reachable: {exc}. Start Docker and make sure this user can use it."
        ) from exc


def _published_port(container: Any) -> int:
    """The host port Docker assigned to a started container's server port."""
    container.reload()
    bindings = (container.attrs.get("NetworkSettings", {}).get("Ports") or {}).get(f"{CONTAINER_PORT}/tcp") or []
    if not bindings:
        raise DeploymentError(f"Docker did not publish a port for {container.name}")
    return int(bindings[0]["HostPort"])


def _free_port(preferred: int | None = None, host: str = "127.0.0.1") -> int:
    if preferred:
        with socket.socket() as s:
            try:
                s.bind((host, preferred))
                return preferred
            except OSError as exc:
                raise DeploymentError(f"Port {preferred} is already in use") from exc
    with socket.socket() as s:
        s.bind((host, 0))
        return cast(int, s.getsockname()[1])


def _versions() -> dict[str, str]:
    import torch
    import transformers

    return {"torch": torch.__version__.split("+")[0], "transformers": transformers.__version__}


def build_context(model_path: str, context_dir: Path) -> Path:
    src = Path(model_path)
    if not src.is_dir():
        raise DeploymentError(f"Model directory not found: {model_path}")
    graph = graph_runtime.is_graph_model(src)
    if not graph and not any((src / f).exists() for f in ("config.json", "optimization.json")):
        raise DeploymentError(f"{model_path} is not a saved model (no config.json or spec.json)")
    if context_dir.exists():
        shutil.rmtree(context_dir)
    context_dir.mkdir(parents=True)
    shutil.copytree(src, context_dir / "model", ignore=shutil.ignore_patterns("checkpoints", "lora_adapter", "*.part"))
    if graph:
        shutil.copy(graph_runtime.__file__, context_dir / "graph_runtime.py")
        server, dockerfile = GRAPH_SERVER_PY, GRAPH_DOCKERFILE
    else:
        server, dockerfile = SERVER_PY, DOCKERFILE
    (context_dir / "server.py").write_text(server.lstrip(), encoding="utf-8")
    (context_dir / "server_metrics.py").write_text(server_metrics_source(), encoding="utf-8")
    extra = ""
    if graph and graph_runtime.read_json(src / graph_runtime.OPTIMIZATION_FILE).get("format") == "onnx":
        import onnxruntime

        extra = f" onnxruntime=={onnxruntime.__version__}"
    (context_dir / "Dockerfile").write_text(
        dockerfile.format(port=CONTAINER_PORT, extra_packages=extra, **_versions()), encoding="utf-8"
    )
    (context_dir / ".dockerignore").write_text("**/__pycache__\n", encoding="utf-8")
    _world_readable(context_dir)
    return context_dir


def _world_readable(root: Path) -> None:
    """COPY keeps file modes; the server runs as a non-root user, so it must be able to read (not write) the model."""
    for path in [root, *root.rglob("*")]:
        if path.is_symlink():
            continue
        path.chmod(0o755 if path.is_dir() else 0o644)


def network_name(deployment_id: str) -> str:
    """The Docker network a deployment's replicas share with its rollout candidates (when DEPLOY_NETWORK is empty)."""
    return f"llm-model-net-{deployment_id.replace('-', '')[:12]}"


def image_tag(deployment_id: str) -> str:
    return f"llm-platform/model-{deployment_id.replace('-', '')[:12]}:latest"


def build_image(
    model_path: str,
    deployment_id: str,
    context_root: Path,
    report: Callable[[float | None, str], None],
    should_stop: Callable[[], bool] = lambda: False,
    tag: str | None = None,
) -> tuple[str, Any, Path]:
    """Build the model server image with the local Docker daemon; returns (tag, image, build context).
    ``deployment_id`` names the build context folder; ``tag`` defaults to ``image_tag(deployment_id)``."""
    client = _client()
    tag = tag or image_tag(deployment_id)
    report(5, "Preparing Docker build context")
    ctx = build_context(model_path, context_root / deployment_id)

    report(10, f"Building image {tag} (first build downloads torch; later builds reuse the cached layer)")
    log_tail: list[str] = []
    last = time.time()
    for chunk in client.api.build(path=str(ctx), tag=tag, rm=True, decode=True, labels={LABEL: deployment_id}):
        if should_stop():
            raise DeploymentError("Deployment stopped by the user during the image build")
        if "error" in chunk:
            raise DeploymentError(f"Image build failed: {chunk['error'].strip()}\n" + "".join(log_tail[-15:]))
        line = (chunk.get("stream") or chunk.get("status") or "").rstrip()
        if line:
            log_tail.append(line + "\n")
            if line.startswith("Step") or time.time() - last > BUILD_LOG_INTERVAL_SECONDS:
                last = time.time()
                report(None, f"build: {line[:160]}")
    image = client.images.get(tag)
    return tag, image, ctx


def deploy_model(
    model_path: str,
    deployment_id: str,
    context_root: Path,
    replicas: int = 1,
    host_port: int | None = None,
    memory_limit: str = "2g",
    cpus: float = 2.0,
    report: Callable[[float | None, str], None] | None = None,
    should_stop: Callable[[], bool] = lambda: False,
    health_timeout: float = 180.0,
    bind_address: str = "127.0.0.1",
    api_key: str = "",
    network: str | None = None,
    routing_token: str = "",
) -> dict[str, Any]:
    """Build the model image and run it. Ports bind to ``bind_address`` (loopback unless asked otherwise);
    with ``api_key`` every route but /health needs ``X-API-Key`` or a bearer token. ``routing_token`` lets the platform
    set the rollout traffic split on these containers (``serving_metrics``).

    ``network`` (default ``DEPLOY_NETWORK``) is for a deployer that runs in a container, like the Compose deploy
    runner: the model containers join that Docker network and are health-checked there by name, and Docker picks
    each host port unless ``host_port`` is given. Endpoints are still reported as ``http://localhost:<host port>``."""
    import docker.errors

    from backend.core.config import settings

    network = settings.DEPLOY_NETWORK if network is None else network
    report = report or (lambda p, m: None)
    client = _client()
    short = deployment_id.replace("-", "")[:12]
    tag, image, ctx = build_image(model_path, deployment_id, context_root, report, should_stop)


    containers = []
    ports = []
    for i in range(max(1, replicas)):
        if should_stop():
            break
        wanted = host_port + i if host_port else None
        # In a container the deployer cannot probe the host's ports: Docker assigns one (None) or refuses a busy one.
        port: int | None = wanted if network else _free_port(wanted, bind_address)
        name = f"llm-model-{short}-{i}"
        try:
            client.containers.get(name).remove(force=True)
        except docker.errors.DockerException as exc:  # usually NotFound: no old container to replace
            logger.debug("No old container %s to remove: %s", name, exc)
        report(60 + 10 * i / max(1, replicas), f"Starting container {name}" + (f" on port {port}" if port else ""))
        c = client.containers.run(
            tag,
            detach=True,
            name=name,
            ports={f"{CONTAINER_PORT}/tcp": (bind_address, port)},
            **({"network": network} if network else {}),
            labels={LABEL: deployment_id, f"{LABEL}.replica": str(i)},
            mem_limit=memory_limit,
            nano_cpus=int(cpus * 1e9),
            environment={
                "NUM_THREADS": str(max(1, int(cpus))),
                **({"API_KEY": api_key} if api_key else {}),
                **({"ROUTING_TOKEN": routing_token} if routing_token else {}),
            },
            restart_policy={"Name": "unless-stopped"},
        )
        containers.append(c)
        ports.append(port if port else _published_port(c))

    report(75, "Waiting for the model server to become healthy")
    endpoints = [f"http://localhost:{p}" for p in ports]
    # Where this process reaches each server: the published port, or the container by name on the shared network.
    probes = [f"http://{c.name}:{CONTAINER_PORT}" if network else ep for c, ep in zip(containers, endpoints, strict=True)]
    wait_healthy(containers, probes, health_timeout, should_stop)

    info = {}
    try:
        request = urllib.request.Request(probes[0] + "/info", headers={"X-API-Key": api_key} if api_key else {})
        with urllib.request.urlopen(request, timeout=10) as r:
            info = json.loads(r.read())
    except (OSError, http.client.HTTPException, ValueError) as exc:  # ValueError: invalid JSON
        logger.warning("Could not read model info from %s: %s", endpoints[0], exc)
    return {
        "endpoint": endpoints[0],
        "endpoints": endpoints,
        "deployment_id": deployment_id,
        "image": tag,
        "image_id": image.id,
        "image_size_mb": round(image.attrs.get("Size", 0) / 1e6, 1),
        "containers": [{"id": c.id[:12], "name": c.name, "port": p} for c, p in zip(containers, ports, strict=True)],
        "model_info": info,
        "routes": ", ".join(f"POST {e}" for e in info.get("endpoints") or []),
        "usage": usage(endpoints[0], model_path, with_key=bool(api_key)),
        "build_context": str(ctx),
        "bind_address": bind_address,
        "api_key_required": bool(api_key),
    }


def wait_healthy(
    containers: list[Any], probes: list[str], health_timeout: float, should_stop: Callable[[], bool]
) -> None:
    """Wait until every probe URL answers /health; fail when a container exits or the time is up."""
    deadline = time.time() + health_timeout
    pending = set(probes)
    while pending and time.time() < deadline:
        if should_stop():
            raise DeploymentError("Deployment stopped by the user while waiting for health")
        for ep in list(pending):
            try:
                with urllib.request.urlopen(ep + "/health", timeout=3) as r:
                    if r.status == HTTPStatus.OK:
                        pending.discard(ep)
            except (OSError, http.client.HTTPException) as exc:  # not up yet; URLError is an OSError
                logger.debug("Health check of %s failed: %s", ep, exc)
        for c in containers:
            c.reload()
            if c.status in ("exited", "dead", "restarting") or c.attrs.get("RestartCount", 0) > 0:
                logs = c.logs(tail=30).decode(errors="replace")
                raise DeploymentError(f"Container {c.name} exited while starting:\n{logs}")
        time.sleep(2)
    if pending:
        raise DeploymentError(f"Model server did not become healthy within {health_timeout:.0f}s: {sorted(pending)}")


def usage(endpoint: str, model_path: str, with_key: bool = False) -> dict[str, str]:
    """Example requests for the deployment summary (``$API_KEY`` stands for the key when one is required)."""
    key = ' -H "X-API-Key: $API_KEY"' if with_key else ""
    post = f"curl -X POST {endpoint}/{{path}}{key} -H 'Content-Type: application/json' -d '{{body}}'"
    out = {"health": f"curl {endpoint}/health", "info": f"curl{key} {endpoint}/info"}
    if not graph_runtime.is_graph_model(model_path):
        out["generate"] = post.format(path="generate", body=json.dumps({"prompt": "Hello", "max_new_tokens": 40}))
        return out
    spec = graph_runtime.read_json(Path(model_path) / graph_runtime.SPEC_FILE)
    if spec.get("kind") == "image_folder":
        out["predict"] = (
            f"curl -X POST {endpoint}/predict{key} -H 'Content-Type: application/json' "
            f'-d "{{\\"images\\": [\\"$(base64 -w0 image.png)\\"]}}"'
        )
    else:
        row = {f: 0 for f in spec.get("features") or []}
        out["predict"] = post.format(path="predict", body=json.dumps({"inputs": [row]}))
    return out


def list_deployments() -> list[dict[str, Any]]:
    client = _client()
    out = []
    for c in client.containers.list(all=True, filters={"label": LABEL}):
        ports = (c.attrs.get("NetworkSettings", {}).get("Ports") or {}).get(f"{CONTAINER_PORT}/tcp") or []
        port = ports[0]["HostPort"] if ports else None
        out.append(
            {
                "deployment_id": c.labels.get(LABEL),
                "container": c.name,
                # Rollout candidates carry their registry version (serving_candidates.py); replicas carry none.
                "role": c.labels.get(ROLE_LABEL) or "replica",
                "model_version": int(c.labels[VERSION_LABEL]) if c.labels.get(VERSION_LABEL, "").isdigit() else None,
                "restart_count": int(c.attrs.get("RestartCount") or 0),
                "id": c.id[:12],
                "status": c.status,
                "image": (c.image.tags or [c.image.id])[0],
                "endpoint": f"http://localhost:{port}" if port else None,
                "started_at": (c.attrs.get("State") or {}).get("StartedAt"),
            }
        )
    return out


def restart(deployment_id: str) -> dict[str, Any]:
    """Restart every container of a deployment (the Deployments screen's Restart)."""
    client = _client()
    restarted = []
    for c in client.containers.list(all=True, filters={"label": f"{LABEL}={deployment_id}"}):
        c.restart(timeout=RESTART_TIMEOUT_SECONDS)
        restarted.append(c.name)
    return {"deployment_id": deployment_id, "restarted_containers": restarted}


def undeploy(deployment_id: str, remove_image: bool = False) -> dict[str, Any]:
    import docker.errors

    client = _client()
    removed = []
    for c in client.containers.list(all=True, filters={"label": f"{LABEL}={deployment_id}"}):
        c.remove(force=True)
        removed.append(c.name)
    try:  # the network rollouts create for a deployment's replicas and candidates (serving_candidates.py)
        client.networks.get(network_name(deployment_id)).remove()
    except docker.errors.DockerException as exc:  # usually NotFound: the deployment never had a rollout
        logger.debug("No rollout network to remove for %s: %s", deployment_id, exc)
    if remove_image:
        short = deployment_id.replace("-", "")[:12]
        try:
            client.images.remove(f"llm-platform/model-{short}:latest", force=True)
        except docker.errors.DockerException as exc:  # best effort: the image may be gone or still in use
            logger.warning("Could not remove the image of deployment %s: %s", deployment_id, exc)
    return {"deployment_id": deployment_id, "removed_containers": removed}
