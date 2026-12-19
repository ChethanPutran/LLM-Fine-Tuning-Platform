"""What this machine has and how busy it is: CPU and memory from psutil, GPUs from NVML or torch.cuda (``gpus``).

Used for the API host in local mode and by shared-memory workers, which put the snapshot in their heartbeat.
"""

from __future__ import annotations

import socket
from typing import Any

import psutil

from backend.core.pipeline.execution.gpus import gpu_devices

GIB = 1024**3
PERCENT = 100.0
CPU_SAMPLE_SECONDS = 0.1


def machine_id() -> str:
    """The id a machine is known by: its hostname (shared-memory workers use the same default)."""
    return socket.gethostname()


def snapshot(torch_fallback: bool = True) -> dict[str, Any]:
    """{"hardware": {cpu_count, memory_gb, gpus}, "usage": {cpu_percent, memory_percent, gpu_percent, vram_percent}}.

    GPU figures are the mean over the devices; None without a GPU (or when the driver does not report them).
    Without ``torch_fallback`` only NVML is asked (workers: no torch import in the heartbeat)."""
    memory = psutil.virtual_memory()
    devices = gpu_devices(torch_fallback=torch_fallback)
    utilisation = [d.utilization_percent for d in devices if d.utilization_percent is not None]
    vram = [d.memory_used_gb / d.memory_total_gb * PERCENT for d in devices if d.memory_total_gb]
    return {
        "hardware": {
            "cpu_count": psutil.cpu_count(),
            "memory_gb": round(memory.total / GIB, 1),
            "gpus": [{"name": d.name, "memory_gb": round(d.memory_total_gb, 1)} for d in devices],
        },
        "usage": {
            "cpu_percent": float(psutil.cpu_percent(interval=CPU_SAMPLE_SECONDS)),
            "memory_percent": float(memory.percent),
            "gpu_percent": round(sum(utilisation) / len(utilisation), 1) if utilisation else None,
            "vram_percent": round(sum(vram) / len(vram), 1) if vram else None,
        },
    }
