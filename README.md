# RotzerCalendar

A Polish-language cycle observation app built with Flet. The current
implementation includes Google Drive JSON storage, daily observation entry and
historical editing, Drive-backed measurement defaults, cycle charts, cycle
comparison, and PNG/PDF exports saved to Drive. Google Drive is the only
persistent data store; the app does not use a local database or offline write
queue. Settings include a confirmed option to delete app-managed cycle,
preference, and export files from the app's Drive folder; this does not delete
the user's Google account or revoke Google authorization. Android reminders are
not yet available.

The app does not yet calculate or provide Rötzer-method fertility
classifications. Those calculations are gated on review of authoritative
materials and qualified review. Android Google sign-in and release validation
are not yet verified: the native Android authorization bridge is implemented,
but the APK build is blocked on this machine by a TLS certificate verification
failure during JDK download. Do not ship a Google OAuth client secret in an APK.

See [PROJECT_SPEC.md](docs/PROJECT_SPEC.md) for product requirements,
[UI_DESIGN.md](docs/UI_DESIGN.md) for the interface, and
[IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) for implementation status.
[PRIVACY_POLICY.md](docs/PRIVACY_POLICY.md) is a draft only and is not a published
user-facing policy.

## Run locally

Install [uv](https://docs.astral.sh/uv/) and run:

```shell
uv sync
make run
```

The equivalent commands are available through the Makefile. Developer setup,
checks, and dependency management are documented in
[DEVELOPMENT.md](docs/DEVELOPMENT.md).