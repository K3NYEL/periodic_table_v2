from collections.abc import Callable

import flet as ft

class Navbar(ft.Container):
    def __init__(
        self,
        on_search: Callable[[str], None],
        # on_toggle_properties: Callable[[], bool],
        # properties_expanded: bool = True,
    ):
        # self._on_toggle_properties = on_toggle_properties
        # self._properties_expanded = properties_expanded
        self.search_field = ft.TextField(
            hint_text="Name, symbol, number, group:8, period:4, block:d",
            prefix_icon=ft.Icons.SEARCH,
            expand=1,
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
        # self.properties_button = ft.TextButton(
        #     content=(
        #         "Hide properties" if properties_expanded else "Show properties"
        #     ),
        #     icon=(
        #         ft.Icons.VISIBILITY_OFF
        #         if properties_expanded
        #         else ft.Icons.VISIBILITY
        #     ),
        #     on_click=lambda _: self._toggle_properties(),
        # )
        super().__init__(
            content=ft.Row(
                controls=[
                    self.search_field,
                    # self.properties_button,
                ],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
                spacing=12,
            ),
            min_height=75,
            padding=ft.Padding.symmetric(horizontal=10, vertical=14),
        )

    # def _toggle_properties(self) -> None:
    #     self._properties_expanded = self._on_toggle_properties()
    #     self.properties_button.content = (
    #         "Hide properties" if self._properties_expanded else "Show properties"
    #     )
    #     self.properties_button.icon = (
    #         ft.Icons.VISIBILITY_OFF
    #         if self._properties_expanded
    #         else ft.Icons.VISIBILITY
    #     )
    #     self.update()
