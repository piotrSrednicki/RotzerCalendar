import asyncio
from collections.abc import Callable
from datetime import date, datetime, time, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import flet as ft
import pytest
from flet.controls.control_event import Event

import rotzercalendar.ui.app as app_module
from rotzercalendar.models.cycle import (
    CervixConsistency,
    CervixOpening,
    CervixPosition,
    Cycle,
    DailyObservation,
    MucusQuality,
    MucusSensation,
    TemperatureDisturbance,
    TemperatureSite,
)
from rotzercalendar.models.preferences import UserPreferences
from rotzercalendar.services.drive_storage import DriveStorageError, GoogleDriveStorage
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

    def run_task(self, handler: Callable[..., object], *args: object) -> None:
        result = handler(*args)
        if asyncio.iscoroutine(result):
            asyncio.run(result)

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
    assert "docs/DEVELOPMENT.md" in setup_message.value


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


def test_login_without_access_token_shows_error_instead_of_raising() -> None:
    class FakeAuthorization:
        async def get_token(self) -> None:
            return None

    page = FakePage()
    page.auth = FakeAuthorization()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.loading = True

    asyncio.run(app._on_login(cast(Event[ft.Page], SimpleNamespace(error=None))))

    assert app.storage is None
    assert app.loading is False
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "nie zwróciło tokenu dostępu" in page.dialog.content.value


def test_desktop_login_initializes_drive_storage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeClient:
        def __init__(self, access_token: str) -> None:
            self.access_token = access_token

    cycle = Cycle("1", date(2026, 1, 1))

    class FakeStorage:
        def __init__(self, client: FakeClient) -> None:
            self.client = client

        def list_cycles(self) -> list[Cycle]:
            return [cycle]

        def load_preferences(self) -> UserPreferences:
            return UserPreferences()

    class FakeAuthorization:
        async def get_token(self) -> object:
            return SimpleNamespace(access_token="desktop-access-token")

    monkeypatch.setattr("rotzercalendar.ui.app.GoogleDriveClient", FakeClient)
    monkeypatch.setattr("rotzercalendar.ui.app.GoogleDriveStorage", FakeStorage)
    page = FakePage()
    page.auth = FakeAuthorization()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.loading = True

    asyncio.run(app._on_login(cast(Event[ft.Page], SimpleNamespace(error=None))))

    assert isinstance(app.storage, FakeStorage)
    assert app.storage.client.access_token == "desktop-access-token"
    assert app.cycles == [cycle]
    assert app.active_cycle_id == cycle.cycle_id
    assert app.last_drive_access is not None
    assert app.loading is False
    assert app.selected_tab == 0


def test_logout_clears_the_entire_drive_session() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))
    app.storage = cast(GoogleDriveStorage, object())
    app.cycles = [cycle]
    app.preferences = UserPreferences(default_measurement_time=time(7, 30))
    app.active_cycle_id = cycle.cycle_id
    app.last_drive_access = datetime.now().astimezone()

    asyncio.run(app._on_logout(cast(Event[ft.Page], None)))

    assert app.storage is None
    assert app.cycles == []
    assert app.preferences == UserPreferences()
    assert app.active_cycle_id is None
    assert app.last_drive_access is None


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
    assert "cycle_1.json" in content.controls[1].value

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


def test_illustrative_chart_cycle_loads_cycle_1_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample_cycle = Cycle(
        cycle_id="sample-file",
        start_date=date(2026, 3, 1),
        observations=(DailyObservation(observed_on=date(2026, 3, 1)),),
    )
    sample_path = tmp_path / "cycle_1.json"
    sample_path.write_text(sample_cycle.to_json(), encoding="utf-8")
    monkeypatch.setattr(app_module, "_SAMPLE_CYCLE_PATH", sample_path)

    assert app_module._illustrative_chart_cycle() == sample_cycle


