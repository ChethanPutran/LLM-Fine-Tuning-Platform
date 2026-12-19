"""ISS-0005: GPU discovery through NVML, falling back to torch.cuda, then to none (no GPU needed)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.core.pipeline.execution import gpus
from backend.core.pipeline.execution.gpus import GIB, gpu_devices


class FakeNvml:
    """The slice of pynvml the discovery uses, with two GPUs; the second has no temperature sensor."""

    NVML_TEMPERATURE_GPU = 0

    class NVMLError(Exception):
        pass

    def __init__(self) -> None:
        self.calls: list[str] = []

    def nvmlInit(self) -> None:
        self.calls.append("init")

    def nvmlShutdown(self) -> None:
        self.calls.append("shutdown")

    def nvmlDeviceGetCount(self) -> int:
        return 2

    def nvmlDeviceGetHandleByIndex(self, index: int) -> int:
        return index

    def nvmlDeviceGetName(self, handle: int) -> Any:
        return b"NVIDIA A100-SXM4-40GB" if handle == 0 else "NVIDIA L4"

    def nvmlDeviceGetMemoryInfo(self, handle: int) -> SimpleNamespace:
        total = (40 if handle == 0 else 24) * GIB
        return SimpleNamespace(total=total, used=10 * GIB, free=total - 10 * GIB)

    def nvmlDeviceGetUtilizationRates(self, handle: int) -> SimpleNamespace:
        return SimpleNamespace(gpu=73)

    def nvmlDeviceGetTemperature(self, handle: int, sensor: int) -> int:
        if handle == 1:
            raise self.NVMLError("not supported")
        return 61


class BrokenNvml(FakeNvml):
    def nvmlInit(self) -> None:
        raise self.NVMLError("NVML Shared Library Not Found")


def test_nvml_reports_every_gpu_and_shuts_down() -> None:
    nvml = FakeNvml()
    devices = gpu_devices(nvml)
    assert [(d.index, d.name, d.memory_total_gb, d.memory_free_gb) for d in devices] == [
        (0, "NVIDIA A100-SXM4-40GB", 40.0, 30.0),
        (1, "NVIDIA L4", 24.0, 14.0),
    ]
    assert devices[0].utilization_percent == 73 and devices[0].temperature_c == 61
    assert devices[1].temperature_c is None and devices[0].source == "nvml"
    assert nvml.calls == ["init", "shutdown"]


def test_without_nvml_it_falls_back_to_torch(monkeypatch: pytest.MonkeyPatch) -> None:
    fallback = [gpus.GpuDevice(0, "torch gpu", 8.0, 1.0, 7.0, source="torch")]
    monkeypatch.setattr(gpus, "_torch_devices", lambda: fallback)
    assert gpu_devices(BrokenNvml()) == fallback
    monkeypatch.setattr(gpus, "_torch_devices", lambda: [])
    assert gpu_devices(BrokenNvml()) == []


def test_this_machine_is_discovered_without_errors() -> None:
    assert isinstance(gpu_devices(), list)  # CPU-only CI: [] ; a GPU host: its devices


def test_resource_manager_and_metrics_use_the_discovery(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.core.pipeline.execution.resource_manager import ResourceManager, ResourceType
    from backend.main import app

    devices = gpu_devices(FakeNvml())
    monkeypatch.setattr("backend.core.pipeline.execution.resource_manager.gpu_devices", lambda: devices)
    monkeypatch.setattr(gpus, "gpu_devices", lambda nvml=None: devices)
    manager = ResourceManager()
    manager._refresh_resources()
    gpu = manager._resources[ResourceType.GPU]
    assert gpu.total == 2 and gpu.metadata["gpu_details"][1]["name"] == "NVIDIA L4"

    client = TestClient(app)
    metrics = client.get("/api/v1/system/metrics").json()["gpu"]
    assert metrics["count"] == 2 and metrics["devices"][0]["memory_used_gb"] == 10.0
    resources = client.get("/api/v1/system/resources").json()["gpu"]
    assert resources == {"available": True, "count": 2, "free_memory_gb": [30.0, 14.0]}
