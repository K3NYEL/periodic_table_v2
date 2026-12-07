from collections.abc import Callable

import flet as ft


class Navbar(ft.Container):
    def __init__(self, on_search: Callable[[str], None]):
        self.search_field = ft.TextField(
            hint_text="Name, symbol, number, group:8, period:4, block:d",
            prefix_icon=ft.Icons.SEARCH,
            expand=True,
            dense=True,
            on_change=lambda event: on_search(event.control.value or ""),
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(width=1, color=ft.Colors.OUTLINE),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=10,
                    side=ft.BorderSide(width=2, color=ft.Colors.PRIMARY),
                ),
            },
        )
        super().__init__(
            content=ft.Row(
                controls=[
                    self.search_field,               
                ],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
            min_height=75,
            padding=ft.Padding.symmetric(horizontal=10, vertical=14),
        )
