from collections.abc import Callable

import flet as ft


class Home(ft.Container):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__(
            content=ft.Column(
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    ft.OutlinedButton(
                        content=ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.TABLE_CHART),
                            ],
                            tight=True,
                        ),
                        tooltip="Open periodic table",
                        on_click=lambda _: on_navigate("/table"),
                    ),
                ],
            ),
            expand=True,
            padding=32,
            margin=0,
        )
