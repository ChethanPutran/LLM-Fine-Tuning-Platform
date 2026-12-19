"""Dataset uploads, the preprocessing test split and the Hugging Face source (no network)."""

from __future__ import annotations

import io
import json
import random
import zipfile
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.core.engines.datasets.store import DatasetStore
from backend.core.engines.ml.modalities.text.corpus import load_texts
from backend.core.engines.ml.modalities.text.preprocess import PreprocessOptions, preprocess
from backend.core.engines.ml.runtime.records import resolve_split

# ------------------------------------------------------------------------------------------------------------------
# Uploads
# ------------------------------------------------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    from backend.api.routes import datasets as routes
    from backend.controllers.dataset_controller import DatasetController
    from backend.main import app

    monkeypatch.setattr(routes, "_controller", DatasetController(DatasetStore(tmp_path / "uploads", 64 * 1024)))
    return TestClient(app)


def _zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_upload_list_and_delete_a_table(client: TestClient) -> None:
    r = client.post("/api/v1/datasets/upload", files={"file": ("../My Data.csv", b"a,b\n1,2\n3,4\n", "text/csv")})
    assert r.status_code == 201, r.text
    meta = r.json()
    assert meta["kind"] == "table" and meta["name"] == "My_Data.csv" and meta["size_bytes"] == 12
    assert meta["kind_label"] == "Table"
    assert Path(meta["path"]).read_text() == "a,b\n1,2\n3,4\n" and ".." not in meta["path"]
    assert [d["id"] for d in client.get("/api/v1/datasets").json()] == [meta["id"]]
    assert client.delete(f"/api/v1/datasets/{meta['id']}").status_code == 204
    assert client.get("/api/v1/datasets").json() == []
    assert client.delete("/api/v1/datasets/../../etc").status_code in (404, 405)


def test_zip_of_an_image_folder_is_unpacked(client: TestClient) -> None:
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    archive = _zip({"pets/cat/1.png": png, "pets/dog/1.png": png, "__MACOSX/._x": b"junk"})
    meta = client.post("/api/v1/datasets/upload", files={"file": ("pets.zip", archive)}).json()
    assert meta["kind"] == "image_folder" and Path(meta["path"]).name == "pets" and meta["files"] == 2
    assert meta["kind_label"] == "Image folder"
    assert not (Path(meta["path"]).parent / "pets.zip").exists()


def test_list_gives_versions_titles_and_short_kinds(client: TestClient) -> None:
    """Re-uploading a file name makes the next version; a CSV led by a time column is a time series."""

    def up(name: str, data: bytes) -> None:
        assert client.post("/api/v1/datasets/upload", files={"file": (name, data)}).status_code == 201

    up("patient-metadata.csv", b"id,age\n1,52\n")
    up("iop-sensor.csv", b"timestamp,iop\n2026-12-01T10:00:00,17\n")
    up("patient-metadata.csv", b"id,age\n1,52\n2,61\n")
    up("fundus.zip", _zip({"fundus/Mild/1.png": b"x"}))
    rows = client.get("/api/v1/datasets").json()
    assert [(r["title"], r["kind_short_label"], r["version"]) for r in rows] == [
        ("fundus", "Images", "v1"),
        ("patient-metadata", "Table", "v2"),
        ("iop-sensor", "Time series", "v1"),
        ("patient-metadata", "Table", "v1"),
    ]
    assert rows[2]["kind"] == "time_series" and rows[0]["kind_label"] == "Image folder"


def test_dataset_details_list_files_and_preview_text(client: TestClient) -> None:
    table = client.post("/api/v1/datasets/upload", files={"file": ("rows.csv", b"a,b\n1,2\n3,4\n", "text/csv")}).json()
    details = client.get(f"/api/v1/datasets/{table['id']}/details").json()
    assert details["name"] == "rows.csv" and details["exists"] is True
    assert details["preview"]["lines"] == ["a,b", "1,2", "3,4"]
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    images = client.post("/api/v1/datasets/upload", files={"file": ("pets.zip", _zip({"pets/cat/1.png": png}))}).json()
    details = client.get(f"/api/v1/datasets/{images['id']}/details").json()
    assert details["is_dir"] is True and [f["path"] for f in details["files"]] == ["cat/1.png"]
    assert details["preview"] is None
    assert client.get("/api/v1/datasets/nope/details").status_code == 404


