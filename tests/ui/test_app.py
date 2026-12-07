"""Tests for test app."""

import asyncio
from collections.abc import Callable, Coroutine
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import flet as ft
import pytest
from flet.controls.control_event import Event

import rotzercalendar.ui.app as app_module
from rotzercalendar.models.cycle import (
    Bleeding,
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

_EMPTY_STATE_CONTROL_COUNT = 3
_HISTORY_EMPTY_CONTROL_COUNT = 4
_RECENT_TILE_COUNT = 10
_SAMPLE_OBSERVATION_COUNT = 12
_DETAIL_LIST_CONTROL_COUNT = 2
_TWO_CYCLES = 2
_SECOND_TAB = 1


class FakePage:
    """Provide the Fake Page test fixture."""

    def __init__(self) -> None:
        """Initialize the instance."""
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
        self.logout_called = False
        self.auth: object | None = None

    def add(self, *controls: ft.Control) -> None:
        """Perform the add operation.

        Args:
            *controls (ft.Control): Value used by add.

        Returns:
            None: No value is returned.
        """
        self.controls.extend(controls)

    def clean(self) -> None:
        """Perform the clean operation.

        Returns:
            None: No value is returned.
        """
        self.controls.clear()

    def update(self) -> None:
        """Perform the update operation.

        Returns:
            None: No value is returned.
        """
        return

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        """Perform the show dialog operation.

        Args:
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.
        """
        self.dialog = dialog

    def pop_dialog(self) -> None:
        """Perform the pop dialog operation.

        Returns:
            None: No value is returned.
        """
        self.dialog = None

    def logout(self) -> None:
        """Perform the logout operation.

        Returns:
            None: No value is returned.
        """
        self.logout_called = True

    def run_task(self, handler: Callable[..., object], *args: object) -> None:
        """Perform the run task operation.

        Args:
            handler (Callable[..., object]): Task handler passed to the fake page.
            *args (object): Arguments passed to the selected operation.

        Returns:
            None: No value is returned.
        """
        result = handler(*args)
        if not asyncio.iscoroutine(result):
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(result)
        else:
            loop.create_task(result)

    async def login(
        self,
        provider: object,
        scope: list[str],
    ) -> None:
        """Perform the login operation.

        Args:
            provider (object): OAuth provider used for Drive access.
            scope (list[str]): OAuth scopes requested by the fake page.

        Returns:
            None: No value is returned.

        Raises:
            self.login_error: If the operation cannot be completed.
        """
        self.login_called = True
        if self.login_error is not None:
            raise self.login_error


class MemoryAppStorage:
    """Provide the Memory App Storage test fixture."""

    def __init__(self) -> None:
        """Initialize the instance."""
        self.cycles: list[Cycle] = []
        self.saved_cycles: list[Cycle] = []
        self.saved_preferences: UserPreferences | None = None
        self.saved_exports: list[tuple[str, str, bytes]] = []
        self.delete_error: DriveStorageError | None = None
        self.save_error_at: int | None = None
        self.delete_app_data_error: DriveStorageError | None = None

    def save_cycle(self, cycle: Cycle) -> None:
        """Perform the save cycle operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        self.saved_cycles.append(cycle)
        if self.save_error_at == len(self.saved_cycles):
            raise DriveStorageError("save failed")
        self.cycles = [item for item in self.cycles if item.cycle_id != cycle.cycle_id]
        self.cycles.append(cycle)

    def delete_cycle(self, cycle_id: str) -> None:
        """Perform the delete cycle operation.

        Args:
            cycle_id (str): Value used by delete cycle.

        Returns:
            None: No value is returned.

        Raises:
            self.delete_error: If the operation cannot be completed.
        """
        if self.delete_error is not None:
            raise self.delete_error
        self.cycles = [item for item in self.cycles if item.cycle_id != cycle_id]

    def list_cycles(self) -> list[Cycle]:
        """Perform the list cycles operation.

        Returns:
            list[Cycle]: Items produced by the operation.
        """
        return list(self.cycles)

    def load_preferences(self) -> UserPreferences:
        """Perform the load preferences operation.

        Returns:
            UserPreferences: Value produced by load preferences.
        """
        return self.saved_preferences or UserPreferences()

    def save_preferences(self, preferences: UserPreferences) -> None:
        """Perform the save preferences operation.

        Args:
            preferences (UserPreferences): Value used by save preferences.

        Returns:
            None: No value is returned.
        """
        self.saved_preferences = preferences

    def delete_app_data(self) -> None:
        """Perform the delete app data operation.

        Returns:
            None: No value is returned.

        Raises:
            self.delete_app_data_error: If the operation cannot be completed.
        """
        if self.delete_app_data_error is not None:
            raise self.delete_app_data_error
        self.cycles.clear()
        self.saved_preferences = None

    def save_export(self, filename: str, mime_type: str, content: bytes) -> None:
        """Perform the save export operation.

        Args:
            filename (str): Filename checked for application ownership.
            mime_type (str): MIME type assigned to the Drive file.
            content (bytes): Serialized content to parse or store.

        Returns:
            None: No value is returned.
        """
        self.saved_exports.append((filename, mime_type, content))


def _observation_form(
    *,
    observed_on: str = "2026-01-01",
    temperature: str = "",
    measured_at: str = "06:30",
    site: str | None = None,
    bleeding: str | None = Bleeding.NONE.value,
) -> app_module.ObservationFormData:
    """Perform the observation form operation.

    Args:
        observed_on (str): Value used by observation form.
        temperature (str): Temperature value being positioned on the chart.
        measured_at (str): Value used by observation form.
        site (str | None): Value used by observation form.
        bleeding (str | None): Value used by observation form.

    Returns:
        app_module.ObservationFormData: Value produced by observation form.
    """
    return app_module.ObservationFormData(
        observed_on=observed_on,
        temperature=temperature,
        measured_at=measured_at,
        site=site,
        bleeding=bleeding,
        sensation=None,
        position=None,
        consistency=None,
        opening=None,
        qualities=frozenset(),
        disturbances=frozenset(),
        mucus_peak=False,
        ovulation_pain=False,
        breast_symptom=False,
        intercourse=False,
        lh_test_positive=False,
        notes="",
    )


@pytest.fixture
def fake_page_app() -> tuple[FakePage, RotzerCalendarApp]:
    """Create a fresh fake page and application pair.

    Returns:
        tuple[FakePage, RotzerCalendarApp]: Isolated UI test dependencies.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    return page, app


def test_app_renders_drive_onboarding_without_oauth_config(
    fake_page_app: tuple[FakePage, RotzerCalendarApp],
) -> None:
    """Test app renders drive onboarding without oauth config.

    Args:
        fake_page_app (tuple[FakePage, RotzerCalendarApp]): Fresh UI test pair.

    Returns:
        None: No value is returned.
    """
    page, _ = fake_page_app

    assert len(page.controls) == 1
    assert isinstance(page.controls[0], ft.Container)


def test_ui_main_creates_app_for_page() -> None:
    """Test ui main creates app for page.

    Returns:
        None: No value is returned.
    """
    page = FakePage()

    app_module.main(cast(ft.Page, page))

    assert len(page.controls) == 1
    assert isinstance(page.controls[0], ft.Container)

    welcome_column = page.controls[0].content
    setup_message = welcome_column.controls[5]
    assert isinstance(setup_message, ft.Text)
    assert ".env" in setup_message.value
    assert "docs/DEVELOPMENT.md" in setup_message.value


def test_desktop_sign_in_without_oauth_config_explains_local_setup() -> None:
    """Test desktop sign in without oauth config explains local setup.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "make run" in page.dialog.content.value


def test_desktop_sign_in_starts_google_authorization(
    configured_oauth_environment: None,
) -> None:
    """Test desktop sign in starts google authorization.

    Args:
        configured_oauth_environment (None): Desktop OAuth environment fixture.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.login_called
    assert page.dialog is None


def test_desktop_sign_in_shows_oauth_start_error_details(
    configured_oauth_environment: None,
) -> None:
    """Test desktop sign in shows oauth start error details.

    Args:
        configured_oauth_environment (None): Desktop OAuth environment fixture.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    page.login_error = RuntimeError("authorization service unavailable")
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.disclaimer_accepted = True

    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))

    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "authorization service unavailable" in page.dialog.content.value


def test_login_without_access_token_shows_error_instead_of_raising() -> None:
    """Test login without access token shows error instead of raising.

    Returns:
        None: No value is returned.
    """

    class FakeAuthorization:
        """Provide the Fake Authorization test fixture."""

        async def get_token(self) -> None:
            """Perform the get token operation.

            Returns:
                None: No value is returned.
            """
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
    """Test desktop login initializes drive storage.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FakeClient:
        """Provide the Fake Client test fixture."""

        def __init__(self, access_token: str) -> None:
            """Initialize the instance.

            Args:
                access_token (str): OAuth access token used for the request.
            """
            self.access_token = access_token

    cycle = Cycle("1", date(2026, 1, 1))

    class FakeStorage:
        """Provide the Fake Storage test fixture."""

        def __init__(self, client: FakeClient) -> None:
            """Initialize the instance.

            Args:
                client (FakeClient): Drive client used for storage operations.
            """
            self.client = client

        def list_cycles(self) -> list[Cycle]:
            """Perform the list cycles operation.

            Returns:
                list[Cycle]: Items produced by the operation.
            """
            return [cycle]

        def load_preferences(self) -> UserPreferences:
            """Perform the load preferences operation.

            Returns:
                UserPreferences: Value produced by load preferences.
            """
            return UserPreferences()

    class FakeAuthorization:
        """Provide the Fake Authorization test fixture."""

        async def get_token(self) -> object:
            """Perform the get token operation.

            Returns:
                object: Value produced by get token.
            """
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
    """Test logout clears the entire drive session.

    Returns:
        None: No value is returned.
    """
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


def test_android_onboarding_does_not_request_oauth_client_secret() -> None:
    """Test android onboarding does not request oauth client secret.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    page.platform = ft.PagePlatform.ANDROID

    RotzerCalendarApp(cast(ft.Page, page))

    welcome_column = page.controls[0].content
    setup_message = welcome_column.controls[5]
    assert isinstance(setup_message, ft.Text)
    assert "zgoda na dostęp do Google Drive" in setup_message.value
    assert "GOOGLE_OAUTH_CLIENT_SECRET" not in setup_message.value


def test_app_renders_chart_and_comparison_views() -> None:
    """Test app renders chart and comparison views.

    Returns:
        None: No value is returned.
    """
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
    """Test empty chart shows clearly labeled illustrative graph.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    chart_view = app._chart_view()
    assert isinstance(chart_view, ft.Container)
    content = chart_view.content
    assert isinstance(content, ft.ListView)
    assert isinstance(content.controls[1], ft.Text)
    assert "cycle_1.json" in content.controls[1].value

    chart_card = content.controls[2]
    assert isinstance(chart_card, ft.Card)
    card_container = chart_card.content
    assert isinstance(card_container, ft.Container)
    chart_column = card_container.content
    assert isinstance(chart_column, ft.Column)
    graph = chart_column.controls[1]
    assert isinstance(graph, ft.Container)
    assert isinstance(graph.content, ft.Image)
    assert graph.content.src
    assert not app.cycles


def test_logged_in_rerender_reuses_page_shell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test logged-in rerenders replace content without rebuilding page shell.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to observe page updates.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    clean_calls: list[None] = []
    original_clean = page.clean

    def track_clean() -> None:
        """Record page cleanup calls and perform the original cleanup.

        Returns:
            None: No value is returned.
        """
        clean_calls.append(None)
        original_clean()

    monkeypatch.setattr(page, "clean", track_clean)
    app.storage = cast(GoogleDriveStorage, MemoryAppStorage())
    app.selected_tab = 3
    app._render()
    shell = page.controls[0]
    navigation_bar = page.navigation_bar
    initial_clean_calls = len(clean_calls)

    app.selected_tab = 1
    app._render()

    assert page.controls[0] is shell
    assert page.navigation_bar is navigation_bar
    assert isinstance(navigation_bar, ft.NavigationBar)
    assert navigation_bar.selected_index == 1
    assert len(clean_calls) == initial_clean_calls


@pytest.mark.parametrize("render_count", [1, 2])
def test_chart_image_cache_reuses_unchanged_cycle(
    render_count: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test chart image cache reuses unchanged cycle rendering.

    Args:
        render_count (int): Number of repeated chart builds to request.
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle(
        "cached",
        date(2026, 1, 1),
        observations=(DailyObservation(observed_on=date(2026, 1, 1)),),
    )
    calls: list[str] = []

    def fake_to_png(rendered_cycle: Cycle) -> bytes:
        """Return a small fake PNG and record its cycle identifier.

        Args:
            rendered_cycle (Cycle): Cycle selected for rendering.

        Returns:
            bytes: Encoded fake PNG content.
        """
        calls.append(rendered_cycle.cycle_id)
        return b"png"

    monkeypatch.setattr(app.exporter, "to_png", fake_to_png)

    for _ in range(render_count):
        app._chart_image(cycle, interactive=False)

    assert calls == ["cached"]


def test_chart_image_cache_evicts_least_recently_used_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test chart image cache evicts its least recently used entry.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch cache size.

    Returns:
        None: No value is returned.
    """
    monkeypatch.setattr(app_module, "_MAX_CACHED_CYCLE_CHARTS", 2)
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    cycles = [
        Cycle(cycle_id, date(2026, 1, index + 1))
        for index, cycle_id in enumerate("abc")
    ]
    calls: list[str] = []

    def fake_to_png(cycle: Cycle) -> bytes:
        """Return fake chart bytes and record the rendered cycle.

        Args:
            cycle (Cycle): Cycle selected for rendering.

        Returns:
            bytes: Encoded fake PNG content.
        """
        calls.append(cycle.cycle_id)
        return cycle.cycle_id.encode()

    monkeypatch.setattr(app.exporter, "to_png", fake_to_png)

    app._chart_image(cycles[0], interactive=False)
    app._chart_image(cycles[1], interactive=False)
    app._chart_image(cycles[0], interactive=False)
    app._chart_image(cycles[2], interactive=False)
    app._chart_image(cycles[0], interactive=False)
    app._chart_image(cycles[1], interactive=False)

    assert calls == ["a", "b", "c", "b"]


def test_comparison_chart_cache_reuses_unchanged_cycles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test comparison cache reuses a chart for unchanged cycles.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to replace rendering.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    app.cycles = [
        Cycle("first", date(2026, 1, 1)),
        Cycle("second", date(2026, 2, 1)),
    ]
    app.comparison_cycle_ids = ["first", "second"]
    calls: list[tuple[str, ...]] = []

    def fake_to_comparison_png(cycles: list[Cycle], alignment: str) -> bytes:
        """Return fake comparison bytes and record the selected cycles.

        Args:
            cycles (list[Cycle]): Cycles selected for comparison.
            alignment (str): Alignment applied to the comparison chart.

        Returns:
            bytes: Encoded fake PNG content.
        """
        calls.append(tuple(cycle.cycle_id for cycle in cycles))
        return alignment.encode()

    monkeypatch.setattr(app.exporter, "to_comparison_png", fake_to_comparison_png)

    app._comparison_view()
    app._comparison_view()

    assert calls == [("first", "second")]


def test_comparison_chart_cache_evicts_least_recently_used_entry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test comparison cache evicts its least recently used entry.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch cache size.

    Returns:
        None: No value is returned.
    """
    monkeypatch.setattr(app_module, "_MAX_CACHED_COMPARISON_CHARTS", 2)
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    cycles = [
        Cycle(cycle_id, date(2026, 1, index + 1))
        for index, cycle_id in enumerate("abcd")
    ]
    calls: list[tuple[str, ...]] = []

    def fake_to_comparison_png(selected: list[Cycle], alignment: str) -> bytes:
        """Return fake comparison bytes and record the selected cycles.

        Args:
            selected (list[Cycle]): Cycles selected for comparison.
            alignment (str): Alignment applied to the comparison chart.

        Returns:
            bytes: Encoded fake PNG content.
        """
        calls.append(tuple(cycle.cycle_id for cycle in selected))
        return alignment.encode()

    monkeypatch.setattr(app.exporter, "to_comparison_png", fake_to_comparison_png)

    app._comparison_chart_image(cycles[:2])
    app._comparison_chart_image(cycles[1:3])
    app._comparison_chart_image(cycles[:2])
    app._comparison_chart_image(cycles[2:4])
    app._comparison_chart_image(cycles[1:3])

    assert calls == [("a", "b"), ("b", "c"), ("c", "d"), ("b", "c")]


@pytest.mark.parametrize("render_fails", [False, True])
def test_cycle_chart_miss_renders_asynchronously(
    render_fails: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle chart misses render in a worker and report failures.

    Args:
        render_fails (bool): Whether the mocked renderer raises an error.
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to replace rendering.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("async", date(2026, 1, 1))
    render_calls: list[str] = []
    queued: list[Callable[[], Coroutine[Any, Any, None]]] = []

    def fake_to_png(rendered_cycle: Cycle) -> bytes:
        """Return fake chart bytes or raise a configured rendering error.

        Args:
            rendered_cycle (Cycle): Cycle selected for rendering.

        Returns:
            bytes: Encoded fake PNG content.

        Raises:
            app_module.ChartExportError: If the test configures rendering failure.
        """
        render_calls.append(rendered_cycle.cycle_id)
        if render_fails:
            raise app_module.ChartExportError("render failed")
        return b"png"

    def capture_task(
        handler: Callable[..., Coroutine[Any, Any, None]], *args: object
    ) -> None:
        """Capture the requested coroutine for explicit test execution.

        Args:
            handler (Callable[..., Coroutine[Any, Any, None]]): Coroutine handler
                scheduled by the page.
            *args (object): Arguments passed to the coroutine handler.

        Returns:
            None: No value is returned.
        """

        async def invoke() -> None:
            """Invoke the queued page task.

            Returns:
                None: No value is returned.
            """
            await handler(*args)

        queued.append(invoke)

    monkeypatch.setattr(app.exporter, "to_png", fake_to_png)
    monkeypatch.setattr(page, "run_task", capture_task, raising=False)
    chart = app._chart_image(cycle, interactive=False)
    second_chart = app._chart_image(cycle, interactive=False)

    assert isinstance(chart, ft.Container)
    assert isinstance(chart.content, ft.ProgressRing)
    assert render_calls == []
    assert isinstance(second_chart, ft.Container)
    assert len(queued) == _TWO_CYCLES

    async def run_queued_tasks() -> None:
        """Run both scheduled chart tasks concurrently.

        Returns:
            None: No value is returned.
        """
        await asyncio.gather(queued[0](), queued[1]())

    asyncio.run(run_queued_tasks())

    assert render_calls == ["async"]
    if render_fails:
        assert isinstance(chart.content, ft.Text)
        assert "Wykres jest niedostępny" in chart.content.value
        assert isinstance(second_chart.content, ft.Text)
    else:
        assert isinstance(chart.content, ft.Image)
        assert isinstance(second_chart.content, ft.Image)
        assert app._chart_cache[cycle] == b"png"


@pytest.mark.parametrize("render_fails", [False, True])
def test_comparison_chart_miss_renders_asynchronously(
    render_fails: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test comparison chart misses render in a worker and report failures.

    Args:
        render_fails (bool): Whether the mocked renderer raises an error.
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to replace rendering.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycles = [
        Cycle("first", date(2026, 1, 1)),
        Cycle("second", date(2026, 2, 1)),
    ]
    render_calls: list[tuple[str, ...]] = []
    queued: list[Callable[[], Coroutine[Any, Any, None]]] = []

    def fake_to_comparison_png(selected: list[Cycle], alignment: str) -> bytes:
        """Return fake comparison bytes or raise a configured rendering error.

        Args:
            selected (list[Cycle]): Cycles selected for comparison.
            alignment (str): Alignment applied to the comparison chart.

        Returns:
            bytes: Encoded fake PNG content.

        Raises:
            app_module.ChartExportError: If the test configures rendering failure.
        """
        render_calls.append(tuple(cycle.cycle_id for cycle in selected))
        if render_fails:
            raise app_module.ChartExportError("comparison failed")
        return alignment.encode()

    def capture_task(
        handler: Callable[..., Coroutine[Any, Any, None]], *args: object
    ) -> None:
        """Capture the requested coroutine for explicit test execution.

        Args:
            handler (Callable[..., Coroutine[Any, Any, None]]): Coroutine handler
                scheduled by the page.
            *args (object): Arguments passed to the coroutine handler.

        Returns:
            None: No value is returned.
        """

        async def invoke() -> None:
            """Invoke the queued page task.

            Returns:
                None: No value is returned.
            """
            await handler(*args)

        queued.append(invoke)

    monkeypatch.setattr(app.exporter, "to_comparison_png", fake_to_comparison_png)
    monkeypatch.setattr(page, "run_task", capture_task, raising=False)
    chart = app._comparison_chart_image(cycles)
    second_chart = app._comparison_chart_image(cycles)

    assert isinstance(chart, ft.Container)
    assert isinstance(chart.content, ft.ProgressRing)
    assert render_calls == []
    assert isinstance(second_chart, ft.Container)
    assert len(queued) == _TWO_CYCLES

    async def run_queued_tasks() -> None:
        """Run both scheduled comparison tasks concurrently.

        Returns:
            None: No value is returned.
        """
        await asyncio.gather(queued[0](), queued[1]())

    asyncio.run(run_queued_tasks())

    assert render_calls == [("first", "second")]
    if render_fails:
        assert isinstance(chart.content, ft.Text)
        assert "comparison failed" in chart.content.value
        assert isinstance(second_chart.content, ft.Text)
    else:
        assert isinstance(chart.content, ft.Image)
        assert isinstance(second_chart.content, ft.Image)
        assert (
            app._comparison_chart_cache[(tuple(cycles), app.comparison_alignment)]
            == b"cycle_day"
        )


def test_illustrative_chart_cycle_loads_cycle_1_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test illustrative chart cycle loads cycle 1 json.

    Args:
        tmp_path (Path): Temporary directory provided by pytest.
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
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
    """Test chart day controls open the selected observation date.

    Returns:
        None: No value is returned.
    """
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
    """Test chart observation rows show raw recorded values and disturbances.

    Returns:
        None: No value is returned.
    """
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


def test_observation_helpers_reuse_ordered_history_for_both_presentations() -> None:
    """Test observation rows and tiles preserve the shared chronological order.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    first_day = DailyObservation(observed_on=date(2026, 1, 1))
    second_day = DailyObservation(observed_on=date(2026, 1, 2))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(second_day, first_day),
    )
    ordered_observations = (first_day, second_day)

    rows = app._observation_rows(cycle, ordered_observations)
    row_dates: list[str] = []
    observation_row = rows[1]
    assert isinstance(observation_row, ft.Row)
    for card in observation_row.controls:
        assert isinstance(card, ft.Card)
        assert isinstance(card.content, ft.Container)
        details = card.content.content
        assert isinstance(details, ft.Column)
        date_label = details.controls[0]
        assert isinstance(date_label, ft.Text)
        row_dates.append(date_label.value)

    tiles = app._observation_tiles(cycle, ordered_observations)
    tile_dates: list[str] = []
    for tile in tiles:
        assert isinstance(tile, ft.Card)
        assert isinstance(tile.content, ft.Container)
        list_tile = tile.content.content
        assert isinstance(list_tile, ft.ListTile)
        assert isinstance(list_tile.title, ft.Text)
        tile_dates.append(list_tile.title.value)

    assert row_dates == ["Dzień 1 · 01.01.2026", "Dzień 2 · 02.01.2026"]
    assert tile_dates == ["2026-01-02", "2026-01-01"]


def test_observation_rows_show_empty_state_without_history() -> None:
    """Test observation details explain when the cycle has no entries.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))

    rows = app._observation_rows(Cycle("empty", date(2026, 1, 1)))

    assert len(rows) == 1
    assert isinstance(rows[0], ft.Text)
    assert "Zapisz obserwację" in rows[0].value


def test_chart_view_limits_initial_history_to_recent_entries() -> None:
    """Test chart view builds only the most recent observation tiles initially.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    observations = tuple(
        DailyObservation(observed_on=date(2026, 1, 1) + timedelta(days=day))
        for day in range(_SAMPLE_OBSERVATION_COUNT)
    )
    cycle = Cycle("1", date(2026, 1, 1), observations=observations)
    app.cycles = [cycle]
    app.active_cycle_id = cycle.cycle_id
    app._chart_cache[cycle] = b"cached chart"

    chart_view = app._chart_view()

    assert isinstance(chart_view, ft.Container)
    assert isinstance(chart_view.content, ft.ListView)
    controls = chart_view.content.controls
    recent_tiles = controls[6 : 6 + _RECENT_TILE_COUNT]
    assert len(recent_tiles) == _RECENT_TILE_COUNT
    tile_dates: list[str] = []
    for tile in recent_tiles:
        assert isinstance(tile, ft.Card)
        assert isinstance(tile.content, ft.Container)
        list_tile = tile.content.content
        assert isinstance(list_tile, ft.ListTile)
        assert isinstance(list_tile.title, ft.Text)
        tile_dates.append(list_tile.title.value)
    assert tile_dates == [
        (date(2026, 1, 1) + timedelta(days=day)).isoformat()
        for day in reversed(
            range(
                _SAMPLE_OBSERVATION_COUNT - _RECENT_TILE_COUNT,
                _SAMPLE_OBSERVATION_COUNT,
            )
        )
    ]
    assert isinstance(controls[6 + _RECENT_TILE_COUNT], ft.TextButton)


def test_full_observation_dialogs_build_history_only_when_opened() -> None:
    """Test on-demand dialogs retain all observation details and actions.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    observations = tuple(
        DailyObservation(observed_on=date(2026, 1, 1) + timedelta(days=day))
        for day in range(_SAMPLE_OBSERVATION_COUNT)
    )
    cycle = Cycle("1", date(2026, 1, 1), observations=observations)

    app._show_observation_details(cycle)

    details_dialog = page.dialog
    assert details_dialog is not None
    assert isinstance(details_dialog.content, ft.Container)
    detail_list = details_dialog.content.content
    assert isinstance(detail_list, ft.ListView)
    assert len(detail_list.controls) == _DETAIL_LIST_CONTROL_COUNT
    details_row = detail_list.controls[1]
    assert isinstance(details_row, ft.Row)
    assert len(details_row.controls) == _SAMPLE_OBSERVATION_COUNT

    app._show_all_observation_tiles(cycle)

    history_dialog = page.dialog
    assert history_dialog is not None
    assert isinstance(history_dialog.content, ft.Container)
    history_list = history_dialog.content.content
    assert isinstance(history_list, ft.ListView)
    assert len(history_list.controls) == _SAMPLE_OBSERVATION_COUNT


def test_scrollable_view_builds_controls_on_demand() -> None:
    """Test scrollable views configure lazy child construction.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    child = ft.Text("history entry")

    scrollable = app._scrollable([child])

    assert isinstance(scrollable, ft.Container)
    assert isinstance(scrollable.content, ft.ListView)
    assert scrollable.content.build_controls_on_demand is True
    assert scrollable.content.controls == [child]


def test_comparison_explains_missing_temperature_peak_and_open_cycle_data() -> None:
    """Test comparison explains missing temperature peak and open cycle data.

    Returns:
        None: No value is returned.
    """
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
    assert isinstance(comparison.content, ft.ListView)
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
    """Test cycle history shows completed cycle length statistics.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.cycles = [
        Cycle("1", date(2026, 1, 1), end_date=date(2026, 1, 27)),
        Cycle("2", date(2026, 2, 1), end_date=date(2026, 3, 1)),
        Cycle("3", date(2026, 3, 2)),
    ]

    history = app._cycles_view()

    assert isinstance(history, ft.Container)
    assert isinstance(history.content, ft.ListView)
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
    """Test app builds edit form for selected historical date.

    Returns:
        None: No value is returned.
    """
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
    """Test observation form uses drive preferences as entry defaults.

    Returns:
        None: No value is returned.
    """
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


def test_temperature_stepper_adjusts_validates_and_clamps_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test temperature stepper adjustment, fallback, and bounds.

    Args:
        monkeypatch (pytest.MonkeyPatch): Fixture used to replace control updates.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    temperature_input = ft.TextField(value="not-a-number")
    monkeypatch.setattr(temperature_input, "update", lambda: None)

    stepper = app._temperature_stepper(temperature_input)
    minus = cast(ft.IconButton, stepper.controls[0])
    plus = cast(ft.IconButton, stepper.controls[2])
    event = cast(Event[ft.IconButton], None)

    assert minus.on_click is not None
    assert plus.on_click is not None
    cast(Callable[[Event[ft.IconButton]], None], plus.on_click)(event)
    assert temperature_input.value == "36,55"

    temperature_input.value = "40,00"
    cast(Callable[[Event[ft.IconButton]], None], plus.on_click)(event)
    assert temperature_input.value == "40,00"

    temperature_input.value = "35,50"
    cast(Callable[[Event[ft.IconButton]], None], minus.on_click)(event)
    assert temperature_input.value == "35,50"

    temperature_input.value = "36,50"
    cast(Callable[[Event[ft.IconButton]], None], minus.on_click)(event)
    assert temperature_input.value == "36,45"


def test_settings_save_persists_measurement_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test settings save persists measurement defaults.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryPreferencesStorage:
        """Provide the Memory Preferences Storage test fixture.

        Attributes:
            saved (UserPreferences | None): Saved used by this class.
        """

        saved: UserPreferences | None = None

        def save_preferences(self, preferences: UserPreferences) -> None:
            """Perform the save preferences operation.

            Args:
                preferences (UserPreferences): Value used by save preferences.

            Returns:
                None: No value is returned.
            """
            self.saved = preferences

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryPreferencesStorage()
    app.storage = cast(GoogleDriveStorage, storage)

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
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
    """Test settings include a short drive only usage tutorial.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    view = app._settings_view()

    assert isinstance(view, ft.Container)
    assert isinstance(view.content, ft.ListView)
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
    """Test drive settings report folder and actual last successful access.

    Returns:
        None: No value is returned.
    """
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
    assert isinstance(settings.content, ft.ListView)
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
    """Test drive data deletion requires confirmation and can be cancelled.

    Returns:
        None: No value is returned.
    """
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


def test_drive_data_deletion_without_storage_reports_connection_requirement() -> None:
    """Test drive data deletion without storage reports connection requirement.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    dialog = ft.AlertDialog(open=True)

    asyncio.run(app._delete_drive_data(dialog))

    assert not dialog.open
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Połącz się z Google Drive" in page.dialog.content.value


def test_observation_deletion_requires_confirmation_and_updates_saved_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test observation deletion requires confirmation and updates saved cycle.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture.

        Attributes:
            saved_cycle (Cycle | None): Saved cycle used by this class.
        """

        saved_cycle: Cycle | None = None

        def save_cycle(self, cycle: Cycle) -> None:
            """Perform the save cycle operation.

            Args:
                cycle (Cycle): Cycle whose observations are being processed.

            Returns:
                None: No value is returned.
            """
            self.saved_cycle = cycle

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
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
    """Test cycle deletion requires confirmation and removes saved cycle.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture.

        Attributes:
            deleted_cycle_id (str | None): Deleted cycle id used by this class.
        """

        deleted_cycle_id: str | None = None

        def delete_cycle(self, cycle_id: str) -> None:
            """Perform the delete cycle operation.

            Args:
                cycle_id (str): Value used by delete cycle.

            Returns:
                None: No value is returned.
            """
            self.deleted_cycle_id = cycle_id

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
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
    """Test confirmed drive data deletion clears in memory user data.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture.

        Attributes:
            deleted: Deleted used by this class.
        """

        deleted = False

        def delete_app_data(self) -> int:
            """Perform the delete app data operation.

            Returns:
                int: Value produced by delete app data.
            """
            self.deleted = True
            return 3

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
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
    """Test drive data deletion failure reloads data and reports partial status.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture."""

        def delete_app_data(self) -> int:
            """Perform the delete app data operation.

            Returns:
                int: Value produced by delete app data.

            Raises:
                DriveStorageError: If the Drive operation fails.
            """
            raise DriveStorageError("Some files may already have been deleted; retry.")

        def list_cycles(self) -> list[Cycle]:
            """Perform the list cycles operation.

            Returns:
                list[Cycle]: Items produced by the operation.
            """
            return [Cycle("1", date(2026, 1, 1))]

        def load_preferences(self) -> UserPreferences:
            """Perform the load preferences operation.

            Returns:
                UserPreferences: Value produced by load preferences.
            """
            return UserPreferences()

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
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


def test_drive_data_deletion_failure_resets_state_when_reload_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test drive data deletion failure resets state when reload fails.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture."""

        def delete_app_data(self) -> int:
            """Perform the delete app data operation.

            Returns:
                int: Value produced by delete app data.

            Raises:
                DriveStorageError: If the Drive operation fails.
            """
            raise DriveStorageError("delete failed")

        def list_cycles(self) -> list[Cycle]:
            """Perform the list cycles operation.

            Returns:
                list[Cycle]: Items produced by the operation.

            Raises:
                DriveStorageError: If the Drive operation fails.
            """
            raise DriveStorageError("reload failed")

        def load_preferences(self) -> UserPreferences:
            """Perform the load preferences operation.

            Returns:
                UserPreferences: Default preferences.
            """
            return UserPreferences()

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, MemoryStorage())
    app.cycles = [Cycle("1", date(2026, 1, 1))]
    app.active_cycle_id = "1"
    app.last_drive_access = datetime(2026, 1, 1, tzinfo=timezone.utc)
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)
    dialog = ft.AlertDialog(open=True)

    asyncio.run(app._delete_drive_data(dialog))

    assert app.storage is None
    assert app.cycles == []
    assert app.active_cycle_id is None
    assert app.last_drive_access is None
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "delete failed" in page.dialog.content.value


