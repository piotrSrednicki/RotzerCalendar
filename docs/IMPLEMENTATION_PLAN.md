# RotzerCalendar Future Implementation Plan

> **Status: In progress.** The app has validated cycle/observation models,
> Google Drive JSON storage, an initial Flet UI, historical observation editing,
> cycle history/comparison, and PNG/PDF exports. Android OAuth, method
> calculations, reminders, privacy/compliance, and release validation remain
> incomplete.

## Problem and approach

The product specification describes a Polish-language Android
fertility-awareness app with Google Drive as its only persistent store. The
repository now contains the first data, storage, UI, and export slices. Continue
in vertical slices, validating platform-specific behavior and preserving the
Drive-only persistence contract.

Method-specific classifications and calculation behavior must be grounded in
reviewed source material documented in `ROTZER_METHOD.md`. The user-facing AI
chatbot is a later phase, not part of the initial usable app. Prepare reviewed
method-reference content for possible future retrieval/input, but do not
generate medical or fertility advice from unverified material.

## Scope decisions and constraints

- Implement the requirements in `PROJECT_SPEC.md`, `UI_DESIGN.md`,
  `ROTZER_METHOD.md`, and `PROJECT_STRUCTURE.md`.
- Persist cycle records, observations, and app index data in the user's Google
  Drive only. Do not add a local database or offline write queue.
- Require Google sign-in and Drive connectivity to access and save the user's
  data. Surface read/write errors without presenting unsaved data as saved.
- Support editing historical cycles and observations.
- Use one sans-serif font, one light Material 3 theme, Polish (`pl-PL`) UI, and
  the documented four-tab navigation.
- Treat the current method document as a requirements reference, not a medical
  authority. Before finalizing algorithmic method guidance, verify authoritative
  supporting material, resolve conflicts with a qualified reviewer, and update
  the reference with provenance.
- Keep the chatbot and AI-generated user guidance outside the initial release.
  Revisit them only after reliable, reviewed source content and safety
  requirements exist.

## Implementation workstreams

### Current implementation status

| Workstream | Status | Implemented / remaining |
|---|---|---|
| Foundation and product contracts | Partial | Typed, validated cycle, observation, and preference models with versioned JSON; no classification/calculation models yet. |
| Method reference and calculation domain | Blocked | No fertility classifications or Rötzer calculations; authoritative sources and qualified review are needed first. |
| Google authentication and Drive-only persistence | Partial | Mock-tested Drive folder, index recovery from intact cycle files, cycle, preference, and export operations. Android uses a native `AuthorizationClient` Flutter plugin. Python packaging and Flutter dependency resolution now succeed; APK generation remains blocked until Android SDK API 36/BuildTools 28.0.3 and Windows Developer Mode for symlinks are available; device validation remains outstanding. |
| Application shell and onboarding | Partial | Polish Flet shell, light theme, one sans-serif font, four destinations, disclaimer, and platform-specific sign-in guidance (native Drive authorization on Android; local OAuth configuration on desktop); native Android sign-in is wired but not build/device-validated. |
| Observation entry and editable charts | Partial | Daily observation forms, historical upsert, cycle rollover, saved-data charts with selectable cycle-day controls, factual horizontally scrollable daily observation columns, and an explicitly labeled synthetic chart for first-run visualization; method-derived rule assistance remains gated on source review. |
| Cycle history and comparison | Partial | History with current/completed states and recent completed-cycle length average/range, 2–3 cycle selection, day/peak alignment, overlays, and explicit missing-data states; method-derived comparison metrics await source review. |
| Settings, reminders, and exports | Partial | Measurement defaults persist in Drive and prefill entry; PNG/PDF exports are uploaded to Drive; Settings show the Drive folder and actual last successful access in the current session. Android reminders remain unavailable, and device-specific validation is outstanding. |
| Privacy, compliance, and release readiness | Partial | User-controlled deletion of app-owned Drive data is implemented; there is no separate RotzerCalendar account. An unpublished privacy-policy draft and checked Play policy references exist; administrator/legal details, public hosting, confirmation of account-deletion applicability, accurate declarations, Android build/device testing, and release validation remain. |

