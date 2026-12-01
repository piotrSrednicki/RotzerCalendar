"""Validated user preferences stored with the user's Google Drive data."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import time
from typing import Self

from rotzercalendar.models.cycle import TemperatureSite


@dataclass(frozen=True, slots=True)
class UserPreferences:
    """Non-clinical defaults used to prefill observation entry."""

    default_measurement_time: time = time(6, 30)
    default_temperature_site: TemperatureSite = TemperatureSite.MOUTH

    def __post_init__(self) -> None:
        """Initialize validated instance state."""
        if not isinstance(self.default_measurement_time, time):
            raise TypeError("default_measurement_time must be a time")
        if (
            self.default_measurement_time.second
            or self.default_measurement_time.microsecond
            or self.default_measurement_time.tzinfo
        ):
            raise ValueError("default_measurement_time must use local HH:MM precision")
        if not isinstance(self.default_temperature_site, TemperatureSite):
            raise TypeError("default_temperature_site must be a TemperatureSite")

    def to_json(self) -> str:
        """Serialize preferences using a versioned JSON representation.

        Returns:
            str: Compact JSON representation of these preferences.
        """
        return json.dumps(
            {
                "schema_version": 1,
                "default_measurement_time": self.default_measurement_time.isoformat(
                    timespec="minutes"
                ),
                "default_temperature_site": self.default_temperature_site.value,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )

    @classmethod
    def from_json(cls, content: str) -> Self:
        """Parse and validate a serialized preferences document.

        Args:
            content (str): JSON settings document to parse.

        Returns:
            Self: Validated preferences represented by the document.
        """
        try:
            data = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError("Preferences must contain valid JSON") from error
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Preferences use an unsupported schema version")

        time_value = data.get("default_measurement_time")
        if not isinstance(time_value, str):
            raise ValueError("default_measurement_time must be an ISO time")
        try:
            measurement_time = time.fromisoformat(time_value)
        except ValueError as error:
            raise ValueError("default_measurement_time must be an ISO time") from error
        if (
            measurement_time.second
            or measurement_time.microsecond
            or measurement_time.tzinfo
        ):
            raise ValueError("default_measurement_time must use local HH:MM precision")

        site_value = data.get("default_temperature_site")
        if not isinstance(site_value, str):
            raise ValueError("default_temperature_site must be a string")
        try:
            site = TemperatureSite(site_value)
        except ValueError as error:
            raise ValueError("default_temperature_site is not supported") from error
        return cls(
            default_measurement_time=measurement_time,
            default_temperature_site=site,
        )