def test_android_sign_in_uses_native_authorization_bridge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android sign in uses native authorization bridge.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FakeClient:
        """Provide the Fake Client test fixture."""

        def __init__(self, access_token: str) -> None:
            """Initialize the instance.

            Args:
                access_token (str): OAuth access token used for the request.
            """
            self.access_token = access_token

    class FakeStorage:
        """Provide the Fake Storage test fixture."""

        def __init__(self, client: FakeClient) -> None:
            """Initialize the instance.

            Args:
                client (FakeClient): Drive client used for storage operations.
            """
            self.client = client

        def list_cycles(self) -> list[Cycle]:
            """Perform the list cycles operation.

            Returns:
                list[Cycle]: Items produced by the operation.
            """
            return []

        def load_preferences(self) -> UserPreferences:
            """Perform the load preferences operation.

            Returns:
                UserPreferences: Value produced by load preferences.
            """
            return UserPreferences()

    async def authorize() -> str:
        """Perform the authorize operation.

        Returns:
            str: Text value produced by the operation.
        """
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


def test_android_drive_token_refresh_reuses_session_without_reauthorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test android drive token refresh reuses the session token.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FakeClient:
        """Provide the Fake Client test fixture."""

        def __init__(self) -> None:
            """Initialize the instance."""
            self.access_token = ""

        def set_access_token(self, access_token: str) -> None:
            """Perform the set access token operation.

            Args:
                access_token (str): OAuth access token used for the request.

            Returns:
                None: No value is returned.
            """
            self.access_token = access_token

    class FakeStorage:
        """Provide the Fake Storage test fixture."""

        def __init__(self) -> None:
            """Initialize the instance."""
            self.client = FakeClient()

    def unexpected_authorization() -> str:
        """Fail if Android authorization is opened during refresh.

        Returns:
            str: This function never returns.

        Raises:
            AssertionError: Always raised when unexpected authorization starts.
        """
        raise AssertionError("Android authorization should not restart on refresh")

    async def unexpected_async_authorization() -> str:
        """Fail if Android authorization is opened during refresh.

        Returns:
            str: This function never returns.

        Raises:
            AssertionError: Always raised when unexpected authorization starts.
        """
        raise AssertionError("Android authorization should not restart on refresh")

    monkeypatch.setattr(
        "rotzercalendar.ui.app.authorize_drive_access",
        unexpected_async_authorization,
    )
    page = FakePage()
    page.platform = ft.PagePlatform.ANDROID
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = FakeStorage()
    app.storage = cast(GoogleDriveStorage, storage)

    asyncio.run(app._refresh_access_token())

    assert storage.client.access_token == ""


