# Software Requirements Specification

## Fertility Awareness Tracker

**Status:** Product requirements  
**Primary language:** Polish (`pl-PL`)  
**Target platform:** Android  
**Primary audience:** People recording fertility-awareness observations

## 1. Product overview and architecture goals

The application is a Polish-language, Google Drive-based fertility-awareness
logbook.

The method-specific terminology, observation fields and classifications, chart
conventions, and calculation rules are defined in
[ROTZER_METHOD.md](ROTZER_METHOD.md).

### Technology

- Python 3.12 or newer
- Flet; keep the Android runtime on the core package and use the CLI/web
  integrations as development tools
- Android App Bundle built with `flet build aab`

### Storage and synchronization

- **Required storage:** The user's Google Drive is the app's persistent data store and source of truth. Google sign-in and Drive access are required to use the app and its saved data.
- **No local database:** The app must not require SQLite or another local database. A local database is not needed for installation, operation, or data persistence.
- **Connectivity:** Reading and saving data requires an internet connection and access to Google Drive; offline entry, including in airplane mode, is not required.
- **Cloud storage:** Store data in a dedicated folder in the user's Google Drive: `/Karta_Rotzera_NPR/`.
- **File format:** Prefer one JSON file per cycle (for example, `cykl_001_2026-03.json`) and a lightweight `index.json` summary. This limits writes during daily edits, supports loading and comparing individual cycles, and helps protect historical data from corruption.

## 2. Functional requirements

### 2.1 Cycle management (Cykle)

- Automatically number cycles (Cykl #1, Cykl #2, ...).
- Track each cycle's start date, end date, total length, and notes. Method-based
  cycle metrics are defined in [ROTZER_METHOD.md](ROTZER_METHOD.md).

### 2.2 Daily observation entry (Codzienna Obserwacja)

Users must be able to create and edit observations associated with any cycle date. See [UI_DESIGN.md](UI_DESIGN.md) for entry and editing interactions.

Support the daily observation fields and method-specific categories defined in
[ROTZER_METHOD.md](ROTZER_METHOD.md).
Temperature input must allow values from 35.50 °C to 40.00 °C, to two decimal
places.

## 3. Google Drive integration and onboarding

### OAuth and access

- Use the `https://www.googleapis.com/auth/drive.file` scope instead of full Drive access.
- The intended user-facing permission description is that the app can view and manage files it creates.
- The Android app must use a supported native Google authorization flow and
  Android OAuth client; it must not bundle a client secret or use an embedded
  web-view OAuth workaround. The current Flet `GoogleOAuthProvider` requires a
  client secret and is not an approved Android implementation. See
  [Google's Android authorization guidance](https://developer.android.com/identity/authorization)
  and [OAuth client policy](https://developers.google.com/identity/protocols/oauth2/policies).

### One-tap onboarding

1. Show a brief Polish welcome and require acceptance of the medical disclaimer.
2. Provide one **“Zaloguj przez Google i połącz Dysk”** button.
3. After sign-in, create `/Karta_Rotzera_NPR/` in Google Drive or detect an existing app folder.
4. If the user reinstalls the app on a new phone, restore cycles from that folder.

### Export and backup

- Allow export of an individual cycle chart as PNG or PDF and export of all charts at once into 1 PNG or PDF.

## 4. UI / UX requirements

- See [UI_DESIGN.md](UI_DESIGN.md) for all UI and UX requirements, including visual style, navigation, page layouts, interactions, and system states.

## 5. Google Play viability and compliance checklist

The release checklist below was checked against official Google Play Help
articles on November 27, 2026. Re-check the linked policy pages and the app's
Play Console declarations at submission time; Console-specific requirements can
depend on the developer account and release track.

### Play Console declarations

- Complete the [Health apps declaration](https://support.google.com/googleplay/android-developer/answer/14738291)
  for apps published on Google Play, including testing tracks. Declare
  **Period Tracking** because the app records menstrual-cycle observations and
  is intended for fertility-awareness tracking. The final declaration must
  describe the shipped feature set accurately; do not claim medical-device
  status or medical benefits without the appropriate regulatory review.
- The Play Store description and the app's onboarding/About screen must state
  in Polish that this is an educational observation logbook, not a certified
  medical device, and does not diagnose, treat, or prevent pregnancy or disease.
- Complete the [Data safety form](https://support.google.com/googleplay/android-developer/answer/10787469)
  for applicable Play tracks. Account for data transmitted to Google Drive and
  the behavior of Flet and all bundled SDKs; do not assume that Drive-only
  storage means no data is transmitted or collected for Play disclosures.
- Complete all other applicable App content declarations, including ads,
  target audience, content rating, and app access instructions for reviewers.

### Target API and testing

- For a new Android mobile app submission, target **Android 16 (API level 36)
  or higher**. Google Play's current policy sets this requirement for new apps
  and updates submitted from August 31, 2026. Confirm the effective target SDK in
  the built app bundle, not just project configuration. See
  [Google Play target API requirements](https://support.google.com/googleplay/android-developer/answer/11926878).
- If the developer account is a personal account created after November 13,
  2023, run a closed test with at least 12 opted-in testers continuously for 14
  days, then apply for production access. Confirm the account's requirements
  directly in Play Console; this rule is account-specific. See
  [testing requirements for personal accounts](https://support.google.com/googleplay/android-developer/answer/14151465).

### Privacy, user data, and listing

- Publish an app-specific privacy policy at an active HTTPS URL that is
  accessible worldwide without login and presented as a standard webpage, not a
  PDF. Link it both from the Play Store listing and within the app. It must
  accurately describe collection, use, sharing, and relevant third parties. See
  [privacy policy requirements](https://support.google.com/googleplay/android-developer/answer/9859455).
- Provide clear, accurate privacy disclosures and consent before accessing or
  processing personal and sensitive data as applicable. Review the
  [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311)
  and applicable legal obligations.
- Review Google's account/data deletion requirements against the final sign-in
  and account model. The app does not create a separate RotzerCalendar
  account. Settings provide a confirmed workflow to delete the app's cycle,
  preference, and export files from its Google Drive folder; this does not
  delete the user's Google account or revoke OAuth access. Verify the behavior
  on Android and confirm whether additional Play account-deletion actions
  apply to the final account model before release.
- A draft is maintained in [PRIVACY_POLICY.md](PRIVACY_POLICY.md). It is not
  suitable for publication until the administrator identity, Android/Flet and
  SDK behavior, deletion/access handling, legal details, and Play Console
  disclosures are verified.

### Official references checked

- [Health apps declaration](https://support.google.com/googleplay/android-developer/answer/14738291)
- [Data safety section](https://support.google.com/googleplay/android-developer/answer/10787469)
- [Target API level requirements](https://support.google.com/googleplay/android-developer/answer/11926878)
- [Personal developer account testing requirements](https://support.google.com/googleplay/android-developer/answer/14151465)
- [Privacy policy and App content declarations](https://support.google.com/googleplay/android-developer/answer/9859455)
- [User Data policy](https://support.google.com/googleplay/android-developer/answer/10144311)

## 6. Recommended project structure

See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for the complete recommended
repository tree and descriptions of each file and directory.
