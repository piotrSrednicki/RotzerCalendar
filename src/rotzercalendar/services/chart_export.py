"""PNG and PDF renderers for user-requested cycle chart exports."""

from __future__ import annotations

import math
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.pdfgen.canvas import Canvas

from rotzercalendar.constants import (
    BACKGROUND_COLOR,
    SAGE_COLOR,
    TERRACOTTA_COLOR,
    TEXT_COLOR,
)
from rotzercalendar.constants import (
    MAX_COMPARISON_CYCLES as _MAX_COMPARE_CYCLES,
)
from rotzercalendar.constants import (
    MIN_COMPARISON_CYCLES as _MIN_COMPARE_CYCLES,
)
from rotzercalendar.models.cycle import Cycle, DailyObservation

_WIDTH = 1200
_HEIGHT = 840
_CHART_LEFT = 100
_CHART_RIGHT = 1120
_CHART_TOP = 150
_CHART_BOTTOM = 620
_MIN_TEMP = 36.0
_MAX_TEMP = 37.5
_TEMP_STEP = 0.05
_FONT_NAME = "RotzerSansSerif"


@lru_cache(maxsize=8)
def _load_font(font_path: str, size: int) -> ImageFont.FreeTypeFont:
    """Load and reuse a chart font for the given path and size.

    Args:
        font_path (str): Path to the TrueType font file.
        size (int): Font size in pixels.

    Returns:
        ImageFont.FreeTypeFont: Loaded font used by Pillow.
    """
    return ImageFont.truetype(font_path, size)


class ChartExportError(RuntimeError):
    """A chart export could not be generated."""


