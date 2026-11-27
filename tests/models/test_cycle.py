from datetime import date, time
from decimal import Decimal

import pytest

from rotzercalendar.models.cycle import (
    Bleeding,
    Cycle,
    DailyObservation,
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
