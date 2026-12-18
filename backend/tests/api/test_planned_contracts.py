"""The planned API contracts (docs/design/d21): examples are valid, routes answer 501, and none is hidden by a real route."""

import re

import pytest
from fastapi.testclient import TestClient

from backend.api.planned import admin, common, data_train, home_build, ship, studio
from backend.api.planned.base import PLANNED, Contract
from backend.main import app

MODULES = [admin, common, data_train, home_build, ship, studio]
MODELS = [
    obj
    for module in MODULES
    for obj in vars(module).values()
    if isinstance(obj, type) and issubclass(obj, Contract) and obj.__module__ == module.__name__
]


def _concrete(path: str) -> str:
    return re.sub(r"{\w+}", "x1", path)


@pytest.mark.parametrize("model", [m for m in MODELS if m.EXAMPLE], ids=lambda m: m.__name__)
def test_example_validates(model: type[Contract]) -> None:
    model.model_validate(model.EXAMPLE)


def test_every_model_with_an_example_is_documented_with_it() -> None:
    schemas = app.openapi()["components"]["schemas"]
    for model in MODELS:
        if model.EXAMPLE and model.__name__ in schemas:
            assert schemas[model.__name__].get("examples"), model.__name__


def test_every_planned_route_is_reached_and_answers_501() -> None:
    """A real route that matches the same request first would hide the planned one: then this gets its answer."""
    assert PLANNED
    client = TestClient(app)
    for endpoint in PLANNED:
        body = None
        if endpoint.request is not None:
            body = endpoint.request.EXAMPLE if issubclass(endpoint.request, Contract) else {}
        response = client.request(endpoint.method, "/api/v1" + _concrete(endpoint.path), json=body)
        if response.status_code == 422 and not (endpoint.request and endpoint.request.EXAMPLE):
            continue  # no example body to send; the route was reached (a real route would not know this body)
        assert response.status_code == 501, (endpoint.method, endpoint.path, response.text)
        assert endpoint.screen in response.json()["detail"]
