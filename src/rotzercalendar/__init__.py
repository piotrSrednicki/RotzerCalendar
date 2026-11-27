import flet as ft


def main(page: ft.Page) -> None:
    page.title = "RotzerCalendar"
    page.add(ft.Text("Hello from Flet!"))


def run() -> None:
    ft.run(main)
