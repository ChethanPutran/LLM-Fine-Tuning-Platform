"""The Artifacts tab: outputs grouped by category, their files and preview, and downloads, inside one project."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.pipeline.engine import artifact_files
from backend.core.pipeline.engine.run_store import RunStore


def _outputs(root: Path) -> dict[str, Path]:
    data = root / "data" / "processed" / "1"
    data.mkdir(parents=True)
    (data / "train.jsonl").write_text("\n".join(json.dumps({"text": f"doc {i}"}) for i in range(20)))
    model = root / "models" / "training" / "1"
    model.mkdir(parents=True)
    (model / "config.json").write_text('{"n_layer": 2}')
    (model / "model.safetensors").write_bytes(b"\0" * 2048)
    return {"data": data, "model": model}


def _run(execution_id: str, paths: dict[str, Path], project_id: str) -> dict[str, Any]:
    return {
        "execution_id": execution_id,
        "pipeline_name": f"pipe-{execution_id}",
        "status": "completed",
        "started_at": "2026-12-18T10:00:00+00:00",
        "project_id": project_id,
        "steps": [
            {
                "node_id": "prep",
                "name": "Prep",
                "type": "data_processing",
                "status": "completed",
                "outputs": {"output_path": str(paths["data"])},
            },
            {
                "node_id": "tok",
                "name": "Tok",
                "type": "tokenization",
                "status": "completed",
                "outputs": {"output_path": "/var/tok"},
            },
            {
                "node_id": "train",
                "name": "Train",
                "type": "model_training",
                "status": "completed",
                "outputs": {"model_path": str(paths["model"]), "checkpoint": str(paths["model"] / "ckpt")},
                "artifacts": {"model_path": "s3://bucket/runs/a/train/model_path"},
            },
            {
                "node_id": "deploy",
                "name": "Deploy",
                "type": "model_deployment",
                "status": "completed",
                "outputs": {"endpoint": "http://localhost:9000"},
            },
        ],
    }


@pytest.mark.asyncio
async def test_artifacts_carry_a_category_and_location_and_resolve_only_in_their_project(tmp_path: Path) -> None:
    paths = _outputs(tmp_path)
    store = RunStore(f"sqlite+aiosqlite:///{tmp_path / 'runs.db'}")
    await store.start()
    await store.save(_run("a", paths, "vision"))
    rows = await store.artifacts(project_id="vision")
    found = {(r["category"], r["location"]) for r in rows}
    assert {r["category"]: r["category_label"] for r in rows}["model"] == "Models"
    assert {
        ("data", "local"),
        ("tokenizer", "local"),
        ("model", "local"),
        ("model", "s3"),
        ("endpoint", "url"),
    } <= found
    assert await store.artifact_uri(str(paths["data"]), "vision") == str(paths["data"])
    assert await store.artifact_uri(str(paths["data"]), "default") is None
    assert await store.artifact_uri(str(tmp_path), "vision") is None  # a folder above an output is not an output
    await store.close()


def test_describe_lists_files_and_previews_the_first_records(tmp_path: Path) -> None:
    paths = _outputs(tmp_path)
    data = artifact_files.describe(str(paths["data"]))
    assert data["exists"] and data["is_dir"] and data["file_count"] == 1
    assert data["preview"]["file"] == "train.jsonl" and len(data["preview"]["lines"]) == artifact_files.PREVIEW_LINES
    assert data["preview"]["truncated"] is True
    model = artifact_files.describe(str(paths["model"]))
    assert model["size_bytes"] > 2048 and model["preview"]["file"] == "config.json"
    assert artifact_files.describe(str(tmp_path / "gone"))["exists"] is False


def test_zip_contains_the_folder_and_refuses_oversized_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _outputs(tmp_path)
    archive = artifact_files.zip_artifact(str(paths["model"]))
    try:
        assert sorted(zipfile.ZipFile(archive).namelist()) == ["1/config.json", "1/model.safetensors"]
    finally:
        archive.unlink()
    monkeypatch.setattr(artifact_files, "MAX_DOWNLOAD_BYTES", 100)
    with pytest.raises(artifact_files.ArtifactTooLarge):
        artifact_files.zip_artifact(str(paths["model"]))


def test_routes_serve_only_the_current_projects_local_outputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.api.routes import pipeline as routes
    from backend.core.platform.config import settings
    from backend.dependencies.controller import get_pipeline_controller

    monkeypatch.setattr(settings, "RUNTIME_PATH", str(tmp_path))
    monkeypatch.setattr(settings, "INPUT_PATH_ROOTS", [])
    paths = _outputs(tmp_path)
    recorded = {
        ("vision", str(paths["data"])),
        ("vision", str(paths["model"])),
        ("vision", "http://localhost:9000"),
        ("vision", "/etc"),  # a stored path outside the runtime folder is never served
    }

    class _Orchestrator:
        async def artifact_uri(self, uri: str, project_id: str | None) -> str | None:
            return uri if (project_id, uri) in recorded else None

    class _Controller:
        orchestrator = _Orchestrator()

    project = {"id": "vision"}
    monkeypatch.setattr(routes, "current_project", lambda request: project["id"])
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_pipeline_controller] = lambda: _Controller()
    client = TestClient(app)

    details = client.get("/pipelines/artifacts/details", params={"uri": str(paths["data"])})
    assert details.status_code == 200 and details.json()["preview"]["file"] == "train.jsonl"
    download = client.get("/pipelines/artifacts/download", params={"uri": str(paths["model"])})
    assert download.status_code == 200 and download.headers["content-type"] == "application/zip"
    assert "1/config.json" in zipfile.ZipFile(io.BytesIO(download.content)).namelist()
    file_download = client.get("/pipelines/artifacts/download", params={"uri": str(paths["data"])})
    assert file_download.status_code == 200
    for uri in ("/etc/passwd", str(tmp_path), "http://localhost:9000", "/etc"):  # not recorded, not local, or outside
        assert client.get("/pipelines/artifacts/download", params={"uri": uri}).status_code == 404
    project["id"] = "default"
    assert client.get("/pipelines/artifacts/details", params={"uri": str(paths["data"])}).status_code == 404
