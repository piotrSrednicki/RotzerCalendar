"""RotzerCalendar package."""

import flet as ft
from dotenv import load_dotenv

from rotzercalendar.ui.app import main as create_app


def main(page: ft.Page) -> None:
    """Run the RotzerCalendar page.

    Args:
        page (ft.Page): Flet page to populate with the application.
    """
    create_app(page)


def run() -> None:
    """Load local configuration and start the web app with its OAuth callback."""
    load_dotenv()
    ft.run(main, port=8000, view=ft.AppView.WEB_BROWSER)