def test_empty_cycle_and_comparison_views_render_actionable_states() -> None:
    """Test empty cycle and comparison views render actionable states.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    history = app._cycles_view()
    comparison = app._comparison_view()

    assert isinstance(history, ft.Container)
    assert isinstance(history.content, ft.Column)
    assert len(history.content.controls) == _HISTORY_EMPTY_CONTROL_COUNT
    assert isinstance(comparison, ft.Container)
    assert isinstance(comparison.content, ft.Column)
    assert len(comparison.content.controls) == _EMPTY_STATE_CONTROL_COUNT
    empty = app._empty_state("Empty", "No records")
    assert isinstance(empty, ft.Container)
    assert isinstance(empty.content, ft.Column)
    assert len(empty.content.controls) == _EMPTY_STATE_CONTROL_COUNT


def test_cycle_history_without_completed_cycles_shows_pending_statistics() -> None:
    """Test cycle history without completed cycles shows pending statistics.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.cycles = [Cycle("ongoing", date(2026, 1, 1))]

    history = app._cycles_view()

    assert isinstance(history, ft.Container)
    assert isinstance(history.content, ft.ListView)
    stats = history.content.controls[2]
    assert isinstance(stats, ft.Text)
    assert "po zakończeniu pierwszego cyklu" in stats.value


