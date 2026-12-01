"""Tests for test entrypoint."""

import flet as ft
import pytest

import rotzercalendar


def test_run_loads_local_environment_before_starting_flet(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test run loads local environment before starting flet."""
    events: list[str] = []
    run_options: dict[str, object] = {}

    def fake_run(*_args: object, **kwargs: object) -> None:
        """Perform the fake run operation."""
        events.append("flet")
        run_options.update(kwargs)

    monkeypatch.setattr(rotzercalendar, "load_dotenv", lambda: events.append("dotenv"))
    monkeypatch.setattr(ft, "run", fake_run)

    rotzercalendar.run()

    assert events == ["dotenv", "flet"]
    assert run_options == {"port": 8000, "view": ft.AppView.WEB_BROWSER}


def test_main_creates_app_for_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test main creates app for page."""
    page = object()
    received: list[object] = []
    monkeypatch.setattr(rotzercalendar, "create_app", received.append)

    rotzercalendar.main(page)  # type: ignore[arg-type]

    assert received == [page]
