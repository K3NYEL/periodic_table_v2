from collections.abc import Callable

import flet as ft

from components.element_categories import CATEGORY_COLORS, PHASE_COLORS, PHASES


class SubNavbar(ft.Container):
    _FILTERS: tuple[tuple[str, str | None], ...] = (
        ("All", None),
        ("Alkali metals", "Alkali metal"),
        ("Alkaline earth", "Alkaline earth metal"),
        ("Transition metals", "Transition metal"),
        ("Post-transition", "Post-transition metal"),
        ("Metalloids", "Metalloid"),
        ("Nonmetals", "Nonmetal"),
        ("Halogens", "Halogen"),
        ("Noble gases", "Noble gas"),
        ("Lanthanides", "Lanthanoid"),
        ("Actinides", "Actinoid"),
    )

    def __init__(self, on_category_change: Callable[[str | None], None]):
        self._on_category_change = on_category_change
        self._buttons: dict[str | None, ft.OutlinedButton] = {}
        self._labels: dict[str | None, ft.Text] = {}
        self._row = ft.Row(
            controls=[],
            expand=True,
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
        )
        super().__init__(
            content=ft.Row(
                controls=[self._row, self._phase_legend()],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            height=60,
            padding=ft.Padding.symmetric(horizontal=8),
        )
        for label, category in self._FILTERS:
            self._row.controls.append(self._create_button(label, category))
        self._set_active(None)

    def _phase_legend(self) -> ft.Row:
        entries = [
            ft.Row(
                controls=[
                    ft.Container(
                        width=10,
                        height=10,
                        bgcolor=PHASE_COLORS[phase],
                        border_radius=3,
                    ),
                    ft.Text(
                        phase,
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
                spacing=4,
                tight=True,
            )
            for phase in PHASES
        ]
        return ft.Row(
            controls=[
                ft.Container(
                    width=1,
                    height=24,
                    bgcolor=ft.Colors.OUTLINE_VARIANT,
                ),
                *entries,
            ],
            spacing=8,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _create_button(self, label: str, category: str | None) -> ft.OutlinedButton:
        label_control = ft.Text(
            label,
            size=14,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_SURFACE,
        )
        category_color = (
            CATEGORY_COLORS[category]
            if category is not None
            else "#CBD5E1"
        )
        marker = ft.Container(
            width=10,
            height=10,
            bgcolor=category_color,
            border_radius=3,
        )
        button = ft.OutlinedButton(
            on_click=lambda _: self.set_category(category),
            style=self._button_style(False),
            content=ft.Row(
                controls=[marker, label_control],
                spacing=6,
                tight=True,
            ),
        )
        self._buttons[category] = button
        self._labels[category] = label_control
        return button

    def _button_style(self, is_active: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            bgcolor={
                ft.ControlState.DEFAULT: (
                    ft.Colors.PRIMARY_CONTAINER
                    if is_active
                    else ft.Colors.TRANSPARENT
                ),
                ft.ControlState.HOVERED: ft.Colors.SURFACE_CONTAINER,
                ft.ControlState.PRESSED: ft.Colors.SURFACE_CONTAINER_HIGH,
            },
            color={
                ft.ControlState.DEFAULT: ft.Colors.ON_SURFACE,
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
            padding=ft.Padding.symmetric(
                horizontal=12,
                vertical=5,
            ),
        )

    def _set_active(self, category: str | None) -> None:
        for button_category, button in self._buttons.items():
            is_active = button_category == category
            button.style = self._button_style(is_active)
            self._labels[button_category].color = (
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_active
                else ft.Colors.ON_SURFACE
            )

    def set_category(self, category: str | None) -> None:
        if category not in self._buttons:
            raise ValueError(f"Unknown element category: {category}")
        self._set_active(category)
        self._on_category_change(category)
        self.update()
