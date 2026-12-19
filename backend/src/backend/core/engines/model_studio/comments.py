"""Comment threads on a model graph (the CoEditing screen, d21), kept in ``comments.json`` next to the graph.

A graph belongs to one project, so its comments do too; each record also carries the ``project_id`` it was written in.
Writes are serialised with a lock (read, change, write the whole file): a graph has few threads. Postgres later, with
the graphs (ISS-0004).

Presence colours: each person gets the slot of their first appearance in the graph's threads (author or reply), so a
person keeps one colour in every pin and avatar of the graph.
"""

from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import UTC, datetime
from typing import Any

from backend.core.engines.model_studio.diff import node_label
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.store import ModelGraphStore

COMMENTS_FILE = "comments.json"
MENTION = re.compile(r"@([\w.-]+)")
STATUS_FILTERS = ("open", "resolved", "all")
MAX_TEXT_CHARS = 4000


def check_text(text: str) -> str:
    """Comment and reply text: 1..4000 characters after trimming (ValueError otherwise)."""
    text = text.strip()
    if not text or len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"Write between 1 and {MAX_TEXT_CHARS} characters")
    return text


class CommentNotFoundError(LookupError):
    pass


def initials(name: str) -> str:
    """'Asha Kumar' -> 'AK'; a single name gives its first two letters ('Ravi' -> 'RA')."""
    words = [w for w in re.split(r"\s+", name.strip()) if w]
    if len(words) > 1:
        return (words[0][0] + words[-1][0]).upper()
    return (words[0][:2] if words else "?").upper()


def _now() -> str:
    return datetime.now(UTC).isoformat()


