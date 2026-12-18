"""Model Studio: component catalog, validation, code generation, dry-run and graph storage."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from backend.core.config import settings
from backend.core.model_studio.codegen import CodegenError, generate
from backend.core.model_studio.components import catalog
from backend.core.model_studio.config import MGIR_VERSION, MODEL_STUDIO, GraphTarget
from backend.core.model_studio.diff import diff_packages
from backend.core.model_studio.dryrun import dry_run
from backend.core.model_studio.export import export_project
from backend.core.model_studio.graph_runs import TRAINING_STEP_TYPE, graph_runs
from backend.core.model_studio.mgir import ModelPackage
from backend.core.model_studio.store import ModelGraphStore
from backend.core.model_studio.targets import check_target
from backend.core.model_studio.templates import TemplateChoice, get_template, listed, ranked
from backend.core.model_studio.validator import analyze, report
from backend.core.pipeline_engine.run_store import RunStore
from backend.core.projects import DEFAULT_PROJECT

logger = logging.getLogger(__name__)

WORKING_COPY = "working"  # the GraphDiff head that means the saved working copy


class ModelStudioController:
    def __init__(self, store: ModelGraphStore | None = None) -> None:
        self.store = store or ModelGraphStore(settings.MODEL_STORAGE_PATH / "graphs")

    @staticmethod
    def components() -> dict[str, Any]:
        return {
            **catalog(),
            "mgir_version": MGIR_VERSION,
            "limits": MODEL_STUDIO.model_dump(),
            "target": GraphTarget.model_json_schema(),
        }

    @staticmethod
    def templates(modality: str | None = None, task_id: str | None = None) -> list[TemplateChoice]:
        """The starter graphs; with a modality or task, only the fitting ones, ranked (the new-model wizard)."""
        if modality is None and task_id is None:
            return listed()
        return ranked(modality, task_id)

    @staticmethod
    def template(template_id: str) -> dict[str, Any] | None:
        return get_template(template_id)

    @staticmethod
    def schema() -> dict[str, Any]:
        return ModelPackage.model_json_schema()

    @staticmethod
    def _validate_sync(
        package: ModelPackage, run_dry: bool, definition: str | None = None, target: GraphTarget | None = None
    ) -> dict[str, Any]:
        analysis = analyze(package, definition=definition)
        result = report(analysis)
        if definition is None:
            seen = len(analysis.diagnostics)
            result["target"] = check_target(analysis, target or GraphTarget(), result["summary"])
            added = analysis.diagnostics[seen:]
            result["diagnostics"].extend(d.to_dict() for d in added)
            result["counts"]["errors"] += sum(1 for d in added if d.severity == "error")
            result["counts"]["warnings"] += sum(1 for d in added if d.severity == "warning")
            result["valid"] = result["valid"] and not any(d.severity == "error" for d in added)
        if run_dry and result["valid"] and definition is None:
            dry = dry_run(analysis)
            result["dry_run"] = dry
            if not dry.get("ok"):
                code = "W-DRYRUN-101" if dry.get("mismatches") else "E-DRYRUN-001"
                message = (
                    f"Dry-run shapes differ from the static ones: {dry['mismatches']}"
                    if dry.get("mismatches")
                    else f"Dry-run failed: {dry.get('error')}"
                )
                severity = "warning" if code.startswith("W-") else "error"
                result["diagnostics"].append({"code": code, "message": message, "severity": severity})
                result["valid"] = result["valid"] and severity != "error"
        return result

    async def validate(
        self,
        package: ModelPackage,
        run_dry: bool = False,
        definition: str | None = None,
        target: GraphTarget | None = None,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self._validate_sync, package, run_dry, definition, target)

    async def generate_code(self, package: ModelPackage) -> dict[str, Any]:
        def work() -> dict[str, Any]:
            analysis = analyze(package)
            if analysis.errors:
                raise CodegenError(
                    f"The graph has {len(analysis.errors)} error(s); fix them before generating code: "
                    + "; ".join(d.message for d in analysis.errors[:3])
                )
            return generate(analysis)

        return await asyncio.to_thread(work)

    # ---- storage ---------------------------------------------------------------------------------------------

    async def list_graphs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self.store.list, project_id)

    async def create_graph(
        self, package: ModelPackage, project_id: str = DEFAULT_PROJECT, author: dict[str, str] | None = None
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self.store.create, package, project_id, author)

    async def graph_project(self, graph_id: str) -> str:
        return await asyncio.to_thread(self.store.project, graph_id)

    async def get_graph(self, graph_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(self.store.get, graph_id)

    async def save_graph(
        self, graph_id: str, package: ModelPackage, author: dict[str, str] | None = None
    ) -> dict[str, Any]:
        return await asyncio.to_thread(self.store.save, graph_id, package, author)

    async def delete_graph(self, graph_id: str) -> None:
        await asyncio.to_thread(self.store.delete, graph_id)

    async def revisions(self, graph_id: str) -> list[dict[str, Any]]:
        return await asyncio.to_thread(self.store.revisions, graph_id)

    async def revision(self, graph_id: str, digest: str) -> dict[str, Any]:
        return await asyncio.to_thread(self.store.revision, graph_id, digest)

    def _diff_sync(self, graph_id: str, base: str, head: str) -> dict[str, Any]:
        if head == WORKING_COPY:
            # The saved working copy is always the latest revision (only the layout may differ, which is not diffed).
            head = self.store.get(graph_id)["revision"]
        packages, entries = [], []
        for digest in (base, head):
            packages.append(ModelPackage.model_validate(self.store.revision(graph_id, digest)))
            entry = self.store.revision_entry(graph_id, digest)
            entries.append({k: entry.get(k) for k in ("hash", "number", "created_at", "parent", "author")})
        return {"base": entries[0], "head": entries[1], **diff_packages(packages[0], packages[1])}

    async def diff(self, graph_id: str, base: str, head: str = WORKING_COPY) -> dict[str, Any]:
        """Structural diff between two revisions (``head`` may be the working copy)."""
        return await asyncio.to_thread(self._diff_sync, graph_id, base, head)

    async def runs(
        self, graph_id: str, run_store: RunStore, project_id: str, revision: str | None = None
    ) -> list[dict[str, Any]]:
        """Stored runs of the project whose training step trained this graph (one revision, or all)."""
        await self.graph_project(graph_id)  # an unknown graph is a 404, not an empty list
        snapshots = await run_store.runs_with_step(TRAINING_STEP_TYPE, project_id)
        return graph_runs(snapshots, graph_id, revision)

    async def revision_code(self, graph_id: str, digest: str | None) -> dict[str, Any]:
        if digest:
            data = await self.revision(graph_id, digest)
        else:
            data = (await self.get_graph(graph_id))["package"]
        return await self.generate_code(ModelPackage.model_validate(data))

    async def export_project(
        self, graph_id: str, digest: str | None, overrides: dict[str, Any] | None = None
    ) -> tuple[str, bytes]:
        """A zip of the standalone project (d12 §9) for the working copy or one revision."""
        if digest:
            data = await self.revision(graph_id, digest)
        else:
            data = (await self.get_graph(graph_id))["package"]
        return await asyncio.to_thread(export_project, ModelPackage.model_validate(data), overrides)
