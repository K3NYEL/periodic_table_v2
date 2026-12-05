from collections.abc import Callable

import flet as ft

from shell.sidebar_buttons import SidebarButtons
# from view.settings_view import Settings


class Sidebar(ft.Container):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__()

        self._is_expanded = True

        self.border = ft.Border.only(
            right=ft.BorderSide(
                width=1,
                color=ft.Colors.OUTLINE_VARIANT,
            )
        )

        self.width = 250
        self.bgcolor = ft.Colors.SURFACE_CONTAINER_LOW
        self.padding = 10
        self.clip_behavior = ft.ClipBehavior.HARD_EDGE

        self._menu_title = ft.Text(
            "Menu",
            size=22,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_SURFACE,
        )
        self._menu_button = ft.IconButton(
            icon=ft.Icons.MENU_OPEN,
            icon_size=26,
            icon_color=ft.Colors.ON_SURFACE_VARIANT,
            tooltip="Collapse menu",
            on_click=lambda _: self.toggle_sidebar(),
        )
        self._menu_spacer = ft.Container(expand=True)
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
        self._header_row = ft.Row(
            controls=[
                self._menu_title,
                self._menu_spacer,
                self._menu_button,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.START,
        )

        self.content = ft.Column(
            margin=0,
            spacing=10,
            controls=[
                ft.Container(
                    content=self._header_row,
                    height=55,      
                    margin=0,
                ),

                self._divider,

                self._section_spacer,

                self._sidebar_buttons,
            ],
        )

    def toggle_sidebar(self) -> None:
        self._is_expanded = not self._is_expanded
        self.width = 250 if self._is_expanded else 72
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
        self._header_row.alignment = (
            ft.MainAxisAlignment.START
            if expanded
            else ft.MainAxisAlignment.CENTER
        )
        self._menu_title.visible = expanded
        self._menu_spacer.visible = expanded
        self._navigation_buttons.set_collapsed(not expanded)

    def set_active_route(self, route: str) -> None:
        self._navigation_buttons.set_active_route(route)