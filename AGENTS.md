# RotzerCalendar agent and developer conventions

- Use Python 3.12 or newer and manage dependencies with `uv`.
- Keep application code under `src/rotzercalendar/`; use `tests/` for pytest
  tests.
- Follow `ruff.toml` for lint and formatting settings. Ruff selects E, W, F, I,
  N, B, A, C4, SIM, PIE, PL, and D rules, including Google-style docstrings.
  Use type annotations for new functions and APIs.
- Add docstrings to every module, class, function, method, nested helper, and
  test declaration. Do not add empty or placeholder docstrings.
- Document parameter names and types, return types, and declared class
  attributes using Google-style sections. Pydoclint enforces this structure for
  every source and test function, method, and class, including private helpers.
  Include a `Returns` section even for `None` returns and document raised
  exception types; pydoclint checks both as well as short docstrings.
  Ruff also enforces docstring presence across the project.
- Use strict mypy configuration from `pyproject.toml` and pytest configuration
  from its `[tool.pytest.ini_options]` section.
- Use Loguru (`loguru.logger`) for application logging when logging is needed.
- Use `make uv-add PACKAGE=name` and `make uv-add-dev PACKAGE=name` to add
  runtime and development dependencies. The related `uv-remove`,
  `uv-remove-dev`, `uv-sync`, and `uv-update` targets handle removal, syncing,
  and lockfile updates. Commit `uv.lock` changes with dependency changes.
- Run `uv lock --check` after dependency or project metadata changes; use
  `uv lock` or `make uv-update` to refresh `uv.lock` when needed.
- Keep user-facing app usage in `README.md` and developer setup, checks, and
  dependency workflows in `docs/DEVELOPMENT.md`.
- Install Git hooks with `make install-pre-commit`. Hooks run on both pre-commit
  and pre-push; run `make static-analysis` before pushing. It runs Ruff lint
  and format checks, strict mypy, pydoclint through Flake8, and pytest.
- Keep native plugin source under `native/` in Git. Ignore only generated native
  build state and outputs, not the plugin source tree itself.
- Run the local OAuth app on port 8000. Keep `make run`,
  `rotzercalendar.run()`, and `GOOGLE_OAUTH_REDIRECT_URL` aligned on that port.
- Update `docs/CHANGELOG.md` under `[Unreleased]` with each project change.
