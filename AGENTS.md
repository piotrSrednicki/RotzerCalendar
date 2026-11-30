# RotzerCalendar agent and developer conventions

- Use Python 3.12 or newer and manage dependencies with `uv`.
- Keep application code under `src/rotzercalendar/`; use `tests/` for pytest
  tests.
- Follow `ruff.toml` for lint and formatting settings. Ruff selects E, W, F, I,
  N, B, A, C4, SIM, PIE, and PL rules. Use type annotations for new functions
  and APIs.
- Use Loguru (`loguru.logger`) for application logging when logging is needed.
- Use `make uv-add PACKAGE=name` and `make uv-add-dev PACKAGE=name` to add
  runtime and development dependencies. The related `uv-remove`,
  `uv-remove-dev`, `uv-sync`, and `uv-update` targets handle removal, syncing,
  and lockfile updates. Commit `uv.lock` changes with dependency changes.
- Keep user-facing app usage in `README.md` and developer setup, checks, and
  dependency workflows in `docs/DEVELOPMENT.md`.
- Install Git hooks with `make install-pre-commit`. Hooks run on both pre-commit
  and pre-push; run `make static-analysis` before pushing. It runs Ruff lint
  and format checks, mypy, pydoclint through Flake8, and pytest.
- Update `docs/CHANGELOG.md` under `[Unreleased]` with each project change.
