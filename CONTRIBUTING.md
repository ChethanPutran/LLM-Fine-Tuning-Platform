# Contributing

Thanks for your interest in improving the LLM Fine-Tuning Platform. This guide explains how to set up the project, how to
propose changes, and what a change needs before it can be merged.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report security problems privately, as
described in [SECURITY.md](SECURITY.md), not in public issues.

## Ways to contribute

- **Report a bug:** open an issue using the bug report template. Include the steps to reproduce, what you expected, what
  happened, and the relevant backend log lines.
- **Suggest a feature:** open an issue using the feature request template. For large features, read the design record
  in [`docs/design/`](docs/design/README.md) first and say which design document your idea relates to.
- **Improve the docs:** fixes to `ReadMe.md`, `docs/` and the design documents are welcome.
- **Write code:** pick an issue, comment that you are working on it, then open a pull request.

## Development setup

Requirements:
- Python 3.12 and [uv](https://docs.astral.sh/uv/);
- Node.js 20 or newer;
- Redis (only for the shared-memory mode);
- Docker (for the deployment stage).

```bash
git clone https://github.com/ChethanPutran/LLM-Fine-Tuning-Platform.git
cd LLM-Fine-Tuning-Platform

# Backend
cd backend
uv sync --extra cpu         # CPU PyTorch; use --extra cu for CUDA wheels
cp .env.example .env        # then fill in your own values; never commit .env
cd ..
scripts/start_backend.sh    # http://localhost:8000/docs

# Frontend (second terminal)
cd frontend
npm install
npm run dev                 # http://localhost:3000
```

See [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) for how to use the app, and [`AGENTS.md`](AGENTS.md) for the architecture
map.

## Making a change

1. **Branch** from `main`: `git checkout -b feat/<short-name>` (or `fix/`, `docs/`, `refactor/`, `test/`).
2. **Follow the coding rules** in [`AGENTS.md`](AGENTS.md). They apply to human and AI contributors alike. The most
   important ones:
   - make the smallest change that solves the problem, with no unrelated reformatting;
   - Pydantic models at boundaries, type annotations, and specific exceptions with helpful messages;
   - stage options and defaults come from the backend (config models and `stage_catalog.py`), never hardcoded in the
     frontend;
   - long-running work reports progress and honours pause and stop.
3. **Add tests.** Every behaviour change or bug fix needs a test that fails without it. Tests must not need the network,
   model downloads or a Docker daemon.
4. **Run the checks:**

   ```bash
   cd backend && .venv/bin/python -m pytest tests -q
   backend/.venv/bin/python scripts/lint_ratchet.py ruff          # no new lint findings
   backend/.venv/bin/python scripts/lint_ratchet.py mypy          # no new type errors (about 2 min)
   python3 scripts/eslint_ratchet.py && (cd frontend && npm run build)
   ```

   Older code has known findings, recorded in `scripts/lint_baseline/`. The checks fail only on new ones, so new files
   must be clean. CI runs the same checks (see "Tools and how they are enforced" in `AGENTS.md`).
5. **Update the docs.** Change the matching design document in `docs/design/` when you change architecture or an
   interface, and `docs/USER_GUIDE.md` when you change user-visible behaviour.
6. **Commit** using [Conventional Commits](https://www.conventionalcommits.org), for example
   `feat(preprocessing): add a test split`. The format, types and scopes are in the "Commit messages and pull requests"
   section of [`AGENTS.md`](AGENTS.md). Turn on the local check once per clone:

   ```bash
   git config core.hooksPath .githooks && git config commit.template .gitmessage
   ```

   Stage files explicitly. Don't commit `.env`, datasets, model weights or anything under `var/`. Don't add AI
   attribution lines; the checker rejects them.
7. **Open a pull request** against `main` and fill in every section of the template (Summary, Why, Changes, Testing,
   Issues and follow-ups, Breaking changes and migration, Security impact, Checklist). Write "None" where a section
   doesn't apply; CI rejects missing or empty sections. The PR title must follow the same commit format,
   because PRs are squash-merged with the title as the commit message. Keep each PR to one topic; small PRs are reviewed
   faster.

## Pull request review

A maintainer reviews every PR. Before merging we check that:

- tests and the frontend build pass;
- the change is in the right layer (see "Architecture boundaries" in `AGENTS.md`);
- no secrets, credentials or personal data are included;
- docs and the design record are updated where needed.

Reviewers may ask for changes. Please reply to each comment, or resolve it by pushing a fix.

## Adding a pipeline stage

A new stage touches these places, in order:

1. a config model in `backend/src/backend/core/<stage>/config.py`;
2. the implementation, in `core/lm/` or another core package;
3. a handler in `core/pipeline_engine/handlers/`, registered in `registry.py`;
4. the artifact inputs and outputs in `core/pipeline_engine/artifact_resolver.py`;
5. the UI schema in `core/pipeline_engine/stage_catalog.py`;
6. the start and status API calls in `frontend/src/services/api.jsx` and `frontend/src/constants/pipelineStages.js`;
7. tests in `backend/tests/pipeline_engine/`.

## License

By contributing, you agree that your contributions are licensed under the project's [MIT License](LICENSE).
