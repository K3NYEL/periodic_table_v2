"""Flet application composition root."""

from __future__ import annotations

import logging
from collections.abc import Callable

import flet as ft

from shared.theme import is_dark
from shell.navigation import NavigationController
from shell.sidebar import Sidebar


_logger = logging.getLogger(__name__)


def _app(page: ft.Page) -> None:
    """Configure the persistent shell and delegate route state to navigation."""
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE)
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.title = "Gab Periodic Table"
    page.padding = 0

    sidebar = Sidebar(page.navigate)
    main_content = ft.Container(
        content=ft.Container(),
        expand=True,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
    )
    view = ft.View(
        route=page.route or "/",
        controls=[
            ft.Row(
                spacing=0,
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[sidebar, main_content],
            )
        ],
        padding=0,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
    )
    page.views.clear()
    page.views.append(view)

    def apply_active_theme() -> None:
        content = main_content.content
        if content is not None and hasattr(content, "apply_theme"):
            content.apply_theme(is_dark(page))

    def set_theme_mode(theme_mode: ft.ThemeMode) -> None:
        page.theme_mode = theme_mode
        apply_active_theme()
        page.update()

    def platform_brightness_change(_event=None) -> None:
        apply_active_theme()
        page.update()

    navigation = NavigationController(
        page=page,
        sidebar=sidebar,
        main_content=main_content,
        view=view,
        set_theme_mode=set_theme_mode,
    )
    page.on_route_change = navigation.route_change
    page.on_platform_brightness_change = platform_brightness_change
    navigation.route_change()
