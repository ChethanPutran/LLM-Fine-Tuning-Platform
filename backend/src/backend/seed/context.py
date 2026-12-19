"""What every seeding area receives: the demo project and the stores' owner."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DEMO_USER_SUBJECT = "system:demo-data"
DEMO_USER_NAME = "Demo data"
MODEL_NAME = "shapes-classifier"  # the demo model in the registry


@dataclass
class SeedContext:
    """The demo project (created by ``project.create_project``) and the records made so far."""

    project_id: str
    user_id: str
    user_name: str
    dataset: dict[str, Any]
    graph_id: str | None
    pipeline_id: str
    recipe: dict[str, Any] | None = None
    created: dict[str, int] = field(default_factory=dict)

    @property
    def actor(self) -> dict[str, str]:
        """The author recorded on records the stores attribute to a person."""
        return {"user_id": self.user_id, "name": self.user_name}

    def count(self, what: str, n: int = 1) -> None:
        """Record that ``n`` records of ``what`` were made."""
        self.created[what] = self.created.get(what, 0) + n