def test_comparison_view_recovers_invalid_selection_and_reports_export_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test comparison view recovers invalid selection and reports export errors.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle("2", date(2026, 2, 1)),
    ]
    app.comparison_cycle_ids = ["unknown"]
    app._comparison_view()
    assert app.comparison_cycle_ids == ["1", "2", ""]

    def fail_comparison(*_: object) -> bytes:
        """Perform the fail comparison operation.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            app_module.ChartExportError: If the operation cannot be completed.
        """
        raise app_module.ChartExportError("render unavailable")

    monkeypatch.setattr(app.exporter, "to_comparison_png", fail_comparison)
    app._clear_chart_caches()
    app.comparison_cycle_ids = ["1", "2", ""]
    comparison = app._comparison_view()
    assert isinstance(comparison, ft.Container)
    assert isinstance(comparison.content, ft.ListView)
    chart_card = next(
        control
        for control in comparison.content.controls
        if isinstance(control, ft.Card)
    )
    assert isinstance(chart_card.content, ft.Container)
    assert isinstance(chart_card.content.content, ft.Container)
    assert isinstance(chart_card.content.content.content, ft.Text)
    assert chart_card.content.content.content.value == "render unavailable"

    app.comparison_cycle_ids = ["1", "1"]
    comparison = app._comparison_view()
    assert isinstance(comparison, ft.Container)
    assert isinstance(comparison.content, ft.ListView)
    assert any(
        isinstance(control, ft.Text) and "co najmniej dwa różne cykle" in control.value
        for control in comparison.content.controls
    )


