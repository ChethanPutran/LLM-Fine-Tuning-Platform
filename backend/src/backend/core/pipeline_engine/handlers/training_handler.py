# backend/core/pipeline_engine/handlers/training_handler.py
"""Train a language model (from scratch or continued from a pretrained one)."""

import logging
from pathlib import Path
from typing import Any, Dict

from backend.common.job_models import TrainingJob
from backend.core.config import settings
from backend.core.lm.trainer import LMTrainingParams, RunHooks, objective_for, train_language_model
from backend.core.pipeline_engine.handlers.base_handler import BaseHandler

logger = logging.getLogger(__name__)

PLACEHOLDER_NAMES = {"", "default_model", "default", "none"}


def _model_name(job: TrainingJob) -> str:
    m = job.train_model_config
    name = (m.model_path or m.model_name or "").strip()
    return "" if name.lower() in PLACEHOLDER_NAMES else name


class TrainingHandler(BaseHandler):
    async def execute(self, job: TrainingJob) -> Dict[str, Any]:
        await self._mark_started(job)
        c = job.config
        try:
            dataset = job.dataset_config.dataset_path
            if not dataset:
                raise ValueError("No training data: connect a preprocessing step or set dataset_path")
            model_name = _model_name(job)
            init = c.init
            if init == "auto":
                init = "scratch" if (c.tokenizer_path and not model_name) else "pretrained"
            if init == "scratch" and not (c.tokenizer_path or model_name):
                raise ValueError("Training from scratch needs a tokenizer: add a tokenization step or a model name")
            out_dir = (Path(c.output_model_path) if c.output_model_path
                       else Path(settings.MODEL_STORAGE_PATH) / "training" / str(job.job_id)).resolve()
            params = LMTrainingParams(
                dataset_path=dataset, output_dir=str(out_dir),
                objective=objective_for(job.train_model_config.model_type, job.dataset_config.dataset_task_type),
                init=init, model_name=model_name, tokenizer_path=c.tokenizer_path or None,
                n_layer=c.n_layer, n_head=c.n_head, n_embd=c.n_embd,
                learning_rate=c.learning_rate, num_epochs=c.num_epochs, max_steps=c.max_steps,
                batch_size=c.batch_size, gradient_accumulation_steps=c.gradient_accumulation_steps,
                max_length=c.max_length, validation_split=c.validation_split,
                sample_prompts=c.sample_prompts, seed=c.seed,
                device="cpu" if c.device == "cpu" else "auto",
            )
            control = self._control_for(job)
            result = await self._run_with_progress(
                job, lambda report: train_language_model(
                    params, RunHooks(report=lambda p, m, x: report(p, m, x), control=control)))
            m = result["metrics"]
            result.update({"success": True, "dataset_path": dataset,
                           "summary": f"{result['init']} {result['objective']} model, "
                                      f"{result['parameters']['total']:,} params, train loss {m['train_loss']}"
                                      + (f", validation perplexity {m['eval_perplexity']}" if 'eval_perplexity' in m else "")
                                      + (" (stopped early)" if result["stopped_early"] else "")})
            c.output_model_path = result["model_path"]
            job.metrics = m
            job.result = result
            await self._mark_completed(job, result)
            return result
        except Exception as e:
            logger.error("Training failed: %s", e)
            await self._mark_failed(job, str(e))
            raise
