import flet as ft

from rotzercalendar.ui.app import main as create_app


def main(page: ft.Page) -> None:
    """Run the RotzerCalendar page."""
    create_app(page)


def run() -> None:
    """Start Flet with the stable OAuth callback port."""
    ft.run(main, port=8550)