def _default_font_path() -> Path:
    """Perform the default font path operation.

    Returns:
        Path: Value produced by default font path.
    """
    asset_path = Path("assets/fonts/SansSerif-Regular.ttf")
    candidates = [Path.cwd() / asset_path]
    candidates.extend(
        parent / asset_path for parent in Path(__file__).resolve().parents
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


class CycleChartExporter:
    """Render a cycle's recorded temperatures and observation markers."""

    def __init__(self, font_path: Path | None = None) -> None:
        """Initialize the chart renderer.

        Args:
            font_path (Path | None): Font file path, or None to locate the bundled
                font.
        """
        self._font_path = font_path or _default_font_path()

    def to_png(self, cycle: Cycle) -> bytes:
        """Return a PNG chart of recorded temperatures and observations.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            ChartExportError: If the chart cannot be generated or exported.
        """
        try:
            font = _load_font(str(self._font_path), 25)
            title_font = _load_font(str(self._font_path), 38)
            image = Image.new("RGB", (_WIDTH, _HEIGHT), BACKGROUND_COLOR)
            draw = ImageDraw.Draw(image)
            observations = sorted(cycle.observations, key=lambda item: item.observed_on)
            self._draw_png(cycle, draw, font, title_font, observations)
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            return buffer.getvalue()
        except (OSError, ValueError, TTFError) as error:
            raise ChartExportError(
                "The chart image could not be generated. Check that the app font "
                "is available."
            ) from error

    def to_pdf(self, cycle: Cycle) -> bytes:
        """Return a PDF chart of recorded temperatures and observations.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            ChartExportError: If the chart cannot be generated or exported.
        """
        try:
            pdfmetrics.registerFont(TTFont(_FONT_NAME, str(self._font_path)))
            buffer = BytesIO()
            canvas = Canvas(buffer, pagesize=landscape(A4), pageCompression=1)
            self._draw_pdf(cycle, canvas)
            canvas.save()
            return buffer.getvalue()
        except (OSError, ValueError, TTFError) as error:
            raise ChartExportError(
                "The PDF chart could not be generated. Check that the app font "
                "is available."
            ) from error

    def to_png_collection(self, cycles: list[Cycle]) -> bytes:
        """Return one PNG containing one chart per cycle.

        Args:
            cycles (list[Cycle]): Cycles included in this operation.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            ChartExportError: If the chart cannot be generated or exported.
        """
        if not cycles:
            raise ChartExportError("Select at least one cycle to export.")
        rendered = [Image.open(BytesIO(self.to_png(cycle))) for cycle in cycles]
        try:
            image = Image.new(
                "RGB", (_WIDTH, _HEIGHT * len(rendered)), BACKGROUND_COLOR
            )
            for index, chart in enumerate(rendered):
                image.paste(chart.convert("RGB"), (0, index * _HEIGHT))
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            return buffer.getvalue()
        finally:
            for chart in rendered:
                chart.close()

    def to_pdf_collection(self, cycles: list[Cycle]) -> bytes:
        """Return one multipage PDF containing one chart per cycle.

        Args:
            cycles (list[Cycle]): Cycles included in this operation.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            ChartExportError: If the chart cannot be generated or exported.
        """
        if not cycles:
            raise ChartExportError("Select at least one cycle to export.")
        try:
            pdfmetrics.registerFont(TTFont(_FONT_NAME, str(self._font_path)))
            buffer = BytesIO()
            canvas = Canvas(buffer, pagesize=landscape(A4), pageCompression=1)
            for cycle in cycles:
                self._draw_pdf(cycle, canvas)
            canvas.save()
            return buffer.getvalue()
        except (OSError, ValueError, TTFError) as error:
            raise ChartExportError(
                "The PDF charts could not be generated. Check that the app font "
                "is available."
            ) from error

    def to_comparison_png(self, cycles: list[Cycle], alignment: str) -> bytes:
        """Return an overlay chart aligned by cycle day or marked mucus peak.

        Args:
            cycles (list[Cycle]): Cycles included in this operation.
            alignment (str): Alignment used to compare cycle charts.

        Returns:
            bytes: Encoded output produced by the operation.

        Raises:
            ChartExportError: If the chart cannot be generated or exported.
        """
        if not _MIN_COMPARE_CYCLES <= len(cycles) <= _MAX_COMPARE_CYCLES:
            raise ChartExportError("Choose two or three cycles to compare.")
        if alignment not in {"cycle_day", "mucus_peak"}:
            raise ChartExportError("Choose a supported cycle comparison alignment.")
        font = _load_font(str(self._font_path), 22)
        title_font = _load_font(str(self._font_path), 36)
        image = Image.new("RGB", (_WIDTH, _HEIGHT), BACKGROUND_COLOR)
        draw = ImageDraw.Draw(image)
        title = (
            "Porównanie — dzień cyklu"
            if alignment == "cycle_day"
            else "Porównanie — dzień względem szczytu śluzu"
        )
        draw.text((80, 48), title, fill=TEXT_COLOR, font=title_font)
        all_values = [
            float(item.temperature_c)
            for cycle in cycles
            for item in cycle.observations
            if item.temperature_c is not None
        ]
        lower_temp, upper_temp = _temperature_value_bounds(all_values)
        steps = round((upper_temp - lower_temp) / _TEMP_STEP)
        for step in range(steps + 1):
            temperature = lower_temp + step * _TEMP_STEP
            y = _temperature_y(
                temperature, _CHART_TOP, _CHART_BOTTOM, lower_temp, upper_temp
            )
            draw.line(
                (_CHART_LEFT, y, _CHART_RIGHT, y),
                fill="#D5D6CE" if step % 5 == 0 else "#E9E8E1",
                width=1,
            )
            if step % 5 == 0:
                draw.text(
                    (26, y - 14), f"{temperature:.2f}", fill=SAGE_COLOR, font=font
                )

        ordered_observations = [
            sorted(cycle.observations, key=lambda item: item.observed_on)
            for cycle in cycles
        ]
        anchors: dict[str, date | None] = {}
        offsets: dict[str, int] = {}
        for cycle, observations in zip(cycles, ordered_observations, strict=True):
            peak = next(
                (item.observed_on for item in observations if item.mucus_peak),
                None,
            )
            anchors[cycle.cycle_id] = peak
            offsets[cycle.cycle_id] = (
                (peak - cycle.start_date).days if peak is not None else 0
            )

        def chart_day(cycle: Cycle, observed_on: date) -> int:
            """Return the horizontal comparison day for one observation.

            Args:
                cycle (Cycle): Cycle whose observations are being processed.
                observed_on (date): Value used by chart day.

            Returns:
                int: Value produced by chart day.
            """
            day = (observed_on - cycle.start_date).days
            return day - offsets[cycle.cycle_id] if alignment == "mucus_peak" else day

        x_values = [
            chart_day(cycle, item.observed_on)
            for cycle, observations in zip(cycles, ordered_observations, strict=True)
            for item in observations
            if item.temperature_c is not None
            and (alignment != "mucus_peak" or anchors[cycle.cycle_id] is not None)
        ]
        minimum_day = min(x_values, default=0)
        maximum_day = max(x_values, default=1)
        day_span = max(1, maximum_day - minimum_day)
        colors_by_cycle = [SAGE_COLOR, TERRACOTTA_COLOR, "#6F9CAB"]

        for index, (cycle, observations) in enumerate(
            zip(cycles, ordered_observations, strict=True)
        ):
            color = colors_by_cycle[index]
            label = f"Cykl {cycle.cycle_id}"
            if alignment == "mucus_peak" and anchors[cycle.cycle_id] is None:
                label += " — brak oznaczonego szczytu"
                draw.text((80, 105 + index * 36), label, fill=color, font=font)
                continue
            draw.text((80, 105 + index * 36), label, fill=color, font=font)
            points = [
                (
                    _CHART_LEFT
                    + int(
                        (chart_day(cycle, item.observed_on) - minimum_day)
                        / day_span
                        * (_CHART_RIGHT - _CHART_LEFT)
                    ),
                    _temperature_y(
                        float(item.temperature_c),
                        _CHART_TOP,
                        _CHART_BOTTOM,
                        lower_temp,
                        upper_temp,
                    ),
                    item,
                )
                for item in observations
                if item.temperature_c is not None
            ]
            if len(points) > 1:
                draw.line(
                    [(x, y) for x, y, _ in points],
                    fill=color,
                    width=4,
                    joint="curve",
                )
            for x, y, observation in points:
                radius = 8
                draw.ellipse(
                    (x - radius, y - radius, x + radius, y + radius),
                    fill=(
                        BACKGROUND_COLOR
                        if observation.temperature_disturbances
                        else color
                    ),
                    outline=color,
                    width=3,
                )
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    def _draw_png(
        self,
        cycle: Cycle,
        draw: ImageDraw.ImageDraw,
        font: ImageFont.FreeTypeFont,
        title_font: ImageFont.FreeTypeFont,
        observations: list[DailyObservation],
    ) -> None:
        """Perform the draw png operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            draw (ImageDraw.ImageDraw): Drawing context used to render the chart.
            font (ImageFont.FreeTypeFont): Font used to render chart labels.
            title_font (ImageFont.FreeTypeFont): Font used to render chart titles.
            observations (list[DailyObservation]): Chronologically sorted cycle
                observations.

        Returns:
            None: No value is returned.
        """
        draw.text((80, 48), "Karta cyklu", fill=TEXT_COLOR, font=title_font)
        draw.text(
            (82, 100),
            f"Cykl {cycle.cycle_id}  •  {cycle.start_date.isoformat()}",
            fill=SAGE_COLOR,
            font=font,
        )
        lower_temp, upper_temp = _temperature_bounds(cycle)
        self._draw_png_grid(draw, font, lower_temp, upper_temp)
        self._draw_png_points(cycle, draw, font, (lower_temp, upper_temp), observations)
        self._draw_png_observations(observations, draw, font)

    def _draw_png_grid(
        self,
        draw: ImageDraw.ImageDraw,
        font: ImageFont.FreeTypeFont,
        lower_temp: float,
        upper_temp: float,
    ) -> None:
        """Perform the draw png grid operation.

        Args:
            draw (ImageDraw.ImageDraw): Drawing context used to render the chart.
            font (ImageFont.FreeTypeFont): Font used to render chart labels.
            lower_temp (float): Lower bound of the displayed temperature range.
            upper_temp (float): Upper bound of the displayed temperature range.

        Returns:
            None: No value is returned.
        """
        steps = round((upper_temp - lower_temp) / _TEMP_STEP)
        for step in range(steps + 1):
            temperature = lower_temp + step * _TEMP_STEP
            y = _temperature_y(
                temperature, _CHART_TOP, _CHART_BOTTOM, lower_temp, upper_temp
            )
            line_color = "#D5D6CE" if step % 5 == 0 else "#E9E8E1"
            draw.line((_CHART_LEFT, y, _CHART_RIGHT, y), fill=line_color, width=1)
            if step % 5 == 0:
                draw.text(
                    (26, y - 14), f"{temperature:.2f}", fill=SAGE_COLOR, font=font
                )
        draw.line(
            (_CHART_LEFT, _CHART_TOP, _CHART_LEFT, _CHART_BOTTOM),
            fill="#7F897F",
            width=2,
        )
        draw.line(
            (_CHART_LEFT, _CHART_BOTTOM, _CHART_RIGHT, _CHART_BOTTOM),
            fill="#7F897F",
            width=2,
        )

    def _draw_png_points(
        self,
        cycle: Cycle,
        draw: ImageDraw.ImageDraw,
        font: ImageFont.FreeTypeFont,
        temperature_bounds: tuple[float, float],
        observations: list[DailyObservation],
    ) -> None:
        """Perform the draw png points operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            draw (ImageDraw.ImageDraw): Drawing context used to render the chart.
            font (ImageFont.FreeTypeFont): Font used to render chart labels.
            temperature_bounds (tuple[float, float]): Lower and upper temperature
                bounds used by the chart.
            observations (list[DailyObservation]): Chronologically sorted cycle
                observations.

        Returns:
            None: No value is returned.
        """
        if not observations:
            draw.text(
                (300, 350), "Brak zapisanych obserwacji", fill=SAGE_COLOR, font=font
            )
            return
        lower_temp, upper_temp = temperature_bounds
        span_days = max(
            1,
            (observations[-1].observed_on - cycle.start_date).days,
        )
        points = [
            (
                _CHART_LEFT
                + int(
                    (observation.observed_on - cycle.start_date).days
                    / span_days
                    * (_CHART_RIGHT - _CHART_LEFT)
                ),
                _temperature_y(
                    float(observation.temperature_c),
                    _CHART_TOP,
                    _CHART_BOTTOM,
                    lower_temp,
                    upper_temp,
                ),
                observation,
            )
            for observation in observations
            if observation.temperature_c is not None
        ]
        if len(points) > 1:
            draw.line(
                [(x, y) for x, y, _ in points],
                fill=SAGE_COLOR,
                width=5,
                joint="curve",
            )
        for x, y, observation in points:
            disturbed = bool(observation.temperature_disturbances)
            radius = 9
            draw.ellipse(
                (x - radius, y - radius, x + radius, y + radius),
                fill=BACKGROUND_COLOR if disturbed else SAGE_COLOR,
                outline=SAGE_COLOR,
                width=4,
            )
            day = (observation.observed_on - cycle.start_date).days + 1
            draw.text(
                (x - 10, _CHART_BOTTOM + 18), str(day), fill=TEXT_COLOR, font=font
            )

    def _draw_png_observations(
        self,
        observations: list[DailyObservation],
        draw: ImageDraw.ImageDraw,
        font: ImageFont.FreeTypeFont,
    ) -> None:
        """Perform the draw png observations operation.

        Args:
            observations (list[DailyObservation]): Chronologically sorted cycle
                observations.
            draw (ImageDraw.ImageDraw): Drawing context used to render the chart.
            font (ImageFont.FreeTypeFont): Font used to render chart labels.

        Returns:
            None: No value is returned.
        """
        y = 700
        draw.text((82, y), "Obserwacje", fill=TEXT_COLOR, font=font)
        for observation in observations[:3]:
            parts = [observation.observed_on.isoformat()]
            if observation.bleeding.value != "none":
                parts.append(f"Krwawienie: {observation.bleeding.value}")
            if observation.mucus_sensation:
                parts.append(f"Śluz: {observation.mucus_sensation.value}")
            if observation.notes:
                parts.append(observation.notes)
            y += 38
            draw.text((82, y), " · ".join(parts)[:100], fill=TEXT_COLOR, font=font)

    def _draw_pdf(self, cycle: Cycle, canvas: Canvas) -> None:
        """Perform the draw pdf operation.

        Args:
            cycle (Cycle): Cycle whose observations are being processed.
            canvas (Canvas): PDF canvas used to render the chart.

        Returns:
            None: No value is returned.
        """
        page_width, page_height = landscape(A4)
        left, right = 60, page_width - 35
        top, bottom = page_height - 90, 100
        canvas.setTitle(f"Karta cyklu {cycle.cycle_id}")
        canvas.setFillColor(colors.HexColor(TEXT_COLOR))
        canvas.setFont(_FONT_NAME, 24)
        canvas.drawString(left, page_height - 48, "Karta cyklu")
        canvas.setFont(_FONT_NAME, 12)
        canvas.setFillColor(colors.HexColor(SAGE_COLOR))
        canvas.drawString(
            left,
            page_height - 70,
            f"Cykl {cycle.cycle_id}  •  {cycle.start_date.isoformat()}",
        )
        lower_temp, upper_temp = _temperature_bounds(cycle)
        steps = round((upper_temp - lower_temp) / _TEMP_STEP)
        for step in range(steps + 1):
            temperature = lower_temp + step * _TEMP_STEP
            y = _temperature_y(temperature, top, bottom, lower_temp, upper_temp)
            canvas.setStrokeColor(
                colors.HexColor("#D5D6CE" if step % 5 == 0 else "#E9E8E1")
            )
            canvas.setLineWidth(0.7 if step % 5 == 0 else 0.3)
            canvas.line(left + 40, y, right, y)
            if step % 5 == 0:
                canvas.setFillColor(colors.HexColor(SAGE_COLOR))
                canvas.drawString(left, y - 4, f"{temperature:.2f} °C")

        observations = sorted(cycle.observations, key=lambda item: item.observed_on)
        span_days = max(
            1,
            (observations[-1].observed_on - cycle.start_date).days
            if observations
            else 1,
        )
        chart_width = right - left - 40
        points = [
            (
                left
                + 40
                + (observation.observed_on - cycle.start_date).days
                / span_days
                * chart_width,
                _temperature_y(
                    float(observation.temperature_c),
                    top,
                    bottom,
                    lower_temp,
                    upper_temp,
                ),
                observation,
            )
            for observation in observations
            if observation.temperature_c is not None
        ]
        canvas.setStrokeColor(colors.HexColor(SAGE_COLOR))
        canvas.setFillColor(colors.HexColor(SAGE_COLOR))
        canvas.setLineWidth(2)
        for current, following in zip(points, points[1:], strict=False):
            canvas.line(current[0], current[1], following[0], following[1])
        for x, y, observation in points:
            if observation.temperature_disturbances:
                canvas.setFillColor(colors.white)
            else:
                canvas.setFillColor(colors.HexColor(SAGE_COLOR))
            canvas.circle(x, y, 4, stroke=1, fill=1)
            day = (observation.observed_on - cycle.start_date).days + 1
            canvas.setFillColor(colors.HexColor(TEXT_COLOR))
            canvas.setFont(_FONT_NAME, 9)
            canvas.drawCentredString(x, bottom - 16, str(day))
        canvas.setFont(_FONT_NAME, 10)
        canvas.drawString(left, 58, "Dzień cyklu")
        canvas.drawRightString(
            right,
            58,
            "Puste markery oznaczają temperaturę oznaczoną jako zaburzona.",
        )
        canvas.showPage()


def _temperature_bounds(cycle: Cycle) -> tuple[float, float]:
    """Perform the temperature bounds operation.

    Args:
        cycle (Cycle): Cycle whose observations are being processed.

    Returns:
        tuple[float, float]: Values produced by the operation.
    """
    values = [
        float(observation.temperature_c)
        for observation in cycle.observations
        if observation.temperature_c is not None
    ]
    return _temperature_value_bounds(values)


def _temperature_value_bounds(values: list[float]) -> tuple[float, float]:
    """Perform the temperature value bounds operation.

    Args:
        values (list[float]): Value used by temperature value bounds.

    Returns:
        tuple[float, float]: Values produced by the operation.
    """
    lower = _MIN_TEMP
    upper = _MAX_TEMP
    if values:
        minimum, maximum = min(values), max(values)
        if minimum < lower:
            lower = max(35.5, math.floor((minimum - 0.1) / _TEMP_STEP) * _TEMP_STEP)
        if maximum > upper:
            upper = min(40.0, math.ceil((maximum + 0.1) / _TEMP_STEP) * _TEMP_STEP)
    return lower, upper


def _temperature_y(
    temperature: float,
    top: float,
    bottom: float,
    lower_temp: float,
    upper_temp: float,
) -> int:
    """Perform the temperature y operation.

    Args:
        temperature (float): Temperature value being positioned on the chart.
        top (float): Upper vertical coordinate of the chart area.
        bottom (float): Lower vertical coordinate of the chart area.
        lower_temp (float): Lower bound of the displayed temperature range.
        upper_temp (float): Upper bound of the displayed temperature range.

    Returns:
        int: Value produced by temperature y.
    """
    clamped = min(upper_temp, max(lower_temp, temperature))
    return int(
        bottom - (clamped - lower_temp) / (upper_temp - lower_temp) * (bottom - top)
    )
