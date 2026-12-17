"""A node that cannot get resources must fail with a reason, not silently 'complete'."""

from uuid import uuid4

import pytest

from backend.common.enums import NodeType
from backend.core.pipeline_engine.executor import PipelineExecutor
from backend.core.pipeline_engine.models import NodeConfig, Pipeline, PipelineNode


class _State:
    async def save_state(self, execution_id, pipeline):
        pass


def _pipeline(node_type, resources=None):
    p = Pipeline(name="t")
    cfg = NodeConfig(retry_policy={"max_retries": 0}, **({"resources": resources} if resources else {}))
    p.add_node(PipelineNode(id="n1", name="Stage", type=node_type, config=cfg))
    return p


@pytest.mark.asyncio
async def test_node_blocked_on_memory_fails_with_reason_after_waiting():
    polls = []

    async def low_memory():
        polls.append(1)
        return {"cpu": 8, "memory": 1.0}

    ran = []
    executor = PipelineExecutor(state_manager=_State(), resource_provider=low_memory, resource_wait_seconds=0.3)
    executor.register_node_handler(NodeType.MODEL_TRAINING.value, lambda job: ran.append(job))

    summary = await executor.execute_pipeline(_pipeline(NodeType.MODEL_TRAINING), uuid4(), {"cpu": 8, "memory": 1.0})

    assert summary["status"] == "failed"
    assert summary["failed_nodes"] == ["n1"]
    assert "Not enough free resources" in summary["node_results"]["n1"]["error"]
    assert "1.5 GB" in summary["node_results"]["n1"]["error"]
    assert polls, "should re-check resources before giving up"
    assert ran == []


@pytest.mark.asyncio
async def test_node_starts_once_memory_frees_up():
    readings = iter([{"cpu": 8, "memory": 4.0}])

    async def provider():
        return next(readings, {"cpu": 8, "memory": 4.0})

    ran = []
    executor = PipelineExecutor(state_manager=_State(), resource_provider=provider, resource_wait_seconds=10)
    executor.register_node_handler(NodeType.MODEL_TRAINING.value, lambda job: ran.append(job) or {"ok": True})

    summary = await executor.execute_pipeline(_pipeline(NodeType.MODEL_TRAINING), uuid4(), {"cpu": 8, "memory": 1.0})
    assert summary["status"] == "completed"
    assert len(ran) == 1


@pytest.mark.asyncio
async def test_data_collection_needs_little_memory():
    ran = []
    executor = PipelineExecutor(state_manager=_State())
    executor.register_node_handler(NodeType.DATA_INGESTION.value, lambda job: ran.append(job) or {"ok": True})

    summary = await executor.execute_pipeline(_pipeline(NodeType.DATA_INGESTION), uuid4(), {"cpu": 8, "memory": 1.0})
    assert summary["status"] == "completed"
    assert len(ran) == 1
