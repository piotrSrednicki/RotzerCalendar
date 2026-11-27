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

## Google Drive authentication

The Drive client accepts an OAuth access token from Flet and requests the
`drive.file` scope. For local desktop development, configure
`GOOGLE_OAUTH_CLIENT_ID` and `GOOGLE_OAUTH_CLIENT_SECRET` in the process
environment. `GOOGLE_OAUTH_REDIRECT_URL` is optional and defaults to
`http://localhost:8550/oauth_callback`.

This Flet OAuth provider requires a client secret and is not a safe Android
release flow. Never embed or package the secret in the Android app. Android
authentication and live Drive validation remain blocked until a supported
secret-safe flow is selected and tested. Tests use a mocked Drive transport and
do not require Google credentials.

User measurement defaults are stored as versioned JSON in
`Karta_Rotzera_NPR/settings.json` in Google Drive. New observation forms use
those defaults; if no settings file exists, the app uses built-in defaults
until the user saves preferences.

## Android builds

The `make build-apk` and `make build-aab` targets delegate to Flet. They require
a valid Flutter SDK and Android build toolchain. An APK build has not yet been
validated; in the current environment Flet reports that Flutter is missing or
invalid.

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
