# Changelog

Notable changes to this project are documented here.

## [Unreleased]

- Add Loguru as a runtime dependency for application logging.
- Add mypy, Ruff, pydoclint with its Flake8 plugin, pytest, and pre-commit as
  development tools.
- Add pre-push static-analysis hooks and matching Makefile targets.
- Add a placeholder pytest test and document development setup.
- Normalize the entry-point import spacing to satisfy Ruff.
- Add `make run-pytest-cov` and pytest-cov for test coverage reports.
- Add Make targets for syncing, updating, adding, and removing uv dependencies.
- Move developer setup and workflow documentation from README.md to DEVELOPMENT.md.
- Move Ruff configuration into `ruff.toml`.
- Expand Ruff's selected rules to include E, W, F, I, N, B, A, C4, SIM, PIE,
  and PL.
- Rename dependency-management Make targets to use the `uv-` prefix.
- Update AGENTS.md to match current lint rules, dependency targets, and
  documentation conventions.
