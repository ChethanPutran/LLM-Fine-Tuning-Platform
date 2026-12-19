"""GPU discovery through NVML (ISS-0005), with torch.cuda as a fallback and an empty list without GPUs.

NVML (``nvidia-ml-py``) reports what the driver sees: total, used and free memory across every process, utilisation and
temperature. torch.cuda only knows its own process's allocations, so it is used only when NVML is unavailable (for
example without the NVIDIA driver library), and then reports free memory from ``cuda.mem_get_info``.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Any

logger = logging.getLogger(__name__)

GIB = 1024**3


@dataclass
class GpuDevice:
    index: int
    name: str
    memory_total_gb: float
    memory_used_gb: float
    memory_free_gb: float
    utilization_percent: float | None = None
    temperature_c: float | None = None
    source: str = "nvml"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _gb(value: float) -> float:
    return round(value / GIB, 2)


def _nvml_devices(nvml: Any) -> list[GpuDevice]:
    nvml.nvmlInit()
    try:
        devices = []
        for index in range(nvml.nvmlDeviceGetCount()):
            handle = nvml.nvmlDeviceGetHandleByIndex(index)
            name = nvml.nvmlDeviceGetName(handle)
            memory = nvml.nvmlDeviceGetMemoryInfo(handle)
            try:
                utilization: float | None = float(nvml.nvmlDeviceGetUtilizationRates(handle).gpu)
            except nvml.NVMLError:
                utilization = None
            try:
                temperature: float | None = float(nvml.nvmlDeviceGetTemperature(handle, nvml.NVML_TEMPERATURE_GPU))
            except nvml.NVMLError:
                temperature = None
            devices.append(
                GpuDevice(
                    index=index,
                    name=name.decode() if isinstance(name, bytes) else str(name),
                    memory_total_gb=_gb(memory.total),
                    memory_used_gb=_gb(memory.used),
                    memory_free_gb=_gb(memory.free),
                    utilization_percent=utilization,
                    temperature_c=temperature,
                )
            )
        return devices
    finally:
        nvml.nvmlShutdown()


def _torch_devices() -> list[GpuDevice]:
    import torch

    if not torch.cuda.is_available():
        return []
    devices = []
    for index in range(torch.cuda.device_count()):
        free, total = torch.cuda.mem_get_info(index)
        devices.append(
            GpuDevice(
                index=index,
                name=torch.cuda.get_device_name(index),
                memory_total_gb=_gb(total),
                memory_used_gb=_gb(total - free),
                memory_free_gb=_gb(free),
                source="torch",
            )
        )
    return devices


def gpu_devices(nvml: Any = None, torch_fallback: bool = True) -> list[GpuDevice]:
    """Every visible GPU; NVML first, then torch.cuda (unless ``torch_fallback`` is off: importing torch takes
    seconds, too long for a worker heartbeat), else an empty list."""
    if nvml is None:
        try:
            import pynvml

            nvml = pynvml
        except ImportError:
            logger.debug("nvidia-ml-py is not installed; trying torch.cuda")
    if nvml is not None:
        try:
            return _nvml_devices(nvml)
        except nvml.NVMLError as exc:  # no driver library, no device permissions, ...
            logger.debug("NVML unavailable (%s); trying torch.cuda", exc)
    if not torch_fallback:
        return []
    try:
        return _torch_devices()
    except (ImportError, RuntimeError) as exc:
        logger.debug("torch.cuda unavailable: %s", exc)
        return []
