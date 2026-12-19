"""The status lines of the sidebar: the compute the platform runs on, and how busy the step workers are."""

from __future__ import annotations

from typing import Any

from backend.core.pipeline.execution.gpus import GpuDevice

GPU_BUSY_PERCENT = 10.0  # a GPU above this utilisation counts as busy
SHARED_MEMORY = "shared_memory"


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def compute_status(cpus: int | None, gpus: list[GpuDevice], backend: str) -> dict[str, str]:
    """'This machine · 1 of 2 GPUs busy', or the CPU count when there is no GPU. With shared-memory workers the API
    host is not where steps run, and the workers' machines are not reported yet (ISS-0104)."""
    if backend == SHARED_MEMORY:
        return {"label": "Redis workers · machines not reported", "tone": "neutral"}
    if not gpus:
        return {"label": f"This machine · {_plural(cpus or 0, 'CPU')} · no GPU", "tone": "success"}
    busy = sum(1 for g in gpus if g.utilization_percent is not None and g.utilization_percent >= GPU_BUSY_PERCENT)
    tone = "warning" if busy == len(gpus) else "success"
    return {"label": f"This machine · {busy} of {_plural(len(gpus), 'GPU')} busy", "tone": tone}


def executor_status(backend: str, workers: int, running_steps: int) -> dict[str, str]:
    """'Local · 2 workers idle', 'Local · 1 of 2 workers busy'; shared-memory workers are counted by Redis."""
    if backend == SHARED_MEMORY:
        return {"label": f"Redis workers · {_plural(running_steps, 'step')} running", "tone": "success"}
    busy = min(running_steps, workers)
    if busy == 0:
        return {"label": f"Local · {_plural(workers, 'worker')} idle", "tone": "success"}
    tone = "warning" if busy >= workers else "success"
    return {"label": f"Local · {busy} of {_plural(workers, 'worker')} busy", "tone": tone}


def running_steps(executions: list[dict[str, Any]]) -> int:
    """Steps running now across the live executions (every project: the workers are shared)."""
    return sum(1 for run in executions for step in run.get("steps") or [] if step.get("status") == "running")