def test_comparison_controls_normalize_missing_values() -> None:
    """Test comparison controls normalize missing values.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    app._set_comparison_cycle(1, "2")
    app._set_comparison_alignment(None)

    assert app.comparison_cycle_ids == ["", "2", ""]
    assert app.comparison_alignment == "cycle_day"
    assert page.controls


def test_empty_sample_chart_shows_fallback_when_sample_file_is_unreadable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test empty sample chart shows fallback when sample file is unreadable.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))

    def fail_sample() -> Cycle:
        """Perform the fail sample operation.

        Returns:
            Cycle: Value produced by fail sample.

        Raises:
            OSError: If the sample cycle cannot be read.
        """
        raise OSError("sample file missing")

    monkeypatch.setattr(app_module, "_illustrative_chart_cycle", fail_sample)
    chart = app._chart_view()

    assert isinstance(chart, ft.Container)
    assert isinstance(chart.content, ft.ListView)
    card = chart.content.controls[2]
    assert isinstance(card, ft.Card)
    assert isinstance(card.content, ft.Container)
    card_content = card.content.content
    assert isinstance(card_content, ft.Column)
    assert isinstance(card_content.controls[1], ft.Text)
    assert "assets/cycle_1.json" in card_content.controls[1].value


def test_chart_image_falls_back_when_chart_export_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test chart image falls back when chart export fails.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))

    def fail_export(_: Cycle) -> bytes:
        """Perform the fail export operation.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            app_module.ChartExportError: If the operation cannot be completed.
        """
        raise app_module.ChartExportError("chart broken")

    monkeypatch.setattr(app.exporter, "to_png", fail_export)

    chart = app._chart_image(cycle)

    assert isinstance(chart, ft.Container)
    assert isinstance(chart.content, ft.Text)
    assert "Wykres jest niedostępny" in chart.content.value


def test_observation_tiles_summarize_mucus_and_disturbed_measurements() -> None:
    """Test observation tiles summarize mucus and disturbed measurements.

    Returns:
        None: No value is returned.
    """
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
                temperature_disturbances=frozenset({TemperatureDisturbance.OTHER}),
                mucus_sensation=MucusSensation.MOIST,
            ),
        ),
    )

    tile = app._observation_tiles(cycle)[0]
    assert isinstance(tile, ft.Card)
    card_content = tile.content
    assert isinstance(card_content, ft.Container)
    list_tile = card_content.content
    assert isinstance(list_tile, ft.ListTile)
    assert list_tile.subtitle is not None
    assert isinstance(list_tile.subtitle, ft.Text)
    assert "Wilgotno" in list_tile.subtitle.value
    assert "pomiar zaburzony" in list_tile.subtitle.value


def test_observation_form_save_button_builds_form_data() -> None:
    """Test observation form save button builds form data.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    captured: list[tuple[object, ...]] = []
    app._save_observation = lambda *args: captured.append(args)  # type: ignore[method-assign]
    cycle = Cycle("1", date(2026, 1, 1))
    app._show_observation_form(cycle=cycle, selected_date=date(2026, 1, 2))
    assert page.dialog is not None
    save_button = next(
        action for action in page.dialog.actions if isinstance(action, ft.FilledButton)
    )
    assert save_button.on_click is not None
    cast(Callable[..., object], save_button.on_click)(None)

    assert len(captured) == 1
    assert captured[0][0] == cycle
    assert isinstance(captured[0][3], app_module.ObservationFormData)
    assert captured[0][3].observed_on == "2026-01-02"


