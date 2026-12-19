"""App-wide check that a route naming a job only answers for jobs of the request's project (ISS-0046).

Applied to every route (``FastAPI(dependencies=...)`` in ``main.py``). The per-stage job routes
(``/training/jobs/{job_id}``, ``/jobs/{job_id}/{action}``, ...) then answer 404 for another project's job, as for an
unknown one. Runs and graphs have their own router-level checks (``pipeline.py``, ``model_studio.py``).
"""

from __future__ import annotations

from fastapi import HTTPException
from starlette.requests import HTTPConnection

from backend.core.tenancy.projects import DEFAULT_PROJECT


async def job_in_project(connection: HTTPConnection) -> None:
    job_id = connection.path_params.get("job_id")
    if not job_id or connection.scope["type"] != "http":
        return
    from backend.dependencies.controller import get_orchestrator

    project_id = get_orchestrator().job_project(job_id)
    current = getattr(connection.state, "project_id", None) or DEFAULT_PROJECT
    if project_id is not None and project_id != current:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
