# Software Requirements Specification

## Karta Rötzera / NPR Tracker

**Status:** Product requirements  
**Primary language:** Polish (`pl-PL`)  
**Target platform:** Android  
**Primary audience:** People practicing natural family planning (NPR)

## 1. Product overview and architecture goals

The application is a Polish-language, Google Drive-based fertility-awareness logbook based on the Rötzer symptothermal method (Metoda Rötzera).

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

- A new cycle begins on the first day of menstrual bleeding. Premenstrual spotting (plamienie) does not start a new cycle.
- Automatically number cycles (Cykl #1, Cykl #2, ...).
- Track each cycle's start date, end date, total length, luteal phase length, and notes.

### 2.2 Daily observation entry (Codzienna Obserwacja)

Users must be able to tap a chart day or open a quick-entry bottom sheet to record the following.

#### Basal body temperature (Temperatura podstawowa - PTC)

- Numeric temperature input from 35.50 °C to 40.00 °C, to two decimal places.
- Quick increment/decrement controls of +0.05 °C and -0.05 °C.
- Measurement time (Godzina pomiaru).
- Measurement site (Miejsce): usta, pochwa, or odbyt.

#### Temperature disturbances (Temperatura zakłócona)

- A disturbance toggle with quick-select tags:
  - Choroba / gorączka
  - Alkohol
  - Późne pójście spać
  - Krótki sen / budzenie w nocy
  - Zmiana termometru
  - Inne
- Mark disturbed temperatures on the chart (for example, with a dashed line or hollow dot).
- Exclude disturbed temperatures from thermal-shift calculations.

#### Menstruation / bleeding (Krwawienie)

Provide the following options: Brak, Plamienie (P), Skąpe (/), Umiarkowane (X), and Obfite (XX).

#### Cervical mucus (Śluz szyjkowy) — Rötzer classification

Record sensation (Odczucie):

- Sucho (S)
- Wilgotno (W)
- Ślisko / mokro (Ś)
- Wnikliwa obserwacja (WO)

Record appearance / quality (Wygląd i jakość).

Lower-quality mucus:

- Mętny (m)
- Białawy (b)
- Żółtawy (ż)
- Kremowy (k)
- Lepki / gęsty (l)

Higher-quality, fertile-type mucus:

- Przejrzysty / szklisty (p)
- Rozciągliwy (r)
- Jak białko jaja kurzego (bj)

Users can manually mark the mucus peak day (Oznacz jako dzień szczytu śluzu). Optionally, suggest a peak day by highlighting the last day of best-quality mucus before drying up or reverting to lower quality.

#### Cervix characteristics (Szyjka macicy — Optional/Advanced)

- Position (Położenie): Nisko, Średnio, Wysoko.
- Consistency (Twardość): Twarda (jak czubek nosa), Średnia, Miękka (jak usta).
- Opening (Otwarcie): Zamknięta, Lekko otwarta, Otwarta.

#### Secondary indicators and notes (Objawy dodatkowe i notatki)

Provide quick chips for:

- Ból owulacyjny (BO)
- Objaw piersiowy (OP)
- Współżycie (S)
- Test LH (+/-)

Also provide free-text description / notes (Opis / Notatki).

### 2.3 Rötzer chart and rule helpers (Wykres i Reguły Rötzera)

#### Interactive chart (Karta obserwacji)

- Provide a horizontally scrollable grid modeled on traditional Rötzer paper charts.
- Display cycle day (Dzień cyklu), calendar date (Data), and measurement time (Godzina) in the top rows.
- Plot a temperature curve with 0.05 °C grid lines.
- Use a default viewport of 36.0 °C–37.5 °C with automatic scaling.
- Show disturbed temperatures as hollow points.
- Show a draggable or automatically calculated cover line (Linia podstawowa) based on the six undisturbed pre-shift temperatures.
- Include color-coded rows for bleeding, mucus sensation / quality, mucus peak, cervix indicators, and notes.

#### Rötzer rule assistance (non-diagnostic)

- Visually highlight the three higher temperatures (3 wyższe temperatury) after the mucus peak.
- Check whether the third temperature is at least +0.2 °C above the cover line; otherwise prompt for a fourth higher temperature according to Rötzer rules.
- Calculate historical cycle statistics, including the shortest cycle among the last 12 cycles for the Döring / calculation rule.

### 2.4 Cycle history and comparison (Historia i Porównywanie Cykli)

#### Cycle list

Browse past cycles and show each cycle's start date, duration, mucus peak day, temperature shift day, and luteal phase length.

- Users must be able to edit previously saved cycle data and daily observations, not only the current cycle.

#### Cycle comparison (Porównaj cykle)

- Allow selection of two or three cycles.
- Overlay temperature graphs aligned either by cycle day (Dzień cyklu 1..N) or by mucus peak day (Dzień szczytu = Dzień 0).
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

- Use Material 3 with the light theme only (`ft.ThemeMode.LIGHT`); do not provide a dark theme or theme selector.
- Support only one font family: sans-serif. Use it consistently throughout the app; do not provide font selection or additional font families.
- Use a warm, calm clinical / wellness palette, such as soft sage green, warm cream, terracotta for bleeding, and sky blue for mucus.
- Provide bottom navigation with four tabs:
  - **Wykres:** Current-cycle chart and a floating action button for today's entry.
  - **Cykle:** Cycle list and aggregate statistics.
  - **Porównaj:** Cycle comparison and overlaid chart.
  - **Ustawienia:** Google Drive sync status, default measurement time, reminder notification, and export.
- Prefer thumb-friendly segmented buttons, chips, and steppers over typing where practical. Morning temperature logging should take under 15 seconds.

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

```text
RotzerCalendar/
├── .gitignore                         # Files excluded from version control
├── .pre-commit-config.yaml            # Pre-commit and pre-push hook configuration
├── .python-version                    # Python version used by uv
├── AGENTS.md                          # Coding and agent instructions
├── CHANGELOG.md                       # Project change history
├── DEVELOPMENT.md                     # Developer setup, checks, and workflows
├── Makefile                           # Development and dependency-management commands
├── README.md                          # User-facing app overview and usage
├── SRS.md                             # Software requirements specification
├── main.py                            # Application launch entry point
├── pyproject.toml                     # Package metadata, dependencies, and tool settings
├── ruff.toml                          # Ruff linting and formatting configuration
├── uv.lock                            # Locked dependency versions
├── src/
│   └── rotzercalendar/                # Application package
│       ├── __init__.py                # Package initialization and public entry point
│       ├── models/                    # Cycle, observation, and rule-domain models
│       │   ├── cycle.py               # Cycle and daily-observation data models
│       │   └── rotzer_rules.py        # Rötzer chart and rule calculations
│       ├── services/                  # Google Drive and export integrations
│       │   ├── drive_storage.py       # Read and write app data in Google Drive
│       │   ├── gdrive_sync.py         # Google OAuth and Drive folder/file operations
│       │   └── pdf_export.py          # Export cycle charts as PDF
│       └── ui/                        # Flet screens and interaction components
│           ├── chart_view.py          # Current-cycle chart and observations
│           ├── entry_sheet.py         # Daily observation entry and editing
│           ├── cycles_view.py         # Cycle history and statistics
│           ├── compare_view.py        # Cycle comparison and overlaid charts
│           └── settings_view.py       # Drive connection, reminders, and disclaimers
├── tests/
│   ├── models/                         # Tests mirroring src/rotzercalendar/models/
│   │   ├── test_cycle.py               # Cycle and daily-observation model tests
│   │   └── test_rotzer_rules.py        # Rötzer rule calculation tests
│   ├── services/                       # Tests mirroring src/rotzercalendar/services/
│   │   ├── test_drive_storage.py       # Google Drive data storage tests
│   │   ├── test_gdrive_sync.py         # OAuth and Drive sync tests
│   │   └── test_pdf_export.py          # PDF export tests
│   ├── ui/                             # Tests mirroring src/rotzercalendar/ui/
│   │   ├── test_chart_view.py          # Chart screen tests
│   │   ├── test_entry_sheet.py         # Observation entry and editing tests
│   │   ├── test_cycles_view.py         # Cycle history screen tests
│   │   ├── test_compare_view.py        # Cycle comparison screen tests
│   │   └── test_settings_view.py       # Settings screen tests
│   └── test_placeholder.py             # Existing pytest placeholder
└── assets/
    ├── icon.png                       # Application icon
    └── fonts/
        └── SansSerif-Regular.ttf      # App's only font; supports Polish diacritics
```