class GraphCommentStore:
    def __init__(self, graphs: ModelGraphStore) -> None:
        self.graphs = graphs
        self._lock = threading.Lock()

    def _read(self, graph_id: str) -> list[dict[str, Any]]:
        file = self.graphs.path(graph_id) / COMMENTS_FILE
        if not file.exists():
            return []
        threads: list[dict[str, Any]] = json.loads(file.read_text())
        return threads

    def _write(self, graph_id: str, threads: list[dict[str, Any]]) -> None:
        file = self.graphs.path(graph_id) / COMMENTS_FILE
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(threads, indent=2))
        tmp.replace(file)

    # ---- reading -----------------------------------------------------------------------------------------------

    def _labels(self, graph_id: str) -> dict[str, str]:
        """Node uid (or id) -> current label, over every definition of the working copy."""
        package = ModelPackage.model_validate(self.graphs.get(graph_id)["package"])
        return {
            node.uid or node.id: node_label(node)
            for definition in package.definitions.values()
            for node in definition.nodes
        }

    @staticmethod
    def _colours(threads: list[dict[str, Any]]) -> dict[str, int]:
        slots: dict[str, int] = {}
        for thread in threads:
            for person in [thread["author"], *(r["author"] for r in thread["replies"])]:
                slots.setdefault(person["id"], len(slots))
        return slots

    @staticmethod
    def _person(person: dict[str, str], slots: dict[str, int]) -> dict[str, Any]:
        return {**person, "kind": "user", "initials": initials(person["name"]), "color": slots.get(person["id"])}

    def _view(self, thread: dict[str, Any], labels: dict[str, str], slots: dict[str, int]) -> dict[str, Any]:
        return {
            "id": thread["id"],
            "number": thread["number"],
            "pin_color": slots.get(thread["author"]["id"]),
            "node_uid": thread["node_uid"],
            "node_label": labels.get(thread["node_uid"], thread["node_label"]),
            "author": self._person(thread["author"], slots),
            "text": thread["text"],
            "mentions": thread["mentions"],
            "created_at": thread["created_at"],
            "resolved": thread["resolved"],
            "resolved_by": thread.get("resolved_by"),
            "resolved_at": thread.get("resolved_at"),
            "replies": [{**r, "author": self._person(r["author"], slots)} for r in thread["replies"]],
        }

    @staticmethod
    def _activity(thread: dict[str, Any]) -> str:
        return str(max([thread["created_at"], *(r["created_at"] for r in thread["replies"])]))

    def threads(self, graph_id: str, status: str = "open") -> dict[str, Any]:
        """Threads matching ``status`` (open, resolved, all), latest activity first, with both counts."""
        threads = self._read(graph_id)
        labels, slots = self._labels(graph_id), self._colours(threads)
        wanted = [t for t in threads if status == "all" or t["resolved"] == (status == "resolved")]
        wanted.sort(key=self._activity, reverse=True)
        resolved = sum(1 for t in threads if t["resolved"])
        return {
            "threads": [self._view(t, labels, slots) for t in wanted],
            "open_count": len(threads) - resolved,
            "resolved_count": resolved,
        }

    def get(self, graph_id: str, comment_id: str) -> dict[str, Any]:
        threads = self._read(graph_id)
        return self._view(self._find(threads, comment_id), self._labels(graph_id), self._colours(threads))

    @staticmethod
    def _find(threads: list[dict[str, Any]], comment_id: str) -> dict[str, Any]:
        for thread in threads:
            if thread["id"] == comment_id:
                found: dict[str, Any] = thread
                return found
        raise CommentNotFoundError(f"Comment '{comment_id}' not found")

    # ---- writing -----------------------------------------------------------------------------------------------

    @staticmethod
    def _mentions(text: str, people: dict[str, str]) -> list[str]:
        """User ids of the known people (name -> id, lower-case names) named with @name in the text."""
        found = [people.get(name.lower()) for name in MENTION.findall(text)]
        return list(dict.fromkeys(f for f in found if f))

    def _people(self, threads: list[dict[str, Any]], members: dict[str, str]) -> dict[str, str]:
        people = dict(members)
        for thread in threads:
            for person in [thread["author"], *(r["author"] for r in thread["replies"])]:
                people.setdefault(person["name"].lower(), person["id"])
        return people

    def add(
        self,
        graph_id: str,
        node_uid: str,
        text: str,
        author: dict[str, str],
        project_id: str,
        members: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Start a thread on a node of the working copy (ValueError when the graph has no such node)."""
        text = check_text(text)
        labels = self._labels(graph_id)
        if node_uid not in labels:
            raise ValueError(f"The graph has no node '{node_uid}'; pin the comment to a node of the working copy")
        with self._lock:
            threads = self._read(graph_id)
            thread: dict[str, Any] = {
                "id": f"gc_{uuid.uuid4().hex[:12]}",
                "number": max((t["number"] for t in threads), default=0) + 1,
                "project_id": project_id,
                "node_uid": node_uid,
                "node_label": labels[node_uid],
                "author": author,
                "text": text,
                "mentions": self._mentions(text, self._people(threads, members or {})),
                "created_at": _now(),
                "resolved": False,
                "resolved_by": None,
                "resolved_at": None,
                "replies": [],
            }
            threads.append(thread)
            self._write(graph_id, threads)
        return self._view(thread, labels, self._colours(threads))

    def reply(
        self,
        graph_id: str,
        comment_id: str,
        text: str,
        author: dict[str, str],
        members: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        text = check_text(text)
        with self._lock:
            threads = self._read(graph_id)
            thread = self._find(threads, comment_id)
            reply = {
                "id": f"cr_{uuid.uuid4().hex[:12]}",
                "author": author,
                "text": text,
                "mentions": self._mentions(text, self._people(threads, members or {})),
                "created_at": _now(),
            }
            thread["replies"].append(reply)
            self._write(graph_id, threads)
        return {**reply, "author": self._person(author, self._colours(threads))}

    def colour_of(self, graph_id: str, user_id: str) -> int:
        """The person's presence slot in this graph (the next free one when they have not commented)."""
        slots = self._colours(self._read(graph_id))
        return slots.get(user_id, len(slots))

    def set_resolved(self, graph_id: str, comment_id: str, resolved: bool, by: dict[str, str]) -> dict[str, Any]:
        with self._lock:
            threads = self._read(graph_id)
            thread = self._find(threads, comment_id)
            if thread["resolved"] != resolved:
                thread["resolved"] = resolved
                thread["resolved_by"] = by if resolved else None
                thread["resolved_at"] = _now() if resolved else None
                self._write(graph_id, threads)
        return self._view(thread, self._labels(graph_id), self._colours(threads))
