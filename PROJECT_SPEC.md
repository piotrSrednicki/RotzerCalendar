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
- Flet, using `flet[all]`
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

These are product requirements and planning assumptions to verify against current Google Play policies before release.

### Developer account and testing

- Verify in Play Console whether the Health Apps Declaration selections require an Organization account (including a D-U-N-S number) or allow an Individual account before paying the registration fee.
- Personal accounts created after November 2023 may need 12 testers opted in for 14 continuous days in Closed Testing before a Production release; verify the requirement in Play Console.

### Health Apps declaration and disclaimer

- Declare **Period Tracking** in Play Console under Policy > App content > Health Apps.
- The first paragraph of the Google Play description and the app's onboarding / About screen must clearly state in Polish that this is an educational observation logbook, not a certified medical device, and it does not diagnose, treat, or prevent pregnancy or disease.

### Target SDK and privacy policy

- Plan to target Android 16 (API level 36) for new Play Store submissions from August 31, 2026, subject to confirmation of the policy in force at release.
- Publish a public Privacy Policy URL (for example, using GitHub Pages).
- The policy must state that cycle data is stored in the user's personal Google Drive, is not stored in a local database or on developer servers, and requires Google Drive access.
- A draft is maintained in [PRIVACY_POLICY.md](PRIVACY_POLICY.md). It is not
  suitable for publication until the administrator identity, Android/Flet
  behavior, legal details, and Google Play disclosures are verified.

## 6. Recommended project structure

See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for the complete recommended
repository tree and descriptions of each file and directory.
