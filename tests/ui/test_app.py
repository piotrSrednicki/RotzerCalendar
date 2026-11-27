from datetime import date, time
from decimal import Decimal
from typing import cast

import flet as ft
import pytest

from rotzercalendar.models.cycle import Cycle, DailyObservation, TemperatureSite
from rotzercalendar.services.drive_storage import GoogleDriveStorage
from rotzercalendar.ui.app import RotzerCalendarApp


class FakePage:
    def __init__(self) -> None:
        self.controls: list[ft.Control] = []
        self.dialog: ft.AlertDialog | None = None
        self.appbar: ft.AppBar | None = None
        self.navigation_bar: ft.NavigationBar | None = None
        self.title = ""
        self.theme_mode = ft.ThemeMode.LIGHT
        self.theme: ft.Theme | None = None
        self.fonts: dict[str, str] = {}
        self.bgcolor = ""
        self.padding = 0
        self.locale_configuration: ft.LocaleConfiguration | None = None

    def add(self, *controls: ft.Control) -> None:
        self.controls.extend(controls)

    def clean(self) -> None:
        self.controls.clear()

    def update(self) -> None:
        return

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.dialog = dialog

    def pop_dialog(self) -> None:
        self.dialog = None


def test_app_renders_drive_onboarding_without_oauth_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    page = FakePage()

    RotzerCalendarApp(cast(ft.Page, page))

    assert len(page.controls) == 1
    assert isinstance(page.controls[0], ft.Container)


def test_app_renders_chart_and_comparison_views() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, object())
    first = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(
                observed_on=date(2026, 1, 1),
                temperature_c=Decimal("36.4"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
            ),
        ),
    )
    second = Cycle(
        "2",
        date(2026, 2, 1),
        observations=(DailyObservation(observed_on=date(2026, 2, 1)),),
    )
    app.cycles = [first, second]
    app.active_cycle_id = first.cycle_id
    app.comparison_cycle_ids = [first.cycle_id, second.cycle_id, ""]

    chart = app._chart_view()
    comparison = app._comparison_view()

    assert isinstance(chart, ft.Container)
    assert isinstance(comparison, ft.Container)
    for selected_tab in range(4):
        app.selected_tab = selected_tab
        app._render()
        assert len(page.controls) == 1
        assert page.navigation_bar is not None


def test_app_builds_edit_form_for_selected_historical_date() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(observed_on=date(2026, 1, 1)),
            DailyObservation(observed_on=date(2026, 1, 2)),
        ),
    )

    app._edit_day(cycle, date(2026, 1, 1))

    assert page.dialog is not None
    assert isinstance(page.dialog, ft.AlertDialog)
