from collections.abc import Callable

import flet as ft

from components.sidebar_buttons import SidebarButtons
# from view.settings_view import Settings


class Sidebar(ft.Container):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__()

        self._is_expanded = True

        self.border = ft.Border.only(
            right=ft.BorderSide(
                width=1,
                color="#3F3F46",
            )
        )

        self.width = 250
        self.padding = 10
        self.animate_size = ft.Animation(
            260,
            ft.AnimationCurve.EASE_IN_OUT,
        )

        self._menu_title = ft.Text(
            "Menu",
            size=30,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_SURFACE,
        )
        self._menu_button = ft.OutlinedButton(
            content=ft.Icon(
                ft.Icons.MENU_OPEN,
                height=40,
                size=30,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            width=48,
            on_click=lambda _: self.toggle_sidebar(),
            style=ft.ButtonStyle(
                side={
                    ft.ControlState.DEFAULT: ft.BorderSide(
                        width=0,
                        color=ft.Colors.TRANSPARENT,
                    ),
                    ft.ControlState.HOVERED: ft.BorderSide(
                        width=0,
                        color=ft.Colors.BLUE,
                    ),
                    ft.ControlState.PRESSED: ft.BorderSide(
                        width=0,
                        color=ft.Colors.BLUE_700,
                    ),
                },
                shape=ft.RoundedRectangleBorder(
                    radius=10,
                ),
                padding=0,
            ),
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
        self.width = 250 if self._is_expanded else 60
        self.padding = 10 if self._is_expanded else 0
        self._header_row.alignment = (
            ft.MainAxisAlignment.START
            if self._is_expanded
            else ft.MainAxisAlignment.CENTER
        )
        self._menu_title.visible = self._is_expanded
        self._menu_spacer.visible = self._is_expanded
        self._divider.visible = self._is_expanded
        self._section_spacer.visible = self._is_expanded
        self._sidebar_buttons.visible = self._is_expanded
        self._menu_button.content = ft.Icon(
            ft.Icons.MENU_OPEN if self._is_expanded else ft.Icons.MENU,
            height=40,
            size=30,
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        self.update()

    def set_active_route(self, route: str) -> None:
        self._navigation_buttons.set_active_route(route)

