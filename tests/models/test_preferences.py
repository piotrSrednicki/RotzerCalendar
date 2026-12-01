"""Tests for test preferences."""

from datetime import time, timezone

import pytest

from rotzercalendar.models.cycle import TemperatureSite
from rotzercalendar.models.preferences import UserPreferences


def test_preferences_json_roundtrip() -> None:
    """Test preferences json roundtrip."""
    preferences = UserPreferences(
        default_measurement_time=time(7, 15),
        default_temperature_site=TemperatureSite.VAGINA,
    )

    assert UserPreferences.from_json(preferences.to_json()) == preferences


@pytest.mark.parametrize(
    "content",
    [
        '{"schema_version":2,"default_measurement_time":"06:30",'
        '"default_temperature_site":"mouth"}',
        '{"schema_version":1,"default_measurement_time":"not-a-time",'
        '"default_temperature_site":"mouth"}',
        '{"schema_version":1,"default_measurement_time":"06:30",'
        '"default_temperature_site":"unsupported"}',
    ],
)
def test_preferences_reject_invalid_or_unsupported_json(content: str) -> None:
    """Test preferences reject invalid or unsupported json."""
    with pytest.raises(ValueError):
        UserPreferences.from_json(content)


def test_preferences_rejects_seconds_and_timezone() -> None:
    """Test preferences rejects seconds and timezone."""
    with pytest.raises(ValueError, match="HH:MM"):
        UserPreferences(default_measurement_time=time(6, 30, 1))

    with pytest.raises(ValueError, match="HH:MM"):
        UserPreferences(default_measurement_time=time(6, 30, tzinfo=timezone.utc))


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        (
            {"default_measurement_time": "06:30"},
            TypeError,
            "default_measurement_time must be a time",
        ),
        (
            {"default_temperature_site": "mouth"},
            TypeError,
            "default_temperature_site must be a TemperatureSite",
        ),
    ],
)
def test_preferences_validate_constructor_types(
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    """Test preferences validate constructor types."""
    with pytest.raises(error, match=message):
        UserPreferences(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "content",
    [
        "{",
        "[]",
        '{"schema_version":1,"default_measurement_time":6,'
        '"default_temperature_site":"mouth"}',
        '{"schema_version":1,"default_measurement_time":"06:30:01",'
        '"default_temperature_site":"mouth"}',
        '{"schema_version":1,"default_measurement_time":"06:30+00:00",'
        '"default_temperature_site":"mouth"}',
        '{"schema_version":1,"default_measurement_time":"06:30",'
        '"default_temperature_site":1}',
    ],
)
def test_preferences_reject_malformed_json_fields(content: str) -> None:
    """Test preferences reject malformed json fields."""
    with pytest.raises(ValueError):
        UserPreferences.from_json(content)
