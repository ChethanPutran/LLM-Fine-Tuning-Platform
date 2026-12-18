"""CoEditing (d21): comment threads on a graph, stored per graph and project, and the honest live-room snapshot."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tests.api.studio_app import studio_app, template

RAVI = {"X-User": "ravi"}
OTHER = {"X-Project-Id": "p_other"}


def _graph(client: TestClient) -> str:
    graph_id: str = client.post("/api/v1/model-graphs", json={"package": template()}).json()["id"]
    return graph_id


def test_threads_replies_mentions_and_resolving(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(studio_app(tmp_path, monkeypatch)) as client:
        graph_id = _graph(client)
        url = f"/api/v1/model-graphs/{graph_id}/comments"
        assert client.get(url).json() == {"threads": [], "open_count": 0, "resolved_count": 0}

        first = client.post(url, json={"node_uid": "head", "text": "Add dropout before the head?"})
        assert first.status_code == 201, first.text
        thread = first.json()
        assert thread["number"] == 1 and thread["node_label"] == "Linear" and thread["pin_color"] == 0
        assert thread["author"]["id"] == "u_asha" and thread["author"]["initials"] == "AS"
        assert thread["resolved"] is False and thread["replies"] == []

        reply = client.post(f"{url}/{thread['id']}/replies", json={"text": "@Asha agreed, adding it"}, headers=RAVI)
        assert reply.status_code == 201
        assert reply.json()["mentions"] == ["u_asha"] and reply.json()["author"]["color"] == 1

        second = client.post(url, json={"node_uid": "fc1", "text": "@asha @nobody wider?"}, headers=RAVI).json()
        assert second["number"] == 2 and second["pin_color"] == 1 and second["mentions"] == ["u_asha"]

        listed = client.get(url).json()
        assert [t["id"] for t in listed["threads"]] == [second["id"], thread["id"]]  # latest activity first
        assert listed["open_count"] == 2 and listed["threads"][1]["replies"][0]["text"] == "@Asha agreed, adding it"

        resolved = client.patch(f"{url}/{thread['id']}", json={"resolved": True}, headers=RAVI).json()
        assert resolved["resolved"] and resolved["resolved_by"]["id"] == "u_ravi" and resolved["resolved_at"]
        assert [t["id"] for t in client.get(url).json()["threads"]] == [second["id"]]
        only_resolved = client.get(url, params={"status": "resolved"}).json()
        assert [t["id"] for t in only_resolved["threads"]] == [thread["id"]] and only_resolved["resolved_count"] == 1
        assert len(client.get(url, params={"status": "all"}).json()["threads"]) == 2
        reopened = client.patch(f"{url}/{thread['id']}", json={"resolved": False}).json()
        assert reopened["resolved"] is False and reopened["resolved_by"] is None


def test_comment_labels_follow_the_working_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(studio_app(tmp_path, monkeypatch)) as client:
        graph_id = _graph(client)
        url = f"/api/v1/model-graphs/{graph_id}/comments"
        client.post(url, json={"node_uid": "head", "text": "check"})
        package = template()
        next(n for n in package["definitions"]["Model"]["nodes"] if n["id"] == "head")["label"] = "Classifier head"
        client.put(f"/api/v1/model-graphs/{graph_id}", json={"package": package})
        assert client.get(url).json()["threads"][0]["node_label"] == "Classifier head"


def test_comments_reject_bad_input_and_stay_in_their_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(studio_app(tmp_path, monkeypatch)) as client:
        graph_id = _graph(client)
        url = f"/api/v1/model-graphs/{graph_id}/comments"
        assert client.post(url, json={"node_uid": "missing", "text": "hi"}).status_code == 422
        assert client.post(url, json={"node_uid": "head", "text": "  "}).status_code == 422
        assert client.post(url, json={"node_uid": "head", "text": "x" * 4001}).status_code == 422
        thread = client.post(url, json={"node_uid": "head", "text": "ok"}).json()
        assert client.post(f"{url}/gc_000000000000/replies", json={"text": "hi"}).status_code == 404
        assert client.patch(f"{url}/gc_000000000000", json={"resolved": True}).status_code == 404
        assert client.get(url, params={"status": "bogus"}).status_code == 422

        assert client.get(url, headers=OTHER).status_code == 404
        assert client.post(url, json={"node_uid": "head", "text": "hi"}, headers=OTHER).status_code == 404
        assert client.post(f"{url}/{thread['id']}/replies", json={"text": "x"}, headers=OTHER).status_code == 404
        assert client.patch(f"{url}/{thread['id']}", json={"resolved": True}, headers=OTHER).status_code == 404
        assert client.get("/api/v1/model-graphs/mg_000000000000/comments").status_code == 404


def test_live_room_shows_only_the_caller(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(studio_app(tmp_path, monkeypatch)) as client:
        graph_id = _graph(client)
        room = client.get(f"/api/v1/model-graphs/{graph_id}/live", headers=RAVI).json()
        assert room["graph_id"] == graph_id and room["revision_number"] == 1
        assert room["recent_changes"] == [] and room["synced"] is True
        [me] = room["participants"]
        assert me["you"] and me["user"]["id"] == "u_ravi" and me["cursor"] is None
        assert client.get(f"/api/v1/model-graphs/{graph_id}/live", headers=OTHER).status_code == 404
