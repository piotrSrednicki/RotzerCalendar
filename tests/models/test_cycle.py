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
    with pytest.raises(ValueError, match="measured_at and temperature_site"):
        DailyObservation(
            observed_on=date(2025, 1, 2),
            temperature_c=Decimal("36.4"),
        )


@pytest.mark.parametrize(
    "temperature",
    [Decimal("35.49"), Decimal("40.01"), Decimal("36.451")],
)
def test_observation_rejects_temperature_outside_supported_input(
    temperature: Decimal,
) -> None:
    with pytest.raises(ValueError):
        DailyObservation(
            observed_on=date(2025, 1, 2),
            temperature_c=temperature,
            measured_at=time(6, 30),
            temperature_site=TemperatureSite.MOUTH,
        )


def test_cycle_rejects_duplicate_observation_dates() -> None:
    observed_on = date(2025, 1, 2)
    observation = DailyObservation(observed_on=observed_on)

    with pytest.raises(ValueError, match="multiple observations per date"):
        Cycle(
            cycle_id="cycle-1",
            start_date=date(2025, 1, 1),
            observations=(observation, observation),
        )


def test_cycle_rejects_observation_after_end_date() -> None:
    with pytest.raises(ValueError, match="after the cycle end"):
        Cycle(
            cycle_id="cycle-1",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 3),
            observations=(DailyObservation(observed_on=date(2025, 1, 4)),),
        )


def test_cycle_rejects_unsupported_json_version() -> None:
    with pytest.raises(ValueError, match="unsupported cycle schema version"):
        Cycle.from_json('{"schema_version":2}')


def test_cycle_rejects_invalid_json() -> None:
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
    with pytest.raises(ValueError):
        Cycle.from_json(content)


def test_cycle_json_round_trip_preserves_optional_observation_fields() -> None:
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
