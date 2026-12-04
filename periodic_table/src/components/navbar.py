from collections.abc import Callable

import flet as ft


class Navbar(ft.Container):
    _SEARCH_FIELD_WIDTH = 300
    _SIDE_SLOT_WIDTH = 220

    def __init__(
        self,
        on_search: Callable[[str], None],
        on_toggle_properties: Callable[[], bool],
        properties_expanded: bool = True,
    ):
        self._on_toggle_properties = on_toggle_properties
        self._properties_expanded = properties_expanded
        self.search_field = ft.TextField(
            hint_text="Search by name, symbol, number, or property...",
            prefix_icon=ft.Icons.SEARCH,
            width=self._SEARCH_FIELD_WIDTH,
            dense=True,
            on_change=lambda event: on_search(event.control.value or ""),
            border={
                ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                    border_radius=12,
                    side=ft.BorderSide(
                        width=1, color=ft.Colors.OUTLINE
                    ),
                ),
                ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                    border_radius=10,
                    side=ft.BorderSide(width=2, color=ft.Colors.PRIMARY),
                ),
            },
        )
        self.properties_button = ft.TextButton(
            content=(
                "Hide properties" if properties_expanded else "Show properties"
            ),
            icon=(
                ft.Icons.VISIBILITY_OFF
                if properties_expanded
                else ft.Icons.VISIBILITY
            ),
            on_click=lambda _: self._toggle_properties(),
        )
        super().__init__(
            content=ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Text(
                            "Periodic Table",
                            size=30,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.ON_SURFACE,
                            opacity=1,
                        ),
                        width=self._SIDE_SLOT_WIDTH,
                        alignment=ft.Alignment.CENTER_LEFT,
                    ),
                    ft.Container(
                        content=self.search_field,
                        width=self._SEARCH_FIELD_WIDTH,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Container(
                        content=self.properties_button,
                        width=self._SIDE_SLOT_WIDTH,
                        alignment=ft.Alignment.CENTER_RIGHT,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
                wrap=True,
                spacing=0,
            ),
            min_height=75,
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        )

    def _toggle_properties(self) -> None:
        self._properties_expanded = self._on_toggle_properties()
        self.properties_button.content = (
            "Hide properties" if self._properties_expanded else "Show properties"
        )
        self.properties_button.icon = (
            ft.Icons.VISIBILITY_OFF
            if self._properties_expanded
            else ft.Icons.VISIBILITY
        )
        self.update()