### 1. Foundation and product contracts

- Reconcile the product specification, UI design, method reference, and
  recommended structure; resolve contradictory or incomplete requirements.
- Define typed cycle, daily-observation, temperature-disturbance,
  classification, and calculation-result models.
- Establish validation, serialization versioning, date/time handling, and
  error types suitable for Drive-backed persistence.
- Replace placeholder tests with model and serialization tests.

### 2. Method reference and calculation domain

- Collect authoritative supporting Rötzer material, record its origin, and
  obtain appropriate expert review before treating it as authoritative.
- Refine `ROTZER_METHOD.md` with source/provenance notes and resolve
  discrepancies before implementing rules.
- Implement deterministic cycle metrics, chart calculations, disturbed
  temperature exclusion, and non-diagnostic rule-assistance results.
- Add boundary, missing-data, edited-history, and regression tests. Keep
  calculations separate from UI and distinguish calculated values from
  observations.

### 3. Google authentication and Drive-only persistence

- Do not use Flet's built-in `GoogleOAuthProvider` for Android: its constructor
  requires a client secret, and an Android APK cannot keep that secret
  confidential. Do not ship a web client secret in app configuration or the
  package.
- A native Android authorization bridge using Google's `AuthorizationClient`
  for the `drive.file` scope is implemented in
  `native/rotzer_drive_auth/`. Configure a separate Android OAuth client with
  the final package name and signing-certificate SHA-1; pass short-lived access
  tokens to the Python Drive client without persisting them in app data or logs.
- Android packaging separates development-only Flet CLI/web integrations from
  the app runtime. Python packaging and Flutter dependency resolution succeed;
  Flutter currently reports missing Android SDK API 36/BuildTools 28.0.3 and
  requires Windows Developer Mode for plugin symlinks before APK generation.
- Preserve the Drive client boundary so that access tokens can be refreshed or
  reacquired through the native bridge before each Drive operation. Surface
  revoked permission, token expiry, and authorization cancellation explicitly.
- Do not implement Google sign-in in an embedded web view, Android custom URI
  redirect flow, or loopback redirect as a workaround; Google documents these
  paths as disallowed or deprecated for Android/mobile use.
- Implement Drive folder discovery/creation and a versioned JSON index plus
  per-cycle data files as specified.
- Implement read, create, update, and export operations with explicit error
  reporting, safe update behavior, and recovery from malformed or missing
  files. Do not silently fall back to a local database.
- Test using mocked Drive/auth boundaries; compile the plugin, document
  package/SHA-1 OAuth setup, and complete live sign-in and Drive validation on
  Android before release.

### 4. Application shell and onboarding

- Replace the placeholder entry point with the app shell, configured Polish
  locale, single sans-serif font, light Material 3 theme, and four persistent
  navigation destinations.
- Implement disclaimer acknowledgement, Google sign-in, folder setup or
  restore, loading/error/disconnected states, and navigation gating until Drive
  is ready.
- Add UI tests for app shell, onboarding states, navigation, and accessibility
  labels.

### 5. Observation entry and editable charts

- Implement daily entry and editing for all required observation categories,
  including fast temperature controls and optional advanced indicators.
- Implement current-cycle and full-cycle chart pages, aligned method rows,
  disturbance markers, rule assistance, and selecting any date to edit.
- Ensure writes reach Drive before showing success; reflect recalculated
  statistics after historical edits.
- Add tests for UI interactions and Drive-backed create/update workflows.

### 6. Cycle history and comparison

- Implement chronological cycle list, summaries, completed/current states, and
  direct access to older cycle charts and editing.
