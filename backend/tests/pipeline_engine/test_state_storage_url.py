"""The orchestrator's Redis state store must use the configured REDIS_URL (ISS-0033)."""

from backend.core.pipeline_engine.state_manager import RedisStateStorage


def test_state_storage_uses_redis_url() -> None:
    storage = RedisStateStorage(url="redis://redis-host:6390/2")
    kwargs = storage.redis.connection_pool.connection_kwargs
    assert kwargs["host"] == "redis-host"
    assert kwargs["port"] == 6390
    assert kwargs["db"] == 2


def test_orchestrator_passes_settings_redis_url(monkeypatch) -> None:
    from backend.core.pipeline_engine import orchestrator as orch_module

    monkeypatch.setattr(orch_module.settings, "REDIS_URL", "redis://compose-redis:6379/0")
    orchestrator = orch_module.PipelineOrchestrator(num_workers=1)
    assert orchestrator.redis.redis.connection_pool.connection_kwargs["host"] == "compose-redis"
