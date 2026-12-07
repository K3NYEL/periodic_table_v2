from collections.abc import Callable

import flet as ft

ACCENT = ft.Colors.PRIMARY
_BUTTON_HEIGHT = 48
_COLLAPSED_WIDTH = 72
_SIDEBAR_PADDING = 10
_ICON_SLOT_WIDTH = _COLLAPSED_WIDTH - 2 * _SIDEBAR_PADDING
_LABEL_WIDTH = 150
_ANIM = ft.Animation(
    duration=220,
    curve=ft.AnimationCurve.EASE_IN_OUT,
)
_LABEL_OPACITY_ANIM = ft.Animation(
    duration=150,
    curve=ft.AnimationCurve.EASE_OUT,
)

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
            overflow=ft.TextOverflow.CLIP,
        )
        icon_container = ft.Container(
            content=icon_control,
            width=_ICON_SLOT_WIDTH,
            height=_BUTTON_HEIGHT,
            alignment=ft.Alignment.CENTER,
        )
        label_container = ft.Container(
            content=label,
            width=_LABEL_WIDTH,
            opacity=1,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            animate=_ANIM,
            animate_opacity=_LABEL_OPACITY_ANIM,
        )
        row = ft.Row(
            controls=[
                icon_container,
                label_container,
            ],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
        )
        button = ft.OutlinedButton(
            on_click=lambda _: on_navigate(route),
            height=_BUTTON_HEIGHT,
            style=self._button_style(False),
            content=row,
        )
        self._rows[route] = row
        self._labels[route] = text
        self._buttons[route] = button
        self._button_content[route] = (icon_control, label)
        return button

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        for route, row in self._rows.items():
            _, label_container = row.controls
            label_container.width = 0 if collapsed else _LABEL_WIDTH
            label_container.opacity = 0 if collapsed else 1
            self._buttons[route].tooltip = (
                self._labels[route] if collapsed else None
            )

    def set_active_route(self, route: str) -> None:
        self._active_route = route
        for button_route, button in self._buttons.items():
            is_active = button_route == route
            button.style = self._button_style(is_active)
            icon, label = self._button_content[button_route]
            color = ACCENT if is_active else ft.Colors.ON_SURFACE_VARIANT
            icon.color = color
            label.color = ft.Colors.ON_SURFACE if is_active else color
            label.weight = ft.FontWeight.W_600 if is_active else ft.FontWeight.W_500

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
            padding=ft.Padding.all(0),
        )