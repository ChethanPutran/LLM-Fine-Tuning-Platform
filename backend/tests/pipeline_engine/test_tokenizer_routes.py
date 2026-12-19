"""ISS-0054: /tokenization/encode and /decode load the tokenizers the pipeline trains, and only readable ones."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.engines.ml.modalities.text.tokenizer import train_tokenizer
from backend.core.platform.config import settings


@pytest.fixture
def runtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "var"
    root.mkdir()
    monkeypatch.setattr(settings, "RUNTIME_PATH", root)
    monkeypatch.setattr(settings, "INPUT_PATH_ROOTS", [])
    monkeypatch.setattr(settings, "INPUT_PATH_CHECK", True)
    corpus = root / "corpus.jsonl"
    corpus.write_text(
        "\n".join(json.dumps({"text": f"rivers and lakes number {i} flow to the sea"}) for i in range(200))
    )
    train_tokenizer(str(corpus), root / "models" / "tok", "bpe", vocab_size=300, min_frequency=1)
    return root


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, dict[str, set[str]]]:
    from backend.api.routes import tokenization

    owners: dict[str, set[str]] = {}

    class _Orchestrator:
        async def path_projects(self, path: str) -> set[str]:
            return owners.get(path, set())

    monkeypatch.setattr("backend.dependencies.controller.get_orchestrator", lambda: _Orchestrator())
    monkeypatch.setattr(tokenization, "current_project", lambda request: "default")
    app = FastAPI()
    app.include_router(tokenization.router)
    return TestClient(app), owners


def test_encode_and_decode_round_trip_a_pipeline_tokenizer(runtime: Path, client: tuple[TestClient, Any]) -> None:
    http, _ = client
    path = str(runtime / "models" / "tok")
    encoded = http.post("/tokenization/encode", json={"tokenizer_path": path, "text": "rivers flow to the sea"})
    assert encoded.status_code == 200, encoded.text
    body = encoded.json()
    assert body["tokenizer_type"] == "bpe" and body["num_tokens"] == len(body["tokens"]) > 0
    decoded = http.post("/tokenization/decode", json={"tokenizer_path": path, "token_ids": body["tokens"]})
    assert decoded.status_code == 200, decoded.text
    assert "rivers" in decoded.json()["text"]
    short = http.post(
        "/tokenization/encode", json={"tokenizer_path": path, "text": "rivers flow to the sea", "max_length": 2}
    )
    assert short.json()["num_tokens"] == 2


def test_paths_outside_the_runtime_folder_or_without_a_tokenizer_are_refused(
    runtime: Path, tmp_path: Path, client: tuple[TestClient, Any]
) -> None:
    http, _ = client
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "tokenizer.json").write_text("{}")
    for path in (str(outside), str(runtime), "gpt2"):
        response = http.post("/tokenization/encode", json={"tokenizer_path": path, "text": "x"})
        assert response.status_code == 400, (path, response.text)


def test_another_projects_tokenizer_is_refused(runtime: Path, client: tuple[TestClient, Any]) -> None:
    http, owners = client
    path = str(runtime / "models" / "tok")
    owners[path] = {"vision"}
    response = http.post("/tokenization/decode", json={"tokenizer_path": path, "token_ids": [1, 2]})
    assert response.status_code == 400 and "another project" in response.text
