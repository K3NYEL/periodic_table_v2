from collections.abc import Callable

import flet as ft

ACCENT = ft.Colors.PRIMARY
_BUTTON_HEIGHT = 48

class SidebarButtons(ft.Column):
    def __init__(self, on_navigate: Callable[[str], None]):
        super().__init__(
            spacing=4,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        self._collapsed = False
        self._active_route = "/"
        self._buttons: dict[str, ft.OutlinedButton] = {}
        self._rows: dict[str, ft.Row] = {}
        self._labels: dict[str, str] = {}
        self._indicators: dict[str, ft.Container] = {}
        self._button_content: dict[str, tuple[ft.Icon, ft.Text]] = {}
        self.controls = [
            self._create_button("Home", ft.Icons.HOME_ROUNDED, "/", on_navigate),
            self._create_button("Table", ft.Icons.GRID_VIEW_ROUNDED, "/table", on_navigate),
            self._create_button(
                "Laboratory",
                ft.Icons.SCIENCE_ROUNDED,
                "/laboratory",
                on_navigate,
            ),
            self._create_button("Catalog", ft.Icons.CATEGORY, "/chart", on_navigate),
            self._create_button("Analysis", ft.Icons.ANALYTICS, "/analysis", on_navigate),
            self._create_button(
                "Calculator",
                ft.Icons.CALCULATE,
                "/calculator",
                on_navigate,
            ),
            ft.Container(expand=True),
            ft.Divider(height=1, thickness=1),
            ft.Container(height=4),
            self._create_button("Settings", ft.Icons.SETTINGS_ROUNDED, "/settings", on_navigate),
        ]
        self.set_active_route("/")

    def _create_button(
        self,
        text: str,
        icon,
        route: str,
        on_navigate: Callable[[str], None],
    ):
        icon_control = ft.Icon(icon, size=22, color=ft.Colors.ON_SURFACE_VARIANT)
        label = ft.Text(
            text,
            size=14,
            weight=ft.FontWeight.W_500,
            color=ft.Colors.ON_SURFACE_VARIANT,
            max_lines=1,
            no_wrap=True,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        # Barrita lateral que marca la ruta activa
        indicator = ft.Container(
            width=4,
            height=22,
            border_radius=2,
            bgcolor=ft.Colors.TRANSPARENT,
            animate=ft.Animation(
                duration=140,
                curve=ft.AnimationCurve.EASE_OUT,
            ),
        )
        row = ft.Row(
            controls=[
                indicator,
                ft.Container(
                    content=icon_control,
                    width=32,
                    height=44,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Container(label, expand=True),
            ],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        )
        button = ft.OutlinedButton(
            on_click=lambda _: on_navigate(route),
            on_hover=self._on_button_hover,
            height=_BUTTON_HEIGHT,
            scale=1,
            animate_scale=ft.Animation(
                duration=120,
                curve=ft.AnimationCurve.EASE_OUT,
            ),
            style=self._button_style(False),
            content=row,
        )
        self._rows[route] = row
        self._labels[route] = text
        self._buttons[route] = button
        self._indicators[route] = indicator
        self._button_content[route] = (icon_control, label)
        return button

    @staticmethod
    def _on_button_hover(event: ft.ControlEvent) -> None:
        event.control.scale = (
            1.015 if str(event.data).lower() == "true" else 1
        )
        event.control.update()

    def set_collapsed(self, collapsed: bool) -> None:
        """Modo compacto: solo iconos (con tooltip) en vez de icono + texto."""
        self._collapsed = collapsed
        for route, row in self._rows.items():
            _, label = self._button_content[route]
            label.visible = not collapsed
            self._indicators[route].visible = not collapsed
            row.alignment = (
                ft.MainAxisAlignment.CENTER
                if collapsed
                else ft.MainAxisAlignment.START
            )
            # el contenedor del label usa expand; se oculta con el texto
            label_container = row.controls[2]
            label_container.visible = not collapsed
            self._buttons[route].tooltip = self._labels[route] if collapsed else None
        self.set_active_route(self._active_route)

    def set_active_route(self, route: str) -> None:
        self._active_route = route
        for button_route, button in self._buttons.items():
            is_active = button_route == route
            button.style = self._button_style(is_active)
            button.scale = 1.015 if is_active else 1
            icon, label = self._button_content[button_route]
            color = ACCENT if is_active else ft.Colors.ON_SURFACE_VARIANT
            icon.color = color
            label.color = ft.Colors.ON_SURFACE if is_active else color
            label.weight = ft.FontWeight.W_600 if is_active else ft.FontWeight.W_500
            self._indicators[button_route].bgcolor = (
                ACCENT if is_active else ft.Colors.TRANSPARENT
            )

    def _button_style(self, is_active: bool) -> ft.ButtonStyle:
        tint = ft.Colors.with_opacity
        if is_active:
            bgcolor = {
                ft.ControlState.DEFAULT: tint(0.14, ACCENT),
                ft.ControlState.HOVERED: tint(0.20, ACCENT),
                ft.ControlState.PRESSED: tint(0.26, ACCENT),
            }
        else:
            bgcolor = {
                ft.ControlState.DEFAULT: ft.Colors.TRANSPARENT,
                ft.ControlState.HOVERED: tint(0.07, ft.Colors.ON_SURFACE),
                ft.ControlState.PRESSED: tint(0.12, ft.Colors.ON_SURFACE),
            }
        return ft.ButtonStyle(
            bgcolor=bgcolor,
            overlay_color=ft.Colors.TRANSPARENT,
            side=ft.BorderSide(width=0, color=ft.Colors.TRANSPARENT),
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.Padding.symmetric(
                horizontal=0 if self._collapsed else 8,
                vertical=0,
            ),
        )