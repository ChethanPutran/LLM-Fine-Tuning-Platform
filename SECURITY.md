# Security policy

## Supported versions

This project is in early development. Only the latest commit on `main` receives security fixes.

| Version | Supported |
|---|---|
| `main` (latest) | Yes |
| Older commits, branches and tags | No |

## Reporting a vulnerability

**Do not open a public issue for security problems.**

Report them privately through GitHub's private vulnerability reporting: go to the repository's **Security** tab, then
**Report a vulnerability**. This sends a private advisory that only the maintainers can see.

Please include:

- a description of the problem and its impact;
- the steps to reproduce, or a proof of concept;
- the affected component (for example the API route, scraper, deployment stage or frontend) and the commit hash;
- any suggested fix.

What to expect:

- acknowledgement within **5 working days**;
- a first assessment within **10 working days**;
- a fix or mitigation plan agreed with you. We will credit you in the advisory unless you prefer not to be named.

Please give us reasonable time to fix the issue before disclosing it publicly, and do not access or change other people's
data while testing.

## Current security limitations

The platform is meant for local or trusted single-user use today. Be aware of these known limitations before exposing it
to a network:

- **Authentication is opt-in:** the API (`/api/v1`) requires a bearer token only when `API_TOKENS` is set (sha256 hashes
  of tokens created with `python -m backend.core.auth`; the UI asks for the token once). With it empty, as by default,
  anyone who can reach port 8000 can use the API. There are no user accounts or roles yet: every token has full access.
  Do not expose port 8000 to untrusted networks without tokens and TLS in front.
- **Scrapers and internal addresses:** scrapers refuse private, loopback, link-local (cloud metadata) and other
  non-public addresses, redirects included, unless `SCRAPER_ALLOW_PRIVATE_NETWORKS=true`.
- **Pickled models:** optimized (quantized) models are saved with `torch.save` (pickle). Loading a pickle can execute
  code, so only load model files this platform produced. Never load model files from untrusted sources.
- **No sandbox for running code:** pipeline steps run inside the backend process or its workers. There is no sandbox for
  user-supplied code yet (see [`docs/design/d17-security-and-isolation.md`](docs/design/d17-security-and-isolation.md)).
- **Docker access:** the deployment stage talks to the local Docker daemon. Anyone who can call the API can therefore
  start containers.
- **Scraped content:** data collection downloads content from the web. Treat collected data as untrusted input.

These limitations are in scope for reports only when you find a way to exploit them beyond what is described here, or
when the docs claim a protection that does not exist.

## Handling secrets

- Secrets belong in `backend/.env`, which is git-ignored. Never commit it, and never paste its contents into issues, pull
  requests or logs.
- If you accidentally commit a secret, rotate it immediately. Removing it from git history is not enough.
- Use `.env.example` with placeholder values to document new settings.
