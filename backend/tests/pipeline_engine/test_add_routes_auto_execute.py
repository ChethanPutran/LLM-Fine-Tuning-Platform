"""Every stage's ``POST /<stage>/add`` must pass ``auto_execute`` to its controller (ISS-0034).

The builder registers each stage with ``auto_execute: false`` and then runs the whole pipeline. A route that drops the
flag lets the controller default (True) start the job on creation, so the stage runs twice.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from backend.api.routes import (
    data_collection,
    deployment,
    evaluation,
    finetuning,
    optimization,
    preprocessing,
    tokenization,
    training,
)

STAGE_ROUTERS = {
    "data_collection": data_collection.router,
    "preprocessing": preprocessing.router,
    "tokenization": tokenization.router,
    "training": training.router,
    "finetuning": finetuning.router,
    "evaluation": evaluation.router,
    "optimization": optimization.router,
    "deployment": deployment.router,
}
BODIES: dict[str, dict[str, Any]] = {"preprocessing": {"config": {}}}


class RecordingController:
    """Stands in for every stage controller and records the auto_execute it receives."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def _record(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"job_id": str(uuid.uuid4()), "status": "created", "message": "ok"}

    def __getattr__(self, name: str) -> Any:
        if name in {"add_job", "create_job", "add", "start_job"} or name.startswith(("add_", "create_")):
            return self._record
        raise AttributeError(name)


def _add_route(router: Any) -> APIRoute:
    return next(r for r in router.routes if isinstance(r, APIRoute) and r.path.endswith("/add"))


@pytest.mark.parametrize("stage", list(STAGE_ROUTERS))
@pytest.mark.parametrize("auto_execute", [False, True])
def test_add_route_forwards_auto_execute(stage: str, auto_execute: bool) -> None:
    router = STAGE_ROUTERS[stage]
    route = _add_route(router)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    controller = RecordingController()

    def provide() -> RecordingController:
        return controller

    for dependency in route.dependant.dependencies:
        if dependency.call is not None and "controller" in getattr(dependency.call, "__name__", ""):
            app.dependency_overrides[dependency.call] = provide

    body = {**BODIES.get(stage, {}), "auto_execute": auto_execute}
    response = TestClient(app).post(f"/api/v1{route.path}", json=body)

    assert response.status_code < 300, response.text
    assert controller.calls, f"{stage}: the controller was not called"
    assert controller.calls[0].get("auto_execute", True) is auto_execute, (
        f"{stage}: /add received auto_execute={auto_execute} but passed {controller.calls[0].get('auto_execute')}"
    )
