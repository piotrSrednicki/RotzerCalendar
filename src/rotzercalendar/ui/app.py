"""Flet application shell and cycle workflows."""

from __future__ import annotations

import asyncio
import os
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path
from typing import Mapping, Sequence, TypeVar, cast

import flet as ft
from flet.auth.providers import GoogleOAuthProvider
from flet.controls.control_event import Event
from loguru import logger

from rotzercalendar.constants import (
    BACKGROUND_COLOR as _BACKGROUND,
)
from rotzercalendar.constants import (
    DEFAULT_OAUTH_REDIRECT_URL,
    FOLDER_NAME,
)
from rotzercalendar.constants import (
    MAX_COMPARISON_CYCLES as _MAX_COMPARISON_CYCLES,
)
from rotzercalendar.constants import (
    MIN_COMPARISON_CYCLES as _MIN_COMPARISON_CYCLES,
)
from rotzercalendar.constants import (
    SAGE_COLOR as _SAGE,
)
from rotzercalendar.constants import (
    TERRACOTTA_COLOR as _TERRACOTTA,
)
from rotzercalendar.constants import (
    TEXT_COLOR as _TEXT,
)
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
from rotzercalendar.services.android_authorization import (
    AndroidAuthorizationError,
    authorize_drive_access,
)
from rotzercalendar.services.chart_export import ChartExportError, CycleChartExporter
from rotzercalendar.services.cycle_workflow import start_cycle, upsert_observation
from rotzercalendar.services.drive_storage import (
    DriveStorageError,
    GoogleDriveClient,
    GoogleDriveStorage,
)

_CARD = "#FFFFFF"
_MAX_CACHED_CYCLE_CHARTS = 8
_MAX_CACHED_COMPARISON_CHARTS = 4
_MAX_RECENT_OBSERVATION_TILES = 10
_MUTED = "#657268"
_CARD_BORDER = "#E5E8E1"
_MAX_CONTENT_WIDTH = 960

_BLEEDING_LABELS = {
    Bleeding.NONE: "Brak",
    Bleeding.SPOTTING: "Plamienie",
    Bleeding.LIGHT: "Skąpe",
    Bleeding.MODERATE: "Umiarkowane",
    Bleeding.HEAVY: "Obfite",
}
_SITE_LABELS = {
    TemperatureSite.MOUTH: "Usta",
    TemperatureSite.VAGINA: "Pochwa",
    TemperatureSite.RECTUM: "Odbyt",
}
_SENSATION_LABELS = {
    MucusSensation.DRY: "Sucho",
    MucusSensation.MOIST: "Wilgotno",
    MucusSensation.SLIPPERY_OR_WET: "Ślisko / mokro",
    MucusSensation.CAREFUL_OBSERVATION: "Wnikliwa obserwacja",
}
_QUALITY_LABELS = {
    MucusQuality.CLOUDY: "Mętny",
    MucusQuality.WHITISH: "Białawy",
    MucusQuality.YELLOWISH: "Żółtawy",
    MucusQuality.CREAMY: "Kremowy",
    MucusQuality.STICKY_OR_THICK: "Lepki / gęsty",
    MucusQuality.CLEAR_OR_GLASSY: "Przejrzysty / szklisty",
    MucusQuality.STRETCHY: "Rozciągliwy",
    MucusQuality.EGG_WHITE_LIKE: "Jak białko jaja",
}
_DISTURBANCE_LABELS = {
    TemperatureDisturbance.ILLNESS_OR_FEVER: "Choroba / gorączka",
    TemperatureDisturbance.ALCOHOL: "Alkohol",
    TemperatureDisturbance.LATE_BEDTIME: "Późne pójście spać",
    TemperatureDisturbance.SHORT_OR_INTERRUPTED_SLEEP: "Krótki lub przerywany sen",
    TemperatureDisturbance.THERMOMETER_CHANGE: "Zmiana termometru",
    TemperatureDisturbance.OTHER: "Inne",
}
EnumType = TypeVar("EnumType", bound=StrEnum)
_SAMPLE_CYCLE_PATH = Path(__file__).resolve().parents[3] / "assets" / "cycle_1.json"


@dataclass(slots=True)
class ObservationFormData:
    """Values collected by the observation-entry dialog.

    Attributes:
        observed_on (str): Calendar date on which the observation was recorded.
        temperature (str): Temperature entered for the daily observation.
        measured_at (str): Local time at which the temperature was measured.
        site (str | None): Body site selected for the temperature measurement.
        bleeding (str | None): Bleeding category recorded for the day.
        sensation (str | None): Cervical-mucus sensation selected for the day.
        position (str | None): Cervix position selected for the day.
        consistency (str | None): Cervix consistency selected for the day.
        opening (str | None): Cervix opening selected for the day.
        qualities (frozenset[MucusQuality]): Cervical-mucus qualities selected for
            the day.
        disturbances (frozenset[TemperatureDisturbance]): Factors that may affect the
            temperature reading.
        mucus_peak (bool): Whether the day was marked as the mucus peak.
        ovulation_pain (bool): Whether ovulation pain was recorded.
        breast_symptom (bool): Whether breast symptoms were recorded.
        intercourse (bool): Whether intercourse was recorded.
        lh_test_positive (bool): Whether an LH test was positive.
        notes (str): Free-text notes recorded for the cycle or observation.
    """

    observed_on: str
    temperature: str
    measured_at: str
    site: str | None
    bleeding: str | None
    sensation: str | None
    position: str | None
    consistency: str | None
    opening: str | None
    qualities: frozenset[MucusQuality]
    disturbances: frozenset[TemperatureDisturbance]
    mucus_peak: bool
    ovulation_pain: bool
    breast_symptom: bool
    intercourse: bool
    lh_test_positive: bool
    notes: str


def _illustrative_chart_cycle() -> Cycle:
    """Load the local sample cycle used for the unsigned-in chart preview.

    Returns:
        Cycle: Sample cycle loaded for the unsigned-in chart preview.
    """
    return Cycle.from_json(_SAMPLE_CYCLE_PATH.read_text(encoding="utf-8"))


def _google_provider() -> GoogleOAuthProvider | None:
    """Perform the google provider operation.

    Returns:
        GoogleOAuthProvider | None: GoogleOAuthProvider value, or None when
            unavailable.
    """
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    redirect_url = os.getenv("GOOGLE_OAUTH_REDIRECT_URL", DEFAULT_OAUTH_REDIRECT_URL)
    return GoogleOAuthProvider(client_id, client_secret, redirect_url)


