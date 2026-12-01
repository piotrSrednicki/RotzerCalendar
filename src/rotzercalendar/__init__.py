"""RotzerCalendar package."""

import flet as ft
from dotenv import load_dotenv

from rotzercalendar.constants import APP_PORT
from rotzercalendar.ui.app import main as create_app


def main(page: ft.Page) -> None:
    """Run the RotzerCalendar page.

    Args:
        page (ft.Page): Flet page configured by the application.

    Returns:
        None: No value is returned.
    """
    create_app(page)


def run() -> None:
    """Load local configuration and start the web app with its OAuth callback.

    Returns:
        None: No value is returned.
    """
    load_dotenv()
    ft.run(main, port=APP_PORT, view=ft.AppView.WEB_BROWSER)
