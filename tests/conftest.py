"""Shared pytest fixtures for RotzerCalendar tests."""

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


@pytest.fixture(autouse=True)
def isolated_oauth_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep OAuth environment variables isolated between tests.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch environment.

    Returns:
        None: No value is returned.
    """
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_SECRET", raising=False)
    monkeypatch.delenv("GOOGLE_OAUTH_REDIRECT_URL", raising=False)


@pytest.fixture
def configured_oauth_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure a desktop OAuth environment for sign-in tests.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch environment.

    Returns:
        None: No value is returned.
    """
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "test.apps.googleusercontent.com")
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv(
        "GOOGLE_OAUTH_REDIRECT_URL",
        "http://localhost:8000/oauth_callback",
    )


@pytest.fixture
def sample_observation() -> DailyObservation:
    """Create a fully populated observation for model and workflow tests.

    Returns:
        DailyObservation: Valid observation with temperature and mucus context.
    """
    return DailyObservation(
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


@pytest.fixture
def sample_cycle(sample_observation: DailyObservation) -> Cycle:
    """Create a cycle containing the shared sample observation.

    Args:
        sample_observation (DailyObservation): Observation included in the cycle.

    Returns:
        Cycle: Valid cycle used across tests.
    """
    return Cycle(
        cycle_id="cycle-1",
        start_date=date(2025, 1, 1),
        observations=(sample_observation,),
    )
