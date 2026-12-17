<!--
PR title: Conventional Commits, e.g. `feat(training): add early stopping` (it becomes the squash commit).
Every section below is required and checked by CI (`scripts/check_pr_body.py`). Write "None" when a section does not
apply. Do not add AI attribution lines.
-->

## Summary

<!-- One or two sentences: what this PR does and the user-visible effect. -->

## Why

<!-- The problem or request behind it. Link the issue: Closes #123. -->

## Changes

<!-- Grouped bullets. Use only the groups that apply. -->
- **Backend:**
- **Frontend:**
- **Docs / design:**
- **Repo / CI:**

## Testing

<!-- Commands you ran with their results, and what you checked by hand (UI flows, Docker deploys). -->

## Issues and follow-ups

<!-- ISS-NNNN rows opened or closed in docs/design/ISSUES.md; TODO.md items added or ticked; known gaps left. -->

## Breaking changes and migration

<!-- API, config, env var, file layout or persisted-state changes and what users must do. "None" if none. -->

## Security impact

<!-- New endpoints, file/network access, user code execution, secrets, Docker. "None" if none. -->

## Checklist

- [ ] Follows `AGENTS.md` (right layer, no hardcoded UI options, no unrelated edits)
- [ ] Tests added or updated; `cd backend && .venv/bin/python -m pytest tests -q` passes
- [ ] Frontend: `npm run lint` shows no new errors and `npm run build` passes (if frontend changed)
- [ ] `docs/design/` (and `ISSUES.md` / `TODO.md`) updated where behaviour or architecture changed
- [ ] No secrets, `.env`, datasets, model weights or `var/` contents committed
