"""Tests for test cycle workflow."""

from datetime import date

import pytest

from rotzercalendar.models.cycle import Bleeding, Cycle, DailyObservation
from rotzercalendar.services.cycle_workflow import start_cycle, upsert_observation


def test_historical_edit_preserves_other_days_and_moves_selected_date() -> None:
    """Test historical edit preserves other days and moves selected date.

    Returns:
        None: No value is returned.
    """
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
    """Test same day save updates without duplicate.

    Returns:
        None: No value is returned.
    """
    existing = DailyObservation(observed_on=date(2026, 1, 1))
    updated = DailyObservation(observed_on=date(2026, 1, 1), notes="updated")
    cycle = Cycle("1", date(2026, 1, 1), observations=(existing,))

    result = upsert_observation(cycle, updated)

    assert result.observations == (updated,)


def test_historical_move_rejects_existing_target_date() -> None:
    """Test historical move rejects existing target date.

    Returns:
        None: No value is returned.
    """
    first = DailyObservation(observed_on=date(2026, 1, 1))
    moving = DailyObservation(observed_on=date(2026, 1, 2))
    occupied = DailyObservation(observed_on=date(2026, 1, 3))
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(first, moving, occupied),
    )
    replacement = DailyObservation(observed_on=date(2026, 1, 3), notes="moved")

    with pytest.raises(ValueError, match="already exists"):
        upsert_observation(cycle, replacement, replacing_date=moving)


def test_historical_move_rejects_missing_source_date() -> None:
    """Test historical move rejects missing source date.

    Returns:
        None: No value is returned.
    """
    cycle = Cycle(
        "1",
        date(2026, 1, 1),
        observations=(DailyObservation(observed_on=date(2026, 1, 1)),),
    )
    missing = DailyObservation(observed_on=date(2026, 1, 2))
    replacement = DailyObservation(observed_on=date(2026, 1, 3))

    with pytest.raises(ValueError, match="was not found"):
        upsert_observation(cycle, replacement, replacing_date=missing)


def test_start_cycle_closes_previous_cycle_day_before() -> None:
    """Test start cycle closes previous cycle day before.

    Returns:
        None: No value is returned.
    """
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
    """Test start cycle rejects non bleeding first observation.

    Returns:
        None: No value is returned.
    """
    with pytest.raises(ValueError, match="must start with a bleeding"):
        start_cycle(
            [],
            DailyObservation(observed_on=date(2026, 1, 1)),
        )


def test_start_cycle_rejects_new_start_before_saved_data_ends() -> None:
    """Test start cycle rejects new start before saved data ends.

    Returns:
        None: No value is returned.
    """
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
    """Test start cycle without existing cycles starts numbering at one.

    Returns:
        None: No value is returned.
    """
    observation = DailyObservation(
        date(2026, 1, 1),
        bleeding=Bleeding.LIGHT,
    )

    cycle, previous = start_cycle([], observation)

    assert cycle.cycle_id == "1"
    assert cycle.observations == (observation,)
    assert previous is None


def test_start_cycle_skips_used_numeric_identifier() -> None:
    """Test start cycle skips used numeric identifier.

    Returns:
        None: No value is returned.
    """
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
