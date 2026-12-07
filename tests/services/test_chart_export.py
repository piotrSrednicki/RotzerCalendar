"""Tests for test chart export."""

import builtins
from datetime import date, time
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image

from rotzercalendar.models.cycle import (
    Cycle,
    DailyObservation,
    TemperatureDisturbance,
    TemperatureSite,
)
from rotzercalendar.services.chart_export import (
    ChartExportError,
    CycleChartExporter,
    _comparison_day,
    _default_font_path,
    _load_font,
    _temperature_value_bounds,
)


def test_chart_exporter_returns_png_with_cycle_content() -> None:
    """Test chart exporter returns png with cycle content.

    Returns:
        None: No value is returned.
    """
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(
                observed_on=date(2026, 1, 1),
                temperature_c=Decimal("36.45"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
            ),
        ),
    )

    png = CycleChartExporter().to_png(cycle)

    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    with Image.open(BytesIO(png)) as image:
        assert image.size == (1200, 840)


@pytest.mark.parametrize("size", [22, 25, 36, 38])
def test_chart_font_is_reused_for_matching_path_and_size(size: int) -> None:
    """Test chart font loading is cached by font path and size.

    Args:
        size (int): Font size used to verify cache separation.

    Returns:
        None: No value is returned.
    """
    font_path = str(_default_font_path())
    _load_font.cache_clear()

    first = _load_font(font_path, size)
    second = _load_font(font_path, size)

    assert first is second
    assert _load_font.cache_info().hits == 1
    _load_font.cache_clear()


def test_chart_exporter_finds_project_font_outside_repository_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Test chart exporter finds project font outside repository directory.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.
        tmp_path (Path): Temporary directory provided by pytest.

    Returns:
        None: No value is returned.
    """
    monkeypatch.chdir(tmp_path)

    png = CycleChartExporter().to_png(Cycle("1", date(2026, 1, 1)))

    assert png.startswith(b"\x89PNG\r\n\x1a\n")


def test_chart_exporter_returns_pdf() -> None:
    """Test chart exporter returns pdf.

    Returns:
        None: No value is returned.
    """
    cycle = Cycle("1", date(2026, 1, 1))

    pdf = CycleChartExporter().to_pdf(cycle)

    assert pdf.startswith(b"%PDF-")


def test_chart_exporter_returns_collection_png() -> None:
    """Test chart exporter returns collection png.

    Returns:
        None: No value is returned.
    """
    cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle("2", date(2026, 2, 1)),
    ]

    png = CycleChartExporter().to_png_collection(cycles)

    with Image.open(BytesIO(png)) as image:
        assert image.size == (1200, 1680)


def test_chart_exporter_returns_collection_pdf() -> None:
    """Test chart exporter returns collection pdf.

    Returns:
        None: No value is returned.
    """
    cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle("2", date(2026, 2, 1)),
    ]

    pdf = CycleChartExporter().to_pdf_collection(cycles)

    assert pdf.startswith(b"%PDF-")
    assert b"/Count 2" in pdf


def test_peak_aligned_comparison_handles_unmarked_cycle() -> None:
    """Test peak aligned comparison handles unmarked cycle.

    Returns:
        None: No value is returned.
    """
    cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle(
            "2",
            date(2026, 2, 1),
            observations=(
                DailyObservation(
                    observed_on=date(2026, 2, 4),
                    temperature_c=Decimal("36.50"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                    mucus_peak=True,
                ),
            ),
        ),
    ]

    png = CycleChartExporter().to_comparison_png(cycles, "mucus_peak")

    with Image.open(BytesIO(png)) as image:
        assert image.size == (1200, 840)


@pytest.mark.parametrize(
    ("offset", "expected_day"),
    [(0, 2), (2, 0)],
)
def test_comparison_day_applies_alignment_offset(
    offset: int,
    expected_day: int,
) -> None:
    """Test comparison day applies the selected alignment offset.

    Args:
        offset (int): Day offset applied by the alignment.
        expected_day (int): Expected zero-based comparison day.

    Returns:
        None: No value is returned.
    """
    cycle = Cycle("1", date(2026, 1, 1))

    assert _comparison_day(cycle, date(2026, 1, 3), offset) == expected_day


@pytest.fixture
def unordered_comparison_cycles() -> list[Cycle]:
    """Provide cycles with unsorted observations for comparison rendering.

    Returns:
        list[Cycle]: Two cycles whose observations are not date-ordered.
    """
    return [
        Cycle(
            "1",
            date(2026, 1, 1),
            observations=(
                DailyObservation(
                    observed_on=date(2026, 1, 3),
                    temperature_c=Decimal("36.60"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                ),
                DailyObservation(
                    observed_on=date(2026, 1, 1),
                    temperature_c=Decimal("36.40"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                ),
                DailyObservation(
                    observed_on=date(2026, 1, 2),
                    temperature_c=Decimal("36.50"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                    mucus_peak=True,
                ),
            ),
        ),
        Cycle(
            "2",
            date(2026, 2, 1),
            observations=(
                DailyObservation(
                    observed_on=date(2026, 2, 3),
                    temperature_c=Decimal("36.70"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                ),
                DailyObservation(
                    observed_on=date(2026, 2, 1),
                    temperature_c=Decimal("36.50"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                ),
                DailyObservation(
                    observed_on=date(2026, 2, 2),
                    temperature_c=Decimal("36.60"),
                    measured_at=time(6, 30),
                    temperature_site=TemperatureSite.MOUTH,
                    mucus_peak=True,
                ),
            ),
        ),
    ]


@pytest.mark.parametrize("alignment", ["cycle_day", "mucus_peak"])
def test_comparison_chart_sorts_each_cycle_only_once(
    alignment: str,
    unordered_comparison_cycles: list[Cycle],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test comparison rendering reuses one chronological sort per cycle.

    Args:
        alignment (str): Chart alignment used for the comparison.
        unordered_comparison_cycles (list[Cycle]): Unordered cycles supplied by
            the comparison fixture.
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch sorting.

    Returns:
        None: No value is returned.
    """
    sorted_observations = Mock(wraps=sorted)
    monkeypatch.setattr(builtins, "sorted", sorted_observations)

    png = CycleChartExporter().to_comparison_png(unordered_comparison_cycles, alignment)

    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert sorted_observations.call_count == len(unordered_comparison_cycles)
    assert [call.args[0] for call in sorted_observations.call_args_list] == [
        cycle.observations for cycle in unordered_comparison_cycles
    ]


