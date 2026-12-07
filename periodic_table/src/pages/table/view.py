from collections.abc import Callable

import flet as ft

from shared.element_grid import ElementGrid
from pages.table.navbar import Navbar
from pages.table.sub_navbar import SubNavbar


class Table(ft.Container):
    def __init__(
        self,
        properties_expanded: bool = True,
        on_open_in_lab: Callable[[int], None] | None = None,
        initial_width: float = 0,
        entry_animation_ms: int = 0,
        is_dark: bool = True,
    ):
        self.element = ElementGrid(
            properties_expanded,
            on_open_in_lab=on_open_in_lab,
            initial_width=initial_width,
            is_dark=is_dark,
        )
        self.navbar = Navbar(
            self.element.set_query,
            self.element.toggle_properties,
            properties_expanded,
        )
        self.sub_navbar = SubNavbar(self.element.set_category, is_dark=is_dark)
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
    def set_properties_expanded(self, expanded: bool) -> None:
        if self.element._properties_expanded != expanded:
            try:
                self.element.toggle_properties()
            except RuntimeError:
                pass
        self.navbar.set_properties_expanded(expanded)

    def apply_theme(self, is_dark: bool) -> None:
        try:
            self.element.apply_theme(is_dark)
        except RuntimeError:
            pass
        try:
            self.sub_navbar.apply_theme(is_dark)
        except RuntimeError:
            pass

