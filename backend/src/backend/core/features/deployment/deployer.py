"""Who touches Docker for deployments: this process, or the deploy runner (ISS-0028).

``get_deployer()`` returns the local implementation unless ``DEPLOY_RUNNER_URL`` is set, in which case every call goes
to the runner over HTTP with ``DEPLOY_RUNNER_TOKEN``. Both expose the same operations.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from backend.core.engines.ml.serving.deploy import DeploymentError

logger = logging.getLogger(__name__)

Report = Callable[[float | None, str], None]
DEPLOY_TIMEOUT = 3600  # seconds; the first image build downloads torch


class Deployer(Protocol):
    def deploy(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]: ...

    def deploy_kubernetes(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]: ...

    def list_deployments(self) -> list[dict[str, Any]]: ...

    def remove(self, deployment_id: str, remove_image: bool = False) -> dict[str, Any]: ...

    def restart(self, deployment_id: str) -> dict[str, Any]: ...

    def start_candidate(
        self,
        model_path: str,
        deployment_id: str,
        version: int,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]: ...

    def stop_candidate(self, deployment_id: str, version: int | None = None) -> dict[str, Any]: ...


class LocalDeployer:
    """This process uses the Docker socket itself (development; SECURITY.md)."""

    def deploy(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        from backend.core.engines.ml.serving.deploy import deploy_model

        return deploy_model(model_path, deployment_id, context_root, report=report, should_stop=should_stop, **options)

    def deploy_kubernetes(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        from backend.core.features.deployment.kubernetes import deploy_kubernetes

        return deploy_kubernetes(
            model_path, deployment_id, context_root, report=report, should_stop=should_stop, **options
        )

    def list_deployments(self) -> list[dict[str, Any]]:
        from backend.core.engines.ml.serving.deploy import list_deployments

        return list_deployments()

    def remove(self, deployment_id: str, remove_image: bool = False) -> dict[str, Any]:
        from backend.core.engines.ml.serving.deploy import undeploy

        return undeploy(deployment_id, remove_image)

    def restart(self, deployment_id: str) -> dict[str, Any]:
        from backend.core.engines.ml.serving.deploy import restart

        return restart(deployment_id)

    def start_candidate(
        self,
        model_path: str,
        deployment_id: str,
        version: int,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        from backend.core.engines.ml.serving.candidates import start_candidate

        return start_candidate(
            model_path, deployment_id, version, context_root, report=report, should_stop=should_stop, **options
        )

    def stop_candidate(self, deployment_id: str, version: int | None = None) -> dict[str, Any]:
        from backend.core.engines.ml.serving.candidates import stop_candidate

        return stop_candidate(deployment_id, version)


class RunnerDeployer:
    """Calls the deploy runner; progress lines arrive as the image builds."""

    def __init__(self, url: str, token: str) -> None:
        if not token:
            raise DeploymentError("DEPLOY_RUNNER_URL is set but DEPLOY_RUNNER_TOKEN is empty")
        self.url = url.rstrip("/")
        self.token = token

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None, timeout: float = 30) -> Any:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            self.url + path,
            data=data,
            method=method,
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
        )
        try:
            return urllib.request.urlopen(request, timeout=timeout)  # the URL comes from settings, not users
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            raise DeploymentError(f"Deploy runner refused {method} {path} ({exc.code}): {detail}") from exc
        except urllib.error.URLError as exc:
            raise DeploymentError(f"Deploy runner at {self.url} is not reachable: {exc.reason}") from exc

    def _stream(
        self, path: str, body: dict[str, Any], report: Report, should_stop: Callable[[], bool]
    ) -> dict[str, Any]:
        with self._request("POST", path, body, timeout=DEPLOY_TIMEOUT) as response:
            for raw in response:
                line = json.loads(raw)
                if "progress" in line:
                    report(line["progress"], line["message"])
                elif "result" in line:
                    return dict(line["result"])
                elif "error" in line:
                    raise DeploymentError(line["error"])
                if should_stop():
                    raise DeploymentError("Deployment stopped by the user (the runner finishes the current build)")
        raise DeploymentError("The deploy runner closed the connection without a result")

    def deploy(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        return self._stream(
            "/deploy", {"model_path": model_path, "deployment_id": deployment_id, **options}, report, should_stop
        )

    def deploy_kubernetes(
        self,
        model_path: str,
        deployment_id: str,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        return self._stream(
            "/kubernetes", {"model_path": model_path, "deployment_id": deployment_id, **options}, report, should_stop
        )

    def list_deployments(self) -> list[dict[str, Any]]:
        with self._request("GET", "/deployments") as response:
            return list(json.loads(response.read()))

    def remove(self, deployment_id: str, remove_image: bool = False) -> dict[str, Any]:
        query = "?remove_image=true" if remove_image else ""
        with self._request("DELETE", f"/deployments/{deployment_id}{query}") as response:
            return dict(json.loads(response.read()))

    def restart(self, deployment_id: str) -> dict[str, Any]:
        with self._request("POST", f"/deployments/{deployment_id}/restart") as response:
            return dict(json.loads(response.read()))

    def start_candidate(
        self,
        model_path: str,
        deployment_id: str,
        version: int,
        context_root: Path,
        report: Report,
        should_stop: Callable[[], bool],
        **options: Any,
    ) -> dict[str, Any]:
        body = {"model_path": model_path, "deployment_id": deployment_id, "version": version, **options}
        return self._stream("/candidates", body, report, should_stop)

    def stop_candidate(self, deployment_id: str, version: int | None = None) -> dict[str, Any]:
        query = f"?version={version}" if version is not None else ""
        with self._request("DELETE", f"/deployments/{deployment_id}/candidates{query}") as response:
            return dict(json.loads(response.read()))


def get_deployer() -> Deployer:
    from backend.core.platform.config import settings

    if settings.DEPLOY_RUNNER_URL:
        return RunnerDeployer(settings.DEPLOY_RUNNER_URL, settings.DEPLOY_RUNNER_TOKEN)
    return LocalDeployer()
