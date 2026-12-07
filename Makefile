.PHONY: help install uv-sync uv-update uv-add uv-add-dev uv-remove uv-remove-dev install-pre-commit run test run-tests run-pytest-cov lint typecheck format static-analysis build-apk build-aab

help:
	@echo "Available targets:"
	@echo "  install    Install project dependencies"
	@echo "  uv-sync    Sync dependencies from the lockfile"
	@echo "  uv-update  Update dependencies and the lockfile"
	@echo "  uv-add     Add a runtime dependency (PACKAGE=name)"
	@echo "  uv-add-dev Add a development dependency (PACKAGE=name)"
	@echo "  uv-remove  Remove a runtime dependency (PACKAGE=name)"
	@echo "  uv-remove-dev Remove a development dependency (PACKAGE=name)"
	@echo "  install-pre-commit Install the pre-commit and pre-push Git hooks"
	@echo "  run        Run the app with Flet"
	@echo "  test       Run the test suite"
	@echo "  run-pytest-cov Run tests with a coverage report"
	@echo "  lint       Run Ruff and pydoclint"
	@echo "  typecheck  Run mypy"
	@echo "  format     Format Python files with Ruff"
	@echo "  static-analysis Run all pre-push checks"
	@echo "  build-apk  Build an APK for direct installation or sideloading"
	@echo "  build-aab  Build an Android App Bundle for Google Play distribution"

install:
	uv sync

uv-sync:
	uv sync

uv-update:
	uv lock --upgrade
	uv sync

uv-add:
	uv add $(PACKAGE)

uv-add-dev:
	uv add --dev $(PACKAGE)

uv-remove:
	uv remove $(PACKAGE)

uv-remove-dev:
	uv remove --dev $(PACKAGE)

install-pre-commit:
	uv run pre-commit install
	uv run pre-commit install --hook-type pre-push

run:
	uv run flet run --web --port 8000 main.py

test:
	uv run pytest

run-tests:
	uv run pytest

run-pytest-cov:
	uv run pytest --cov=rotzercalendar --cov-report=term-missing --cov-fail-under=100

lint:
	uv run ruff check . && uv run flake8 --exclude=.venv,build,dist,.git,.idea,.flet,.mypy_cache,.pytest_cache,.ruff_cache,__pycache__ --allow-init-docstring=True --style=google --arg-type-hints-in-docstring=True --skip-checking-short-docstrings=False --skip-checking-private-functions=False --ignore-private-args=False --check-class-attributes=True --require-return-section-when-returning-nothing=True --skip-checking-raises=False --select=DOC,D100,D101,D102,D103,D104,D105,D107,D419 .

typecheck:
	uv run mypy --check-untyped-defs src

format:
	uv run ruff format .

static-analysis:
	uv run pre-commit run --hook-stage pre-push --all-files

build-apk:
	uv run flet build apk

build-aab:
	uv run flet build aab
