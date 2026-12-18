"""The planned empty-states contract (d21 "EmptyStates"): one entry per empty-able screen, buttons the UI can route."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.api.planned.home_build import EmptyStateAction, EmptyStateCopy, ProjectEmptyStates
from backend.main import app


def test_example_covers_each_screen_once_with_one_primary_action_first() -> None:
    states = ProjectEmptyStates.model_validate(ProjectEmptyStates.EXAMPLE)
    areas = [copy.area for copy in states.areas]
    assert areas == ["runs", "datasets", "models", "deployments"]
    for copy in states.areas:
        assert [action.primary for action in copy.actions] == [True, False], copy.area


def test_example_shows_the_design_project_and_command_line_hint() -> None:
    states = ProjectEmptyStates.model_validate(ProjectEmptyStates.EXAMPLE)
    assert (states.project_name, states.project_label) == ("Bird sounds", "new project")
    runs = next(copy for copy in states.areas if copy.area == "runs")
    assert runs.cli_command == "mw run my-pipeline"


def test_action_target_outside_the_known_screens_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EmptyStateAction.model_validate({"label": "Open", "target": "somewhere_else"})


def test_unknown_area_is_rejected() -> None:
    with pytest.raises(ValidationError):
        EmptyStateCopy.model_validate({**EmptyStateCopy.EXAMPLE, "area": "sweeps"})


def test_route_answers_501_until_implemented() -> None:
    response = TestClient(app).get("/api/v1/workspace/empty-states")
    assert response.status_code == 501
    assert response.json()["detail"].startswith("Planned for the EmptyStates screen")