@pytest.mark.parametrize(
    ("name", "data", "status", "message"),
    [
        ("big.csv", b"x" * (64 * 1024 + 1), 413, "limit"),
        ("evil.zip", _zip({"../../escape.txt": b"x"}), 400, "outside"),
        ("bomb.zip", _zip({"a.txt": b"0" * (65 * 1024)}), 413, "unpacks"),
        ("tool.exe", b"MZ", 400, "cannot be uploaded"),
        ("empty.csv", b"", 400, "empty"),
        ("broken.zip", b"not a zip", 400, "valid zip"),
    ],
)
def test_rejected_uploads_leave_nothing_behind(
    client: TestClient, tmp_path: Path, name: str, data: bytes, status: int, message: str
) -> None:
    r = client.post("/api/v1/datasets/upload", files={"file": (name, data)})
    assert r.status_code == status and message in r.json()["detail"]
    assert list((tmp_path / "uploads").iterdir()) == []
    assert not (tmp_path / "escape.txt").exists()


def test_preprocessing_upload_streams_through_the_store(client: TestClient, tmp_path: Path) -> None:
    from unittest.mock import AsyncMock, patch

    from backend.controllers.preprocessing_controller import PreprocessingController

    with patch.object(PreprocessingController, "add_job", AsyncMock(return_value={"job_id": "j1"})) as add_job:
        r = client.post(
            "/api/v1/preprocessing/upload",
            files={"file": ("docs.jsonl", b'{"content": "hello"}\n')},
            data={"config": "{}", "auto_execute": "false"},
        )
    assert r.status_code == 200, r.text
    stored = Path(add_job.call_args.kwargs["input_path"])
    assert stored.is_relative_to(tmp_path / "uploads") and stored.read_text() == '{"content": "hello"}\n'
    too_big = client.post(
        "/api/v1/preprocessing/upload", files={"file": ("big.csv", b"x" * 70_000)}, data={"config": "{}"}
    )
    assert too_big.status_code == 413


# ------------------------------------------------------------------------------------------------------------------
# Test split
# ------------------------------------------------------------------------------------------------------------------


def _corpus(path: Path, n: int = 40) -> Path:
    rng = random.Random(0)
    with path.open("w") as f:
        for i in range(n):  # distinct random words, so near-duplicate removal keeps every document
            text = " ".join("".join(rng.choice("abcdefghijklmnop") for _ in range(6)) for _ in range(80))
            f.write(json.dumps({"id": f"d{i}", "content": text, "source": "test"}) + "\n")
    return path


def test_test_split_is_held_out_by_document(tmp_path: Path) -> None:
    out = preprocess(
        str(_corpus(tmp_path / "raw.jsonl")),
        tmp_path / "out",
        PreprocessOptions(validation_split=0.1, test_split=0.2, chunk_size_words=30, extract_entities=False),
    )
    s = out["stats"]
    assert s["test_chunks"] > 0 and s["validation_chunks"] > 0 and Path(out["test_path"]).exists()

    def docs(split: str) -> set[str]:
        return {
            json.loads(line)["doc_id"] for line in Path(tmp_path / "out" / f"{split}.jsonl").read_text().splitlines()
        }

    train, val, test = docs("train"), docs("validation"), docs("test")
    assert len(test) == 8 and len(val) == 4 and not (train & test) and not (val & test) and not (train & val)
    assert resolve_split(tmp_path / "out", "test") is not None
    assert len(load_texts(tmp_path / "out", split="train")) == s["train_chunks"]  # training never sees test


def test_no_test_file_without_a_test_split_and_too_much_held_out_is_refused(tmp_path: Path) -> None:
    out = preprocess(str(_corpus(tmp_path / "raw.jsonl")), tmp_path / "a", PreprocessOptions(extract_entities=False))
    assert "test_path" not in out and not (tmp_path / "a" / "test.jsonl").exists()
    with pytest.raises(ValueError, match=r"below 0\.9"):
        preprocess(
            str(_corpus(tmp_path / "raw.jsonl")),
            tmp_path / "b",
            PreprocessOptions(validation_split=0.5, test_split=0.4, extract_entities=False),
        )


