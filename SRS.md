# Software Requirements Specification

## Karta Rötzera / NPR Tracker

**Status:** Product requirements  
**Primary language:** Polish (`pl-PL`)  
**Target platform:** Android  
**Primary audience:** People practicing natural family planning (NPR)

## 1. Product overview and architecture goals

The application is a Polish-language, offline-first fertility-awareness logbook based on the Rötzer symptothermal method (Metoda Rötzera).

### Technology

- Python 3.11 or newer
- Flet, using `flet[all]`
- Android App Bundle built with `flet build aab`

### Storage and synchronization

- **Local cache:** SQLite or JSON in the app's private storage. Users must be able to record morning temperatures offline, including in airplane mode.
- **Cloud storage:** Synchronize data to a dedicated folder in the user's Google Drive, for example `/Karta_Rotzera_NPR/`.
- **File format:** Prefer one JSON file per cycle (for example, `cykl_001_2026-03.json`) and a lightweight `index.json` summary. This limits writes during daily edits, supports loading and comparing individual cycles, and helps protect historical data from corruption.

## 2. Functional requirements

### 2.1 Cycle management (Cykle)

- A new cycle begins on the first day of menstrual bleeding. Premenstrual spotting (plamienie) does not start a new cycle.
- Automatically number cycles (Cykl #1, Cykl #2, ...).
- Track each cycle's start date, end date, total length, luteal phase length, and notes.

### 2.2 Daily observation entry (Codzienna Obserwacja)

Users must be able to tap a chart day or open a quick-entry bottom sheet to record the following.

#### Basal body temperature (Temperatura podstawowa - PTC)

- Numeric temperature input from 35.50 °C to 41.00 °C, to two decimal places.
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

- Allow export of an individual cycle chart as PNG or PDF.
- Save exported charts directly to the same Google Drive folder.
- Make it easy for users to share a chart with an NFP instructor (doradca NPR) or doctor.

## 4. UI / UX requirements

- Use Material 3 with light and dark themes (`ft.ThemeMode.LIGHT` / `DARK`).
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
- The policy must state that cycle data is stored exclusively on the user's device and personal Google Drive, and is never stored on developer servers.

## 6. Recommended project structure

```text
karta_rotzera/
├── main.py                  # Flet entry point and routing
├── pyproject.toml           # Flet build metadata, package name, icons, permissions, API 36
├── models/
│   ├── cycle.py             # Cycle and DailyEntry dataclasses / Pydantic models
│   └── rotzer_rules.py      # Cover line, 3-over-6 shift check, Döring calculation
├── services/
│   ├── local_storage.py     # Offline-first JSON / SQLite persistence
│   ├── gdrive_sync.py       # Google OAuth2 (drive.file), folder and file sync
│   └── pdf_export.py        # Render cycle chart to PDF
├── ui/
│   ├── chart_view.py        # Interactive temperature and symptom grid
│   ├── entry_sheet.py       # Fast daily-entry bottom sheet
│   ├── cycles_view.py       # Historical cycle list and statistics
│   ├── compare_view.py      # Multi-cycle overlay chart and comparison table
│   └── settings_view.py     # Drive connection, reminders, disclaimers
└── assets/
    ├── icon.png             # 512x512 app icon
    └── fonts/               # Sans-serif font supporting Polish diacritics
```