- Implement two/three-cycle selection, supported chart alignments, legends,
  comparison metrics, and clear incomplete-data states.
- Add UI and domain tests for empty histories, incomplete cycles, and
  historical edits.

### 7. Settings, reminders, and exports

- Implement Drive/account status, measurement defaults, reminder settings,
  app/method information, and privacy/disclaimer links.
- Implement PNG/PDF export for an individual cycle and all cycles, saving
  exports to the user's Drive folder and showing progress and failures.
- Validate Android notification and file/export behavior on target devices.

### 8. Privacy, compliance, and release readiness

- Prepare a privacy policy consistent with Drive-only storage, OAuth scopes,
  export behavior, and no developer-server storage.
- Complete the draft in `PRIVACY_POLICY.md` only after verifying the shipped
  OAuth, Flet/Android storage, logging, deletion, and data-disclosure behavior;
  add the administrator's identity and publish a stable HTTPS webpage that is
  publicly accessible worldwide without login. Link it in the app and Play
  Store listing.
- Verify Google Play account and data-deletion requirements against the final
  Google sign-in/account model. The app now lets users delete app-managed Drive
  data, but has no separate RotzerCalendar account; confirm whether any
  additional account-deletion flow is required and do not describe Drive-data
  deletion as Google-account deletion.
- Complete the applicable Health apps declaration (Period Tracking), Data
  safety form, and other App content declarations. Review every bundled SDK and
  the Drive transfer flow before making disclosures.
- Target API level 36 or higher for a new Android submission under the current
  Play deadline. For personal developer accounts created after November 13,
  2023, plan for 12 opted-in closed-test users over 14 continuous days before
  applying for production access. Re-check the official policy and account
  status at release time; current references are recorded in `PROJECT_SPEC.md`.
- Build and smoke-test the Android App Bundle; verify onboarding,
  authentication, Drive CRUD, historical editing, exports, and error states on
  Android.
- Run `make static-analysis`, resolve relevant failures, and document build,
  OAuth configuration, and release steps in project documentation.

## Key risks and dependencies

- **Method correctness:** Existing method content requires verification
  against authoritative source material. Calculation behavior must wait for
  source review and, where possible, qualified review.
- **Android OAuth and Drive API:** The current Flet Google provider requires a
  client secret. Google's Android guidance recommends `AuthorizationClient` for
  Drive authorization and an Android OAuth client. A native bridge is
  implemented but still needs to compile and pass real device testing. APK
  generation currently needs Android SDK API 36/BuildTools 28.0.3 and Windows
  Developer Mode enabled for Flutter plugin symlinks; do not bypass TLS checks
  when installing toolchain components.
- **No local persistence:** Drive outages prevent saved-data access and writes.
  The UI must communicate this honestly and protect unsaved edits within the
  active interaction only.
- **Android exports/reminders:** Validate platform permissions and lifecycle
  behavior with the selected Flet version and target SDK.
- **Chatbot deferred:** AI retrieval, prompt policy, privacy, evaluation, and
  safety requirements require a separate scoped plan once approved reference
  content is available.

## Suggested acceptance gates

- Domain/calculation tests pass with reviewed input cases and explicit boundary
  behavior.
- Mocked Drive tests cover folder/index/cycle operations, update failures, and
  malformed data without local-database fallback.
- Android authorization uses the native Google authorization API and a
  platform-specific client; no client secret is packaged, and access-token
  refresh/revocation/cancellation behavior is exercised on device.
- UI tests demonstrate onboarding, all navigation destinations, adding and
  editing current and older observations, comparisons, and clear unavailable
  data states.
- Android smoke testing confirms real sign-in, Drive restore/CRUD, chart
  editing, reminders, and PNG/PDF export.
- The published privacy policy is linked in the app and listing; deletion
  behavior and Play declarations accurately reflect the shipped app.
- The required target API, Play testing gate (when applicable), Android build,
  and `make static-analysis` checks are complete before release.
