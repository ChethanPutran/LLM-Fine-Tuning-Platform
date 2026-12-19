"""Model import: the sources, analysing a model and starting an import (d21 "ImportModel", ISS-0109)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from backend.core.engines.model_import import builders
from backend.core.engines.model_import.analyse import analyse, head_width, public
from backend.core.engines.model_import.errors import ModelImportError, SourceUnavailableError
from backend.core.engines.model_import.hub import ModelFiles, check_model_id, file_url
from backend.core.engines.model_import.job import ImportJobs
from backend.core.engines.model_import.sources import import_sources, source
from backend.core.engines.model_import.store import ImportAnalysisStore
from backend.core.engines.model_studio.store import GraphNotFoundError, ModelGraphStore

logger = logging.getLogger(__name__)


class ModelImportService:
    """Analyses models and starts imports for one graph store and one analysis store."""

    def __init__(
        self, files: ModelFiles, graphs: ModelGraphStore, analyses: ImportAnalysisStore, jobs: ImportJobs
    ) -> None:
        self.files = files
        self.graphs = graphs
        self.analyses = analyses
        self.jobs = jobs

    @staticmethod
    def sources() -> list[dict[str, Any]]:
        """The import sources and whether each can be used here."""
        return import_sources()

    def _graph_in_project(self, graph_id: str, project_id: str) -> dict[str, Any]:
        """The graph, or GraphNotFoundError when it is unknown or another project's."""
        if self.graphs.project(graph_id) != project_id:
            raise GraphNotFoundError(f"Model graph '{graph_id}' not found")
        return self.graphs.get(graph_id)

    async def _build(self, source_id: str, model_ref: str) -> builders.BuiltModel:
        if source_id == "huggingface":
            model_id = check_model_id(model_ref)
            config = await self.files.fetch_json(file_url(model_id, "config.json"))
            return await asyncio.to_thread(builders.build_huggingface, model_id, config)
        if source_id == "torchvision":
            return await asyncio.to_thread(builders.build_torchvision, model_ref)
        if source_id == "timm":
            return await asyncio.to_thread(builders.build_timm, model_ref)
        raise ModelImportError(f"Unknown import source {source_id!r}")

    async def analyse(self, project_id: str, request: dict[str, Any], user: str) -> dict[str, Any]:
        """Build the model on the meta device, map it to MGIR and store the analysis; returns ImportAnalysis."""
        found = source(request["source"])
        if found is None:
            raise ModelImportError(f"Unknown import source {request['source']!r}; see GET /model-studio/import-sources")
        if not found["enabled"]:
            raise SourceUnavailableError(found["disabled_reason"])
        model_ref = (request.get("model_id") or "").strip()
        if not model_ref:
            raise ModelImportError(f"Give the {found['label']} model id")
        target = request.get("target_graph_id")
        classes = None
        if target:
            graph = await asyncio.to_thread(self._graph_in_project, target, project_id)
            classes = head_width(graph["package"])
        built = await self._build(found["id"], model_ref)
        result = await asyncio.to_thread(analyse, built, classes)
        analysis_id = await self.analyses.add(
            project_id, found["id"], model_ref, bool(request.get("trust_remote_code")), target, result, user
        )
        logger.info("Analysed %s model %s as %s (%d nodes)", found["id"], model_ref, analysis_id, result["graph_nodes"])
        return {**public(result), "analysis_id": analysis_id}

    async def start_import(self, project_id: str, request: dict[str, Any], author: dict[str, str]) -> dict[str, Any]:
        """Start the import job of a stored analysis; returns JobAccepted."""
        analysis = await self.analyses.get(project_id, request["analysis_id"])
        target = request.get("target_graph_id")
        if target:
            await asyncio.to_thread(self._graph_in_project, target, project_id)
        job_id = await self.jobs.start(project_id, analysis, request.get("name"), target, author)
        return {"job_id": job_id, "execution_id": None}