def test_save_observation_creates_cycle_with_all_form_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save observation creates cycle with all form values.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryAppStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))
    form = app_module.ObservationFormData(
        observed_on="2026-01-01",
        temperature="36,55",
        measured_at="06:45",
        site=TemperatureSite.RECTUM.value,
        bleeding=Bleeding.MODERATE.value,
        sensation=MucusSensation.MOIST.value,
        position=CervixPosition.HIGH.value,
        consistency=CervixConsistency.SOFT.value,
        opening=CervixOpening.OPEN.value,
        qualities=frozenset({MucusQuality.STRETCHY}),
        disturbances=frozenset({TemperatureDisturbance.OTHER}),
        mucus_peak=True,
        ovulation_pain=True,
        breast_symptom=True,
        intercourse=True,
        lh_test_positive=True,
        notes="  note  ",
    )
    dialog = ft.AlertDialog(open=True)

    asyncio.run(app._save_observation(None, True, None, form, dialog))

    saved = storage.saved_cycles[0]
    observation = saved.observations[0]
    assert saved.cycle_id == "1"
    assert observation.temperature_c == Decimal("36.55")
    assert observation.measured_at == time(6, 45)
    assert observation.temperature_site is TemperatureSite.RECTUM
    assert observation.bleeding is Bleeding.MODERATE
    assert observation.mucus_sensation is MucusSensation.MOIST
    assert observation.mucus_qualities == frozenset({MucusQuality.STRETCHY})
    assert observation.temperature_disturbances == frozenset(
        {TemperatureDisturbance.OTHER}
    )
    assert observation.mucus_peak
    assert observation.ovulation_pain
    assert observation.breast_symptom
    assert observation.intercourse
    assert observation.lh_test_positive
    assert observation.notes == "note"
    assert app.cycles == [saved]
    assert app.active_cycle_id == saved.cycle_id
    assert not dialog.open


def test_save_observation_updates_existing_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save observation updates existing cycle.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    storage = MemoryAppStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))
    existing = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(DailyObservation(date(2026, 1, 1), notes="old"),),
    )
    app.cycles = [existing]
    form = _observation_form(temperature="36.50", site=TemperatureSite.MOUTH.value)

    asyncio.run(
        app._save_observation(
            existing, False, existing.observations[0], form, ft.AlertDialog(open=True)
        )
    )

    assert storage.saved_cycles[0].cycle_id == "1"
    assert storage.saved_cycles[0].observations[0].temperature_c == Decimal("36.50")
    assert app.cycles == storage.saved_cycles


def test_save_observation_keeps_new_cycle_when_closing_previous_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save observation keeps new cycle when closing previous fails.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    previous_cycle = Cycle("1", date(2026, 1, 1))
    app.cycles = [previous_cycle]
    storage = MemoryAppStorage()
    storage.save_error_at = 2
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))

    asyncio.run(
        app._save_observation(
            None,
            True,
            None,
            _observation_form(
                observed_on="2026-02-01",
                bleeding=Bleeding.MODERATE.value,
            ),
            ft.AlertDialog(open=True),
        )
    )

    assert storage.saved_cycles[0].cycle_id == "2"
    assert storage.saved_cycles[1].end_date == date(2026, 1, 31)
    assert app.cycles[-1] == storage.saved_cycles[0]
    assert app.cycles[0] == previous_cycle
    assert app.active_cycle_id == "2"
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "nie udało się zamknąć poprzedniego cyklu" in page.dialog.content.value


def test_save_observation_successfully_closes_previous_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save observation successfully closes previous cycle.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    previous_cycle = Cycle("1", date(2026, 1, 1))
    app.cycles = [previous_cycle]
    storage = MemoryAppStorage()
    app.storage = cast(GoogleDriveStorage, storage)
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))

    asyncio.run(
        app._save_observation(
            None,
            True,
            None,
            _observation_form(
                observed_on="2026-02-01",
                bleeding=Bleeding.MODERATE.value,
            ),
            ft.AlertDialog(open=True),
        )
    )

    assert {cycle.cycle_id for cycle in app.cycles} == {"1", "2"}
    assert next(cycle for cycle in app.cycles if cycle.cycle_id == "1").end_date == (
        date(2026, 1, 31)
    )
    assert app.active_cycle_id == "2"
    assert len(storage.saved_cycles) == _TWO_CYCLES


