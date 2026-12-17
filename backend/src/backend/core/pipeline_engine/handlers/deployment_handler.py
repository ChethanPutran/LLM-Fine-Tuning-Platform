# backend/core/pipeline_engine/handlers/deployment_handler.py
"""Build a Docker image serving the model over HTTP and run it as container(s)."""

import logging
import secrets
from pathlib import Path
from typing import Any, Dict

from backend.common.job_models import DeploymentJob
from backend.core.config import settings
from backend.core.lm.serving import deploy_model
from backend.core.pipeline_engine.handlers.base_handler import BaseHandler

logger = logging.getLogger(__name__)

DOCKER_FRAMEWORKS = {"docker", "fastapi", "container", "custom", ""}

# Listed in the UI so the roadmap is visible; not implemented.
PLANNED_TARGETS = {
    "aws_sagemaker": "AWS SageMaker",
    "azure_ml": "Azure Machine Learning",
    "gcp_vertex_ai": "Google Cloud Vertex AI",
    "hf_inference_endpoints": "Hugging Face Inference Endpoints",
    "kubernetes": "Kubernetes",
    "edge": "Edge device",
    "cloud": "Cloud",
}


class DeploymentHandler(BaseHandler):
    async def execute(self, job: DeploymentJob) -> Dict[str, Any]:
        await self._mark_started(job)
        c = job.config
        try:
            if not c.model_path:
                raise ValueError("No model to deploy: connect a training/fine-tuning/optimization step or set the model")
            framework = (c.serving_framework or "docker").lower()
            if framework not in DOCKER_FRAMEWORKS:
                raise ValueError(f"Serving framework {c.serving_framework!r} is not available; "
                                 f"use 'docker' (FastAPI model server container)")
            target = (c.deployment_target or "local").lower()
            if target not in ("local", "docker"):
                planned = PLANNED_TARGETS.get(target)
                raise ValueError(
                    f"{planned or repr(c.deployment_target)} deployment is planned but not implemented yet; "
                    f"use the 'local' target (this machine's Docker)")
            control = self._control_for(job)
            deployment_id = str(job.job_id)
            context_root = (Path(settings.DATA_STORAGE_PATH) / "deployments").resolve()
            api_key, key_file = (_new_api_key(context_root, deployment_id) if c.require_api_key else ("", None))
            result = await self._run_with_progress(
                job, lambda report: deploy_model(
                    c.model_path, deployment_id, context_root,
                    replicas=c.replicas, host_port=c.host_port, memory_limit=c.memory_limit, cpus=c.cpus,
                    report=lambda p, m: report(p, m), should_stop=lambda: control() == "stopped",
                    bind_address=c.bind_address, api_key=api_key),
                min_interval=2.0)
            result.update({"success": True, "model_path": c.model_path,
                           "summary": f"Serving at {result['endpoint']} ({len(result['containers'])} container(s))"
                                      + (", open to the network" if c.bind_address != "127.0.0.1" else "")
                                      + (f", API key in {key_file}" if key_file else "")})
            if key_file:
                result["api_key_file"] = str(key_file)
            c.deployment_id = deployment_id
            c.endpoint = result["endpoint"]
            c.status_info = {"containers": result["containers"], "image": result["image"]}
            job.result = result
            await self._mark_completed(job, result)
            return result
        except Exception as e:
            logger.error("Deployment failed: %s", e)
            await self._mark_failed(job, str(e))
            raise


def _new_api_key(context_root: Path, deployment_id: str) -> tuple[str, Path]:
    """A random key for one deployment, written to a file only the owner can read (never into run logs)."""
    context_root.mkdir(parents=True, exist_ok=True)
    key = secrets.token_urlsafe(32)
    path = context_root / f"{deployment_id}.api_key"
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(key + "\n", encoding="utf-8")
    return key, path
