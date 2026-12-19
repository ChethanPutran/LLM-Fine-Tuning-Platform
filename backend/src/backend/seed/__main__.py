"""``python -m backend.seed``: fill the runtime folder's stores with the demo project (once)."""

from __future__ import annotations

import asyncio
import json
import sys

from backend.seed.runner import seed_demo


def main() -> int:
    """Seed and print what was made. ``--deploy`` also trains and deploys a model in Docker (slow, needs Docker)."""
    deploy = "--deploy" in sys.argv[1:]
    report = asyncio.run(seed_demo(deploy))
    sys.stdout.write(
        json.dumps(
            {
                "project_id": report.project_id,
                "already_seeded": report.already_seeded,
                "deployment_id": report.deployment_id,
                "created": report.created,
            },
            indent=2,
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
