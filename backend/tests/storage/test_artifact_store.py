"""Artifact store (d16 §4, §8 step 3): S3 upload with a commit manifest, cached downloads, step hooks (no network)."""

from __future__ import annotations

import asyncio
import io
import shutil
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError

from backend.common.enums import NodeType
from backend.common.job_models import PreprocessingJob, TrainingJob
from backend.core.engines.runs.models import Pipeline, PipelineEdge, PipelineNode
from backend.core.pipeline.engine.artifact_resolver import resolve_job_inputs
from backend.core.platform.storage import artifact_store, step_artifacts
from backend.core.platform.storage.artifact_store import (
    MANIFEST,
    ArtifactStoreError,
    LocalArtifactStore,
    S3ArtifactStore,
)


class FakeS3:
    """The subset of the boto3 S3 client the store uses, in memory."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}
        self.buckets: set[str] = set()
        self.calls: list[str] = []

    def _missing(self, op: str) -> ClientError:
        return ClientError({"Error": {"Code": "404", "Message": "Not Found"}}, op)

    def head_bucket(self, Bucket: str) -> None:
        if Bucket not in self.buckets:
            raise self._missing("HeadBucket")

    def create_bucket(self, Bucket: str) -> None:
        self.buckets.add(Bucket)

    def upload_file(self, filename: str, bucket: str, key: str) -> None:
        self.calls.append(f"upload {key}")
        self.objects[(bucket, key)] = Path(filename).read_bytes()

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str = "") -> None:
        self.calls.append(f"put {Key}")
        self.objects[(Bucket, Key)] = Body

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        if (Bucket, Key) not in self.objects:
            raise self._missing("GetObject")
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def download_file(self, bucket: str, key: str, filename: str) -> None:
        self.calls.append(f"download {key}")
        if (bucket, key) not in self.objects:
            raise self._missing("GetObject")
        Path(filename).write_bytes(self.objects[(bucket, key)])


@pytest.fixture
def s3(tmp_path: Path) -> tuple[FakeS3, S3ArtifactStore]:
    client = FakeS3()
    return client, S3ArtifactStore(client, "bucket", tmp_path / "cache")


def _model_dir(root: Path) -> Path:
    model = root / "model"
    (model / "sub").mkdir(parents=True)
    (model / "config.json").write_text('{"layers": 2}')
    (model / "sub" / "weights.bin").write_bytes(b"\x00\x01" * 1000)
    return model


def test_folder_round_trip_commits_the_manifest_last_and_caches(s3: Any, tmp_path: Path) -> None:
    client, store = s3
    uri = store.put(_model_dir(tmp_path), "runs/e1/train/model_path")
    assert uri == "s3://bucket/runs/e1/train/model_path"
    assert client.calls[-1] == f"put runs/e1/train/model_path/{MANIFEST}"
    local = store.open_local(uri)
    assert (local / "config.json").read_text() == '{"layers": 2}'
    assert (local / "sub" / "weights.bin").read_bytes() == b"\x00\x01" * 1000
    downloads = sum(c.startswith("download") for c in client.calls)
    assert store.open_local(uri) == local
    assert sum(c.startswith("download") for c in client.calls) == downloads, "second open uses the cache"


def test_a_single_file_comes_back_as_a_file(s3: Any, tmp_path: Path) -> None:
    _, store = s3
    report = tmp_path / "report.json"
    report.write_text("{}")
    local = store.open_local(store.put(report, "runs/e1/eval/report_path"))
    assert local.is_file() and local.name == "report.json" and local.read_text() == "{}"


def test_incomplete_corrupt_and_unsafe_artifacts_are_refused(s3: Any, tmp_path: Path) -> None:
    client, store = s3
    client.buckets.add("bucket")
    client.objects[("bucket", "runs/x/model/a.bin")] = b"data"
    with pytest.raises(ArtifactStoreError, match=r"no MANIFEST\.json"):
        store.open_local("s3://bucket/runs/x/model")

    uri = store.put(_model_dir(tmp_path), "runs/e2/train/model_path")
    client.objects[("bucket", "runs/e2/train/model_path/config.json")] = b"tampered"
    with pytest.raises(ArtifactStoreError, match="checksum"):
        store.open_local(uri)
    assert not any((tmp_path / "cache").glob("*/.complete")), "nothing half-downloaded is kept"

    client.objects[("bucket", f"runs/e3/m/{MANIFEST}")] = b'{"kind": "dir", "files": [{"path": "../../etc/x"}]}'
    with pytest.raises(ArtifactStoreError, match="Unsafe"):
        store.open_local("s3://bucket/runs/e3/m")


def test_hooks_download_missing_inputs_and_upload_outputs(
    s3: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, store = s3
    monkeypatch.setattr(artifact_store, "_STORE", store)
    source = _model_dir(tmp_path / "elsewhere")
    uri = store.put(source, "runs/e1/train/model_path")
    shutil.rmtree(source)  # this worker does not have the upstream folder

    job = TrainingJob()
    job.metadata.update(
        {"execution_id": "e1", "node_id": "evaluate", "input_artifacts": {"config.output_model_path": uri}}
    )
    job.config.output_model_path = str(source)
    out_dir = tmp_path / "evaluation"
    seen: dict[str, str] = {}

    async def handler(j: Any) -> dict[str, Any]:
        seen["input"] = j.config.output_model_path
        out_dir.mkdir()
        (out_dir / "metrics.json").write_text('{"loss": 1.0}')
        return {"output_path": str(out_dir), "endpoint": "http://x"}

    result = asyncio.run(step_artifacts.with_artifacts(handler)(job))
    assert Path(seen["input"]).is_dir() and (Path(seen["input"]) / "config.json").exists()
    assert result["artifacts"] == {"output_path": "s3://bucket/runs/e1/evaluate/output_path"}
    assert (out_dir / "metrics.json").read_text() == (
        store.open_local(result["artifacts"]["output_path"]) / "metrics.json"
    ).read_text()


def test_hooks_do_nothing_with_the_local_store(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(artifact_store, "_STORE", LocalArtifactStore())

    async def handler(j: Any) -> dict[str, Any]:
        return {"output_path": "/somewhere"}

    assert asyncio.run(step_artifacts.with_artifacts(handler)(object())) == {"output_path": "/somewhere"}


def test_resolver_records_the_stored_copy_of_an_upstream_output() -> None:
    prep = PreprocessingJob()
    p = Pipeline(name="wiring")
    p.add_node(PipelineNode(id="collect", name="collect", type=NodeType.DATA_INGESTION, job=None))
    p.add_node(PipelineNode(id="prep", name="prep", type=NodeType.DATA_PROCESSING, job=prep))
    p.add_edge(PipelineEdge(source="collect", target="prep"))
    p.nodes["collect"].metadata["output"] = {
        "output_path": "/var/data/raw.json",
        "artifacts": {"output_path": "s3://bucket/runs/e/collect/output_path"},
    }
    assert resolve_job_inputs(prep, p, "prep") == {"config.input_path": "/var/data/raw.json"}
    assert prep.metadata["input_artifacts"] == {"config.input_path": "s3://bucket/runs/e/collect/output_path"}
