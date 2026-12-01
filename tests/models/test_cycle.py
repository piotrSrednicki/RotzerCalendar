"""Tests for test cycle."""

from datetime import date, datetime, time
from decimal import Decimal

import pytest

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


def test_cycle_json_round_trip_preserves_observations() -> None:
    """Test cycle json round trip preserves observations.

    Returns:
        None: No value is returned.
    """
    observation = DailyObservation(
        observed_on=date(2025, 1, 2),
        temperature_c=Decimal("36.45"),
        measured_at=time(6, 30),
        temperature_site=TemperatureSite.MOUTH,
        temperature_disturbances=frozenset(
            {TemperatureDisturbance.SHORT_OR_INTERRUPTED_SLEEP}
        ),
        bleeding=Bleeding.SPOTTING,
        ovulation_pain=False,
        notes="Spokojna noc",
    )
    cycle = Cycle(
        cycle_id="cycle-1",
        start_date=date(2025, 1, 1),
        observations=(observation,),
    )

    restored = Cycle.from_json(cycle.to_json())

    assert restored == cycle


def test_observation_requires_temperature_context() -> None:
    """Test observation requires temperature context.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError, match="measured_at and temperature_site"):
        DailyObservation(
            observed_on=date(2025, 1, 2),
            temperature_c=Decimal("36.4"),
        )


@pytest.mark.parametrize(
    ("field_name", "value", "message"),
    [
        ("bleeding", "heavy", "bleeding must be a Bleeding"),
        ("mucus_sensation", "wet", "mucus_sensation must be"),
        (
            "mucus_qualities",
            frozenset({"creamy"}),
            "mucus_qualities must be",
        ),
        ("cervix_position", "high", "cervix_position must be"),
        ("cervix_consistency", "soft", "cervix_consistency must be"),
        ("cervix_opening", "open", "cervix_opening must be"),
        ("ovulation_pain", 1, "ovulation_pain must be"),
        ("lh_test_positive", "yes", "lh_test_positive must be"),
        ("measured_at", "06:30", "measured_at must be"),
        ("temperature_site", "mouth", "temperature_site must be"),
        (
            "temperature_disturbances",
            frozenset({"other"}),
            "temperature_disturbances must be",
        ),
    ],
)
def test_observation_rejects_invalid_enum_or_optional_field_types(
    field_name: str,
    value: object,
    message: str,
) -> None:
    """Test observation rejects invalid enum or optional field types.

    Args:
        field_name (str): Name of the field being validated.
        value (object): Value supplied for validation.
        message (str): Expected portion of the error message.

    Returns:
        None: No value is returned.
    """
    values: dict[str, object] = {"observed_on": date(2025, 1, 2)}
    values[field_name] = value

    with pytest.raises(TypeError, match=message):
        DailyObservation(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "temperature",
    [Decimal("35.49"), Decimal("40.01"), Decimal("36.451")],
)
def test_observation_rejects_temperature_outside_supported_input(
    temperature: Decimal,
) -> None:
    """Test observation rejects temperature outside supported input.

    Args:
        temperature (Decimal): Temperature value being positioned on the chart.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError):
        DailyObservation(
            observed_on=date(2025, 1, 2),
            temperature_c=temperature,
            measured_at=time(6, 30),
            temperature_site=TemperatureSite.MOUTH,
        )


def test_cycle_rejects_duplicate_observation_dates() -> None:
    """Test cycle rejects duplicate observation dates.

    Returns:
        None: No value is returned.
    """
    observed_on = date(2025, 1, 2)
    observation = DailyObservation(observed_on=observed_on)

    with pytest.raises(ValueError, match="multiple observations per date"):
        Cycle(
            cycle_id="cycle-1",
            start_date=date(2025, 1, 1),
            observations=(observation, observation),
        )


def test_cycle_rejects_observation_after_end_date() -> None:
    """Test cycle rejects observation after end date.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError, match="after the cycle end"):
        Cycle(
            cycle_id="cycle-1",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 3),
            observations=(DailyObservation(observed_on=date(2025, 1, 4)),),
        )


def test_cycle_rejects_unsupported_json_version() -> None:
    """Test cycle rejects unsupported json version.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError, match="unsupported cycle schema version"):
        Cycle.from_json('{"schema_version":2}')


