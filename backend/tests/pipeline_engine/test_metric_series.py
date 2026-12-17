"""The per-step metric series behind the live training charts."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from backend.core.pipeline_engine.metric_series import MAX_POINTS, append_point, metric_point


def test_lm_and_graph_reports_map_to_one_vocabulary() -> None:
    lm = {"step": 10, "max_steps": 50, "last": {"step": 10, "loss": 2.5, "learning_rate": 1e-4, "epoch": 0.2}}
    assert metric_point(lm) == {"step": 10, "train_loss": 2.5, "learning_rate": 1e-4, "epoch": 0.2}
    lm_eval = {"step": 20, "last": {"step": 20, "eval_loss": 2.1, "eval_perplexity": 8.2}}
    assert metric_point(lm_eval) == {"step": 20, "val_loss": 2.1, "val_perplexity": 8.2}
    graph = {"step": 8, "epoch": 2, "train_loss": 0.4, "val_loss": 0.5, "val_accuracy": 0.9}
    assert metric_point(graph) == {"step": 8, "train_loss": 0.4, "val_loss": 0.5, "val_accuracy": 0.9, "epoch": 2}


@pytest.mark.parametrize(
    "metrics",
    [None, {}, {"train_loss": 1.0}, {"step": 3}, {"step": 3, "epoch": 1, "learning_rate": 0.1}, {"step": True}],
)
def test_reports_without_a_step_or_a_value_are_ignored(metrics: dict[str, Any] | None) -> None:
    assert metric_point(metrics) is None


def test_same_step_merges_and_long_series_are_thinned() -> None:
    series: list[dict[str, float]] = []
    append_point(series, {"step": 4, "train_loss": 1.0})
    append_point(series, {"step": 4, "val_loss": 1.2})
    assert series == [{"step": 4, "train_loss": 1.0, "val_loss": 1.2}]
    for step in range(5, 5 + 2 * MAX_POINTS):
        append_point(series, {"step": step, "train_loss": 1.0 / step})
    assert len(series) <= MAX_POINTS + 1
    assert series[0]["step"] == 4 and series[-1]["step"] == 4 + 2 * MAX_POINTS
    assert [p["step"] for p in series] == sorted(p["step"] for p in series)


@pytest.mark.asyncio
async def test_throttled_reports_still_reach_the_series() -> None:
    from backend.common.job_models import TrainingJob
    from backend.core.pipeline_engine.handlers.base_handler import BaseHandler

    class Handler(BaseHandler):  # type: ignore[type-arg]
        async def execute(self, job: Any) -> Any:
            def work(report: Any) -> None:
                for step in range(1, 31):  # 30 reports in well under the 1 s throttle window
                    report(10 + step / 10, f"step {step}", {"step": step, "train_loss": 1 / step})

            await self._run_with_progress(job, work)

    job = TrainingJob()
    await Handler().execute(job)
    await asyncio.sleep(0)
    series = job.metadata["metric_series"]
    assert [p["step"] for p in series] == list(range(1, 31))