@pytest.mark.parametrize(
    ("form", "new_cycle", "message"),
    [
        (_observation_form(observed_on="invalid"), False, "Invalid isoformat"),
        (_observation_form(temperature="not-a-number"), False, "ConversionSyntax"),
        (
            _observation_form(bleeding=Bleeding.NONE.value),
            True,
            "zapisz obserwację z krwawieniem",
        ),
    ],
)
def test_save_observation_reports_invalid_form_values(
    form: app_module.ObservationFormData,
    new_cycle: bool,
    message: str,
) -> None:
    """Test save observation reports invalid form values.

    Args:
        form (app_module.ObservationFormData): Values submitted by the observation
            form.
        new_cycle (bool): Whether the observation starts a new cycle.
        message (str): Expected portion of the error message.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))

    asyncio.run(app._save_observation(None, new_cycle, None, form, ft.AlertDialog()))

    assert app.page.dialog is not None
    assert isinstance(app.page.dialog.content, ft.Text)
    assert message in app.page.dialog.content.value


def test_save_observation_reports_drive_errors_and_prior_cycle_save_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save observation reports drive errors and prior cycle save failure.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))
    form = _observation_form(bleeding=Bleeding.LIGHT.value)
    dialog = ft.AlertDialog(open=True)
    asyncio.run(app._save_observation(None, True, None, form, dialog))
    assert app.page.dialog is not None
    assert isinstance(app.page.dialog.content, ft.Text)
    assert "Google Drive is not connected" in app.page.dialog.content.value

    storage = MemoryAppStorage()
    storage.save_error_at = 2
    app.storage = cast(GoogleDriveStorage, storage)
    previous = Cycle(
        "old",
        date(2025, 12, 1),
        observations=(DailyObservation(date(2025, 12, 31)),),
    )
    app.cycles = [previous]
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))
    dialog = ft.AlertDialog(open=True)
    asyncio.run(
        app._save_observation(
            None,
            True,
            None,
            _observation_form(observed_on="2026-01-01", bleeding=Bleeding.LIGHT.value),
            dialog,
        )
    )
    assert not dialog.open
    assert app.active_cycle_id == "1"
    assert len(app.cycles) == _TWO_CYCLES
    assert app.page.dialog is not None
    assert isinstance(app.page.dialog.content, ft.Text)
    assert "nie udało się zamknąć poprzedniego cyklu" in app.page.dialog.content.value


def test_google_login_handles_oauth_event_errors_and_missing_authorization() -> None:
    """Test google login handles oauth event errors and missing authorization.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.loading = True
    asyncio.run(
        app._on_login(cast(ft.Event[ft.Page], SimpleNamespace(error="oauth failed")))
    )
    assert app.loading is False
    assert page.dialog is not None

    page.dialog = None
    app.loading = True
    asyncio.run(app._on_login(cast(ft.Event[ft.Page], SimpleNamespace(error=None))))
    assert app.loading is False
    assert page.dialog is not None


def test_google_login_reports_drive_initialization_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test google login reports drive initialization errors.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FakeAuthorization:
        """Provide the Fake Authorization test fixture."""

        async def get_token(self) -> object:
            """Perform the get token operation.

            Returns:
                object: Value produced by get token.
            """
            return SimpleNamespace(access_token="valid-token")

    page = FakePage()
    page.auth = FakeAuthorization()
    app = RotzerCalendarApp(cast(ft.Page, page))
    monkeypatch.setattr(
        app,
        "_initialize_drive_storage",
        lambda _: (_ for _ in ()).throw(DriveStorageError("drive failed")),
    )

    asyncio.run(app._on_login(cast(ft.Event[ft.Page], SimpleNamespace(error=None))))

    assert app.storage is None
    assert app.loading is False
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "drive failed" in page.dialog.content.value


def test_save_preferences_reports_unavailable_inputs_and_invalid_values() -> None:
    """Test save preferences reports unavailable inputs and invalid values.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))
    assert page.dialog is not None

    app.storage = cast(GoogleDriveStorage, MemoryAppStorage())
    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Nie można odczytać" in page.dialog.content.value

    app._settings_view()
    assert app.preference_time_input is not None
    assert app.preference_site_dropdown is not None
    app.preference_time_input.value = "bad"
    app.preference_site_dropdown.value = TemperatureSite.MOUTH.value
    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Sprawdź godzinę" in page.dialog.content.value

    app.preference_time_input.value = "06:30"
    app.preference_site_dropdown.value = None
    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Wybierz domyślne miejsce" in page.dialog.content.value


def test_save_preferences_reports_drive_write_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test save preferences reports drive write failure.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FailingPreferencesStorage(MemoryAppStorage):
        """Provide the Failing Preferences Storage test fixture."""

        def save_preferences(self, _: UserPreferences) -> None:
            """Perform the save preferences operation.

            Returns:
                None: No value is returned.

            Raises:
                DriveStorageError: If the Drive operation fails.
            """
            raise DriveStorageError("write failed")

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, FailingPreferencesStorage())
    app._settings_view()
    assert app.preference_time_input is not None
    assert app.preference_site_dropdown is not None
    app.preference_time_input.value = "06:30"
    app.preference_site_dropdown.value = TemperatureSite.MOUTH.value
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))

    asyncio.run(app._save_preferences(cast(Event[ft.Button], None)))

    assert app.loading is False
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "write failed" in page.dialog.content.value


def test_sign_in_requires_disclaimer_and_reports_android_authorization_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test sign in requires disclaimer and reports android authorization failure.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))
    assert page.dialog is not None

    async def fail_authorization() -> str:
        """Perform the fail authorization operation.

        Returns:
            str: Text value produced by the operation.

        Raises:
            app_module.AndroidAuthorizationError: If the operation cannot be completed.
        """
        raise app_module.AndroidAuthorizationError("native failed")

    monkeypatch.setattr(app_module, "authorize_drive_access", fail_authorization)
    page.platform = ft.PagePlatform.ANDROID
    app.disclaimer_accepted = True
    asyncio.run(app._on_sign_in(cast(Event[ft.Button], None)))
    assert app.loading is False
    assert app.storage is None
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "native failed" in page.dialog.content.value


def test_disclaimer_sign_out_and_token_refresh_lifecycle() -> None:
    """Test disclaimer sign out and token refresh lifecycle.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    event = SimpleNamespace(control=SimpleNamespace(value=True))
    app._on_disclaimer_change(cast(Event[ft.Checkbox], event))
    assert app.disclaimer_accepted

    app.storage = cast(GoogleDriveStorage, MemoryAppStorage())
    asyncio.run(app._on_sign_out(cast(Event[ft.OutlinedButton], None)))
    assert page.logout_called
    assert app.storage is None

    android_page = FakePage()
    android_page.platform = ft.PagePlatform.ANDROID
    android_app = RotzerCalendarApp(cast(ft.Page, android_page))
    asyncio.run(android_app._on_sign_out(cast(Event[ft.OutlinedButton], None)))
    assert not android_page.logout_called

    with pytest.raises(DriveStorageError, match="not connected"):
        asyncio.run(app._refresh_access_token())

    class Token:
        """Provide the Token test fixture.

        Attributes:
            access_token: Access token used by this class.
        """

        access_token = "desktop-token"

    class Authorization:
        """Provide the Authorization test fixture."""

        async def get_token(self) -> Token:
            """Perform the get token operation.

            Returns:
                Token: Value produced by get token.
            """
            return Token()

    class Client:
        """Provide the Client test fixture.

        Attributes:
            access_token: Access token used by this class.
        """

        access_token = ""

        def set_access_token(self, value: str) -> None:
            """Perform the set access token operation.

            Args:
                value (str): Value supplied for validation.

            Returns:
                None: No value is returned.
            """
            self.access_token = value

    class Storage:
        """Provide the Storage test fixture.

        Attributes:
            client: Google Drive client used by this storage instance.
        """

        client = Client()

    page.auth = Authorization()
    app.storage = cast(GoogleDriveStorage, Storage())
    asyncio.run(app._refresh_access_token())
    assert app.storage.client.access_token == "desktop-token"

    page.auth = None
    with pytest.raises(DriveStorageError, match="not connected"):
        asyncio.run(app._refresh_access_token())


