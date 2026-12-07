# Changelog

Notable changes to this project are documented here.

## [Unreleased]

- Avoid reopening Android authorization for routine Drive refreshes and load
  cycle/preferences data concurrently during sign-in/recovery.
- Cache rendered cycle and comparison charts and invalidate them after data or
  session changes to reduce UI rebuild and tab-switch latency.
- Use immutable cycle values as chart-cache keys and bound both caches with
  least-recently-used eviction to avoid repeated JSON serialization and
  unbounded image-memory growth.
- Render uncached cycle and comparison charts in worker threads so chart
  generation does not block UI interactions.
- Reuse in-flight chart renders when the same view is rebuilt, avoiding duplicate
  worker jobs during rapid navigation.
- Reuse the logged-in page shell when switching tabs and download indexed cycle
  records concurrently (with a bounded worker pool) to reduce navigation and
  Drive startup latency.
- Reuse parsed chart fonts and sort observations once per PNG render, reducing
  repeated chart-rendering work without changing exported content.
- Reuse chronological observations throughout comparison-chart rendering and
  format only the three PNG annotation rows that are displayed.
- Simplify comparison-chart alignment by tracking per-cycle day offsets directly
  and applying one shared day-mapping helper.
- Reuse one chronological observation ordering across the active-cycle summary,
  detail rows, and recent-entry tiles instead of sorting the history repeatedly.
- Use Flet's on-demand ListView child construction for scrollable screens so
  off-screen history controls are not all laid out eagerly.
- Keep the active chart view focused on the ten most recent editable entries;
  build full detail and edit/delete histories only when opened.
- Centralize Google Drive access-token validation and reject surrounding
  whitespace.
- Add the documented `make test` target, enforce strict pytest marker/config
  validation, and require 100% coverage for `make run-pytest-cov`.
- Remove redundant OAuth environment cleanup from UI tests because the shared
  autouse fixture already isolates each test case.
- Reject nonnumeric and non-finite Google Drive timeout values and isolate OAuth
  environment configuration across tests.
- Replace placeholder coverage with shared pytest fixtures and fixture-backed
  Android and blank-token test setup.
- Validate Google Drive access tokens and HTTP timeout values at the client
  boundary.
- Increase application test coverage to 100% across all source modules.
- Centralize shared application, comparison, Drive-folder, and UI/chart palette
  constants in `rotzercalendar.constants`.
- Enforce Google-style parameter, return, and class-attribute sections through
  pydoclint for all source and test declarations, including private helpers.
- Require pydoclint return sections for functions returning `None` and validate
  raised-exception sections; explicitly check untyped function bodies with mypy.
- Require Google-style parameter/type and return sections for documented public
  source APIs through pydoclint.
- Enforce typed Google-style parameter and return sections for all test
  functions and methods, including private helpers.
- Document native plugin source tracking and generated build-output ignore rules.
- Update AGENTS.md for docstring enforcement, strict pytest/mypy configuration,
  native plugin conventions, and port 8000.
- Require docstrings with Ruff and pydoclint/Flake8 enforcement in pre-commit
  and pre-push checks, including test modules and public test declarations.
- Configure pytest and mypy explicitly, and move the local web/OAuth callback
  from port 8550 to 8000.
- Tighten the HTTP transport return type for strict mypy validation.
- Refine the UI shell, card hierarchy, responsive content framing, and observation
  temperature controls for a more consistent and touch-friendly experience.
- Reject historical observation moves that would overwrite another saved date.
- Narrow Android authorization JNI exception handling to known native, runtime,
  and missing-plugin failures.
- Validate direct observation construction consistently for enum, set, time,
  and optional boolean fields, matching serialized-data validation.
- Wrap the desktop OAuth setup message to satisfy the configured line-length limit.
- Expand tests for model validation and Drive, authorization, workflow, and chart
  export failure paths.
- Clear the selected cycle when a Google OAuth session ends.
- Share initial Google Drive storage setup between desktop and Android sign-in.
- Move project documentation into `docs/` and the illustrative cycle JSON into
  `assets/cycle_1.json`.
- Add confirmation-protected deletion for individual observations and cycles.
- Handle Google OAuth callbacks that complete without an access token.
- Use `assets/cycle_1.json` as the unsigned-in chart preview data.
- Keep Flet CLI and web dependencies out of the Android runtime package to avoid
  installing desktop-only packages on Android.
