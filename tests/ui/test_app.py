import asyncio
from datetime import date, time
from decimal import Decimal
from typing import cast

import flet as ft
import pytest
from flet.controls.control_event import Event

from rotzercalendar.models.cycle import Cycle, DailyObservation, TemperatureSite
from rotzercalendar.models.preferences import UserPreferences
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
        self.platform = ft.PagePlatform.WINDOWS
        self.login_error: RuntimeError | None = None
        self.login_called = False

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

    async def login(
        self,
        provider: object,
        scope: list[str],
    ) -> None:
        self.login_called = True
        if self.login_error is not None:
            raise self.login_error


def test_app_renders_drive_onboarding_without_oauth_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    page = FakePage()

    RotzerCalendarApp(cast(ft.Page, page))

    assert len(page.controls) == 1
    assert isinstance(page.controls[0], ft.Container)

    welcome_column = page.controls[0].content
    setup_message = welcome_column.controls[5]
    assert isinstance(setup_message, ft.Text)
    assert ".env" in setup_message.value
    assert "DEVELOPMENT.md" in setup_message.value


def test_desktop_sign_in_without_oauth_config_explains_local_setup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert ".env.example" in page.dialog.content.value
    assert "make run" in page.dialog.content.value


def test_desktop_sign_in_starts_google_authorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.login_called
    assert page.dialog is None


def test_desktop_sign_in_shows_oauth_start_error_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")
    page = FakePage()
    page.login_error = RuntimeError("authorization service unavailable")
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "authorization service unavailable" in page.dialog.content.value


def test_android_onboarding_does_not_request_oauth_client_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    page = FakePage()
    page.platform = ft.PagePlatform.ANDROID

    RotzerCalendarApp(cast(ft.Page, page))

    welcome_column = page.controls[0].content
    setup_message = welcome_column.controls[5]
    assert isinstance(setup_message, ft.Text)
    assert "zgoda na dostęp do Google Drive" in setup_message.value
    assert "GOOGLE_OAUTH_CLIENT_SECRET" not in setup_message.value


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


def test_empty_chart_shows_clearly_labeled_illustrative_graph() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    chart_view = app._chart_view()
    assert isinstance(chart_view, ft.Container)
    content = chart_view.content
    assert isinstance(content, ft.Column)
    assert isinstance(content.controls[1], ft.Text)
    assert "fikcyjne pomiary" in content.controls[1].value

    chart_card = content.controls[2]
    assert isinstance(chart_card, ft.Card)
    card_container = chart_card.content
    assert isinstance(card_container, ft.Container)
    chart_column = card_container.content
    assert isinstance(chart_column, ft.Column)
    graph = chart_column.controls[1]
    assert isinstance(graph, ft.Image)
    assert graph.src
    assert not app.cycles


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


def test_observation_form_uses_drive_preferences_as_entry_defaults() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.preferences = UserPreferences(
        default_measurement_time=time(7, 15),
        default_temperature_site=TemperatureSite.VAGINA,
    )

    app._show_observation_form(cycle=Cycle("1", date(2026, 1, 1)))

    assert page.dialog is not None
    content = page.dialog.content
    assert isinstance(content, ft.Container)
    assert isinstance(content.content, ft.Column)
    fields = content.content.controls
    measurement_time = next(
        control
        for control in fields
        if isinstance(control, ft.TextField)
        and control.label == "Godzina pomiaru (GG:MM)"
    )
    site = next(
        control
        for control in fields
        if isinstance(control, ft.Dropdown) and control.label == "Miejsce pomiaru"
    )
    assert measurement_time.value == "07:15"
    assert site.value == TemperatureSite.VAGINA.value


def test_settings_save_persists_measurement_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MemoryPreferencesStorage:
        saved: UserPreferences | None = None

        def save_preferences(self, preferences: UserPreferences) -> None:
            self.saved = preferences

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryPreferencesStorage()
    app.storage = cast(GoogleDriveStorage, storage)

    async def skip_token_refresh() -> None:
        return

    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)
    app._settings_view()
    assert app.preference_time_input is not None
    assert app.preference_site_dropdown is not None
    app.preference_time_input.value = "07:15"
    app.preference_site_dropdown.value = TemperatureSite.RECTUM.value

    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))

    assert storage.saved == UserPreferences(
        default_measurement_time=time(7, 15),
        default_temperature_site=TemperatureSite.RECTUM,
    )


def test_settings_include_a_short_drive_only_usage_tutorial() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    view = app._settings_view()

    assert isinstance(view, ft.Container)
    assert isinstance(view.content, ft.Column)
    tutorial_card = view.content.controls[3]
    assert isinstance(tutorial_card, ft.Card)
    card_container = tutorial_card.content
    assert isinstance(card_container, ft.Container)
    tutorial = card_container.content
    assert isinstance(tutorial, ft.Column)
    text = " ".join(
        control.value for control in tutorial.controls if isinstance(control, ft.Text)
    )
    assert "pierwszy dzień krwawienia" in text
    assert "Google Drive" in text
    assert "od dwóch do trzech cykli" in text
    assert "nie diagnozuje" in text


def test_android_sign_in_uses_native_authorization_bridge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeClient:
        def __init__(self, access_token: str) -> None:
            self.access_token = access_token

    class FakeStorage:
        def __init__(self, client: FakeClient) -> None:
            self.client = client

        def list_cycles(self) -> list[Cycle]:
            return []

        def load_preferences(self) -> UserPreferences:
            return UserPreferences()

    async def authorize() -> str:
        return "native-access-token"

    monkeypatch.setattr("rotzercalendar.ui.app.authorize_drive_access", authorize)
    monkeypatch.setattr("rotzercalendar.ui.app.GoogleDriveClient", FakeClient)
    monkeypatch.setattr("rotzercalendar.ui.app.GoogleDriveStorage", FakeStorage)
    page = FakePage()
    page.platform = ft.PagePlatform.ANDROID
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert isinstance(app.storage, FakeStorage)
    assert app.storage.client.access_token == "native-access-token"
    assert app.loading is False
    assert app.selected_tab == 0


def test_android_drive_token_refresh_uses_native_authorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeClient:
        def __init__(self) -> None:
            self.access_token = ""

        def set_access_token(self, access_token: str) -> None:
            self.access_token = access_token

    class FakeStorage:
        def __init__(self) -> None:
            self.client = FakeClient()

    async def authorize() -> str:
        return "refreshed-native-token"

    monkeypatch.setattr("rotzercalendar.ui.app.authorize_drive_access", authorize)
    page = FakePage()
    page.platform = ft.PagePlatform.ANDROID
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = FakeStorage()
    app.storage = cast(GoogleDriveStorage, storage)

    asyncio.run(app._refresh_access_token())

    assert storage.client.access_token == "refreshed-native-token"
