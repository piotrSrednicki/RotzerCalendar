"""Cycle creation and observation-editing invariants."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

from rotzercalendar.models.cycle import Bleeding, Cycle, DailyObservation


def upsert_observation(
    cycle: Cycle,
    observation: DailyObservation,
    replacing_date: DailyObservation | None = None,
) -> Cycle:
    """Create or edit one daily entry without losing other observations.

    Args:
        cycle (Cycle): Cycle whose saved observations are being updated.
        observation (DailyObservation): New or edited daily observation.
        replacing_date (DailyObservation | None): Existing entry being moved, if any.

    Returns:
        Cycle: Updated cycle with observations sorted by date.
    """
    if replacing_date is not None:
        saved_dates = {item.observed_on for item in cycle.observations}
        if replacing_date.observed_on not in saved_dates:
            raise ValueError("The observation to replace was not found in the cycle.")
        target_dates = {
            item.observed_on
            for item in cycle.observations
            if item.observed_on != replacing_date.observed_on
        }
        if observation.observed_on in target_dates:
            raise ValueError(
                "An observation already exists on the selected replacement date."
            )
    excluded_dates = {observation.observed_on}
    if replacing_date is not None:
        excluded_dates.add(replacing_date.observed_on)
    observations = [
        item for item in cycle.observations if item.observed_on not in excluded_dates
    ]
    observations.append(observation)
    return replace(
        cycle,
        observations=tuple(sorted(observations, key=lambda item: item.observed_on)),
    )


def start_cycle(
    cycles: list[Cycle], first_observation: DailyObservation
) -> tuple[Cycle, Cycle | None]:
    """Build a new bleeding-started cycle and optionally close the prior one.

    Args:
        cycles (list[Cycle]): Existing cycles used to choose the next identifier
            and identify the current open cycle.
        first_observation (DailyObservation): First bleeding observation of the
            new cycle.

    Returns:
        tuple[Cycle, Cycle | None]: New cycle and the closed prior cycle, if any.
    """
    if first_observation.bleeding is Bleeding.NONE:
        raise ValueError("A new cycle must start with a bleeding observation.")

    start_date = first_observation.observed_on
    open_cycles = [cycle for cycle in cycles if cycle.end_date is None]
    previous = max(open_cycles, key=lambda item: item.start_date, default=None)
    if previous is not None:
        latest_recorded_date = max(
            (item.observed_on for item in previous.observations),
            default=previous.start_date,
        )
        if start_date <= latest_recorded_date:
            raise ValueError(
                "The new cycle must start after the previous cycle's saved dates."
            )
        closed_previous = replace(
            previous,
            end_date=start_date - timedelta(days=1),
        )
    else:
        closed_previous = None

    next_number = (
        max(
            (int(cycle.cycle_id) for cycle in cycles if cycle.cycle_id.isdigit()),
            default=0,
        )
        + 1
    )
    new_cycle = Cycle(
        cycle_id=str(next_number),
        start_date=start_date,
        observations=(first_observation,),
    )
    return new_cycle, closed_previous
