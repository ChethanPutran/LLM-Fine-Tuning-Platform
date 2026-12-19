"""Request and response models of the sdk routes (contracts from docs/design/d21)."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract


class SdkClient(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "rest",
        "label": "REST",
        "package": None,
        "version": None,
        "install": None,
        "snippets": [
            {
                "title": "List runs",
                "language": "shell",
                "code": 'curl -H "Authorization: Bearer $MW_TOKEN" -H "X-Project-Id: p_1a2b3c4d5e6f" http://localhost:8000/api/v1/pipelines/executions',
            }
        ],
    }
    id: Literal["python", "cli", "rest"]
    label: str
    package: str | None = Field(None)
    version: str | None = Field(None, description="None if not published/installed")
    install: str | None = Field(None, description="install command or note")
    snippets: list[SdkSnippet]


class SdkInfo(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_id": "vision-experiments",
        "project_name": "Vision experiments",
        "base_url": "http://localhost:8000/api/v1",
        "openapi_url": "http://localhost:8000/openapi.json",
        "docs_url": "http://localhost:8000/docs",
        "token_env_var": "NF_TOKEN",
        "clients": [
            {
                "id": "python",
                "label": "Python SDK",
                "package": "modelwright-sdk",
                "version": "0.4.1",
                "install": "pip install modelwright-sdk",
                "snippets": [
                    {
                        "title": "Install and log in",
                        "language": "python",
                        "code": 'pip install modelwright-sdk\n\nimport os\nimport modelwright as mw\nmw.login(token=os.environ["NF_TOKEN"],\n         url="http://localhost:8000")',
                    },
                    {
                        "title": "Open the project and run a pipeline",
                        "language": "python",
                        "code": 'project = mw.Project("vision-experiments")\nrun = project.pipelines["retina-finetune"].run(\n    overrides={"training.epochs": 20},\n)\nprint(run.id, run.status)',
                    },
                    {
                        "title": "Stream metrics while it trains",
                        "language": "python",
                        "code": 'for event in run.stream():\n    if event.kind == "metric":\n        print(event.step, event.values["val_acc"])\nrun.wait()',
                    },
                    {
                        "title": "Pull the trained model",
                        "language": "python",
                        "code": 'model = project.models["retina-classifier"].latest()\nmodel.download("./models/retina-v3")\nprint(model.metrics["accuracy"])  # 0.903',
                    },
                ],
            },
            {
                "id": "cli",
                "label": "CLI",
                "package": "mw",
                "version": "0.4.1",
                "install": "installed with the SDK",
                "snippets": [
                    {
                        "title": "Same steps from the CLI",
                        "language": "shell",
                        "code": "mw login --url http://localhost:8000          # reads NF_TOKEN\nmw run retina-finetune --project vision-experiments --set training.epochs=20\nmw logs -f run-12                              # follow the logs\nmw models pull retina-classifier@latest -o ./models/retina-v3",
                    },
                ],
            },
            SdkClient.EXAMPLE,
        ],
    }
    project_id: str
    project_name: str
    base_url: str
    openapi_url: str
    docs_url: str | None = Field(None, description="None when interactive docs are off")
    token_env_var: str = Field(description="env var the SDK reads the token from")
    clients: list[SdkClient] = Field(description="the tabs")


class SdkSnippet(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "title": "Stream metrics while it trains",
        "language": "python",
        "code": 'for event in run.stream():\n    if event.kind == "metric":\n        print(event.step, event.values["val_acc"])\nrun.wait()',
    }
    title: str
    language: Literal["python", "shell", "http"]
    code: str
