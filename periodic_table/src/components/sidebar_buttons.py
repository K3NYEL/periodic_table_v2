from collections.abc import Callable

import flet as ft


class SidebarButtons(ft.Column):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__(
            spacing=8,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        self._buttons: dict[str, ft.OutlinedButton] = {}
        self._button_content: dict[str, tuple[ft.Icon, ft.Text]] = {}
        self.controls = [
            self._create_button("Home", ft.Icons.HOME, "/", on_navigate),
            self._create_button("Table", ft.Icons.TABLE_CHART, "/table", on_navigate),
            self._create_button(
                "Laboratory",
                ft.Icons.SCIENCE,
                "/laboratory",
                on_navigate,
            ),
            self._create_button("Catalog", ft.Icons.CATEGORY, "/chart", on_navigate),
            self._create_button("Analysis", ft.Icons.ANALYTICS, "/analysis", on_navigate),
            self._create_button("Calculator", ft.Icons.CALCULATE, "/calculator", on_navigate),
            ft.Container(expand=True),
            ft.Divider(height=1, thickness=1),
            self._create_button("Settings", ft.Icons.SETTINGS, "/settings", on_navigate),
        ]
        self.set_active_route("/")

    def _create_button(
        self,
        text: str,
        icon,
        route: str,
        on_navigate: Callable[[str], None],
    ):
        icon_control = ft.Icon(icon, size=25, color=ft.Colors.ON_SURFACE)
        label = ft.Text(
            text,
            size=14,
            weight=ft.FontWeight.W_500,
            color=ft.Colors.ON_SURFACE,
            opacity=1,
        )
        button = ft.OutlinedButton(
            on_click=lambda _: on_navigate(route),
            animate_scale=ft.Animation(
                180,
                ft.AnimationCurve.EASE_IN_OUT,
            ),
            style=self._button_style(False),
            content=ft.Row(
                controls=[
                    ft.Container(
                        content=icon_control,
                        width=35,
                        height=50,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Container(label, expand=True),
                ],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
            ),
        )
        self._buttons[route] = button
        self._button_content[route] = (icon_control, label)
        return button

    def set_active_route(self, route: str) -> None:
        for button_route, button in self._buttons.items():
            is_active = button_route == route
            button.style = self._button_style(is_active)
            icon, label = self._button_content[button_route]
            color = ft.Colors.BLUE if is_active else ft.Colors.ON_SURFACE
            button.scale = 1.02 if is_active else 1
            icon.color = color
            label.color = color
            label.weight = (
                ft.FontWeight.BOLD if is_active else ft.FontWeight.W_500
            )

    def _button_style(self, is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            bgcolor={
                ft.ControlState.DEFAULT: ft.Colors.SURFACE_CONTAINER_HIGH,
                ft.ControlState.HOVERED: ft.Colors.SURFACE_CONTAINER,
                ft.ControlState.PRESSED: ft.Colors.SURFACE_CONTAINER_HIGH,
            },
            color={
                ft.ControlState.DEFAULT: (
                    ft.Colors.BLUE if is_active else ft.Colors.ON_SURFACE
                ),
                ft.ControlState.HOVERED: ft.Colors.BLUE,
                ft.ControlState.PRESSED: ft.Colors.BLUE_700,
            },
            side={
                ft.ControlState.DEFAULT: ft.BorderSide(
                    width=2 if is_active else 0,
                    color=ft.Colors.BLUE if is_active else ft.Colors.TRANSPARENT,
                ),
                ft.ControlState.HOVERED: ft.BorderSide(
                    width=2,
                    color=ft.Colors.BLUE,
                ),
                ft.ControlState.PRESSED: ft.BorderSide(
                    width=2,
                    color=ft.Colors.BLUE_700,
                ),
            },
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding.symmetric(horizontal=12, vertical=5),
        )
