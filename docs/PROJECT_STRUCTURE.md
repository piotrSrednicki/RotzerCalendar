# Project Structure

The tree below reflects the current repository. Method calculations,
independent screen modules, and Android release assets remain future work; the
implemented UI is currently composed in `app.py`.

```text
RotzerCalendar/
├── .gitignore                         # Files excluded from version control
├── .pre-commit-config.yaml            # Pre-commit and pre-push hook configuration
├── .python-version                    # Python version used by uv
├── AGENTS.md                          # Coding and agent instructions
├── Makefile                           # Development and dependency-management commands
├── README.md                          # User-facing app overview and usage
├── docs/
│   ├── CHANGELOG.md                   # Project change history
│   ├── DEVELOPMENT.md                 # Developer setup, checks, and workflows
│   ├── IMPLEMENTATION_PLAN.md         # Implementation roadmap and current status
│   ├── PLAN.md                        # Historical implementation plan
│   ├── PRIVACY_POLICY.md              # Unpublished privacy policy draft and release checklist
│   ├── PROJECT_SPEC.md                # Product and software requirements specification
│   ├── PROJECT_STRUCTURE.md           # Current repository layout
│   ├── ROTZER_METHOD.md               # Rötzer terminology and calculation reference
│   ├── TODO.md                        # Release and implementation tasks
│   └── UI_DESIGN.md                   # Detailed page-by-page UI and interaction design
├── native/
│   └── rotzer_drive_auth/             # Flutter Android authorization plugin
│       ├── android/
│       │   └── src/main/kotlin/...    # Google AuthorizationClient bridge
│       ├── lib/                       # Flutter plugin package entry point
│       └── pubspec.yaml               # Native plugin package metadata
├── native/
│   └── rotzer_drive_auth/             # Flutter Android authorization plugin
│       ├── android/
│       │   └── src/main/kotlin/...    # Google AuthorizationClient bridge
│       ├── lib/                       # Flutter plugin package entry point
│       └── pubspec.yaml               # Native plugin package metadata
├── main.py                            # Application launch entry point
├── pyproject.toml                     # Package metadata, dependencies, and tool settings
├── ruff.toml                          # Ruff linting and formatting configuration
├── uv.lock                            # Locked dependency versions
├── src/
│   └── rotzercalendar/                # Application package
│       ├── __init__.py                # Package initialization and public entry point
│       ├── models/                    # Cycle and observation domain models
│       │   ├── __init__.py            # Domain model package
│       │   ├── cycle.py               # Cycle and daily-observation data models
│       │   └── preferences.py         # User measurement-entry defaults
│       ├── services/                  # Google Drive and export integrations
│       │   ├── __init__.py            # Integration package
│       │   ├── android_authorization.py # Native Android authorization bridge
│       │   ├── chart_export.py        # Cycle, comparison, PNG, and PDF chart exports
│       │   ├── cycle_workflow.py      # Cycle rollover and historical observation updates
│       │   └── drive_storage.py       # Google Drive API and cycle storage
│       └── ui/                        # Flet app shell and interaction workflows
│           ├── __init__.py            # UI package
│           └── app.py                 # Onboarding, navigation, and observation workflows
├── tests/
│   ├── models/                        # Tests mirroring src/rotzercalendar/models/
│   │   ├── test_cycle.py              # Cycle and daily-observation model tests
│   │   └── test_preferences.py        # User preference validation and serialization
│   ├── services/                      # Tests mirroring src/rotzercalendar/services/
│   │   ├── test_android_authorization.py # Native authorization bridge contract tests
│   │   ├── test_chart_export.py       # PNG/PDF chart and comparison tests
│   │   ├── test_cycle_workflow.py     # Historical edits and cycle rollover tests
│   │   └── test_drive_storage.py      # Google Drive data storage tests
│   ├── ui/                            # Tests mirroring src/rotzercalendar/ui/
│   │   └── test_app.py                # Flet view construction smoke tests
│   └── test_placeholder.py            # Existing pytest placeholder
└── assets/
    ├── cycle_1.json                 # Illustrative unsigned-in cycle chart data
    └── fonts/
        ├── OFL.txt                    # Font license
        └── SansSerif-Regular.ttf      # App's only font; supports Polish diacritics
```
