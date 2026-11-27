from datetime import date, time
from decimal import Decimal
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from rotzercalendar.models.cycle import Cycle, DailyObservation, TemperatureSite
from rotzercalendar.services.chart_export import CycleChartExporter


def test_chart_exporter_returns_png_with_cycle_content() -> None:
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


def test_chart_exporter_finds_project_font_outside_repository_directory(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)

    png = CycleChartExporter().to_png(Cycle("1", date(2026, 1, 1)))

    assert png.startswith(b"\x89PNG\r\n\x1a\n")


def test_chart_exporter_returns_pdf() -> None:
    cycle = Cycle("1", date(2026, 1, 1))

    pdf = CycleChartExporter().to_pdf(cycle)

    assert pdf.startswith(b"%PDF-")


def test_chart_exporter_returns_collection_png() -> None:
    cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle("2", date(2026, 2, 1)),
    ]

    png = CycleChartExporter().to_png_collection(cycles)

    with Image.open(BytesIO(png)) as image:
        assert image.size == (1200, 1680)


def test_chart_exporter_returns_collection_pdf() -> None:
    cycles = [
        Cycle("1", date(2026, 1, 1)),
        Cycle("2", date(2026, 2, 1)),
    ]

    pdf = CycleChartExporter().to_pdf_collection(cycles)

    assert pdf.startswith(b"%PDF-")
    assert b"/Count 2" in pdf


def test_peak_aligned_comparison_handles_unmarked_cycle() -> None:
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
