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

The Drive client accepts an OAuth access token and requests the `drive.file`
scope. For local desktop development only, Flet's Google OAuth provider can be
configured in a root `.env` file. Copy `.env.example` to `.env`, enter the
OAuth client ID and secret for a Google Cloud **Web application** OAuth client,
then run `make run`. The app loads `.env` automatically; do not commit it.
Register `http://localhost:8000/oauth_callback` as an authorized redirect URI
for that client. `GOOGLE_OAUTH_REDIRECT_URL` is optional and defaults to that
same URI. On desktop, Google authorization opens in the system browser and
returns to the running Flet app. If startup fails, the app dialog includes the
underlying error details.

OAuth requires Flet's web-server transport. The project's `make run` entry point
starts a browser app on port `8000`; the fixed port is required to match the
registered OAuth redirect URI. Do not remove `--web` or `--port 8000` from the
Make target, or switch the app to the native desktop `FLET_APP` view, whose
local connection does not implement OAuth callbacks.

This Flet OAuth provider requires a client secret and is not a safe Android
release flow. Never embed or package the secret in the Android app. Android
authorization must use Google's native `AuthorizationClient` with a separate
Android OAuth client configured for the package name and signing-certificate
SHA-1. The bridge is implemented as a local Flutter plugin under
`native/rotzer_drive_auth/` and configured in `pyproject.toml`; its Kotlin
authorization behavior still requires a successful Android build and device
validation. Do not substitute an embedded web view, custom URI redirect, or
loopback redirect for Android OAuth. See [Google's Android authorization
guidance](https://developer.android.com/identity/authorization) and [OAuth
client policy](https://developers.google.com/identity/protocols/oauth2/policies).
Tests use a mocked Drive transport and do not require Google credentials.

User measurement defaults are stored as versioned JSON in
`Karta_Rotzera_NPR/settings.json` in Google Drive. New observation forms use
those defaults; if no settings file exists, the app uses built-in defaults
until the user saves preferences.

When there are no saved cycles, the chart preview loads the sample data from the
`assets/cycle_1.json`. Edit that file to change the illustrative chart; it is not
imported into or saved to Google Drive.

## Android builds

The `make build-apk` and `make build-aab` targets delegate to Flet. They require
a valid Flutter SDK and Android build toolchain. The current build packages the
Python application and resolves Flutter dependencies, but stops before
producing an APK because the installed Android SDK is API 34 (Flutter requires
API 36 and BuildTools 28.0.3) and Windows Developer Mode is disabled. Install
the required SDK components with Android SDK Manager, enable Developer Mode in
Windows Settings for plugin symlink support, and rerun the build. Do not disable
TLS certificate checks.

The Flet CLI and web transport are development dependencies. The Android
package uses the core Flet runtime so desktop-only CLI dependencies are not
installed into the Android Python environment.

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
- Add Google-style docstrings to every module, class, function, method, and test
  declaration. Ruff D rules and pydoclint/Flake8 enforce docstring presence;
  for non-private source APIs, pydoclint also requires Google-style parameter
  descriptions with type hints and matching return sections. Keep class
  attributes described in the class summary and document raised exceptions
  where useful; those checks are intentionally not required by the current
  pydoclint policy.
- Use type annotations for new functions and APIs. Strict mypy configuration is
  in `pyproject.toml`.
- Use Loguru (`loguru.logger`) for application logging when needed.
- Run `make static-analysis` before pushing.
- Keep native plugin source under `native/` tracked; generated Gradle and build
  outputs are ignored.
- Update `docs/CHANGELOG.md` under `[Unreleased]` with each project change.