def test_chart_day_controls_open_the_selected_observation_date() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(observed_on=date(2026, 1, 1)),
            DailyObservation(observed_on=date(2026, 1, 3)),
        ),
    )

    chart = app._chart_image(cycle)

    assert isinstance(chart, ft.Column)
    day_controls = chart.controls[2]
    assert isinstance(day_controls, ft.Row)
    day_buttons = [
        control
        for control in day_controls.controls
        if isinstance(control, ft.TextButton)
    ]
    assert [button.content for button in day_buttons] == [
        "D1 · 01.01",
        "D2 · 02.01",
        "D3 · 03.01",
    ]
    assert day_buttons[1].tooltip == "Dodaj obserwację"
    assert day_buttons[2].tooltip == "Edytuj zapisany pomiar"

    assert day_buttons[1].on_click is not None
    click_handler = cast(
        Callable[[Event[ft.TextButton]], None], day_buttons[1].on_click
    )
    click_handler(cast(Event[ft.TextButton], None))

    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Container)
    form = page.dialog.content.content
    assert isinstance(form, ft.Column)
    date_field = next(
        control
        for control in form.controls
        if isinstance(control, ft.TextField) and control.label == "Data (RRRR-MM-DD)"
    )
    assert date_field.value == "2026-01-02"


def test_chart_observation_rows_show_raw_recorded_values_and_disturbances() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(
                observed_on=date(2026, 1, 1),
                temperature_c=Decimal("36.55"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
                temperature_disturbances=frozenset(
                    {TemperatureDisturbance.SHORT_OR_INTERRUPTED_SLEEP}
                ),
                mucus_sensation=MucusSensation.MOIST,
                mucus_qualities=frozenset({MucusQuality.STRETCHY}),
                mucus_peak=True,
                cervix_position=CervixPosition.HIGH,
                cervix_consistency=CervixConsistency.SOFT,
                cervix_opening=CervixOpening.SLIGHTLY_OPEN,
                ovulation_pain=True,
                breast_symptom=False,
                intercourse=True,
                lh_test_positive=False,
                notes="Notatka testowa",
            ),
        ),
    )

    observation_rows = app._observation_rows(cycle)

    assert isinstance(observation_rows[1], ft.Row)
    card = observation_rows[1].controls[0]
    assert isinstance(card, ft.Card)
    card_container = card.content
    assert isinstance(card_container, ft.Container)
    details = card_container.content
    assert isinstance(details, ft.Column)
    text = " ".join(
        control.value for control in details.controls if isinstance(control, ft.Text)
    )
    assert "Dzień 1" in text
    assert "36.55 °C, 06:30, Usta" in text
    assert "Krótki lub przerywany sen" in text
    assert "Wilgotno" in text
    assert "Rozciągliwy" in text
    assert "Ręcznie oznaczono dzień szczytu śluzu" in text
    assert "Wysoko" in text
    assert "Miękka" in text
    assert "Lekko otwarta" in text
    assert "Ból owulacyjny: tak" in text
    assert "Objaw piersiowy: nie" in text
    assert "Test LH: ujemny" in text
    assert "Notatka testowa" in text


