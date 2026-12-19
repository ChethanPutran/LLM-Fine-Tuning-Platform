"""Modality- and task-neutral ML runtime, serving and (next) the modality/task/backend registries.

See docs/architecture/modality-generalization.md. Dependency rule: nothing under `core.ml` imports
`core.model_studio`, `core.pipeline_engine`, `api` or `controllers`.
"""
