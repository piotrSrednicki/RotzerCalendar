# Recommended Project Structure

The tree below shows the recommended repository layout. Application modules
and assets under `src/rotzercalendar/` are planned locations for implementation.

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
├── PROJECT_SPEC.md                    # Product and software requirements specification
├── PROJECT_STRUCTURE.md               # Recommended repository layout
├── ROTZER_METHOD.md                   # Rötzer terminology, observation categories, and calculation reference
├── UI_DESIGN.md                       # Detailed page-by-page UI and interaction design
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
│   ├── models/                        # Tests mirroring src/rotzercalendar/models/
│   │   ├── test_cycle.py              # Cycle and daily-observation model tests
│   │   └── test_rotzer_rules.py       # Rötzer rule calculation tests
│   ├── services/                      # Tests mirroring src/rotzercalendar/services/
│   │   ├── test_drive_storage.py      # Google Drive data storage tests
│   │   ├── test_gdrive_sync.py         # OAuth and Drive sync tests
│   │   └── test_pdf_export.py          # PDF export tests
│   ├── ui/                            # Tests mirroring src/rotzercalendar/ui/
│   │   ├── test_chart_view.py         # Chart screen tests
│   │   ├── test_entry_sheet.py        # Observation entry and editing tests
│   │   ├── test_cycles_view.py        # Cycle history screen tests
│   │   ├── test_compare_view.py       # Cycle comparison screen tests
│   │   └── test_settings_view.py      # Settings screen tests
│   └── test_placeholder.py            # Existing pytest placeholder
└── assets/
    ├── icon.png                       # Application icon
    └── fonts/
        └── SansSerif-Regular.ttf      # App's only font; supports Polish diacritics
```
