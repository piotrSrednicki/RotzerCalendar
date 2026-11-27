# Changelog

Notable changes to this project are documented here.

## [Unreleased]

- Move method-specific Rötzer terminology, observations, and calculation
  conventions to ROTZER_METHOD.md and link it from the project specification.
- Move the recommended project structure to PROJECT_STRUCTURE.md and link it
  from PROJECT_SPEC.md.
- Rename SRS.md to PROJECT_SPEC.md.
- Update SRS to allow editing historical cycles and observations, use only a
  light theme, and include all tracked repository files in the recommended
  project structure.
- Restore descriptions for each file and directory in the recommended project
  structure.
- Make the recommended test directories mirror the application models,
  services, and UI structure.
- Add shared UI and UX requirements to the project specification.
- Add detailed page-by-page interface and interaction specifications in
  UI_DESIGN.md and link them from the SRS.
- Move chart presentation and interaction requirements from PROJECT_SPEC.md to
  UI_DESIGN.md.
- Move cycle history and comparison screen presentation details to UI_DESIGN.md,
  retaining their functional requirements in PROJECT_SPEC.md.
- Move the complete chart/rule-assistance and cycle-history/comparison
  requirements sections from PROJECT_SPEC.md into UI_DESIGN.md.
- Centralize method-specific observation fields and definitions in
  ROTZER_METHOD.md, referencing it from product and UI requirements.
- Move remaining method-specific chart, cycle metric, observation, and
  comparison details to ROTZER_METHOD.md, referencing it from UI_DESIGN.md.
- Update SRS project structure to include the single sans-serif font file.
- Update SRS to require Google Drive as the only persistent data store and remove
  local database and offline-operation requirements.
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