def test_navigation_and_cycle_selection_update_selected_tab() -> None:
    """Test navigation and cycle selection update selected tab.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app._on_tab_change(
        cast(
            Event[ft.NavigationBar],
            SimpleNamespace(control=SimpleNamespace(selected_index=_SECOND_TAB)),
        )
    )
    assert app.selected_tab == _SECOND_TAB
    app._select_cycle("selected")
    assert app.active_cycle_id == "selected"
    assert app.selected_tab == 0


def test_observation_and_cycle_deletion_report_missing_storage() -> None:
    """Test observation and cycle deletion report missing storage.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))
    dialog = ft.AlertDialog(open=True)
    observation = DailyObservation(date(2026, 1, 1))
    asyncio.run(app._delete_observation(cycle, observation, dialog))
    assert not dialog.open
    assert page.dialog is not None

    dialog = ft.AlertDialog(open=True)
    asyncio.run(app._delete_cycle(cycle, dialog))
    assert not dialog.open
    assert page.dialog is not None


def test_observation_deletion_failure_reloads_cycles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test observation deletion failure reloads cycles.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    observation = DailyObservation(date(2026, 1, 1))
    cycle = Cycle("1", date(2026, 1, 1), observations=(observation,))
    storage = MemoryAppStorage()
    storage.cycles = [cycle]
    storage.save_error_at = 1
    app.storage = cast(GoogleDriveStorage, storage)
    app.cycles = [cycle]
    app.active_cycle_id = cycle.cycle_id
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))

    asyncio.run(app._delete_observation(cycle, observation, ft.AlertDialog(open=True)))

    assert app.storage is storage
    assert app.cycles == [cycle]
    assert app.active_cycle_id == cycle.cycle_id
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "Nie udało się usunąć wpisu" in page.dialog.content.value


def test_cycle_deletion_without_remaining_cycles_clears_active_cycle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle deletion without remaining cycles clears active cycle.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class MemoryStorage:
        """Provide the Memory Storage test fixture."""

        def delete_cycle(self, _: str) -> None:
            """Perform the delete cycle operation.

            Returns:
                None: No value is returned.
            """
            return

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))
    app.cycles = [cycle]
    app.active_cycle_id = cycle.cycle_id
    app.storage = cast(GoogleDriveStorage, MemoryStorage())
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    asyncio.run(app._delete_cycle(cycle, ft.AlertDialog(open=True)))

    assert app.cycles == []
    assert app.active_cycle_id is None


def test_cycle_deletion_failure_reloads_data_then_resets_if_reload_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle deletion failure reloads data then resets if reload fails.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    cycle = Cycle("1", date(2026, 1, 1))
    storage = MemoryAppStorage()
    storage.cycles = [cycle]
    storage.delete_error = DriveStorageError("delete failed")
    app.storage = cast(GoogleDriveStorage, storage)
    app.cycles = [cycle]
    app.active_cycle_id = cycle.cycle_id

    async def token_refresh() -> None:
        """Perform the token refresh operation.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if storage.delete_error is not None:
            raise DriveStorageError("refresh failed")

    monkeypatch.setattr(app, "_refresh_access_token", token_refresh)
    asyncio.run(app._delete_cycle(cycle, ft.AlertDialog(open=True)))

    assert app.storage is None
    assert app.cycles == []
    assert app.active_cycle_id is None
    assert app.last_drive_access is None
    assert page.dialog is not None


def test_cycle_reload_selects_no_active_cycle_when_storage_is_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle reload selects no active cycle when storage is empty.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
        return

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.cycles = [Cycle("1", date(2026, 1, 1))]
    app.active_cycle_id = "1"
    app.storage = cast(GoogleDriveStorage, MemoryAppStorage())
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)

    asyncio.run(app._reload_cycles_after_delete_failure(app.storage))

    assert app.cycles == []
    assert app.active_cycle_id is None
    assert app.last_drive_access is not None


def test_cycle_export_validates_selection_and_exports_pdf_png_and_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle export validates selection and exports pdf png and all.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))
    assert page.dialog is not None

    storage = MemoryAppStorage()
    first = Cycle("1", date(2026, 1, 1))
    second = Cycle("2", date(2026, 2, 1))
    app.storage = cast(GoogleDriveStorage, storage)
    app.cycles = [first, second]
    app.export_cycle_id = "missing"
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))
    assert page.dialog is not None

    class Exporter:
        """Provide the Exporter test fixture."""

        def to_pdf(self, _: Cycle) -> bytes:
            """Perform the to pdf operation.

            Returns:
                bytes: Encoded output produced by the operation.
            """
            return b"pdf"

        def to_png(self, _: Cycle) -> bytes:
            """Perform the to png operation.

            Returns:
                bytes: Encoded output produced by the operation.
            """
            return b"png"

        def to_pdf_collection(self, _: list[Cycle]) -> bytes:
            """Perform the to pdf collection operation.

            Returns:
                bytes: Encoded output produced by the operation.
            """
            return b"all pdf"

        def to_png_collection(self, _: list[Cycle]) -> bytes:
            """Perform the to png collection operation.

            Returns:
                bytes: Encoded output produced by the operation.
            """
            return b"all png"

    async def skip_token_refresh() -> None:
        """Perform the skip token refresh operation.

        Returns:
            None: No value is returned.
        """
        return

    app.exporter = cast(app_module.CycleChartExporter, Exporter())
    monkeypatch.setattr(app, "_refresh_access_token", skip_token_refresh)
    app.export_cycle_id = "1"
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))
    app.export_format = "png"
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))
    app.export_scope = "all"
    app.export_format = "pdf"
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))
    app.export_format = "png"
    asyncio.run(app._on_export(cast(Event[ft.Button], None)))

    assert [item[0] for item in storage.saved_exports] == [
        "cykl_1.pdf",
        "cykl_1.png",
        "wszystkie_cykle.pdf",
        "wszystkie_cykle.png",
    ]
    assert storage.saved_exports[-1][1] == "image/png"


def test_cycle_export_reports_storage_and_renderer_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test cycle export reports storage and renderer failures.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """

    class FailingStorage(MemoryAppStorage):
        """Provide the Failing Storage test fixture."""

        def save_export(self, *_: object) -> None:
            """Perform the save export operation.

            Returns:
                None: No value is returned.

            Raises:
                DriveStorageError: If the Drive operation fails.
            """
            raise DriveStorageError("upload failed")

    class FailingExporter:
        """Provide the Failing Exporter test fixture."""

        def to_pdf(self, _: Cycle) -> bytes:
            """Perform the to pdf operation.

            Returns:
                bytes: Encoded output produced by the operation.

            Raises:
                RuntimeError: If the configured test failure occurs.
            """
            raise RuntimeError("render failed")

        def to_png(self, _: Cycle) -> bytes:
            """Perform the to png operation.

            Returns:
                bytes: Encoded output produced by the operation.
            """
            return b"png"

    page = FakePage()
    app = RotzerCalendarApp(cast(ft.Page, page))
    app.storage = cast(GoogleDriveStorage, FailingStorage())
    app.cycles = [Cycle("1", date(2026, 1, 1))]
    app.export_cycle_id = "1"
    app.exporter = cast(app_module.CycleChartExporter, FailingExporter())
    monkeypatch.setattr(app, "_refresh_access_token", lambda: asyncio.sleep(0))

    asyncio.run(app._on_export(cast(Event[ft.Button], None)))

    assert app.loading is False
    assert page.dialog is not None
    assert isinstance(page.dialog.content, ft.Text)
    assert "render failed" in page.dialog.content.value


def test_comparison_export_setters_normalize_empty_values() -> None:
    """Test comparison export setters normalize empty values.

    Returns:
        None: No value is returned.
    """
    app = RotzerCalendarApp(cast(ft.Page, FakePage()))

    app._set_export_cycle(None)
    app._set_export_scope(None)
    app._set_export_format(None)

    assert app.export_cycle_id == ""
    assert app.export_scope == "current"
    assert app.export_format == "pdf"
