from collections.abc import Callable

import flet as ft

from components.element_grid import ElementGrid
from components.navbar import Navbar
from components.sub_navbar import SubNavbar


class Table(ft.Container):
    def __init__(
        self,
        properties_expanded: bool = True,
        on_open_in_lab: Callable[[int], None] | None = None,
    ):
        self.element = ElementGrid(
            properties_expanded,
            on_open_in_lab=on_open_in_lab,
        )
        self.navbar = Navbar(
            self.element.set_query,
            self.element.toggle_properties,
            properties_expanded,
        )
        self.sub_navbar = SubNavbar(self.element.set_category)
        super().__init__(
            content=ft.Column(
                spacing=0,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    self.navbar,
                    ft.Divider(height=1, thickness=1),
                    self.sub_navbar,
                    self.element,
                ],
            ),
            expand=True,
            padding=0,
            margin=0,
        )
