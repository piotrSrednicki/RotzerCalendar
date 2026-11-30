from datetime import date

import pytest

from rotzercalendar.models.cycle import Bleeding, Cycle, DailyObservation
from rotzercalendar.services.cycle_workflow import start_cycle, upsert_observation


def test_historical_edit_preserves_other_days_and_moves_selected_date() -> None:
    first = DailyObservation(observed_on=date(2026, 1, 1))
    middle = DailyObservation(observed_on=date(2026, 1, 2))
    last = DailyObservation(observed_on=date(2026, 1, 3))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(first, middle, last),
    )
    moved = DailyObservation(observed_on=date(2026, 1, 4))

    result = upsert_observation(cycle, moved, replacing_date=middle)

    assert result.observations == (first, last, moved)


def test_same_day_save_updates_without_duplicate() -> None:
    existing = DailyObservation(observed_on=date(2026, 1, 1))
    updated = DailyObservation(observed_on=date(2026, 1, 1), notes="updated")
    cycle = Cycle("1", date(2026, 1, 1), observations=(existing,))

    result = upsert_observation(cycle, updated)

    assert result.observations == (updated,)


def test_start_cycle_closes_previous_cycle_day_before() -> None:
    previous = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(DailyObservation(observed_on=date(2026, 1, 28)),),
    )
    first_day = DailyObservation(
        observed_on=date(2026, 1, 29),
        bleeding=Bleeding.MODERATE,
    )

    new_cycle, closed_previous = start_cycle([previous], first_day)

    assert new_cycle.cycle_id == "2"
    assert new_cycle.start_date == date(2026, 1, 29)
    assert closed_previous is not None
    assert closed_previous.end_date == date(2026, 1, 28)


def test_start_cycle_rejects_non_bleeding_first_observation() -> None:
    with pytest.raises(ValueError, match="must start with a bleeding"):
        start_cycle(
            [],
            DailyObservation(observed_on=date(2026, 1, 1)),
        )


def test_start_cycle_rejects_new_start_before_saved_data_ends() -> None:
    previous = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(DailyObservation(observed_on=date(2026, 1, 28)),),
    )
    first_day = DailyObservation(
        observed_on=date(2026, 1, 28),
        bleeding=Bleeding.MODERATE,
    )

    with pytest.raises(ValueError, match="after the previous cycle"):
        start_cycle([previous], first_day)


def test_start_cycle_without_existing_cycles_starts_numbering_at_one() -> None:
    observation = DailyObservation(
        date(2026, 1, 1),
        bleeding=Bleeding.LIGHT,
    )

    cycle, previous = start_cycle([], observation)

    assert cycle.cycle_id == "1"
    assert cycle.observations == (observation,)
    assert previous is None


def test_start_cycle_skips_used_numeric_identifier() -> None:
    existing = [
        Cycle("1", date(2025, 1, 1), end_date=date(2025, 1, 2)),
        Cycle("3", date(2025, 2, 1), end_date=date(2025, 2, 2)),
        Cycle("legacy", date(2025, 3, 1), end_date=date(2025, 3, 2)),
    ]
    observation = DailyObservation(
        date(2026, 1, 1),
        bleeding=Bleeding.LIGHT,
    )

    cycle, previous = start_cycle(existing, observation)

    assert cycle.cycle_id == "4"
    assert previous is None