- Add an explicit confirmation workflow to delete RotzerCalendar-managed cycle,
  preference, and export files from Google Drive without deleting the Google
  account or unrelated files in the app folder.
- Show the Google Drive app folder and the most recent successful Drive
  read/write time for the current app session in Settings.
- Add clickable cycle-day controls below charts to edit saved observations or
  start an entry for a missing day.
- Explain missing temperatures, mucus-peak markers, and incomplete cycle length
  in comparison summaries without hiding selected cycles.
- Show completed cycle lengths, including the average and range of up to the
  six most recent cycles, while excluding ongoing cycles.
- Display recorded daily observation details in horizontally scrollable,
  cycle-day columns without inferring method classifications.
- Add a Polish in-app tutorial explaining cycle setup, Drive-backed observations,
  history, comparisons, exports, and the app's non-diagnostic scope.
- Resolve the chart font independently of the process working directory, fixing
  unavailable cycle graphs when Flet runs from another directory.
- Show a clearly labeled, non-persisted illustrative temperature graph before
  the user has recorded a cycle, so first-run users can preview the chart.
- Start the local app in Flet web-browser mode on the fixed OAuth callback port
  so the callback transport is available; native desktop mode raised
  `NotImplementedError` on login.
- Use Flet's browser OAuth flow and show OAuth startup errors in the app instead
  of hiding them behind a generic prompt.
- Load local desktop OAuth settings from an ignored `.env` file when starting
  with `make run`, and document the setup steps.
- Add an Android Flutter plugin and Python bridge for native Google Drive
  authorization, using only the `drive.file` scope and no packaged client secret.
- Route Android sign-in and token refresh through the native authorization
  plugin; retain Flet OAuth only for local desktop development.
- Show Android-specific Drive authorization instructions during onboarding
  instead of incorrectly asking Android users to configure a desktop OAuth
  client secret.
- Record Android build validation as blocked before compilation because the
  automatic JDK download failed certificate verification; do not bypass TLS.
- Document the Android OAuth decision: replace the secret-requiring Flet Google
  provider with a native AuthorizationClient bridge using an Android-specific
  OAuth client and the Drive file scope.
- Rebuild a missing Google Drive cycle index from intact cycle files and fail
  explicitly if recovery encounters invalid cycle data.
- Add explicit Google Play, privacy-policy, account/data deletion, Android OAuth,
  and target API release tasks to `TODO.md`.
- Record verified Google Play requirements for health-app and Data safety
  declarations, API 36 targeting, applicable personal-account closed testing,
  and public in-app/store privacy-policy links; clarify account/data deletion
  as an unresolved release gate.
- Add an unpublished Polish privacy-policy draft describing Drive storage,
  sensitive observation categories, user deletion controls, and release
  verification requirements; link it from the project documentation.
- Add versioned Drive-backed preferences for default measurement time and site,
  prefill new observations from those settings, and clearly label Android
  reminders as unavailable until native scheduling is implemented.
- Add validation, serialization, Drive round-trip, and UI-default tests for
  measurement preferences.
- Update the UI design, development notes, README, and implementation status to
  reflect Drive-backed measurement preferences and the reminder limitation.
- Add UI construction smoke tests for onboarding, charts, comparisons, and
  historical-edit forms.
- Add regression coverage for multi-cycle PNG/PDF exports and peak-aligned
  comparisons when a cycle has no marked mucus peak.
- Add explicit cycle rollover and historical observation edit workflows.
- Reconcile the project structure, implementation plan, and README with the
  features currently implemented and the outstanding Android OAuth/method-review
  blockers.
- Add Flet onboarding, four-tab navigation, observation editing, history, and
  Drive-backed PNG/PDF chart export workflows.
- Add Google Drive folder, versioned index, cycle JSON, and upload services with
  mocked persistence tests.
- Bundle the OFL-licensed Noto Sans font and use it in the app and chart exports.
- Add Pillow and ReportLab for raster and PDF chart generation.
- Add validated, versioned cycle and daily-observation domain models with
  serialization tests.
- Add IMPLEMENTATION_PLAN.md as a future roadmap for staged app implementation.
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