def test_chart_exporter_draws_multiple_temperatures_and_disturbance_markers() -> None:
    """Test chart exporter draws multiple temperatures and disturbance markers.

    Returns:
        None: No value is returned.
    """
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(
            DailyObservation(
                observed_on=date(2026, 1, 1),
                temperature_c=Decimal("35.60"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
                temperature_disturbances=frozenset(),
                notes="first",
            ),
            DailyObservation(
                observed_on=date(2026, 1, 2),
                temperature_c=Decimal("39.90"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
                temperature_disturbances=frozenset({TemperatureDisturbance.OTHER}),
                notes="second",
            ),
            DailyObservation(
                observed_on=date(2026, 1, 3),
                temperature_c=Decimal("36.80"),
                measured_at=time(6, 30),
                temperature_site=TemperatureSite.MOUTH,
                temperature_disturbances=frozenset(),
                mucus_sensation=None,
            ),
        ),
    )

    exporter = CycleChartExporter()
    assert exporter.to_png(cycle).startswith(b"\x89PNG")
    assert exporter.to_pdf(cycle).startswith(b"%PDF-")
    assert exporter.to_comparison_png(
        [cycle, Cycle("2", date(2026, 2, 1))], "cycle_day"
    ).startswith(b"\x89PNG")


def test_chart_exporter_raises_actionable_errors_for_missing_font(
    tmp_path: Path,
) -> None:
    """Test chart exporter raises actionable errors for missing font.

    Args:
        tmp_path (Path): Temporary directory provided by pytest.

    Returns:
        None: No value is returned.
    """
    exporter = CycleChartExporter(tmp_path / "missing.ttf")
    cycle = Cycle("1", date(2026, 1, 1))

    with pytest.raises(ChartExportError, match="chart image"):
        exporter.to_png(cycle)
    with pytest.raises(ChartExportError, match="PDF chart"):
        exporter.to_pdf(cycle)
    with pytest.raises(ChartExportError, match="PDF charts"):
        exporter.to_pdf_collection([cycle])


@pytest.mark.parametrize(
    ("method", "args"),
    [
        ("to_png_collection", ([],)),
        ("to_pdf_collection", ([],)),
        ("to_comparison_png", ([], "cycle_day")),
        ("to_comparison_png", ([Cycle("1", date(2026, 1, 1))], "cycle_day")),
        (
            "to_comparison_png",
            (
                [Cycle("1", date(2026, 1, 1)), Cycle("2", date(2026, 2, 1))],
                "unsupported",
            ),
        ),
    ],
)
def test_chart_exporter_rejects_invalid_collection_or_comparison(
    method: str,
    args: tuple[object, ...],
) -> None:
    """Test chart exporter rejects invalid collection or comparison.

    Args:
        method (str): HTTP method used for the request.
        args (tuple[object, ...]): Arguments passed to the selected operation.

    Returns:
        None: No value is returned.
    """
    exporter = CycleChartExporter()

    with pytest.raises(ChartExportError):
        getattr(exporter, method)(*args)


def test_chart_exporter_locates_no_font_when_all_candidates_are_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Test chart exporter locates no font when all candidates are missing.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.
        tmp_path (Path): Temporary directory provided by pytest.

    Returns:
        None: No value is returned.
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Path, "is_file", lambda _: False)

    assert _default_font_path() == tmp_path / "assets/fonts/SansSerif-Regular.ttf"


def test_temperature_bounds_expand_only_when_required() -> None:
    """Test temperature bounds expand only when required.

    Returns:
        None: No value is returned.
    """
    assert _temperature_value_bounds([]) == (36.0, 37.5)
    assert _temperature_value_bounds([35.6, 40.0]) == (35.5, 40.0)
