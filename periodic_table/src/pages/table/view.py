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
    ):
        self.element = ElementGrid(
            properties_expanded,
            on_open_in_lab=on_open_in_lab,
            initial_width=initial_width,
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
        if entry_animation_ms > 0:
            self.opacity = 0
            self.animate_opacity = ft.Animation(
                entry_animation_ms,
                ft.AnimationCurve.EASE_OUT,
            )

    def did_mount(self):
        """Reveal the table after Flet attaches it to the page."""
        super().did_mount()
        if self.opacity == 0:
            self.opacity = 1
            self.update()
