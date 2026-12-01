"""Tests for test entrypoint."""

import flet as ft
import pytest

import rotzercalendar


def test_run_loads_local_environment_before_starting_flet(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test run loads local environment before starting flet.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    events: list[str] = []
    run_options: dict[str, object] = {}

    def fake_run(*_args: object, **kwargs: object) -> None:
        """Perform the fake run operation.

        Args:
            *_args (object): Value used by fake run.
            **kwargs (object): Constructor fields supplied to the model under test.

        Returns:
            None: No value is returned.
        """
        events.append("flet")
        run_options.update(kwargs)

    monkeypatch.setattr(rotzercalendar, "load_dotenv", lambda: events.append("dotenv"))
    monkeypatch.setattr(ft, "run", fake_run)

    rotzercalendar.run()

    assert events == ["dotenv", "flet"]
    assert run_options == {"port": 8000, "view": ft.AppView.WEB_BROWSER}


def test_main_creates_app_for_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test main creates app for page.

    Args:
        monkeypatch (pytest.MonkeyPatch): Pytest fixture used to patch dependencies.

    Returns:
        None: No value is returned.
    """
    page = object()
    received: list[object] = []
    monkeypatch.setattr(rotzercalendar, "create_app", received.append)

    rotzercalendar.main(page)  # type: ignore[arg-type]

    assert received == [page]
