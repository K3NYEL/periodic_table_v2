from collections.abc import Callable

import flet as ft

from shell.sidebar_buttons import SidebarButtons


class Sidebar(ft.Container):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__()

        self._is_expanded = True

        self.width = 250
        self.animate = ft.Animation(
            duration=220,
            curve=ft.AnimationCurve.EASE_IN_OUT,
        )
        self._border_right = ft.Border.only(
            right=ft.BorderSide(
                width=1,
                color=ft.Colors.OUTLINE_VARIANT
            )
        )   
        
        self.bgcolor = ft.Colors.SURFACE_CONTAINER_LOW
        self.padding = 10
        self.clip_behavior = ft.ClipBehavior.HARD_EDGE

        self._menu_button = ft.IconButton(
            icon=ft.Icons.MENU_OPEN,
            icon_size=26,
            icon_color=ft.Colors.ON_SURFACE_VARIANT,
            tooltip="Collapse menu",
            on_click=lambda _: self.toggle_sidebar(),
        )
        self._divider = ft.Divider(height=1, thickness=1)
        self._section_spacer = ft.Container(
            padding=0,
            height=25,
        )
        self._navigation_buttons = SidebarButtons(on_navigate)
        self._sidebar_buttons = ft.Container(
            content=self._navigation_buttons,
            padding=0,
            expand=True,
            alignment=ft.Alignment.CENTER,
        )
        self._header_container = ft.Container(
            content=self._menu_button,
            width=float("inf"),
            height=55,
            alignment=ft.Alignment(-1, 0),
            animate_alignment=ft.Animation(
                duration=220,
                curve=ft.AnimationCurve.EASE_IN_OUT,
            ),
            margin=0,
        )

        self.content = ft.Column(
            margin=0,
            spacing=10,
            controls=[
                self._header_container,

                self._divider,

                self._section_spacer,

                self._sidebar_buttons,
            ],
        )

    def toggle_sidebar(self) -> None:
        self._is_expanded = not self._is_expanded
        self.width = 250  if self._is_expanded else 72
        self.border = self._border_right if self._is_expanded else None
        self._menu_button.icon = (
            ft.Icons.MENU_OPEN if self._is_expanded else ft.Icons.MENU
        )
        self._menu_button.tooltip = (
            "Collapse menu" if self._is_expanded else "Expand menu"
        )

        self._apply_layout()
        self.update()

    def _apply_layout(self) -> None:
        expanded = self._is_expanded
        self._header_container.alignment = (
            ft.Alignment(-1, 0)
            if expanded
            else ft.Alignment(0, 0)
        )

        self._navigation_buttons.set_collapsed(not expanded)

    def set_active_route(self, route: str) -> None:
        self._navigation_buttons.set_active_route(route)
