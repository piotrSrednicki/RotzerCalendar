from datetime import time, timezone

import pytest

from rotzercalendar.models.cycle import TemperatureSite
from rotzercalendar.models.preferences import UserPreferences


def test_preferences_json_roundtrip() -> None:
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
    with pytest.raises(ValueError):
        UserPreferences.from_json(content)


def test_preferences_rejects_seconds_and_timezone() -> None:
    with pytest.raises(ValueError, match="HH:MM"):
        UserPreferences(default_measurement_time=time(6, 30, 1))

    with pytest.raises(ValueError, match="HH:MM"):
        UserPreferences(default_measurement_time=time(6, 30, tzinfo=timezone.utc))