class RotzerCalendarApp:
    """App-level state and view handlers; clinical rule calculations are absent."""

    def __init__(self, page: ft.Page) -> None:
        """Initialize the application state and configure its Flet page.

        Args:
            page (ft.Page): Flet page configured by the application.
        """
        self.page = page
        self.provider = _google_provider()
        self.storage: GoogleDriveStorage | None = None
        self.last_drive_access: datetime | None = None
        self.cycles: list[Cycle] = []
        self.preferences = UserPreferences()
        self.preference_time_input: ft.TextField | None = None
        self.preference_site_dropdown: ft.Dropdown | None = None
        self.active_cycle_id: str | None = None
        self.comparison_cycle_ids: list[str] = []
        self.comparison_alignment = "cycle_day"
        self.selected_tab = 0
        self.disclaimer_accepted = False
        self.loading = False
        self.export_scope = "current"
        self.export_format = "pdf"
        self.export_cycle_id = ""
        self.exporter = CycleChartExporter()
        self._chart_cache: OrderedDict[Cycle, bytes] = OrderedDict()
        self._comparison_chart_cache: OrderedDict[
            tuple[tuple[Cycle, ...], str], bytes
        ] = OrderedDict()
        self._cycle_chart_tasks: dict[Cycle, asyncio.Task[bytes]] = {}
        self._comparison_chart_tasks: dict[
            tuple[tuple[Cycle, ...], str], asyncio.Task[bytes]
        ] = {}
        self._main_content: ft.Container | None = None
        self._navigation_bar: ft.NavigationBar | None = None
        page.title = "RotzerCalendar"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.theme = ft.Theme(
            color_scheme_seed=_SAGE,
            font_family="SansSerif",
        )
        page.fonts = {
            "SansSerif": "assets/fonts/SansSerif-Regular.ttf",
        }
        page.bgcolor = _BACKGROUND
        page.padding = 0
        page.locale_configuration = ft.LocaleConfiguration(
            supported_locales=[ft.Locale("pl", "PL")],
            current_locale=ft.Locale("pl", "PL"),
        )
        page.on_login = self._on_login
        page.on_logout = self._on_logout
        self._render()

    def _render(self) -> None:
        """Perform the render operation.

        Returns:
            None: No value is returned.
        """
        if self.storage is None:
            self.page.clean()
            self._main_content = None
            self._navigation_bar = None
            self.page.appbar = None
            self.page.navigation_bar = None
            self.page.add(self._welcome_view())
            self.page.update()
            return

        views = [
            self._chart_view,
            self._cycles_view,
            self._comparison_view,
            self._settings_view,
        ]
        active_view = views[self.selected_tab]()
        if self._main_content is not None and self._navigation_bar is not None:
            self._navigation_bar.selected_index = self.selected_tab
            self._main_content.content = active_view
            self.page.update()
            return

        self.page.clean()
        self.page.appbar = ft.AppBar(
            title=ft.Text(
                "RotzerCalendar",
                color=_TEXT,
                weight=ft.FontWeight.W_600,
                size=19,
            ),
            bgcolor=_BACKGROUND,
            elevation=0,
            center_title=False,
            actions=[
                ft.IconButton(
                    icon=ft.Icons.CLOUD_DONE,
                    tooltip="Połączono z Google Drive",
                    icon_color=_SAGE,
                )
            ],
        )
        self._navigation_bar = ft.NavigationBar(
            selected_index=self.selected_tab,
            bgcolor=_CARD,
            indicator_color="#E2E9E1",
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.SHOW_CHART, label="Wykres"),
                ft.NavigationBarDestination(
                    icon=ft.Icons.CALENDAR_MONTH, label="Cykle"
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.COMPARE_ARROWS, label="Porównaj"
                ),
                ft.NavigationBarDestination(icon=ft.Icons.SETTINGS, label="Ustawienia"),
            ],
            on_change=self._on_tab_change,
        )
        self.page.navigation_bar = self._navigation_bar
        self._main_content = ft.Container(content=active_view, expand=True)
        self.page.add(self._main_content)
        self.page.update()

    def _welcome_view(self) -> ft.Control:
        """Perform the welcome view operation.

        Returns:
            ft.Control: Value produced by welcome view.
        """
        self.disclaimer_checkbox = ft.Checkbox(
            label=(
                "Rozumiem, że aplikacja służy do zapisywania obserwacji i nie "
                "diagnozuje ani nie gwarantuje zapobiegania ciąży."
            ),
            value=self.disclaimer_accepted,
            on_change=self._on_disclaimer_change,
        )
        title = ft.Text(
            "Twoje obserwacje, w jednym miejscu",
            size=30,
            weight=ft.FontWeight.W_600,
            color=_TEXT,
        )
        sign_in = ft.FilledButton(
            "Zaloguj przez Google i połącz Dysk",
            icon=ft.Icons.CLOUD_DONE,
            on_click=self._on_sign_in,
            disabled=self.loading,
            width=380,
        )
        if self.page.platform == ft.PagePlatform.ANDROID:
            setup_message = (
                "Połączenie z internetem i zgoda na dostęp do Google Drive są "
                "wymagane, aby odczytywać i zapisywać dane."
            )
        elif self.provider is None:
            setup_message = (
                "Aby zalogować się na komputerze, skonfiguruj lokalny plik .env "
                "zgodnie z docs/DEVELOPMENT.md (GOOGLE_OAUTH_CLIENT_ID i "
                "GOOGLE_OAUTH_CLIENT_SECRET)."
            )
        else:
            setup_message = (
                "Połączenie z internetem i Google Drive jest wymagane, aby "
                "odczytywać i zapisywać dane."
            )
        return ft.Container(
            expand=True,
            bgcolor=_BACKGROUND,
            padding=32,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                [
                    ft.Container(height=24),
                    ft.Icon(ft.Icons.SHOW_CHART, size=48, color=_SAGE),
                    title,
                    ft.Text(
                        "Zapisuj codzienne obserwacje i przeglądaj historię cykli.",
                        color=_MUTED,
                        size=16,
                    ),
                    self._card(
                        ft.Column(
                            [
                                ft.Text(
                                    "Ważna informacja",
                                    size=17,
                                    weight=ft.FontWeight.W_600,
                                    color=_TEXT,
                                ),
                                ft.Text(
                                    "RotzerCalendar jest edukacyjnym dziennikiem "
                                    "obserwacji. Nie jest wyrobem medycznym i nie "
                                    "diagnozuje, nie leczy ani nie zapobiega ciąży "
                                    "lub chorobom.",
                                    color=_TEXT,
                                ),
                                self.disclaimer_checkbox,
                            ],
                            spacing=12,
                        )
                    ),
                    ft.Text(setup_message, color=_MUTED),
                    sign_in,
                    ft.Text(
                        "Zapisane dane znajdują się wyłącznie na Twoim Dysku Google.",
                        color=_MUTED,
                        size=13,
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=18,
            ),
        )

    def _chart_view(self) -> ft.Control:
        """Perform the chart view operation.

        Returns:
            ft.Control: Value produced by chart view.
        """
        cycle = self._active_cycle()
        if cycle is None:
            try:
                sample_chart = self._chart_image(
                    _illustrative_chart_cycle(), interactive=False
                )
            except (OSError, ValueError) as error:
                logger.warning("Could not load sample cycle from JSON: {}", error)
                sample_chart = ft.Text(
                    "Nie można wczytać przykładowego cyklu z pliku "
                    "assets/cycle_1.json. "
                    "Sprawdź, czy plik istnieje i zawiera prawidłowy cykl.",
                    color=_MUTED,
                )
            return self._scrollable(
                [
                    ft.Text(
                        "Nie masz jeszcze zapisanego cyklu.",
                        size=23,
                        weight=ft.FontWeight.W_600,
                        color=_TEXT,
                    ),
                    ft.Text(
                        "Poniższy wykres jest wyłącznie ilustracją opartą na danych "
                        "z pliku assets/cycle_1.json. "
                        "Nie został zapisany na Dysku Google.",
                        color=_MUTED,
                    ),
                    self._card(
                        ft.Column(
                            [
                                ft.Text(
                                    "Przykładowy wykres temperatury",
                                    size=17,
                                    weight=ft.FontWeight.W_600,
                                    color=_TEXT,
                                ),
                                sample_chart,
                                ft.Text(
                                    "Przykładowe wartości nie są normą ani "
                                    "wskazówką medyczną. Zapisz własne obserwacje, "
                                    "aby zobaczyć swój wykres.",
                                    color=_MUTED,
                                    size=12,
                                ),
                            ]
                        )
                    ),
                    ft.FilledButton(
                        "Rozpocznij cykl",
                        icon=ft.Icons.ADD,
                        on_click=lambda _: self._show_observation_form(new_cycle=True),
                    ),
                ]
            )
        observations = tuple(
            sorted(cycle.observations, key=lambda item: item.observed_on)
        )
        latest = observations[-1] if observations else None
        day = (
            (date.today() - cycle.start_date).days + 1
            if cycle.start_date <= date.today()
            else 1
        )
        items: list[ft.Control] = [
            ft.Text(
                f"Cykl {cycle.cycle_id} · dzień {day}",
                size=23,
                weight=ft.FontWeight.W_600,
                color=_TEXT,
            ),
            ft.Text(f"Rozpoczęty {cycle.start_date.isoformat()}", color=_MUTED),
        ]
        if latest and latest.temperature_c is not None:
            items.append(
                self._card(
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("Ostatnia temperatura", color=_MUTED),
                                    ft.Text(
                                        f"{latest.temperature_c:.2f} °C",
                                        size=28,
                                        color=_SAGE,
                                        weight=ft.FontWeight.W_600,
                                    ),
                                ],
                                expand=True,
                            ),
                            ft.Text(
                                latest.measured_at.strftime("%H:%M")
                                if latest.measured_at
                                else "",
                                color=_MUTED,
                            ),
                        ]
                    )
                )
            )
        items.append(
            self._card(
                ft.Column(
                    [
                        ft.Text(
                            "Temperatura i obserwacje",
                            size=17,
                            weight=ft.FontWeight.W_600,
                            color=_TEXT,
                        ),
                        self._chart_image(cycle),
                        ft.TextButton(
                            "Pokaż szczegółowe dane wszystkich dni",
                            icon=ft.Icons.LIST_ALT,
                            on_click=lambda _: self._show_observation_details(cycle),
                        ),
                        ft.Text(
                            "Wykres przedstawia zapisane pomiary. Puste markery "
                            "oznaczają pomiary oznaczone jako zaburzone; nie są "
                            "oceną medyczną.",
                            color=_MUTED,
                            size=12,
                        ),
                    ]
                )
            )
        )
        items.append(
            ft.FilledButton(
                "Dodaj obserwację",
                icon=ft.Icons.ADD,
                on_click=lambda _: self._show_observation_form(cycle=cycle),
            )
        )
        items.append(
            ft.FilledButton(
                "Rozpocznij nowy cykl",
                icon=ft.Icons.CALENDAR_MONTH,
                on_click=lambda _: self._show_observation_form(new_cycle=True),
                style=ft.ButtonStyle(
                    bgcolor="#E7ECE6",
                    color=_SAGE,
                ),
            )
        )
        if cycle.observations:
            items.extend(
                [
                    ft.Text(
                        "Ostatnie wpisy",
                        size=18,
                        weight=ft.FontWeight.W_600,
                        color=_TEXT,
                    ),
                    *self._observation_tiles(
                        cycle, observations[-_MAX_RECENT_OBSERVATION_TILES:]
                    ),
                ]
            )
            if len(observations) > _MAX_RECENT_OBSERVATION_TILES:
                items.append(
                    ft.TextButton(
                        f"Pokaż wszystkie wpisy ({len(observations)})",
                        icon=ft.Icons.HISTORY,
                        on_click=lambda _: self._show_all_observation_tiles(cycle),
                    )
                )
        return self._scrollable(items)

    def _observation_rows(
        self,
        cycle: Cycle,
        observations: Sequence[DailyObservation] | None = None,
    ) -> list[ft.Control]:
        """Perform the observation rows operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            observations (Sequence[DailyObservation] | None): Chronologically
                ordered observations to reuse, or None to sort the cycle values.

        Returns:
            list[ft.Control]: Items produced by the operation.
        """
        ordered_observations = (
            sorted(cycle.observations, key=lambda item: item.observed_on)
            if observations is None
            else observations
        )
        if not ordered_observations:
            return [
                ft.Text(
                    "Zapisz obserwację, aby zobaczyć szczegóły dni pod wykresem.",
                    color=_MUTED,
                )
            ]

        day_columns: list[ft.Control] = []
        for observation in ordered_observations:
            day_number = (observation.observed_on - cycle.start_date).days + 1
            details: list[ft.Control] = [
                ft.Text(f"Dzień {day_number} · {observation.observed_on:%d.%m.%Y}"),
                ft.Text(
                    "Temperatura: "
                    + (
                        f"{observation.temperature_c:.2f} °C"
                        + (
                            f", {observation.measured_at:%H:%M}"
                            if observation.measured_at is not None
                            else ""
                        )
                        + (
                            f", {_SITE_LABELS[observation.temperature_site]}"
                            if observation.temperature_site is not None
                            else ""
                        )
                        if observation.temperature_c is not None
                        else "brak wpisu"
                    )
                ),
                ft.Text(f"Krwawienie: {_BLEEDING_LABELS[observation.bleeding]}"),
                ft.Text(
                    "Odczucie śluzu: "
                    + (
                        _SENSATION_LABELS[observation.mucus_sensation]
                        if observation.mucus_sensation is not None
                        else "brak wpisu"
                    )
                ),
                ft.Text(
                    "Jakość śluzu: "
                    + (
                        ", ".join(
                            _QUALITY_LABELS[quality]
                            for quality in sorted(
                                observation.mucus_qualities, key=lambda item: item.value
                            )
                        )
                        if observation.mucus_qualities
                        else "brak wpisu"
                    )
                ),
            ]
            if observation.cervix_position is not None:
                details.append(
                    ft.Text(
                        "Położenie szyjki: "
                        + {
                            CervixPosition.LOW: "Nisko",
                            CervixPosition.MEDIUM: "Średnio",
                            CervixPosition.HIGH: "Wysoko",
                        }[observation.cervix_position]
                    )
                )
            if observation.cervix_consistency is not None:
                details.append(
                    ft.Text(
                        "Twardość szyjki: "
                        + {
                            CervixConsistency.FIRM: "Twarda",
                            CervixConsistency.MEDIUM: "Średnia",
                            CervixConsistency.SOFT: "Miękka",
                        }[observation.cervix_consistency]
                    )
                )
            if observation.cervix_opening is not None:
                details.append(
                    ft.Text(
                        "Otwarcie szyjki: "
                        + {
                            CervixOpening.CLOSED: "Zamknięta",
                            CervixOpening.SLIGHTLY_OPEN: "Lekko otwarta",
                            CervixOpening.OPEN: "Otwarta",
                        }[observation.cervix_opening]
                    )
                )
            if observation.temperature_disturbances:
                details.append(
                    ft.Text(
                        "Zakłócenia pomiaru: "
                        + ", ".join(
                            _DISTURBANCE_LABELS[disturbance]
                            for disturbance in sorted(
                                observation.temperature_disturbances,
                                key=lambda item: item.value,
                            )
                        )
                    )
                )
            if observation.mucus_peak:
                details.append(ft.Text("Ręcznie oznaczono dzień szczytu śluzu"))
            secondary_observations = [
                ("Ból owulacyjny", observation.ovulation_pain),
                ("Objaw piersiowy", observation.breast_symptom),
                ("Współżycie", observation.intercourse),
                ("Test LH", observation.lh_test_positive),
            ]
            for label, value in secondary_observations:
                if value is not None:
                    display_value = (
                        ("dodatni" if value else "ujemny")
                        if label == "Test LH"
                        else ("tak" if value else "nie")
                    )
                    details.append(ft.Text(f"{label}: {display_value}"))
            if observation.notes:
                details.append(ft.Text(f"Notatka: {observation.notes}"))
            day_columns.append(
                self._card(
                    ft.Column(
                        details,
                        spacing=6,
                        width=220,
                    )
                )
            )
        return [
            ft.Text("Zapisane obserwacje według dnia cyklu", color=_MUTED),
            ft.Row(day_columns, scroll=ft.ScrollMode.AUTO, spacing=8),
        ]

    def _cycles_view(self) -> ft.Control:
        """Perform the cycles view operation.

        Returns:
            ft.Control: Value produced by cycles view.
        """
        if not self.cycles:
            return self._empty_state(
                "Brak historii cykli.",
                "Zapisz pierwszy dzień krwawienia, aby rozpocząć.",
                ft.FilledButton(
                    "Rozpocznij cykl",
                    icon=ft.Icons.ADD,
                    on_click=lambda _: self._show_observation_form(new_cycle=True),
                ),
            )
        items: list[ft.Control] = [
            ft.Text(
                "Historia cykli",
                size=23,
                weight=ft.FontWeight.W_600,
                color=_TEXT,
            ),
            ft.Text(
                f"Zapisane cykle: {len(self.cycles)}",
                color=_MUTED,
            ),
        ]
        completed_cycles = sorted(
            (cycle for cycle in self.cycles if cycle.end_date is not None),
            key=lambda cycle: cycle.start_date,
        )
        recent_cycles = completed_cycles[-6:]
        if recent_cycles:
            lengths = [
                (cycle.end_date - cycle.start_date).days + 1
                for cycle in recent_cycles
                if cycle.end_date is not None
            ]
            average_length = f"{sum(lengths) / len(lengths):.1f}".replace(".", ",")
            items.append(
                ft.Text(
                    f"Średnia długość ostatnich {len(lengths)} zakończonych "
                    f"cykli: {average_length} dni · zakres: "
                    f"{min(lengths)}–{max(lengths)} dni",
                    color=_MUTED,
                )
            )
        else:
            items.append(
                ft.Text(
                    "Statystyki długości pojawią się po zakończeniu pierwszego cyklu.",
                    color=_MUTED,
                )
            )
        for cycle in reversed(self.cycles):
            end_date_text = (
                cycle.end_date.isoformat() if cycle.end_date is not None else "trwa"
            )
            cycle_status = (
                f"Zakończony · {(cycle.end_date - cycle.start_date).days + 1} dni"
                if cycle.end_date is not None
                else "Trwa"
            )
            items.append(
                self._card(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(
                                        f"Cykl {cycle.cycle_id}",
                                        size=18,
                                        weight=ft.FontWeight.W_600,
                                        color=_TEXT,
                                        expand=True,
                                    ),
                                    ft.Text(
                                        f"{len(cycle.observations)} dni z wpisami",
                                        color=_MUTED,
                                    ),
                                ]
                            ),
                            ft.Text(
                                f"{cycle.start_date.isoformat()} – {end_date_text}",
                                color=_MUTED,
                            ),
                            ft.Text(cycle_status, color=_MUTED),
                            ft.Row(
                                [
                                    ft.TextButton(
                                        "Otwórz wykres",
                                        icon=ft.Icons.SHOW_CHART,
                                        on_click=lambda _, value=cycle.cycle_id: (
                                            self._select_cycle(value)
                                        ),
                                    ),
                                    ft.TextButton(
                                        "Dodaj / edytuj wpis",
                                        icon=ft.Icons.EDIT,
                                        on_click=lambda _, value=cycle: (
                                            self._show_observation_form(cycle=value)
                                        ),
                                    ),
                                    ft.TextButton(
                                        "Usuń cykl",
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        on_click=lambda _, value=cycle: (
                                            self._confirm_delete_cycle(value)
                                        ),
                                        style=ft.ButtonStyle(color=_TERRACOTTA),
                                        disabled=self.loading,
                                    ),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=8,
                    )
                )
            )
        return self._scrollable(items)

    def _comparison_view(self) -> ft.Control:
        """Perform the comparison view operation.

        Returns:
            ft.Control: Value produced by comparison view.
        """
        if len(self.cycles) < _MIN_COMPARISON_CYCLES:
            return self._empty_state(
                "Do porównania potrzebujesz co najmniej dwóch cykli.",
                "Zapisuj obserwacje, aby zbudować historię.",
            )
        sorted_cycles = sorted(self.cycles, key=lambda item: item.start_date)
        available_ids = {cycle.cycle_id for cycle in sorted_cycles}
        selected_ids = [
            cycle_id
            for cycle_id in self.comparison_cycle_ids
            if cycle_id in available_ids
        ]
        if len(selected_ids) < _MIN_COMPARISON_CYCLES:
            selected_ids = [cycle.cycle_id for cycle in sorted_cycles[-2:]]
            self.comparison_cycle_ids = [*selected_ids, ""]
        selected = [cycle for cycle in sorted_cycles if cycle.cycle_id in selected_ids][
            :3
        ]
        cycle_options = [
            ft.DropdownOption(key="none", text="Pomiń"),
            *[
                ft.DropdownOption(key=cycle.cycle_id, text=f"Cykl {cycle.cycle_id}")
                for cycle in sorted_cycles
            ],
        ]
        selectors: list[ft.Control] = []
        for index in range(_MAX_COMPARISON_CYCLES):
            selection = (
                self.comparison_cycle_ids[index]
                if index < len(self.comparison_cycle_ids)
                else ""
            )
            selectors.append(
                ft.Dropdown(
                    label=f"Cykl {index + 1}",
                    value=selection or "none",
                    options=cycle_options,
                    on_select=lambda event, slot=index: self._set_comparison_cycle(
                        slot, event.control.value
                    ),
                )
            )
        alignment = ft.Dropdown(
            label="Wyrównanie",
            value=self.comparison_alignment,
            options=[
                ft.DropdownOption(key="cycle_day", text="Dzień cyklu"),
                ft.DropdownOption(key="mucus_peak", text="Dzień szczytu śluzu"),
            ],
            on_select=lambda event: self._set_comparison_alignment(event.control.value),
        )
        items: list[ft.Control] = [
            ft.Text(
                "Porównanie cykli",
                size=23,
                weight=ft.FontWeight.W_600,
                color=_TEXT,
            ),
            ft.Text(
                "Wybierz cykle. Ta wersja zestawia zapisane temperatury i długości "
                "obserwacji; nie wyznacza dni płodnych.",
                color=_MUTED,
            ),
            *selectors,
            alignment,
        ]
        if len(selected) >= _MIN_COMPARISON_CYCLES:
            items.append(self._card(self._comparison_chart_image(selected)))
        else:
            items.append(
                ft.Text(
                    "Wybierz co najmniej dwa różne cykle, aby zobaczyć wykres.",
                    color=_MUTED,
                )
            )
        for cycle in selected:
            temperature_count = sum(
                item.temperature_c is not None for item in cycle.observations
            )
            comparison_status = f"Pomiary temperatury: {temperature_count}"
            if temperature_count == 0:
                comparison_status += " · Brak pomiarów temperatury do porównania."
            if self.comparison_alignment == "mucus_peak" and not any(
                item.mucus_peak for item in cycle.observations
            ):
                comparison_status += (
                    " · Brak oznaczonego szczytu śluzu; nie można wyrównać tego cyklu."
                )
            if cycle.end_date is None:
                comparison_status += (
                    " · Cykl trwa; jego długość nie jest jeszcze znana."
                )
            items.extend(
                [
                    ft.Text(f"Cykl {cycle.cycle_id}", color=_TEXT, size=17),
                    self._chart_image(cycle),
                    ft.Text(
                        f"Rozpoczęcie: {cycle.start_date.isoformat()} · "
                        f"{comparison_status}",
                        color=_MUTED,
                    ),
                ]
            )
        return self._scrollable(items)

    def _comparison_chart_image(self, cycles: list[Cycle]) -> ft.Control:
        """Build a comparison chart control and render cache misses asynchronously.

        Args:
            cycles (list[Cycle]): Cycles selected for comparison.

        Returns:
            ft.Control: Cached chart image or a loading control.
        """
        cache_key = (tuple(cycles), self.comparison_alignment)
        png = self._comparison_chart_cache.get(cache_key)
        if png is not None:
            self._comparison_chart_cache.move_to_end(cache_key)
            return self._comparison_chart_control(png)

        placeholder = self._chart_placeholder()
        self.page.run_task(
            self._load_comparison_chart,
            cycles,
            self.comparison_alignment,
            placeholder,
        )
        return placeholder

    async def _load_comparison_chart(
        self, cycles: list[Cycle], alignment: str, placeholder: ft.Container
    ) -> None:
        """Render a comparison chart in a worker and update its placeholder.

        Args:
            cycles (list[Cycle]): Cycles selected for comparison.
            alignment (str): Alignment applied to the comparison chart.
            placeholder (ft.Container): Loading control replaced after rendering.

        Returns:
            None: No value is returned.
        """
        cache_key = (tuple(cycles), alignment)
        task = self._comparison_chart_tasks.get(cache_key)
        if task is None:
            task = asyncio.create_task(
                asyncio.to_thread(self.exporter.to_comparison_png, cycles, alignment)
            )
            self._comparison_chart_tasks[cache_key] = task
        try:
            png = await task
        except ChartExportError as error:
            logger.warning("Cycle comparison chart unavailable: {}", error)
            placeholder.content = ft.Text(str(error), color=_TERRACOTTA)
        else:
            if self._comparison_chart_cache.get(cache_key) is None:
                self._store_comparison_chart(tuple(cycles), alignment, png)
            placeholder.content = self._comparison_chart_control(png)
        finally:
            if self._comparison_chart_tasks.get(cache_key) is task:
                del self._comparison_chart_tasks[cache_key]
        self.page.update()

    def _store_comparison_chart(
        self, cycles: tuple[Cycle, ...], alignment: str, png: bytes
    ) -> None:
        """Store a comparison chart and evict the least recently used entry if needed.

        Args:
            cycles (tuple[Cycle, ...]): Cycles included in the chart.
            alignment (str): Alignment applied to the chart.
            png (bytes): Rendered comparison chart image.

        Returns:
            None: No value is returned.
        """
        self._comparison_chart_cache[(cycles, alignment)] = png
        if len(self._comparison_chart_cache) > _MAX_CACHED_COMPARISON_CHARTS:
            self._comparison_chart_cache.popitem(last=False)

    @staticmethod
    def _chart_placeholder() -> ft.Container:
        """Create a fixed-size loading control for an asynchronously rendered chart.

        Returns:
            ft.Container: Loading indicator with reserved chart dimensions.
        """
        return ft.Container(
            content=ft.ProgressRing(),
            width=760,
            height=480,
        )

    @staticmethod
    def _comparison_chart_control(png: bytes) -> ft.Image:
        """Create an image control for a rendered comparison chart.

        Args:
            png (bytes): Rendered comparison chart image.

        Returns:
            ft.Image: Comparison chart image control.
        """
        return ft.Image(
            src=png,
            fit=ft.BoxFit.CONTAIN,
            width=760,
            height=480,
            error_content=ft.Text("Nie udało się wyświetlić wykresu porównawczego."),
        )

    def _set_comparison_cycle(self, slot: int, cycle_id: str | None) -> None:
        """Perform the set comparison cycle operation.

        Args:
            slot (int): Value used by set comparison cycle.
            cycle_id (str | None): Value used by set comparison cycle.

        Returns:
            None: No value is returned.
        """
        while len(self.comparison_cycle_ids) < _MAX_COMPARISON_CYCLES:
            self.comparison_cycle_ids.append("")
        self.comparison_cycle_ids[slot] = cycle_id or ""
        self._render()

    def _set_comparison_alignment(self, alignment: str | None) -> None:
        """Perform the set comparison alignment operation.

        Args:
            alignment (str | None): Alignment used to compare cycle charts.

        Returns:
            None: No value is returned.
        """
        self.comparison_alignment = alignment or "cycle_day"
        self._render()

    def _settings_view(self) -> ft.Control:
        """Perform the settings view operation.

        Returns:
            ft.Control: Value produced by settings view.
        """
        self.preference_time_input = ft.TextField(
            label="Domyślna godzina pomiaru",
            value=self.preferences.default_measurement_time.strftime("%H:%M"),
            keyboard_type=ft.KeyboardType.DATETIME,
            disabled=self.loading,
        )
        self.preference_site_dropdown = self._enum_dropdown(
            "Domyślne miejsce pomiaru",
            _SITE_LABELS,
            default=self.preferences.default_temperature_site,
        )
        self.preference_site_dropdown.disabled = self.loading
        cycle_options = [
            ft.DropdownOption(key=cycle.cycle_id, text=f"Cykl {cycle.cycle_id}")
            for cycle in self.cycles
        ]
        export_cycle = ft.Dropdown(
            label="Cykl do eksportu",
            options=cycle_options,
            value=self.export_cycle_id
            or (self.cycles[-1].cycle_id if self.cycles else None),
            on_select=lambda event: self._set_export_cycle(event.control.value),
            disabled=not self.cycles,
        )
        scope = ft.Dropdown(
            label="Zakres",
            value=self.export_scope,
            options=[
                ft.DropdownOption(key="current", text="Jeden cykl"),
                ft.DropdownOption(key="all", text="Wszystkie cykle"),
            ],
            on_select=lambda event: self._set_export_scope(event.control.value),
        )
        export_format = ft.Dropdown(
            label="Format",
            value=self.export_format,
            options=[
                ft.DropdownOption(key="pdf", text="PDF"),
                ft.DropdownOption(key="png", text="PNG"),
            ],
            on_select=lambda event: self._set_export_format(event.control.value),
        )
        export_button = ft.FilledButton(
            "Eksportuj na Dysk Google",
            icon=ft.Icons.FILE_DOWNLOAD_OUTLINED,
            on_click=self._on_export,
            disabled=not self.cycles or self.loading,
        )
        return self._scrollable(
            [
                ft.Text(
                    "Ustawienia",
                    size=23,
                    weight=ft.FontWeight.W_600,
                    color=_TEXT,
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Dane i konto",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            ft.Text(
                                self._drive_status_text(),
                                color=_MUTED,
                            ),
                            ft.Text(
                                f"Folder aplikacji: /{FOLDER_NAME}/",
                                color=_MUTED,
                            ),
                            ft.OutlinedButton(
                                "Odłącz konto",
                                icon=ft.Icons.LOGOUT,
                                on_click=self._on_sign_out,
                            ),
                            ft.OutlinedButton(
                                "Usuń moje dane aplikacji z Dysku",
                                icon=ft.Icons.DELETE_OUTLINE,
                                on_click=self._confirm_delete_drive_data,
                                disabled=self.storage is None or self.loading,
                                style=ft.ButtonStyle(color=_TERRACOTTA),
                            ),
                        ]
                    )
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Pomiary",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            self.preference_time_input,
                            self.preference_site_dropdown,
                            ft.FilledButton(
                                "Zapisz ustawienia pomiaru",
                                icon=ft.Icons.SAVE_OUTLINED,
                                on_click=lambda event: self.page.run_task(
                                    self._save_preferences, event
                                ),
                                disabled=self.loading,
                            ),
                            ft.Text(
                                "Ustawienia są zapisywane na Twoim Dysku Google.",
                                color=_MUTED,
                            ),
                        ],
                        spacing=12,
                    )
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Jak korzystać z aplikacji",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            ft.Text(
                                "1. Zapisz pierwszy dzień krwawienia, aby "
                                "rozpocząć cykl.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "2. Dodawaj codzienne obserwacje. Zapis "
                                "wymaga połączenia z Google Drive.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "3. Otwórz wykres lub historię cykli, aby "
                                "przeglądać i edytować zapisane dni.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "4. W zakładce Porównaj zestaw od dwóch do "
                                "trzech cykli.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "5. Wybierz PNG lub PDF w sekcji Eksport, "
                                "aby zapisać wykresy na swoim Dysku Google.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "Aplikacja jest dziennikiem obserwacji, nie "
                                "diagnozuje ani nie udziela porad medycznych.",
                                color=_MUTED,
                            ),
                        ],
                        spacing=8,
                    )
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Przypomnienia",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            ft.Text(
                                "Powiadomienia Android nie są jeszcze dostępne. "
                                "Aplikacja nie zaplanowała żadnego przypomnienia.",
                                color=_MUTED,
                            ),
                        ]
                    )
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Eksport",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            scope,
                            export_cycle,
                            export_format,
                            export_button,
                        ],
                        spacing=12,
                    )
                ),
                self._card(
                    ft.Column(
                        [
                            ft.Text(
                                "Informacje",
                                size=18,
                                weight=ft.FontWeight.W_600,
                                color=_TEXT,
                            ),
                            ft.Text(
                                "Aplikacja zapisuje obserwacje i pokazuje je na "
                                "wykresie. Nie udziela porad ani diagnoz.",
                                color=_MUTED,
                            ),
                            ft.Text(
                                "Polityka prywatności jest wersją roboczą i nie "
                                "została opublikowana. Gotowa polityka będzie "
                                "dostępna przed wydaniem aplikacji.",
                                color=_MUTED,
                            ),
                        ]
                    )
                ),
            ]
        )

    def _drive_status_text(self) -> str:
        """Perform the drive status text operation.

        Returns:
            str: Text value produced by the operation.
        """
        if self.storage is None:
            return "Google Drive nie jest połączony. Zaloguj się, aby otworzyć dane."
        if self.last_drive_access is None:
            return (
                "Połączenie z Google Drive jest skonfigurowane. "
                "Brak udanego odczytu lub zapisu w tej sesji."
            )
        return (
            "Google Drive połączony w tej sesji. Ostatni udany dostęp: "
            f"{self.last_drive_access.astimezone().strftime('%Y-%m-%d %H:%M')}."
        )

    def _mark_drive_access(self) -> None:
        """Perform the mark drive access operation.

        Returns:
            None: No value is returned.
        """
        self.last_drive_access = datetime.now().astimezone()

    def _clear_chart_caches(self) -> None:
        """Clear rendered cycle and comparison charts after data changes.

        Returns:
            None: No value is returned.
        """
        self._chart_cache.clear()
        self._comparison_chart_cache.clear()

    def _confirm_delete_drive_data(self, _: Event[ft.OutlinedButton]) -> None:
        """Perform the confirm delete drive data operation.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog

        def cancel(_: Event[ft.TextButton]) -> None:
            """Perform the cancel operation.

            Returns:
                None: No value is returned.
            """
            self._close_dialog(dialog)

        def confirm(_: Event[ft.Button]) -> None:
            """Perform the confirm operation.

            Returns:
                None: No value is returned.
            """
            self.page.run_task(self._delete_drive_data, dialog)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Trwale usunąć dane aplikacji?"),
            content=ft.Text(
                "Z Dysku Google zostaną trwale usunięte pliki cykli, ustawienia "
                "i eksporty RotzerCalendar z folderu aplikacji. Inne pliki w tym "
                "folderze pozostaną. Ta operacja nie usuwa konta Google ani nie "
                "cofa zgody OAuth. Nie można jej cofnąć."
            ),
            actions=[
                ft.TextButton("Anuluj", on_click=cancel),
                ft.FilledButton(
                    "Usuń dane aplikacji",
                    icon=ft.Icons.DELETE_FOREVER,
                    on_click=confirm,
                    style=ft.ButtonStyle(bgcolor=_TERRACOTTA, color=_CARD),
                ),
            ],
        )
        self.page.show_dialog(dialog)

    async def _delete_drive_data(self, dialog: ft.AlertDialog) -> None:
        """Perform the delete drive data operation.

        Args:
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.
        """
        if self.storage is None:
            self._close_dialog(dialog)
            self._show_message("Połącz się z Google Drive, aby usunąć dane aplikacji.")
            return
        storage = self.storage
        self.loading = True
        self._render()
        try:
            await self._refresh_access_token()
            await asyncio.to_thread(storage.delete_app_data)
            self._clear_chart_caches()
            self.cycles = []
            self.preferences = UserPreferences()
            self.active_cycle_id = None
            self._mark_drive_access()
            self.loading = False
            self._close_dialog(dialog)
            self._render()
            self._show_message(
                "Dane aplikacji zostały usunięte z Dysku Google. Konto Google "
                "pozostaje połączone; uprawnienia możesz cofnąć w ustawieniach "
                "konta Google."
            )
        except (DriveStorageError, AndroidAuthorizationError) as error:
            self.loading = False
            logger.warning("Drive app data deletion failed: {}", error)
            try:
                await self._refresh_access_token()
                self._clear_chart_caches()
                cycles, preferences = await asyncio.gather(
                    asyncio.to_thread(storage.list_cycles),
                    asyncio.to_thread(storage.load_preferences),
                )
                self.cycles = cycles
                self.preferences = preferences
                self._mark_drive_access()
            except (DriveStorageError, AndroidAuthorizationError) as refresh_error:
                logger.warning(
                    "Could not reload app data after deletion failure: {}",
                    refresh_error,
                )
                self.storage = None
                self.cycles = []
                self.preferences = UserPreferences()
                self.active_cycle_id = None
                self.last_drive_access = None
            self._close_dialog(dialog)
            self._render()
            self._show_message(f"Nie udało się dokończyć usuwania danych. {error}")

    def _resolve_observation_date(
        self,
        cycle: Cycle | None,
        new_cycle: bool,
        selected_date: date | None,
    ) -> date:
        """Perform the resolve observation date operation.

        Args:
            cycle (Cycle | None): Cycle whose observations are being processed.
            new_cycle (bool): Whether the observation starts a new cycle.
            selected_date (date | None): Date selected for the observation.

        Returns:
            date: Value produced by resolve observation date.
        """
        if selected_date is not None:
            return selected_date
        resolved = date.today()
        if cycle is not None and not new_cycle:
            resolved = max(
                (item.observed_on for item in cycle.observations),
                default=resolved,
            )
        return resolved

    def _show_observation_form(
        self,
        cycle: Cycle | None = None,
        new_cycle: bool = False,
        selected_date: date | None = None,
    ) -> None:
        """Perform the show observation form operation.

        Args:
            cycle (Cycle | None): Cycle whose observations are being processed.
            new_cycle (bool): Whether the observation starts a new cycle.
            selected_date (date | None): Date selected for the observation.

        Returns:
            None: No value is returned.
        """
        cycle = cycle or self._active_cycle()
        existing: DailyObservation | None = None
        selected_date = self._resolve_observation_date(cycle, new_cycle, selected_date)
        date_input = ft.TextField(
            label="Data (RRRR-MM-DD)",
            value=selected_date.isoformat(),
            keyboard_type=ft.KeyboardType.DATETIME,
        )
        temperature_input = ft.TextField(
            label="Temperatura °C (35,50–40,00)",
            keyboard_type=ft.KeyboardType.NUMBER,
            text_align=ft.TextAlign.CENTER,
            expand=True,
        )
        temperature_stepper = self._temperature_stepper(temperature_input)
        time_input = ft.TextField(
            label="Godzina pomiaru (GG:MM)",
            value=self.preferences.default_measurement_time.strftime("%H:%M"),
        )
        site_dropdown = self._enum_dropdown(
            "Miejsce pomiaru",
            _SITE_LABELS,
            default=self.preferences.default_temperature_site,
        )
        bleeding_dropdown = self._enum_dropdown(
            "Krwawienie",
            _BLEEDING_LABELS,
            default=Bleeding.NONE,
        )
        sensation_dropdown = self._enum_dropdown(
            "Odczucie śluzu",
            _SENSATION_LABELS,
        )
        position_dropdown = self._enum_dropdown(
            "Położenie szyjki",
            {
                CervixPosition.LOW: "Nisko",
                CervixPosition.MEDIUM: "Średnio",
                CervixPosition.HIGH: "Wysoko",
            },
        )
        consistency_dropdown = self._enum_dropdown(
            "Twardość szyjki",
            {
                CervixConsistency.FIRM: "Twarda",
                CervixConsistency.MEDIUM: "Średnia",
                CervixConsistency.SOFT: "Miękka",
            },
        )
        opening_dropdown = self._enum_dropdown(
            "Otwarcie szyjki",
            {
                CervixOpening.CLOSED: "Zamknięta",
                CervixOpening.SLIGHTLY_OPEN: "Lekko otwarta",
                CervixOpening.OPEN: "Otwarta",
            },
        )
        quality_checks = {
            quality: ft.Checkbox(label=label)
            for quality, label in _QUALITY_LABELS.items()
        }
        disturbance_checks = {
            disturbance: ft.Checkbox(label=label)
            for disturbance, label in _DISTURBANCE_LABELS.items()
        }
        mucus_peak = ft.Checkbox(label="Oznacz jako dzień szczytu śluzu")
        ovulation_pain = ft.Checkbox(label="Ból owulacyjny")
        breast_symptom = ft.Checkbox(label="Objaw piersiowy")
        intercourse = ft.Checkbox(label="Współżycie")
        lh_test = ft.Checkbox(label="Dodatni test LH")
        notes_input = ft.TextField(
            label="Notatki", multiline=True, min_lines=2, max_lines=4
        )

        if cycle is not None and not new_cycle:
            existing = next(
                (
                    item
                    for item in cycle.observations
                    if item.observed_on == selected_date
                ),
                None,
            )
        if existing:
            date_input.value = existing.observed_on.isoformat()
            temperature_input.value = (
                str(existing.temperature_c)
                if existing.temperature_c is not None
                else ""
            )
            time_input.value = (
                existing.measured_at.strftime("%H:%M") if existing.measured_at else ""
            )
            site_dropdown.value = (
                existing.temperature_site.value if existing.temperature_site else None
            )
            bleeding_dropdown.value = existing.bleeding.value
            sensation_dropdown.value = (
                existing.mucus_sensation.value if existing.mucus_sensation else None
            )
            position_dropdown.value = (
                existing.cervix_position.value if existing.cervix_position else None
            )
            consistency_dropdown.value = (
                existing.cervix_consistency.value
                if existing.cervix_consistency
                else None
            )
            opening_dropdown.value = (
                existing.cervix_opening.value if existing.cervix_opening else None
            )
            for quality, checkbox in quality_checks.items():
                checkbox.value = quality in existing.mucus_qualities
            for disturbance, checkbox in disturbance_checks.items():
                checkbox.value = disturbance in existing.temperature_disturbances
            mucus_peak.value = existing.mucus_peak
            ovulation_pain.value = existing.ovulation_pain is True
            breast_symptom.value = existing.breast_symptom is True
            intercourse.value = existing.intercourse is True
            lh_test.value = existing.lh_test_positive is True
            notes_input.value = existing.notes

        dialog: ft.AlertDialog

        def save_click(_: Event[ft.Button]) -> None:
            """Perform the save click operation.

            Returns:
                None: No value is returned.
            """
            form_data = ObservationFormData(
                observed_on=date_input.value,
                temperature=temperature_input.value,
                measured_at=time_input.value,
                site=site_dropdown.value,
                bleeding=bleeding_dropdown.value,
                sensation=sensation_dropdown.value,
                position=position_dropdown.value,
                consistency=consistency_dropdown.value,
                opening=opening_dropdown.value,
                qualities=frozenset(
                    key for key, control in quality_checks.items() if control.value
                ),
                disturbances=frozenset(
                    key for key, control in disturbance_checks.items() if control.value
                ),
                mucus_peak=bool(mucus_peak.value),
                ovulation_pain=bool(ovulation_pain.value),
                breast_symptom=bool(breast_symptom.value),
                intercourse=bool(intercourse.value),
                lh_test_positive=bool(lh_test.value),
                notes=notes_input.value,
            )
            self.page.run_task(
                self._save_observation,
                cycle,
                new_cycle,
                existing,
                form_data,
                dialog,
            )

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Rozpocznij cykl" if new_cycle else "Obserwacja dnia"),
            content=ft.Container(
                width=520,
                height=560,
                content=ft.Column(
                    [
                        date_input,
                        ft.Text(
                            "Temperatura",
                            weight=ft.FontWeight.W_600,
                            color=_TEXT,
                        ),
                        temperature_stepper,
                        time_input,
                        site_dropdown,
                        ft.Text(
                            "Krwawienie i śluz",
                            weight=ft.FontWeight.W_600,
                            color=_TEXT,
                        ),
                        bleeding_dropdown,
                        sensation_dropdown,
                        ft.Text("Jakość śluzu", color=_MUTED),
                        *quality_checks.values(),
                        mucus_peak,
                        ft.Text(
                            "Dodatkowe obserwacje",
                            weight=ft.FontWeight.W_600,
                            color=_TEXT,
                        ),
                        ft.Text("Zaburzenie pomiaru", color=_MUTED),
                        *disturbance_checks.values(),
                        position_dropdown,
                        consistency_dropdown,
                        opening_dropdown,
                        ovulation_pain,
                        breast_symptom,
                        intercourse,
                        lh_test,
                        notes_input,
                    ],
                    scroll=ft.ScrollMode.AUTO,
                    spacing=10,
                ),
            ),
            actions=[
                ft.TextButton("Anuluj", on_click=lambda _: self._close_dialog(dialog)),
                ft.FilledButton("Zapisz obserwację", on_click=save_click),
            ],
        )
        self.page.show_dialog(dialog)

    async def _save_observation(
        self,
        cycle: Cycle | None,
        new_cycle: bool,
        existing: DailyObservation | None,
        form: ObservationFormData,
        dialog: ft.AlertDialog,
    ) -> None:
        """Perform the save observation operation.

        Args:
            cycle (Cycle | None): Cycle whose observations are being processed.
            new_cycle (bool): Whether the observation starts a new cycle.
            existing (DailyObservation | None): Existing observation being edited,
                if any.
            form (ObservationFormData): Values submitted by the observation form.
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
            ValueError: If a field value is invalid.
        """
        try:
            observed_on = date.fromisoformat(form.observed_on.strip())
            temperature = (
                Decimal(form.temperature.strip().replace(",", "."))
                if form.temperature.strip()
                else None
            )
            measured_at = (
                time.fromisoformat(form.measured_at.strip())
                if temperature is not None
                else None
            )
            site = (
                TemperatureSite(form.site)
                if temperature is not None and form.site
                else None
            )
            bleeding = Bleeding(form.bleeding or Bleeding.NONE.value)
            if new_cycle and bleeding is Bleeding.NONE:
                raise ValueError(
                    "Aby rozpocząć nowy cykl, zapisz obserwację z krwawieniem."
                )
            observation = DailyObservation(
                observed_on=observed_on,
                temperature_c=temperature,
                measured_at=measured_at,
                temperature_site=site,
                temperature_disturbances=form.disturbances,
                bleeding=bleeding,
                mucus_sensation=(
                    MucusSensation(form.sensation) if form.sensation else None
                ),
                mucus_qualities=form.qualities,
                mucus_peak=form.mucus_peak,
                cervix_position=(
                    CervixPosition(form.position) if form.position else None
                ),
                cervix_consistency=(
                    CervixConsistency(form.consistency) if form.consistency else None
                ),
                cervix_opening=CervixOpening(form.opening) if form.opening else None,
                ovulation_pain=form.ovulation_pain,
                breast_symptom=form.breast_symptom,
                intercourse=form.intercourse,
                lh_test_positive=form.lh_test_positive,
                notes=form.notes.strip(),
            )
            previous_cycle: Cycle | None = None
            if new_cycle or cycle is None:
                selected_cycle, previous_cycle = start_cycle(self.cycles, observation)
            else:
                selected_cycle = upsert_observation(
                    cycle,
                    observation,
                    replacing_date=existing,
                )
            if self.storage is None:
                raise DriveStorageError("Google Drive is not connected.")
            await self._refresh_access_token()
            await asyncio.to_thread(self.storage.save_cycle, selected_cycle)
            self._mark_drive_access()
            if previous_cycle is not None:
                try:
                    await asyncio.to_thread(self.storage.save_cycle, previous_cycle)
                    self._mark_drive_access()
                except DriveStorageError as error:
                    self.cycles = [
                        *(
                            item
                            for item in self.cycles
                            if item.cycle_id != selected_cycle.cycle_id
                        ),
                        selected_cycle,
                    ]
                    self.active_cycle_id = selected_cycle.cycle_id
                    self._close_dialog(dialog)
                    self._render()
                    self._show_message(
                        "Nowy cykl został zapisany, ale nie udało się zamknąć "
                        f"poprzedniego cyklu. Sprawdź połączenie z Dyskiem. {error}"
                    )
                    return
            self._close_dialog(dialog)
            self.cycles = [
                item
                for item in self.cycles
                if item.cycle_id
                not in {
                    selected_cycle.cycle_id,
                    previous_cycle.cycle_id if previous_cycle else "",
                }
            ]
            self.cycles.append(selected_cycle)
            if previous_cycle is not None:
                self.cycles.append(previous_cycle)
            self.cycles.sort(key=lambda item: item.start_date)
            self.active_cycle_id = selected_cycle.cycle_id
            self._clear_chart_caches()
            self._render()
            self._show_message("Obserwacja została zapisana na Dysku Google.")
        except (ValueError, InvalidOperation) as error:
            self._show_message(str(error))
        except DriveStorageError as error:
            logger.warning("Drive observation save failed: {}", error)
            self._show_message(f"Nie zapisano zmian. {error}")

    async def _on_login(self, event: Event[ft.Page]) -> None:
        """Perform the on login operation.

        Args:
            event (Event[ft.Page]): Value used by on login.

        Returns:
            None: No value is returned.
        """
        login_event = cast(ft.LoginEvent, event)
        if login_event.error:
            self.loading = False
            logger.warning("Google sign-in failed: {}", login_event.error)
            self._show_message("Nie udało się połączyć konta Google. Spróbuj ponownie.")
            self._render()
            return
        authorization = self.page.auth
        if authorization is None:
            self.loading = False
            self._show_message("Logowanie Google nie zwróciło autoryzacji.")
            self._render()
            return
        try:
            token = await authorization.get_token()
            if token is None or not token.access_token:
                self.loading = False
                logger.warning("Google sign-in completed without an access token.")
                self._show_message(
                    "Logowanie Google nie zwróciło tokenu dostępu. "
                    "Spróbuj ponownie połączyć konto."
                )
                self._render()
                return
            await self._initialize_drive_storage(token.access_token)
            self.loading = False
            self.selected_tab = 0
            self._render()
        except (DriveStorageError, AndroidAuthorizationError) as error:
            logger.warning("Google Drive initialization failed: {}", error)
            self.storage = None
            self.loading = False
            self._show_message(f"Nie udało się odczytać danych z Dysku Google. {error}")
            self._render()

    async def _save_preferences(self, _: Event[ft.Button]) -> None:
        """Perform the save preferences operation.

        Returns:
            None: No value is returned.

        Raises:
            ValueError: If a field value is invalid.
        """
        if self.storage is None:
            self._show_message("Połącz się z Google Drive, aby zapisać ustawienia.")
            return
        if self.preference_time_input is None or self.preference_site_dropdown is None:
            self._show_message("Nie można odczytać ustawień pomiaru.")
            return
        try:
            measurement_time = time.fromisoformat(
                (self.preference_time_input.value or "").strip()
            )
            site_value = self.preference_site_dropdown.value
            if site_value is None:
                raise ValueError("Wybierz domyślne miejsce pomiaru.")
            preferences = UserPreferences(
                default_measurement_time=measurement_time,
                default_temperature_site=TemperatureSite(site_value),
            )
            self.loading = True
            self._render()
            await self._refresh_access_token()
            await asyncio.to_thread(self.storage.save_preferences, preferences)
            self._mark_drive_access()
            self.preferences = preferences
            self.loading = False
            self._render()
            self._show_message("Ustawienia zapisano na Dysku Google.")
        except ValueError as error:
            self._show_message(f"Sprawdź godzinę i miejsce pomiaru. {error}")
        except DriveStorageError as error:
            self.loading = False
            logger.warning("Drive preference save failed: {}", error)
            self._render()
            self._show_message(f"Nie zapisano ustawień. {error}")

    async def _on_sign_in(self, _: Event[ft.Button]) -> None:
        """Perform the on sign in operation.

        Returns:
            None: No value is returned.
        """
        if not self.disclaimer_accepted:
            self._show_message("Przed połączeniem konta zaakceptuj informację.")
            return
        if self.page.platform == ft.PagePlatform.ANDROID:
            self.last_drive_access = None
            self.loading = True
            self._render()
            try:
                access_token = await authorize_drive_access()
                await self._initialize_drive_storage(access_token)
                self.loading = False
                self.selected_tab = 0
                self._render()
            except (AndroidAuthorizationError, DriveStorageError) as error:
                logger.warning("Native Google authorization failed: {}", error)
                self.storage = None
                self.loading = False
                self._render()
                self._show_message(f"Nie udało się połączyć z Google Drive. {error}")
            return
        if self.provider is None:
            self._show_message(
                "Brak konfiguracji OAuth dla komputera. "
                "Uzupełnij dane OAuth z Google Cloud i uruchom ponownie "
                "make run. Nie umieszczaj sekretu w aplikacji Android."
            )
            return
        self.last_drive_access = None
        self.loading = True
        self._render()
        try:
            await self.page.login(
                self.provider,
                scope=["https://www.googleapis.com/auth/drive.file"],
            )
        except (OSError, RuntimeError) as error:
            logger.exception("Could not start Google OAuth: {}", error)
            self.loading = False
            self._render()
            self._show_message(
                f"Nie można rozpocząć logowania Google. Szczegóły: {error}"
            )

    def _on_disclaimer_change(self, event: Event[ft.Checkbox]) -> None:
        """Perform the on disclaimer change operation.

        Args:
            event (Event[ft.Checkbox]): Value used by on disclaimer change.

        Returns:
            None: No value is returned.
        """
        self.disclaimer_accepted = bool(event.control.value)

    async def _on_sign_out(self, _: Event[ft.OutlinedButton]) -> None:
        """Perform the on sign out operation.

        Returns:
            None: No value is returned.
        """
        self._clear_drive_session()
        if self.page.platform != ft.PagePlatform.ANDROID:
            self.page.logout()
        self._render()

    async def _on_logout(self, _: Event[ft.Page]) -> None:
        """Perform the on logout operation.

        Returns:
            None: No value is returned.
        """
        self._clear_drive_session()

    def _clear_drive_session(self) -> None:
        """Perform the clear drive session operation.

        Returns:
            None: No value is returned.
        """
        self.storage = None
        self.last_drive_access = None
        self._clear_chart_caches()
        self.cycles = []
        self.preferences = UserPreferences()
        self.active_cycle_id = None

    async def _initialize_drive_storage(self, access_token: str) -> None:
        """Perform the initialize drive storage operation.

        Args:
            access_token (str): OAuth access token used for the request.

        Returns:
            None: No value is returned.
        """
        storage = GoogleDriveStorage(GoogleDriveClient(access_token))
        cycles, preferences = await asyncio.gather(
            asyncio.to_thread(storage.list_cycles),
            asyncio.to_thread(storage.load_preferences),
        )

        self._clear_chart_caches()
        self.storage = storage
        self.cycles = cycles
        self.preferences = preferences
        if self.active_cycle_id not in {cycle.cycle_id for cycle in cycles}:
            self.active_cycle_id = cycles[-1].cycle_id if cycles else None
        self._mark_drive_access()

    async def _refresh_access_token(self) -> None:
        """Perform the refresh access token operation.

        Returns:
            None: No value is returned.

        Raises:
            DriveStorageError: If the Drive operation fails.
        """
        if self.storage is None:
            raise DriveStorageError("Google Drive is not connected.")
        if self.page.platform == ft.PagePlatform.ANDROID:
            return
        if self.page.auth is None:
            raise DriveStorageError("Google Drive is not connected.")
        token = await self.page.auth.get_token()
        access_token = token.access_token
        self.storage.client.set_access_token(access_token)

    def _on_tab_change(self, event: Event[ft.NavigationBar]) -> None:
        """Perform the on tab change operation.

        Args:
            event (Event[ft.NavigationBar]): Value used by on tab change.

        Returns:
            None: No value is returned.
        """
        self.selected_tab = int(event.control.selected_index)
        self._render()

    def _select_cycle(self, cycle_id: str) -> None:
        """Perform the select cycle operation.

        Args:
            cycle_id (str): Value used by select cycle.

        Returns:
            None: No value is returned.
        """
        self.active_cycle_id = cycle_id
        self.selected_tab = 0
        self._render()

    def _active_cycle(self) -> Cycle | None:
        """Perform the active cycle operation.

        Returns:
            Cycle | None: Cycle value, or None when unavailable.
        """
        if not self.cycles:
            return None
        return next(
            (cycle for cycle in self.cycles if cycle.cycle_id == self.active_cycle_id),
            self.cycles[-1],
        )

    def _chart_image(self, cycle: Cycle, interactive: bool = True) -> ft.Control:
        """Perform the chart image operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            interactive (bool): Value used by chart image.

        Returns:
            ft.Control: Value produced by chart image.
        """
        chart: ft.Control
        png = self._chart_cache.get(cycle)
        if png is None:
            chart = self._chart_placeholder()
            self.page.run_task(self._load_cycle_chart, cycle, chart)
        else:
            self._chart_cache.move_to_end(cycle)
            chart = self._cycle_chart_control(png)
        if not interactive or not cycle.observations:
            return chart

        observed_dates = {item.observed_on for item in cycle.observations}
        last_chart_date = max(observed_dates)
        day_buttons: list[ft.Control] = []
        chart_length = (last_chart_date - cycle.start_date).days + 1
        for day_offset in range(chart_length):
            observed_on = cycle.start_date + timedelta(days=day_offset)
            has_observation = observed_on in observed_dates
            day_buttons.append(
                ft.TextButton(
                    f"D{day_offset + 1} · {observed_on:%d.%m}",
                    icon=ft.Icons.EDIT_OUTLINED if has_observation else ft.Icons.ADD,
                    tooltip=(
                        "Edytuj zapisany pomiar"
                        if has_observation
                        else "Dodaj obserwację"
                    ),
                    on_click=lambda _, selected_date=observed_on: self._edit_day(
                        cycle, selected_date
                    ),
                )
            )
        return ft.Column(
            [
                chart,
                ft.Text("Wybierz dzień na wykresie, aby dodać lub edytować wpis:"),
                ft.Row(day_buttons, wrap=True, spacing=4, run_spacing=2),
            ],
            spacing=8,
        )

    async def _load_cycle_chart(self, cycle: Cycle, placeholder: ft.Container) -> None:
        """Render a cycle chart in a worker and update its placeholder.

        Args:
            cycle (Cycle): Cycle whose observations are being charted.
            placeholder (ft.Container): Loading control replaced after rendering.

        Returns:
            None: No value is returned.
        """
        task = self._cycle_chart_tasks.get(cycle)
        if task is None:
            task = asyncio.create_task(asyncio.to_thread(self.exporter.to_png, cycle))
            self._cycle_chart_tasks[cycle] = task
        try:
            png = await task
        except ChartExportError as error:
            logger.warning("Could not render cycle chart: {}", error)
            placeholder.content = ft.Text(
                "Wykres jest niedostępny. Zapisane obserwacje pozostają bez zmian.",
                color=_TERRACOTTA,
            )
        else:
            if self._chart_cache.get(cycle) is None:
                self._store_cycle_chart(cycle, png)
            placeholder.content = self._cycle_chart_control(png)
        finally:
            if self._cycle_chart_tasks.get(cycle) is task:
                del self._cycle_chart_tasks[cycle]
        self.page.update()

    def _store_cycle_chart(self, cycle: Cycle, png: bytes) -> None:
        """Store a cycle chart and evict the least recently used entry if needed.

        Args:
            cycle (Cycle): Cycle represented by the rendered chart.
            png (bytes): Rendered cycle chart image.

        Returns:
            None: No value is returned.
        """
        self._chart_cache[cycle] = png
        if len(self._chart_cache) > _MAX_CACHED_CYCLE_CHARTS:
            self._chart_cache.popitem(last=False)

    @staticmethod
    def _cycle_chart_control(png: bytes) -> ft.Image:
        """Create an image control for a rendered cycle chart.

        Args:
            png (bytes): Rendered cycle chart image.

        Returns:
            ft.Image: Cycle chart image control.
        """
        return ft.Image(
            src=png,
            fit=ft.BoxFit.CONTAIN,
            width=760,
            height=480,
            error_content=ft.Text("Nie udało się wyświetlić wykresu."),
        )

    def _observation_tiles(
        self,
        cycle: Cycle,
        observations: Sequence[DailyObservation] | None = None,
    ) -> list[ft.Control]:
        """Perform the observation tiles operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            observations (Sequence[DailyObservation] | None): Chronologically
                ordered observations to reuse, or None to sort the cycle values.

        Returns:
            list[ft.Control]: Items produced by the operation.
        """
        ordered_observations = (
            sorted(cycle.observations, key=lambda item: item.observed_on)
            if observations is None
            else observations
        )
        tiles: list[ft.Control] = []
        for observation in reversed(ordered_observations):
            summary: list[str] = [_BLEEDING_LABELS[observation.bleeding]]
            if observation.temperature_c is not None:
                summary.append(f"{observation.temperature_c:.2f} °C")
            if observation.mucus_sensation is not None:
                summary.append(_SENSATION_LABELS[observation.mucus_sensation])
            if observation.temperature_disturbances:
                summary.append("pomiar zaburzony")
            tiles.append(
                self._card(
                    ft.ListTile(
                        title=ft.Text(observation.observed_on.isoformat()),
                        subtitle=ft.Text(" · ".join(summary)),
                        trailing=ft.Row(
                            [
                                ft.IconButton(
                                    icon=ft.Icons.EDIT,
                                    tooltip="Edytuj wpis",
                                    icon_color=_SAGE,
                                    on_click=lambda _, day=observation.observed_on: (
                                        self._edit_day(cycle, day)
                                    ),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    tooltip="Usuń wpis",
                                    icon_color=_TERRACOTTA,
                                    on_click=lambda _, value=observation: (
                                        self._confirm_delete_observation(cycle, value)
                                    ),
                                    disabled=self.loading,
                                ),
                            ],
                            tight=True,
                        ),
                        on_click=lambda _, day=observation.observed_on: self._edit_day(
                            cycle, day
                        ),
                    )
                )
            )
        return tiles

    def _show_observation_details(self, cycle: Cycle) -> None:
        """Show all daily observation details in an on-demand dialog.

        Args:
            cycle (Cycle): Cycle whose full observation details are displayed.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Szczegółowe dane obserwacji"),
            content=ft.Container(
                content=ft.ListView(
                    controls=self._observation_rows(cycle),
                    build_controls_on_demand=True,
                    expand=True,
                    spacing=8,
                ),
                height=450,
            ),
            actions=[
                ft.TextButton("Zamknij", on_click=lambda _: self._close_dialog(dialog))
            ],
        )
        self.page.show_dialog(dialog)

    def _show_all_observation_tiles(self, cycle: Cycle) -> None:
        """Show every editable observation tile in an on-demand dialog.

        Args:
            cycle (Cycle): Cycle whose observation history is displayed.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Wszystkie wpisy"),
            content=ft.Container(
                content=ft.ListView(
                    controls=self._observation_tiles(cycle),
                    build_controls_on_demand=True,
                    expand=True,
                    spacing=8,
                ),
                height=450,
            ),
            actions=[
                ft.TextButton("Zamknij", on_click=lambda _: self._close_dialog(dialog))
            ],
        )
        self.page.show_dialog(dialog)

    def _edit_day(self, cycle: Cycle, observed_on: date) -> None:
        """Perform the edit day operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            observed_on (date): Value used by edit day.

        Returns:
            None: No value is returned.
        """
        self._show_observation_form(cycle, selected_date=observed_on)

    def _confirm_delete_observation(
        self, cycle: Cycle, observation: DailyObservation
    ) -> None:
        """Perform the confirm delete observation operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            observation (DailyObservation): Daily observation being processed.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog

        def confirm(_: Event[ft.Button]) -> None:
            """Perform the confirm operation.

            Returns:
                None: No value is returned.
            """
            self.page.run_task(self._delete_observation, cycle, observation, dialog)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Usunąć wpis?"),
            content=ft.Text(
                f"Wpis z dnia {observation.observed_on:%d.%m.%Y} zostanie trwale "
                "usunięty z cyklu. Tej operacji nie można cofnąć."
            ),
            actions=[
                ft.TextButton("Anuluj", on_click=lambda _: self._close_dialog(dialog)),
                ft.FilledButton(
                    "Usuń wpis",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=confirm,
                    style=ft.ButtonStyle(bgcolor=_TERRACOTTA, color=_CARD),
                ),
            ],
        )
        self.page.show_dialog(dialog)

    def _confirm_delete_cycle(self, cycle: Cycle) -> None:
        """Perform the confirm delete cycle operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog

        def confirm(_: Event[ft.Button]) -> None:
            """Perform the confirm operation.

            Returns:
                None: No value is returned.
            """
            self.page.run_task(self._delete_cycle, cycle, dialog)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Usunąć cykl {cycle.cycle_id}?"),
            content=ft.Text(
                "Cykl wraz ze wszystkimi zapisanymi wpisami zostanie trwale "
                "usunięty z Dysku Google. Tej operacji nie można cofnąć."
            ),
            actions=[
                ft.TextButton("Anuluj", on_click=lambda _: self._close_dialog(dialog)),
                ft.FilledButton(
                    "Usuń cykl",
                    icon=ft.Icons.DELETE_FOREVER,
                    on_click=confirm,
                    style=ft.ButtonStyle(bgcolor=_TERRACOTTA, color=_CARD),
                ),
            ],
        )
        self.page.show_dialog(dialog)

    async def _delete_observation(
        self,
        cycle: Cycle,
        observation: DailyObservation,
        dialog: ft.AlertDialog,
    ) -> None:
        """Perform the delete observation operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            observation (DailyObservation): Daily observation being processed.
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.
        """
        if self.storage is None:
            self._close_dialog(dialog)
            self._show_message("Połącz się z Google Drive, aby usunąć wpis.")
            return
        storage = self.storage
        updated_cycle = Cycle(
            cycle_id=cycle.cycle_id,
            start_date=cycle.start_date,
            end_date=cycle.end_date,
            notes=cycle.notes,
            observations=tuple(
                item
                for item in cycle.observations
                if item.observed_on != observation.observed_on
            ),
        )
        self.loading = True
        self._render()
        try:
            await self._refresh_access_token()
            await asyncio.to_thread(storage.save_cycle, updated_cycle)
            self._clear_chart_caches()
            self.cycles = [
                updated_cycle if item.cycle_id == cycle.cycle_id else item
                for item in self.cycles
            ]
            self._mark_drive_access()
            self.loading = False
            self._close_dialog(dialog)
            self._render()
            self._show_message("Wpis został usunięty.")
        except (DriveStorageError, AndroidAuthorizationError) as error:
            logger.warning("Cycle observation deletion failed: {}", error)
            await self._reload_cycles_after_delete_failure(storage)
            self.loading = False
            self._close_dialog(dialog)
            self._render()
            self._show_message(f"Nie udało się usunąć wpisu. {error}")

    async def _delete_cycle(self, cycle: Cycle, dialog: ft.AlertDialog) -> None:
        """Perform the delete cycle operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.
        """
        if self.storage is None:
            self._close_dialog(dialog)
            self._show_message("Połącz się z Google Drive, aby usunąć cykl.")
            return
        storage = self.storage
        self.loading = True
        self._render()
        try:
            await self._refresh_access_token()
            await asyncio.to_thread(storage.delete_cycle, cycle.cycle_id)
            self._clear_chart_caches()
            self.cycles = [
                item for item in self.cycles if item.cycle_id != cycle.cycle_id
            ]
            if self.active_cycle_id == cycle.cycle_id:
                self.active_cycle_id = self.cycles[-1].cycle_id if self.cycles else None
            if self.export_cycle_id == cycle.cycle_id:
                self.export_cycle_id = ""
            self.comparison_cycle_ids = [
                cycle_id if cycle_id != cycle.cycle_id else ""
                for cycle_id in self.comparison_cycle_ids
            ]
            self._mark_drive_access()
            self.loading = False
            self._close_dialog(dialog)
            self._render()
            self._show_message(f"Cykl {cycle.cycle_id} został usunięty.")
        except (DriveStorageError, AndroidAuthorizationError) as error:
            logger.warning("Cycle deletion failed: {}", error)
            await self._reload_cycles_after_delete_failure(storage)
            self.loading = False
            self._close_dialog(dialog)
            self._render()
            self._show_message(f"Nie udało się usunąć cyklu. {error}")

    async def _reload_cycles_after_delete_failure(
        self, storage: GoogleDriveStorage
    ) -> None:
        """Perform the reload cycles after delete failure operation.

        Args:
            storage (GoogleDriveStorage): Value used by reload cycles after delete
                failure.

        Returns:
            None: No value is returned.
        """
        try:
            await self._refresh_access_token()
            self.cycles = await asyncio.to_thread(storage.list_cycles)
            if self.active_cycle_id not in {item.cycle_id for item in self.cycles}:
                self.active_cycle_id = self.cycles[-1].cycle_id if self.cycles else None
            self._mark_drive_access()
        except (DriveStorageError, AndroidAuthorizationError) as error:
            logger.warning("Could not reload cycles after deletion failure: {}", error)
            self.storage = None
            self.cycles = []
            self.active_cycle_id = None
            self.last_drive_access = None

    def _temperature_stepper(self, temperature_input: ft.TextField) -> ft.Row:
        """Perform the temperature stepper operation.

        Args:
            temperature_input (ft.TextField): Temperature input control updated by
                the callback.

        Returns:
            ft.Row: Value produced by temperature stepper.
        """

        def adjust(delta: Decimal, _: Event[ft.IconButton]) -> None:
            """Perform the adjust operation.

            Args:
                delta (Decimal): Value used by adjust.

            Returns:
                None: No value is returned.
            """
            del _
            try:
                current = Decimal(
                    (temperature_input.value or "").strip().replace(",", ".")
                )
            except InvalidOperation:
                current = Decimal("36.50")
            adjusted = min(
                Decimal("40.00"),
                max(Decimal("35.50"), current + delta),
            )
            temperature_input.value = f"{adjusted:.2f}".replace(".", ",")
            temperature_input.update()

        return ft.Row(
            [
                ft.IconButton(
                    icon=ft.Icons.REMOVE,
                    tooltip="Odejmij 0,05 °C",
                    on_click=lambda event: adjust(Decimal("-0.05"), event),
                    style=ft.ButtonStyle(
                        bgcolor="#E7ECE6",
                        color=_SAGE,
                    ),
                ),
                temperature_input,
                ft.IconButton(
                    icon=ft.Icons.ADD,
                    tooltip="Dodaj 0,05 °C",
                    on_click=lambda event: adjust(Decimal("0.05"), event),
                    style=ft.ButtonStyle(
                        bgcolor="#E7ECE6",
                        color=_SAGE,
                    ),
                ),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _enum_dropdown(
        self,
        label: str,
        labels: Mapping[EnumType, str],
        default: EnumType | None = None,
    ) -> ft.Dropdown:
        """Perform the enum dropdown operation.

        Args:
            label (str): Value used by enum dropdown.
            labels (Mapping[EnumType, str]): Value used by enum dropdown.
            default (EnumType | None): Fallback value used when the setting is
                absent.

        Returns:
            ft.Dropdown: Value produced by enum dropdown.
        """
        return ft.Dropdown(
            label=label,
            value=default.value if default else None,
            options=[
                ft.DropdownOption(key=value.value, text=display)
                for value, display in labels.items()
            ],
        )

    def _set_export_cycle(self, value: str | None) -> None:
        """Perform the set export cycle operation.

        Args:
            value (str | None): Value supplied for validation.

        Returns:
            None: No value is returned.
        """
        self.export_cycle_id = value or ""

    def _set_export_scope(self, value: str | None) -> None:
        """Perform the set export scope operation.

        Args:
            value (str | None): Value supplied for validation.

        Returns:
            None: No value is returned.
        """
        self.export_scope = value or "current"

    def _set_export_format(self, value: str | None) -> None:
        """Perform the set export format operation.

        Args:
            value (str | None): Value supplied for validation.

        Returns:
            None: No value is returned.
        """
        self.export_format = value or "pdf"

    async def _on_export(self, _: Event[ft.Button]) -> None:
        """Perform the on export operation.

        Returns:
            None: No value is returned.
        """
        if self.storage is None:
            self._show_message("Połącz się z Google Drive, aby wyeksportować dane.")
            return
        selected = (
            [cycle for cycle in self.cycles if cycle.cycle_id == self.export_cycle_id]
            if self.export_scope == "current"
            else self.cycles
        )
        if not selected:
            self._show_message("Wybierz cykl do eksportu.")
            return
        self.loading = True
        self._render()
        try:
            await self._refresh_access_token()
            extension = self.export_format
            mime_type = "application/pdf" if extension == "pdf" else "image/png"
            if self.export_scope == "all":
                content = (
                    await asyncio.to_thread(self.exporter.to_pdf_collection, selected)
                    if extension == "pdf"
                    else await asyncio.to_thread(
                        self.exporter.to_png_collection, selected
                    )
                )
                filename = f"wszystkie_cykle.{extension}"
            else:
                content = (
                    await asyncio.to_thread(self.exporter.to_pdf, selected[0])
                    if extension == "pdf"
                    else await asyncio.to_thread(self.exporter.to_png, selected[0])
                )
                filename = f"cykl_{selected[0].cycle_id}.{extension}"
            await asyncio.to_thread(
                self.storage.save_export,
                filename,
                mime_type,
                content,
            )
            self._mark_drive_access()
            self.loading = False
            self._render()
            self._show_message("Eksport zapisano na Dysku Google.")
        except (DriveStorageError, RuntimeError) as error:
            self.loading = False
            logger.warning("Cycle export failed: {}", error)
            self._render()
            self._show_message(f"Nie udało się zapisać eksportu. {error}")

    def _scrollable(self, controls: list[ft.Control]) -> ft.Control:
        """Perform the scrollable operation.

        Args:
            controls (list[ft.Control]): Value used by scrollable.

        Returns:
            ft.Control: Value produced by scrollable.
        """
        return ft.Container(
            expand=True,
            bgcolor=_BACKGROUND,
            padding=24,
            alignment=ft.Alignment.TOP_CENTER,
            content=ft.ListView(
                controls=controls,
                build_controls_on_demand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=16,
                width=_MAX_CONTENT_WIDTH,
            ),
        )

    def _empty_state(
        self,
        title: str,
        message: str,
        action: ft.Control | None = None,
    ) -> ft.Control:
        """Perform the empty state operation.

        Args:
            title (str): Value used by empty state.
            message (str): Expected portion of the error message.
            action (ft.Control | None): Value used by empty state.

        Returns:
            ft.Control: Value produced by empty state.
        """
        controls: list[ft.Control] = [
            ft.Icon(ft.Icons.INFO_OUTLINE, size=40, color=_SAGE),
            ft.Text(title, size=20, weight=ft.FontWeight.W_600, color=_TEXT),
            ft.Text(message, color=_MUTED),
        ]
        if action:
            controls.append(action)
        return ft.Container(
            expand=True,
            bgcolor=_BACKGROUND,
            padding=24,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                controls,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=14,
            ),
        )

    def _card(self, content: ft.Control) -> ft.Control:
        """Perform the card operation.

        Args:
            content (ft.Control): Serialized content to parse or store.

        Returns:
            ft.Control: Value produced by card.
        """
        return ft.Card(
            content=ft.Container(content=content, padding=16),
            bgcolor=_CARD,
            elevation=0,
            shadow_color=_CARD_BORDER,
            shape=ft.RoundedRectangleBorder(radius=16),
        )

    def _show_message(self, message: str) -> None:
        """Perform the show message operation.

        Args:
            message (str): Expected portion of the error message.

        Returns:
            None: No value is returned.
        """
        dialog: ft.AlertDialog
        dialog = ft.AlertDialog(
            modal=True,
            content=ft.Text(message),
            actions=[
                ft.TextButton("OK", on_click=lambda _: self._close_dialog(dialog))
            ],
        )
        self.page.show_dialog(dialog)

    def _close_dialog(self, dialog: ft.AlertDialog) -> None:
        """Perform the close dialog operation.

        Args:
            dialog (ft.AlertDialog): Dialog associated with the observation
                operation.

        Returns:
            None: No value is returned.
        """
        dialog.open = False
        self.page.update()


def main(page: ft.Page) -> None:
    """Create the RotzerCalendar application for a Flet page.

    Args:
        page (ft.Page): Flet page configured by the application.

    Returns:
        None: No value is returned.
    """
    RotzerCalendarApp(page)