def test_cycle_rejects_invalid_json() -> None:
    """Test cycle rejects invalid json.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError, match="valid JSON"):
        Cycle.from_json("{")


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        (
            {"observed_on": datetime(2025, 1, 2)},
            TypeError,
            "observed_on must be a date",
        ),
        (
            {
                "observed_on": date(2025, 1, 2),
                "temperature_c": 36.5,
            },
            TypeError,
            "temperature_c must be a Decimal",
        ),
        (
            {
                "observed_on": date(2025, 1, 2),
                "temperature_c": Decimal("NaN"),
            },
            ValueError,
            "temperature_c must be finite",
        ),
        (
            {
                "observed_on": date(2025, 1, 2),
                "measured_at": time(6, 30),
            },
            ValueError,
            "measurement details require temperature_c",
        ),
        (
            {
                "observed_on": date(2025, 1, 2),
                "temperature_disturbances": frozenset({TemperatureDisturbance.OTHER}),
            },
            ValueError,
            "disturbances require a temperature measurement",
        ),
        (
            {"observed_on": date(2025, 1, 2), "mucus_peak": 1},
            TypeError,
            "mucus_peak must be a boolean",
        ),
        (
            {"observed_on": date(2025, 1, 2), "notes": None},
            TypeError,
            "notes must be a string",
        ),
    ],
)
def test_observation_rejects_invalid_field_types_and_values(
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    """Test observation rejects invalid field types and values.

    Args:
        kwargs (dict[str, object]): Constructor fields supplied to the model under
            test.
        error (type[Exception]): Exception type expected for this validation case.
        message (str): Expected portion of the error message.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(error, match=message):
        DailyObservation(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"cycle_id": 1}, TypeError, "cycle_id must be a string"),
        ({"cycle_id": " "}, ValueError, "cycle_id must not be empty"),
        (
            {"start_date": datetime(2025, 1, 1)},
            TypeError,
            "start_date must be a date",
        ),
        (
            {"end_date": datetime(2025, 1, 2)},
            TypeError,
            "end_date must be a date or None",
        ),
        (
            {"end_date": date(2024, 12, 31)},
            ValueError,
            "end_date cannot be before",
        ),
        ({"notes": None}, TypeError, "notes must be a string"),
        (
            {"observations": [DailyObservation(date(2025, 1, 1))]},
            TypeError,
            "observations must be a tuple",
        ),
        (
            {"observations": (DailyObservation(date(2024, 12, 31)),)},
            ValueError,
            "before the cycle start",
        ),
    ],
)
def test_cycle_rejects_invalid_fields(
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    """Test cycle rejects invalid fields.

    Args:
        kwargs (dict[str, object]): Constructor fields supplied to the model under
            test.
        error (type[Exception]): Exception type expected for this validation case.
        message (str): Expected portion of the error message.

    Returns:
        None: No value is returned.
    """
    values: dict[str, object] = {
        "cycle_id": "cycle-1",
        "start_date": date(2025, 1, 1),
        **kwargs,
    }
    with pytest.raises(error, match=message):
        Cycle(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":{}}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[null]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","temperature_c":"hot"}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","temperature_c":36.5}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","measured_at":"invalid"}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","measured_at":6}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","bleeding":1}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","bleeding":"unknown"}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","mucus_qualities":"creamy"}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","mucus_peak":1}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"2025-01-01",'
        '"observations":[{"observed_on":"2025-01-01","notes":null}]}',
        '{"schema_version":1,"cycle_id":"1","start_date":"not-a-date",'
        '"observations":[]}',
        '{"schema_version":1,"cycle_id":"1","start_date":1,"observations":[]}',
        '{"schema_version":1,"cycle_id":1,"start_date":"2025-01-01","observations":[]}',
    ],
)
def test_cycle_rejects_malformed_serialized_fields(content: str) -> None:
    """Test cycle rejects malformed serialized fields.

    Args:
        content (str): Serialized content to parse or store.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError):
        Cycle.from_json(content)


def test_cycle_json_round_trip_preserves_optional_observation_fields() -> None:
    """Test cycle json round trip preserves optional observation fields.

    Returns:
        None: No value is returned.
    """
    observation = DailyObservation(
        observed_on=date(2025, 1, 2),
        temperature_c=Decimal("36.50"),
        measured_at=time(6, 30),
        temperature_site=TemperatureSite.RECTUM,
        temperature_disturbances=frozenset({TemperatureDisturbance.OTHER}),
        bleeding=Bleeding.HEAVY,
        mucus_sensation=MucusSensation.SLIPPERY_OR_WET,
        mucus_qualities=frozenset({MucusQuality.CREAMY, MucusQuality.STRETCHY}),
        mucus_peak=True,
        cervix_position=CervixPosition.HIGH,
        cervix_consistency=CervixConsistency.SOFT,
        cervix_opening=CervixOpening.OPEN,
        ovulation_pain=True,
        breast_symptom=False,
        intercourse=True,
        lh_test_positive=False,
        notes="full observation",
    )
    cycle = Cycle(
        "cycle-all-fields",
        date(2025, 1, 1),
        end_date=date(2025, 1, 3),
        notes="completed",
        observations=(observation,),
    )

    assert Cycle.from_json(cycle.to_json()) == cycle