def test_comparison_explains_missing_temperature_peak_and_open_cycle_data() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    complete_cycle = Cycle(
        "1",
        date(2026, 1, 1),
        end_date=date(2026, 1, 28),
        observations=(
            DailyObservation(
                observed_on=date(2026, 1, 1),
                temperature_c=Decimal("36.40"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
                mucus_peak=True,
            ),
        ),
    )
    incomplete_cycle = Cycle(
        "2",
        date(2026, 2, 1),
        observations=(DailyObservation(observed_on=date(2026, 2, 1)),),
    )
    app.cycles = [complete_cycle, incomplete_cycle]
    app.comparison_cycle_ids = ["1", "2", ""]
    app.comparison_alignment = "mucus_peak"

    comparison = app._comparison_view()

    assert isinstance(comparison, ft.Container)
    assert isinstance(comparison.content, ft.Column)
    complete_status = comparison.content.controls[9]
    incomplete_status = comparison.content.controls[12]
    assert isinstance(complete_status, ft.Text)
    assert isinstance(incomplete_status, ft.Text)
    assert "Brak pomiarów temperatury" not in complete_status.value
    assert "Brak oznaczonego szczytu śluzu" not in complete_status.value
    assert "Brak pomiarów temperatury" in incomplete_status.value
    assert "Brak oznaczonego szczytu śluzu" in incomplete_status.value
    assert "Cykl trwa" in incomplete_status.value


def test_cycle_history_shows_completed_cycle_length_statistics() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.cycles = [
        Cycle("1", date(2026, 1, 1), end_date=date(2026, 1, 27)),
        Cycle("2", date(2026, 2, 1), end_date=date(2026, 3, 1)),
        Cycle("3", date(2026, 3, 2)),
    ]

    history = app._cycles_view()

    assert isinstance(history, ft.Container)
    assert isinstance(history.content, ft.Column)
    stats = history.content.controls[2]
    assert isinstance(stats, ft.Text)
    assert "ostatnich 2 zakończonych cykli: 28,0 dni" in stats.value
    assert "zakres: 27–29 dni" in stats.value
    newest_card = history.content.controls[3]
    assert isinstance(newest_card, ft.Card)
    card_container = newest_card.content
    assert isinstance(card_container, ft.Container)
    card = card_container.content
    assert isinstance(card, ft.Column)
    assert isinstance(card.controls[2], ft.Text)
    assert card.controls[2].value == "Trwa"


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


def test_drive_settings_report_folder_and_actual_last_successful_access() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, object())

    assert "Brak udanego odczytu lub zapisu" in app._drive_status_text()

    successful_access = datetime(2026, 11, 27, 18, 30, tzinfo=timezone.utc)
    app.last_drive_access = successful_access
    expected_access = successful_access.astimezone().strftime("%Y-%m-%d %H:%M")
    assert expected_access in app._drive_status_text()

    settings = app._settings_view()
    assert isinstance(settings, ft.Container)
    assert isinstance(settings.content, ft.Column)
    account_card = settings.content.controls[1]
    assert isinstance(account_card, ft.Card)
    card_container = account_card.content
    assert isinstance(card_container, ft.Container)
    account_details = card_container.content
    assert isinstance(account_details, ft.Column)
    account_text = " ".join(
        control.value
        for control in account_details.controls
        if isinstance(control, ft.Text)
    )
    assert "Google Drive połączony w tej sesji" in account_text
    assert expected_access in account_text
    assert "/Karta_Rotzera_NPR/" in account_text


def test_drive_data_deletion_requires_confirmation_and_can_be_cancelled() -> None:
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, object())

    app._confirm_delete_drive_data(cast(Event[ft.OutlinedButton], None))

    dialog = page.dialog
    assert dialog is not None
    assert isinstance(dialog.content, ft.Text)
    assert "trwale usunięte" in dialog.content.value
    assert "nie usuwa konta Google" in dialog.content.value
    cancel = next(
        action
        for action in dialog.actions
        if isinstance(action, ft.TextButton) and action.content == "Anuluj"
    )
    assert cancel.on_click is not None
    cast(Callable[[Event[ft.TextButton]], None], cancel.on_click)(
        cast(Event[ft.TextButton], None)
    )

    assert not dialog.open
    assert app.storage is not None


def test_observation_deletion_requires_confirmation_and_updates_saved_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MemoryStorage:
        saved_cycle: Cycle | None = None

        def save_cycle(self, cycle: Cycle) -> None:
            self.saved_cycle = cycle

    async def skip_token_refresh() -> None:
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    first = DailyObservation(observed_on=date(2026, 1, 1))
    second = DailyObservation(observed_on=date(2026, 1, 2))
    cycle = Cycle("1", date(2026, 1, 1), observations=(first, second))
    app.cycles = [cycle]
    app.active_cycle_id = cycle.cycle_id
    storage = MemoryStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    app._confirm_delete_observation(cycle, first)
    confirmation = page.dialog
    assert confirmation is not None
    assert "01.01.2026" in cast(ft.Text, confirmation.content).value
    delete_button = next(
        action for action in confirmation.actions if isinstance(action, ft.FilledButton)
    )
    assert delete_button.on_click is not None
    cast(Callable[[Event[ft.Button]], None], delete_button.on_click)(
        cast(Event[ft.Button], None)
    )

    assert storage.saved_cycle is not None
    assert storage.saved_cycle.observations == (second,)
    assert app.cycles == [storage.saved_cycle]
    assert page.dialog is not None
    assert "Wpis został usunięty" in cast(ft.Text, page.dialog.content).value


