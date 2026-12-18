"""Shared pieces of the planned API: the 501 route helper, paging, and the example-carrying model base."""

from __future__ import annotations

import inspect
import re
from typing import Any, ClassVar

from fastapi import APIRouter, Body, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict

PLANNED_TAG = "planned"


class Contract(BaseModel):
    """A planned model. ``EXAMPLE`` is a realistic instance: it is validated by the tests, shown in /docs, and is what
    the frontend mocks with until the endpoint is implemented."""

    EXAMPLE: ClassVar[dict[str, Any]] = {}

    model_config = ConfigDict(extra="forbid")

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if cls.EXAMPLE:
            cls.model_config = ConfigDict(**{**cls.model_config, "json_schema_extra": {"examples": [cls.EXAMPLE]}})


class Page[T](BaseModel):
    """One page of a long list: pass ``next_cursor`` back as ``cursor`` for the next one; null means the last page."""

    items: list[T]
    next_cursor: str | None = None


class PlannedEndpoint(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    method: str
    path: str
    screen: str
    summary: str
    request: type[BaseModel] | None = None
    response: Any = None
    example: Any = None
    examples: dict[str, Any] | None = None


PLANNED: list[PlannedEndpoint] = []


_PATH_PARAM = re.compile(r"{(\w+)}")


class _NotImplemented:
    """A planned endpoint: declares the path parameters, query parameters and body (so FastAPI documents and validates
    them) and answers 501."""

    __signature__: inspect.Signature

    def __init__(self, screen: str, path: str, request: type[BaseModel] | None, query: dict[str, str] | None) -> None:
        self.screen = screen
        params = [
            inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY, annotation=str, default=Path(...))
            for name in _PATH_PARAM.findall(path)
        ]
        params += [
            inspect.Parameter(
                name, inspect.Parameter.KEYWORD_ONLY, annotation=str | None, default=Query(None, description=doc)
            )
            for name, doc in (query or {}).items()
        ]
        if request is not None:
            params.append(
                inspect.Parameter("body", inspect.Parameter.KEYWORD_ONLY, annotation=request, default=Body(...))
            )
        self.__signature__ = inspect.Signature(params)

    async def __call__(self, **_: Any) -> None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"Planned for the {self.screen} screen; the contract is in /docs (tag 'planned'), not implemented yet",
        )


def planned(
    router: APIRouter,
    method: str,
    path: str,
    *,
    screen: str,
    summary: str,
    response: Any = None,
    request: type[BaseModel] | None = None,
    status_code: int = 200,
    query: dict[str, str] | None = None,
    example: Any = None,
    examples: dict[str, Any] | None = None,
) -> None:
    """Declare a planned endpoint: documented with its models, answering 501 until implemented.

    ``example`` is a whole response (a list of several items, say) published as the operation's example; without it
    the preview builds the response from the models' own examples (one item per list).

    ``examples`` are whole responses keyed by a value of the path's last parameter (``{"ds_8f21": ...}``): one
    resource's example for a screen that shows that resource, while ``example`` (or the models' examples) stays the
    answer for any other value. They are published as named OpenAPI examples, with ``x-examples-param`` naming the
    parameter.
    """
    responses: dict[int | str, dict[str, Any]] = {501: {"description": "Not implemented yet"}}
    content: dict[str, Any] = {}
    if example is not None:
        content["example"] = example
    extra: dict[str, Any] | None = None
    if examples:
        names = _PATH_PARAM.findall(path)
        if not names:
            raise ValueError(f"{method} {path}: examples keyed by a path parameter need one in the path")
        content["examples"] = {
            key: {"summary": f"{names[-1]} = {key}", "value": value} for key, value in examples.items()
        }
        extra = {"x-examples-param": names[-1]}
    if content:
        responses[status_code] = {"content": {"application/json": content}}
    router.add_api_route(
        path,
        _NotImplemented(screen, path, request, query),
        methods=[method],
        summary=f"[planned] {summary}",
        response_model=response,
        status_code=status_code,
        tags=[PLANNED_TAG, f"screen: {screen}"],
        responses=responses,
        openapi_extra=extra,
    )
    PLANNED.append(
        PlannedEndpoint(
            method=method,
            path=path,
            screen=screen,
            summary=summary,
            request=request,
            response=response,
            example=example,
            examples=examples,
        )
    )
