# RotzerCalendar Future Implementation Plan

> **Status: Future plans.** This document describes work that has not started.
> Implementation and adding this plan to the repository will happen only after
> the plan is approved.

## Required project-file deliverable

The first approved action is to add this plan itself to the repository root as
`IMPLEMENTATION_PLAN.md`. Update `PROJECT_STRUCTURE.md` to list it and
`CHANGELOG.md` to record it. This deliverable adds planning documentation only;
it does not begin implementation of the app.

## Problem and approach

The repository is currently a small Flet placeholder, while the product
specification describes a Polish-language Android fertility-awareness app with
Google Drive as its only persistent store. Implement the app in vertical slices:
establish typed domain models and deterministic rule calculations, build and
test Drive-only storage and authentication, deliver the light-theme mobile UI,
then complete exports, privacy/compliance documentation, packaging, and release
validation. Keep method-specific classifications and calculation behavior
grounded in reviewed source material documented in `ROTZER_METHOD.md`.

The user-facing AI chatbot is a later phase, not part of the initial usable app.
Prepare reviewed method-reference content for possible future retrieval/input,
but do not generate medical or fertility advice from unverified material.

## Scope decisions and constraints

- Implement the full app requirements in `PROJECT_SPEC.md`, `UI_DESIGN.md`,
  `ROTZER_METHOD.md`, and `PROJECT_STRUCTURE.md`.
- Persist cycle records, observations, and app index data in the user's Google
  Drive only. No local database or offline write queue.
- Require Google sign-in and Drive connectivity to access and save the user's
  data; surface read/write errors without presenting unsaved data as saved.
- Support editable historical cycles and observations.
- Use one sans-serif font, one light Material 3 theme, Polish (`pl-PL`) UI, and
  the documented four-tab navigation.
- Treat the current method document as a requirements reference, not a medical
  authority. Before finalizing algorithmic method guidance, obtain and review
  authoritative supporting method material, resolve conflicts with a qualified
  reviewer, and update the reference with provenance.
- Keep the chatbot and any AI-generated user guidance outside the initial
  release; revisit only after reliable, reviewed source content and safety
  requirements exist.

## Implementation workstreams

1. **Foundation and product contracts**
   - Reconcile the project spec, UI design, method reference, and proposed
     structure; resolve contradictory or incomplete requirements.
   - Define typed cycle, daily observation, temperature disturbance,
     classification, and calculation-result models.
   - Establish validation, serialization versioning, date/time handling, and
     error types suitable for Drive-backed persistence.
   - Replace placeholder tests with model and serialization tests.

2. **Method reference and calculation domain**
   - Collect authoritative supporting Rötzer material; record its origin and
     obtain appropriate expert review before treating it as authoritative.
   - Refine `ROTZER_METHOD.md` with source/provenance notes and resolve any
     discrepancies before implementing rules.
   - Implement deterministic cycle metrics, chart calculations, disturbed
     temperature exclusion, and non-diagnostic rule-assistance results.
   - Add boundary, missing-data, edited-history, and regression tests. Keep
     calculations separate from UI and clearly distinguish calculated values
     from observations.

3. **Google authentication and Drive-only persistence**
   - Select and verify a supported Android/Flet Google OAuth flow with the
     least-required `drive.file` scope, redirect handling, token lifecycle,
     and secure credential handling.
   - Implement Drive folder discovery/creation and a versioned JSON index plus
     per-cycle data files as specified.
   - Implement read, create, update, and export operations with explicit error
     reporting, safe update behavior, and recovery from malformed or missing
     files. Do not silently fall back to a local database.
   - Test using mocked Drive/auth boundaries; document any live OAuth setup
     needed for Android validation.

4. **Application shell and onboarding**
   - Replace the placeholder entry point with the app shell, configured Polish
     locale, single sans-serif font, light Material 3 theme, and four persistent
     navigation destinations.
   - Implement disclaimer acknowledgement, Google sign-in, folder setup or
     restore, loading/error/disconnected states, and navigation gating until
     Drive is ready.
   - Add UI tests for app shell, onboarding states, navigation, and accessibility
     labels.

5. **Observation entry and editable charts**
   - Implement daily entry and editing for all required observation categories,
     including fast temperature controls and optional advanced indicators.
   - Implement current-cycle and full-cycle chart pages, aligned method rows,
     disturbance markers, rule assistance, and selecting any date to edit.
   - Ensure writes reach Drive before showing success; reflect recalculated
     statistics after historical edits.
   - Add tests for UI interactions and Drive-backed create/update workflows.

6. **Cycle history and comparison**
   - Implement chronological cycle list, summaries, completed/current states,
     and direct access to older cycle charts and editing.
   - Implement two/three-cycle selection, supported chart alignments, legends,
     comparison metrics, and clear incomplete-data states.
   - Add UI and domain tests for empty histories, incomplete cycles, and
     historical edits.

7. **Settings, reminders, and exports**
   - Implement Drive/account status, measurement defaults, reminder settings,
     app/method information, and privacy/disclaimer links.
   - Implement PNG/PDF export for an individual cycle and all cycles, saving
     exports to the user's Drive folder and showing progress and failures.
   - Validate Android notification and file/export behavior on target devices.

8. **Privacy, compliance, and release readiness**
   - Prepare a privacy policy consistent with Drive-only storage, OAuth scopes,
     export behavior, and no developer-server storage.
   - Verify current Play Console health-app declarations, target SDK/API
     requirements, and account/testing requirements at release time.
   - Build and smoke-test the Android App Bundle; verify onboarding,
     authentication, Drive CRUD, historical editing, exports, and error states
     on Android.
   - Run `make static-analysis`, resolve relevant failures, and document build,
     OAuth configuration, and release steps in the project docs.

## Key risks and dependencies

- **Method correctness:** Existing method content requires verification against
  authoritative source material; calculation behavior must wait for source
  review and, where possible, qualified review.
- **Android OAuth and Drive API:** Flet/mobile redirect and credential
  requirements may constrain implementation. Confirm the supported flow before
  committing to an auth design.
- **No local persistence:** Drive outages prevent saved-data access and writes;
  UI must communicate this honestly and protect unsaved edits within the active
  interaction only.
- **Android exports/reminders:** Validate platform permissions and lifecycle
  behavior with the selected Flet version and target SDK.
- **No chatbot in initial release:** AI retrieval, prompt policy, privacy,
  evaluation, and safety requirements require a separate scoped plan once
  approved reference content is available.

## Suggested acceptance gates

- Domain/calculation tests pass with reviewed input cases and explicit boundary
  behavior.
- Mocked Drive tests cover folder/index/cycle operations, update failures, and
  malformed data without local-database fallback.
- UI tests demonstrate onboarding, all navigation destinations, adding and
  editing current and older observations, comparisons, and clear unavailable
  data states.
- Android smoke test confirms real sign-in, Drive restore/CRUD, chart editing,
  reminders, and PNG/PDF export.
- Privacy, Play compliance, Android build, and `make static-analysis` checks are
  complete before release.