def test_cycle_deletion_requires_confirmation_and_removes_saved_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MemoryStorage:
        deleted_cycle_id: str | None = None

        def delete_cycle(self, cycle_id: str) -> None:
            self.deleted_cycle_id = cycle_id

    async def skip_token_refresh() -> None:
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))
    remaining = Cycle("2", date(2026, 2, 1))
    app.cycles = [cycle, remaining]
    app.active_cycle_id = cycle.cycle_id
    app.export_cycle_id = cycle.cycle_id
    app.comparison_cycle_ids = [cycle.cycle_id, remaining.cycle_id, ""]
    storage = MemoryStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    app._confirm_delete_cycle(cycle)
    confirmation = page.dialog
    assert confirmation is not None
    assert "wszystkimi zapisanymi wpisami" in cast(ft.Text, confirmation.content).value
    delete_button = next(
        action for action in confirmation.actions if isinstance(action, ft.FilledButton)
    )
    assert delete_button.on_click is not None
    cast(Callable[[Event[ft.Button]], None], delete_button.on_click)(
        cast(Event[ft.Button], None)
    )

    assert storage.deleted_cycle_id == cycle.cycle_id
    assert app.cycles == [remaining]
    assert app.active_cycle_id == remaining.cycle_id
    assert app.export_cycle_id == ""
    assert app.comparison_cycle_ids == ["", remaining.cycle_id, ""]
    assert page.dialog is not None
    assert "Cykl 1 został usunięty" in cast(ft.Text, page.dialog.content).value


def test_confirmed_drive_data_deletion_clears_in_memory_user_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MemoryStorage:
        deleted = False

        def delete_app_data(self) -> int:
            self.deleted = True
            return 3

    async def skip_token_refresh() -> None:
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    app.cycles = [Cycle("1", date(2026, 1, 1))]
    app.active_cycle_id = "1"
    app.preferences = UserPreferences(
        default_measurement_time=time(7, 15),
        default_temperature_site=TemperatureSite.RECTUM,
    )
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    app._confirm_delete_drive_data(cast(Event[ft.OutlinedButton], None))
    confirmation = page.dialog
    assert confirmation is not None
    delete_button = next(
        action for action in confirmation.actions if isinstance(action, ft.FilledButton)
    )
    assert delete_button.on_click is not None
    cast(Callable[[Event[ft.Button]], None], delete_button.on_click)(
        cast(Event[ft.Button], None)
    )

    assert storage.deleted
    assert app.storage is storage
    assert app.cycles == []
    assert app.active_cycle_id is None
    assert app.preferences == UserPreferences()
    assert app.last_drive_access is not None
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Dane aplikacji zostały usunięte" in page.dialog.content.value
    assert "Konto Google pozostaje połączone" in page.dialog.content.value


def test_drive_data_deletion_failure_reloads_data_and_reports_partial_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MemoryStorage:
        def delete_app_data(self) -> int:
            raise DriveStorageError("Some files may already have been deleted; retry.")

        def list_cycles(self) -> list[Cycle]:
            return [Cycle("1", date(2026, 1, 1))]

        def load_preferences(self) -> UserPreferences:
            return UserPreferences()

    async def skip_token_refresh() -> None:
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    app.cycles = [Cycle("old", date(2025, 1, 1))]
    dialog = ft.AlertDialog(open=True)
    page.show_dialog(dialog)
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    asyncio.run(app._delete_drive_data(dialog))

    assert app.storage is storage
    assert app.cycles == [Cycle("1", date(2026, 1, 1))]
    assert app.last_drive_access is not None
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Nie udało się dokończyć usuwania" in page.dialog.content.value
    assert "Some files may already have been deleted" in page.dialog.content.value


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
    assert app.last_drive_access is not None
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
