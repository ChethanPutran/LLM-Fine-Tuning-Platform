"""The traffic split of a rollout: start and stop the candidate container, and set the share the replicas forward.

How the split works (d21 Rollout): clients keep calling the deployment's endpoint, that is its replica containers. Each
replica runs the split from ``core/engines/ml/serving/metrics.py``: told ``PUT /_routing {"candidate_url", "percent"}``
(authorised by the deployment's routing token), it forwards that share of prediction requests to the candidate
container by name on a Docker network they share (``core/engines/ml/serving/candidates.py``). The candidate is started through
the deployer, so it works with the deploy runner too. Only Docker deployments made after this feature have a routing
token; older ones must be deployed again (ISS-0165).

``DockerTraffic`` is the real implementation; tests pass a fake with the same three methods.
"""

from __future__ import annotations

import asyncio
import http.client
import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from backend.core.engines.ml.serving.candidates import candidate_name
from backend.core.engines.ml.serving.deploy import CONTAINER_PORT
from backend.core.engines.ml.serving.metrics import ROUTING_PATH, ROUTING_TOKEN_HEADER
from backend.core.features.deployment.deployer import get_deployer
from backend.core.features.deployment.deployments import (
    CANDIDATE_ROLE,
    ROUTING_TOKEN_SUFFIX,
    Deployments,
    api_key_for,
    container_url,
    secret_file,
)

logger = logging.getLogger(__name__)

ROUTING_TIMEOUT_SECONDS = 5.0


class TrafficError(RuntimeError):
    """The split could not be changed or the candidate could not be started, explained."""


class TrafficControl(Protocol):
    def check(self, step: dict[str, Any]) -> None: ...

    async def start_candidate(
        self, step: dict[str, Any], version: int, model_uri: str, cancelled: Callable[[], bool]
    ) -> str: ...

    async def set_split(self, step: dict[str, Any], version: int, percent: int) -> None: ...

    async def stop_candidate(self, step: dict[str, Any], version: int) -> None: ...


def candidate_url(deployment_id: str, version: int) -> str:
    """The URL replicas forward to: the candidate container by name (``serving_candidates.candidate_name``)."""
    return f"http://{candidate_name(deployment_id, version)}:{CONTAINER_PORT}"


def routing_token(step: dict[str, Any]) -> str:
    """The deployment's routing token, or TrafficError when it was deployed before rollouts existed."""
    token = secret_file(str(step["job_id"]), ROUTING_TOKEN_SUFFIX)
    if not token:
        raise TrafficError(
            "This deployment has no routing token: it was deployed before rollouts were available."
            " Run its deployment step again, then start the rollout."
        )
    return token


def _put_routing(base_url: str, body: dict[str, Any], token: str, api_key: str) -> None:
    headers = {"Content-Type": "application/json", ROUTING_TOKEN_HEADER: token}
    if api_key:
        headers["X-API-Key"] = api_key
    request = urllib.request.Request(
        base_url.rstrip("/") + ROUTING_PATH, data=json.dumps(body).encode(), method="PUT", headers=headers
    )
    try:
        with urllib.request.urlopen(request, timeout=ROUTING_TIMEOUT_SECONDS) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        raise TrafficError(f"{base_url} refused the traffic split ({exc.code}): {exc.read()[:200]!r}") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise TrafficError(f"{base_url} did not take the traffic split: {exc}") from exc


class DockerTraffic:
    """The split on Docker deployments, through the deployer and the replicas' routing endpoint."""

    def __init__(self, deployments: Deployments) -> None:
        self.deployments = deployments

    def check(self, step: dict[str, Any]) -> None:
        """Refuse a deployment the split cannot work on (not Docker, or deployed without a routing token)."""
        if str((step.get("settings") or {}).get("deployment_target") or "").lower() == "kubernetes":
            raise TrafficError("Rollouts work on Docker deployments; Kubernetes deployments are not supported yet")
        routing_token(step)

    async def start_candidate(
        self, step: dict[str, Any], version: int, model_uri: str, cancelled: Callable[[], bool]
    ) -> str:
        """Build and start the candidate; returns the URL the replicas forward to."""
        from backend.core.engines.ml.serving.deploy import DeploymentError
        from backend.core.platform.config import settings

        routing_token(step)  # fail before a long image build
        settings_of = step.get("settings") or {}
        options = {
            "memory_limit": settings_of.get("memory_limit") or "2g",
            "cpus": float(settings_of.get("cpus") or 2.0),
            "bind_address": settings_of.get("bind_address") or "127.0.0.1",
            "api_key": api_key_for(step),
        }
        context_root = (Path(settings.DATA_STORAGE_PATH) / "deployments").resolve()
        deployment_id = str(step["job_id"])
        try:
            await asyncio.to_thread(
                get_deployer().start_candidate,
                model_uri,
                deployment_id,
                version,
                context_root,
                lambda p, m: logger.info("Rollout candidate v%s of %s: %s", version, deployment_id, m),
                cancelled,
                **options,
            )
        except DeploymentError as exc:
            raise TrafficError(str(exc)) from exc
        return candidate_url(deployment_id, version)

    async def set_split(self, step: dict[str, Any], version: int, percent: int) -> None:
        """Tell every running replica to forward ``percent`` of prediction requests to the candidate."""
        token = routing_token(step)
        key = api_key_for(step)
        containers = await self.deployments.containers()
        if containers is None:
            raise TrafficError("Docker cannot be reached to find the deployment's replicas")
        replicas = [
            c
            for c in containers.get(str(step["job_id"]), [])
            if c.get("status") == "running" and c.get("role") != CANDIDATE_ROLE
        ]
        if not replicas:
            raise TrafficError("The deployment has no running replica to split traffic on")
        body = {"candidate_url": candidate_url(str(step["job_id"]), version) if percent else None, "percent": percent}
        for replica in replicas:
            url = container_url(replica)
            if url is None:
                raise TrafficError(f"Replica {replica.get('container')} has no reachable endpoint")
            await asyncio.to_thread(_put_routing, url, body, token, key)

    async def stop_candidate(self, step: dict[str, Any], version: int) -> None:
        """Remove the candidate's containers (best effort: logged when Docker refuses)."""
        from backend.core.engines.ml.serving.deploy import DeploymentError

        try:
            await asyncio.to_thread(get_deployer().stop_candidate, str(step["job_id"]), version)
        except DeploymentError as exc:
            logger.warning("Could not remove candidate v%s of %s: %s", version, step["job_id"], exc)
