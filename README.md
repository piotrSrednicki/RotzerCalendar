# RotzerCalendar

A minimal Flet application.

## Run locally

Install [uv](https://docs.astral.sh/uv/) and run:

```shell
uv sync
uv run flet run main.py
```

The equivalent commands are available through the Makefile.

# Development

See [DEVELOPMENT.md](DEVELOPMENT.md) for developer setup, checks, and dependency
management.

Install the project's development tools and Git hooks:

```shell
uv sync
make install-pre-commit
```

This installs the regular pre-commit hook and the pre-push hook. The pre-push
hook runs Ruff linting and formatting checks, mypy, pydoclint through Flake8,
and pytest. Run the same pre-push checks manually at any time with:

```shell
make static-analysis
```

Individual checks are available as `make lint`, `make typecheck`, and
`make test`; `make format` applies Ruff formatting.

Run tests with coverage using `make run-pytest-cov`. Manage dependencies
through Make targets; pass a package name with `PACKAGE`, for example:

```shell
make uv-add PACKAGE=loguru
make uv-add-dev PACKAGE=pytest-cov
make uv-remove PACKAGE=loguru
make uv-remove-dev PACKAGE=pytest-cov
make uv-sync
make uv-update
```

`uv-add` and `uv-remove` manage runtime dependencies, while their `-dev`
variants manage development dependencies. `uv-sync` installs the locked
environment; `uv-update` upgrades the lockfile and syncs the environment.