def test_preprocessing_catalog_offers_the_test_split() -> None:
    from backend.core.pipeline.engine.stage_catalog import stage_catalog

    stage = next(s for s in stage_catalog() if s["id"] == "preprocessing")
    field = next(f for f in stage["fields"] if f["key"] == "test_split")
    assert field["default"] == 0.0 and field["max"] == 0.4


# ------------------------------------------------------------------------------------------------------------------
# Hugging Face source
# ------------------------------------------------------------------------------------------------------------------


ROWS = [{"label": i % 2, "text": f"review number {i} " * 10, "lang": "en"} for i in range(250)]


def _fake_hub(calls: list[tuple[str, dict[str, Any]]]):
    async def request(self: Any, url: str, *, params: dict[str, Any] | None = None, **kw: Any) -> tuple[Any, str]:
        params = params or {}
        calls.append((url, params))
        if url.endswith("/api/datasets"):
            return [{"id": "gated/one", "gated": "auto"}, {"id": "acme/reviews"}], url
        if url.endswith("/splits"):
            return {"splits": [{"config": "default", "split": "train"}, {"config": "default", "split": "test"}]}, url
        if url.endswith("/rows"):
            start, n = params["offset"], params["length"]
            page = [{"row_idx": i, "row": ROWS[i]} for i in range(start, min(start + n, len(ROWS)))]
            return {"rows": page, "num_rows_total": len(ROWS)}, url
        raise AssertionError(url)

    return request


@pytest.mark.asyncio
async def test_huggingface_source_imports_rows_by_search(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.core.engines.data_collection.collector import MultiSourceCollector
    from backend.core.engines.data_collection.config import DataCollectionConfig
    from backend.core.engines.data_collection.sources import PoliteHttpClient

    calls: list[tuple[str, dict[str, Any]]] = []
    monkeypatch.setattr(PoliteHttpClient, "request", _fake_hub(calls))
    cfg = DataCollectionConfig(topic="movie reviews", sources=["huggingface"], limit=150, requests_per_second=20)
    result = await MultiSourceCollector(cfg).run()
    docs = result.documents
    assert len(docs) == 150
    assert docs[0].metadata["dataset"] == "acme/reviews" and docs[0].content.startswith("review number 0")
    rows_calls = [p for u, p in calls if u.endswith("/rows")]
    assert [p["offset"] for p in rows_calls] == [0, 100] and all(p["split"] == "train" for p in rows_calls)


@pytest.mark.asyncio
async def test_huggingface_source_reports_a_missing_split(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.core.engines.data_collection.collector import MultiSourceCollector
    from backend.core.engines.data_collection.config import DataCollectionConfig
    from backend.core.engines.data_collection.sources import PoliteHttpClient

    monkeypatch.setattr(PoliteHttpClient, "request", _fake_hub([]))
    cfg = DataCollectionConfig(
        topic="x", sources=["huggingface"], limit=10, hf_dataset="acme/reviews", hf_split="validation"
    )
    result = await MultiSourceCollector(cfg).run()
    assert result.documents == []
    errors = json.dumps([result.snapshot, result.per_source], default=str)
    assert "available: default/train, default/test" in errors


def test_hf_fields_show_only_for_the_hf_source() -> None:
    from backend.core.engines.data_collection.config import DataCollectionConfig
    from backend.core.pipeline.engine.stage_catalog import stage_catalog

    stage = next(s for s in stage_catalog() if s["id"] == "data_collection")
    hf = {f["key"]: f for f in stage["advancedFields"] if f["key"].startswith("hf_")}
    assert set(hf) == {"hf_dataset", "hf_config", "hf_split", "hf_text_field"}
    assert all(f["showWhen"] == {"sources": ["huggingface"]} for f in hf.values())
    assert "huggingface" not in DataCollectionConfig(source="all").resolved_sources()
    assert any(o["value"] == "huggingface" for o in stage["fields"][1]["options"])
