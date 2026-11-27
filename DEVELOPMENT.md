# Development

## Setup

Install [uv](https://docs.astral.sh/uv/) and sync the project environment,
including development tools:

```shell
uv sync
```

Install the Git hooks:

```shell
make install-pre-commit
```

This installs hooks for both regular commits and pushes. The configured
pre-push checks are Ruff linting and formatting checks, mypy, pydoclint through
Flake8, and pytest.

## Checks

Run all pre-push checks manually:

```shell
make static-analysis
```

Individual commands are available:

```shell
make lint
make typecheck
make test
make run-pytest-cov
make format
```

`make format` applies Ruff formatting; the other checks do not modify source
files.

## Dependency management

Use the Make targets to manage dependencies with uv. Set `PACKAGE` to the
dependency name for add and remove commands:

```shell
make uv-add PACKAGE=loguru
make uv-add-dev PACKAGE=pytest-cov
make uv-remove PACKAGE=loguru
make uv-remove-dev PACKAGE=pytest-cov
make uv-sync
make uv-update
```

The `-dev` targets manage development dependencies. `uv-sync` installs the
locked environment, while `uv-update` upgrades the lockfile and syncs the
environment.

## Project conventions

- Use Python 3.12 or newer and manage dependencies with `uv`.
- Keep application code under `src/rotzercalendar/` and pytest tests under
  `tests/`.
- Use type annotations for new functions and APIs.
- Use Loguru (`loguru.logger`) for application logging when needed.
- Run `make static-analysis` before pushing.
- Update `CHANGELOG.md` under `[Unreleased]` with each project change.
