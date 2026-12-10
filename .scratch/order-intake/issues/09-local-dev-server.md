# 09: Local dev server installs with the project

**What to build:** A reviewer who clones the repo and runs `uv sync` can start the API locally with one command from the README, without adding packages by hand.

**Blocked by:** None. Held until every spec ticket has merged, per the frontier rule for non-Must findings.

**Status:** ready-for-agent

Source: /pr-grade on frontier 1 (52259f6..eb9b517), finding at `pyproject.toml:5`. No server is in the lockfile, so `uv run fastapi dev` fails with `ModuleNotFoundError: uvicorn`. Vercel brings its own server, and the tests run through TestClient, so nothing deployed or tested fails today.

- [ ] [Should] `uvicorn` is a dev dependency, and `uv run uvicorn app.main:app` serves `/health` locally after `uv sync`
