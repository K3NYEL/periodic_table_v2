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
                    ft.Text(
                        "Welcome to the Periodic Table",
                        size=32,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Explore the elements and discover their properties.",
                        size=16,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.OutlinedButton(
                        content=ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.TABLE_CHART),
                                ft.Text("Explore the table"),
                            ],
                            tight=True,
                        ),
                        on_click=lambda _: on_navigate("/table"),
                    ),
                ],
            ),
            expand=True,
            padding=32,
            margin=0,
        )
