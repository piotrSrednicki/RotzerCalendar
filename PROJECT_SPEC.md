# Software Requirements Specification

## Karta Rötzera / NPR Tracker

**Status:** Product requirements  
**Primary language:** Polish (`pl-PL`)  
**Target platform:** Android  
**Primary audience:** People practicing natural family planning (NPR)

## 1. Product overview and architecture goals

The application is a Polish-language, Google Drive-based fertility-awareness logbook based on the Rötzer symptothermal method (Metoda Rötzera).

See [ROTZER_METHOD.md](ROTZER_METHOD.md) for all method-specific terminology,
observation classifications, and calculation conventions.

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

- Follow the cycle definition in [ROTZER_METHOD.md](ROTZER_METHOD.md).
- Automatically number cycles (Cykl #1, Cykl #2, ...).
- Track each cycle's start date, end date, total length, luteal phase length, and notes.

### 2.2 Daily observation entry (Codzienna Obserwacja)

Users must be able to create and edit observations associated with any cycle date. See [UI_DESIGN.md](UI_DESIGN.md) for entry and editing interactions.

#### Basal body temperature (Temperatura podstawowa - PTC)

- Numeric temperature input from 35.50 °C to 40.00 °C, to two decimal places.
- Measurement time (Godzina pomiaru).
- Measurement site (Miejsce): usta, pochwa, or odbyt.

#### Temperature disturbances (Temperatura zakłócona)

- Record whether a temperature was disturbed and its reason using the categories in [ROTZER_METHOD.md](ROTZER_METHOD.md).
- Exclude disturbed temperatures from thermal-shift calculations according to [ROTZER_METHOD.md](ROTZER_METHOD.md).

#### Menstruation / bleeding (Krwawienie)

Provide the bleeding categories defined in [ROTZER_METHOD.md](ROTZER_METHOD.md).

#### Cervical mucus, cervix, and secondary indicators

Record cervical mucus sensation and quality, optional cervix characteristics,
and secondary indicators using the categories defined in
[ROTZER_METHOD.md](ROTZER_METHOD.md). Allow users to manually mark the mucus
peak and optionally suggest a peak day according to that reference.

Also provide free-text description / notes (Opis / Notatki).

### 2.3 Chart and rule assistance

- See [UI_DESIGN.md](UI_DESIGN.md) for all chart layout, navigation, and visualization requirements.
- Provide non-diagnostic rule assistance and historical statistics according to [ROTZER_METHOD.md](ROTZER_METHOD.md).

### 2.4 Cycle history and comparison (Historia i Porównywanie Cykli)

#### Cycle list

- Users must be able to browse their cycle history.
- Users must be able to edit previously saved cycle data and daily observations, not only the current cycle.

#### Cycle comparison (Porównaj cykle)

- Allow selection of two or three cycles.
- Allow temperature comparisons aligned by cycle day or mucus peak day.
- Provide a side-by-side summary of cycle length, pre-ovulatory phase length, cover line temperature, and post-ovulatory phase length.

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
- The first paragraph of the Google Play description and the app's onboarding / About screen must clearly state in Polish that this is an educational self-observation logbook, not a certified medical device, and it does not diagnose, treat, or prevent pregnancy or disease.

### Target SDK and privacy policy

- Plan to target Android 16 (API level 36) for new Play Store submissions from August 31, 2026, subject to confirmation of the policy in force at release.
- Publish a public Privacy Policy URL (for example, using GitHub Pages).
- The policy must state that cycle data is stored in the user's personal Google Drive, is not stored in a local database or on developer servers, and requires Google Drive access.

## 6. Recommended project structure

See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for the complete recommended
repository tree and descriptions of each file and directory.
