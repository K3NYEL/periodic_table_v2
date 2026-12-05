from collections.abc import Callable

import flet as ft


class Settings(ft.Container):
    _THEME_OPTIONS = (
        (ft.ThemeMode.SYSTEM, "System", ft.Icons.SETTINGS),
        (ft.ThemeMode.LIGHT, "Light", ft.Icons.LIGHT_MODE),
        (ft.ThemeMode.DARK, "Dark", ft.Icons.DARK_MODE),
    )

    def __init__(
        self,
        theme_mode: ft.ThemeMode,
        on_theme_change: Callable[[ft.ThemeMode], None],
        properties_expanded: bool,
        on_properties_default_change: Callable[[bool], None],
    ):
        self._theme_mode = theme_mode
        self._on_theme_change = on_theme_change
        self._on_properties_default_change = on_properties_default_change
        self._theme_buttons: dict[ft.ThemeMode, ft.OutlinedButton] = {}
        self._theme_labels: dict[ft.ThemeMode, ft.Text] = {}
        self._theme_icons: dict[ft.ThemeMode, ft.Icon] = {}
        self._properties_switch = ft.Switch(
            value=properties_expanded,
            on_change=lambda event: self._on_properties_switch_change(
                event.control.value
            ),
        )
        super().__init__(
            content=self._build_content(),
            expand=True,
            padding=0,
            margin=0,
        )

    def _build_content(self) -> ft.Column:
        theme_buttons: list[ft.Control] = []
        for mode, label, icon in self._THEME_OPTIONS:
            theme_buttons.append(
                self._create_theme_button(mode, label, icon)
            )
        return ft.Column(
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                "Settings",
                                size=30,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.ON_SURFACE,
                            ),
                        ],
                        spacing=5,
                    ),
                    padding=ft.Padding.symmetric(horizontal=20, vertical=15),
                    margin=0,
                ),
                ft.Divider(height=1, thickness=1),
                ft.Container(
                    content=ft.Column(
                        controls=[
                            self._appearance_card(theme_buttons),
                            self._table_card(),
                            self._about_card(),
                        ],
                        spacing=16,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                    padding=20,
                    expand=True,
                ),
            ],
        )

    def _create_theme_button(
        self,
        mode: ft.ThemeMode,
        label: str,
        icon: ft.IconData,
    ) -> ft.OutlinedButton:
        is_selected = mode == self._theme_mode
        label_control = ft.Text(
            label,
            color=(
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.ON_SURFACE
            ),
        )
        icon_control = ft.Icon(
            icon,
            size=18,
            color=(
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.ON_SURFACE_VARIANT
            ),
        )
        button = ft.OutlinedButton(
            content=ft.Row(
                controls=[icon_control, label_control],
                spacing=8,
                tight=True,
            ),
            style=self._theme_button_style(is_selected),
            on_click=lambda _, selected_mode=mode: self._select_theme(
                selected_mode
            ),
        )
        self._theme_buttons[mode] = button
        self._theme_labels[mode] = label_control
        self._theme_icons[mode] = icon_control
        return button

    def _theme_button_style(self, is_selected: bool) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            bgcolor=(
                ft.Colors.PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.SURFACE_CONTAINER_HIGH
            ),
            color=(
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.ON_SURFACE
            ),
            side=ft.BorderSide(
                width=1,
                color=(
                    ft.Colors.PRIMARY
                    if is_selected
                    else ft.Colors.OUTLINE_VARIANT
                ),
            ),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        )

    def _appearance_card(
        self,
        theme_buttons: list[ft.Control],
    ) -> ft.Container:
        controls: list[ft.Control] = [
            ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.PALETTE_OUTLINED,
                        color=ft.Colors.PRIMARY,
                    ),
                    ft.Text(
                        "Appearance",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                ],
                spacing=10,
            ),
            ft.Text(
                "Theme",
                weight=ft.FontWeight.W_600,
                color=ft.Colors.ON_SURFACE,
            ),
            ft.Row(
                controls=theme_buttons,
                spacing=8,
                run_spacing=8,
                wrap=True,
            ),
            ft.Row(
                controls=[
                    ft.Text(
                        "Default theme: System",
                        size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.TextButton(
                        content="Restore default",
                        icon=ft.Icons.REPLAY,
                        on_click=lambda _: self._restore_defaults(),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                wrap=True,
            ),
        ]
        return ft.Container(
            content=ft.Column(
                controls=controls,
                spacing=12,
            ),
            padding=20,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=14,
        )

    def _table_card(self) -> ft.Container:
        controls: list[ft.Control] = [
            ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.TABLE_CHART,
                        color=ft.Colors.PRIMARY,
                    ),
                    ft.Text(
                        "Periodic table",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                ],
                spacing=10,
            ),
            ft.Row(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text(
                                "Show properties panel by default",
                                weight=ft.FontWeight.W_600,
                                color=ft.Colors.ON_SURFACE,
                            ),

                        ],
                        spacing=4,
                        expand=True,
                    ),
                    self._properties_switch,
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
            ),
        ]
        return ft.Container(
            content=ft.Column(controls=controls, spacing=12),
            padding=20,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=14,
        )

    def _about_card(self) -> ft.Container:
        controls: list[ft.Control] = [
            ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.INFO_OUTLINE,
                        color=ft.Colors.PRIMARY,
                    ),
                    ft.Text(
                        "About",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                ],
                spacing=10,
            ),
            ft.Text(
                "Version 0.1.0",
                size=12,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ]
        return ft.Container(
            content=ft.Column(controls=controls, spacing=12),
            padding=20,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=14,
        )

    def _select_theme(self, theme_mode: ft.ThemeMode) -> None:
        if theme_mode not in {mode for mode, _, _ in self._THEME_OPTIONS}:
            raise ValueError(f"Unknown theme mode: {theme_mode}")
        self._theme_mode = theme_mode
        for mode, button in self._theme_buttons.items():
            is_selected = mode == theme_mode
            button.style = self._theme_button_style(is_selected)
            self._theme_labels[mode].color = (
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.ON_SURFACE
            )
            self._theme_icons[mode].color = (
                ft.Colors.ON_PRIMARY_CONTAINER
                if is_selected
                else ft.Colors.ON_SURFACE_VARIANT
            )
        self._on_theme_change(theme_mode)
        self.update()

    def _on_properties_switch_change(self, value: bool | None) -> None:
        if not isinstance(value, bool):
            raise ValueError("The default properties setting must be on or off.")
        self._on_properties_default_change(value)

    def _restore_defaults(self) -> None:
        self._properties_switch.value = True
        self._on_properties_default_change(True)
        self._select_theme(ft.ThemeMode.SYSTEM)
