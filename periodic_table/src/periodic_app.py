import logging

_ENTRY_ANIMATION_MS = 140

import flet as ft

from pages.home.view import Home
from pages.settings.view import Settings
from pages.table.view import Table
from shell.sidebar import Sidebar
from pages.catalog.view import Chart
from pages.laboratory.view import Laboratory


_logger = logging.getLogger(__name__)


def _app(page: ft.Page):
    sidebar = Sidebar(page.navigate)

    page.title = "Gab Periodic Table"
    page.padding = 0
    page.theme_mode = ft.ThemeMode.DARK
    properties_expanded = True
    pending_laboratory_element: int | None = None
    pending_laboratory_reaction_id: str | None = None
    chart_content: Chart | None = None

    def _open_element_in_lab(number: int) -> None:
        nonlocal pending_laboratory_element
        pending_laboratory_element = number
        page.navigate("/laboratory")

    def _open_reaction_in_lab(reaction_id: str) -> None:
        nonlocal pending_laboratory_reaction_id
        pending_laboratory_reaction_id = reaction_id
        page.pop_dialog()
        page.navigate("/laboratory")

    def _set_theme_mode(theme_mode: ft.ThemeMode) -> None:
        page.theme_mode = theme_mode
        page.update()

    def _set_default_properties_expanded(expanded: bool) -> None:
        nonlocal properties_expanded
        properties_expanded = expanded

    def _content_for_route(route: str):
        nonlocal chart_content, pending_laboratory_element
        nonlocal pending_laboratory_reaction_id
        if route == "/":
            return Home(page.navigate)
        if route == "/table":
            initial_width = max(0, float(page.width or 0) - float(sidebar.width or 250) - 40)
            table = Table(
                properties_expanded,
                on_open_in_lab=_open_element_in_lab,
                initial_width=initial_width,
            )
            if _ENTRY_ANIMATION_MS <= 0:
                return table
            entry = ft.Container(
                content=table,
                expand=True,
                opacity=0,
                animate_opacity=ft.Animation(_ENTRY_ANIMATION_MS, ft.AnimationCurve.EASE_OUT),
            )

            def _reveal_table(_event=None):
                if entry.opacity == 0:
                    entry.opacity = 1
                    entry.update()

            entry.on_mount = _reveal_table
            return entry
        if route == "/laboratory":
            initial_element = pending_laboratory_element
            initial_reaction_id = pending_laboratory_reaction_id
            pending_laboratory_element = None
            pending_laboratory_reaction_id = None
            return Laboratory(
                initial_element=initial_element,
                initial_reaction_id=initial_reaction_id,
            )
        if route == "/chart":
            if chart_content is None:
                chart_content = Chart(
                    page,
                    on_open_in_lab=_open_reaction_in_lab,
                )
            return chart_content
        if route == "/settings":
            return Settings(
                page.theme_mode or ft.ThemeMode.DARK,
                _set_theme_mode,
                properties_expanded,
                _set_default_properties_expanded,
            )

        page_titles = {
            "/analysis": "Analysis",
            "/calculator": "Calculator",
        }
        title = page_titles.get(route)
        if title is None:
            title = "Page not found"
            message = f"No page is registered for {route}."
        else:
            message = f"The {title.lower()} page is coming soon."

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=28, weight=ft.FontWeight.BOLD),
                    ft.Text(message),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            expand=True,
        )

    main_content = ft.Container(
        content=ft.Container(),
        expand=True,
    )
    view = ft.View(
        route=page.route or "/",
        controls=[
            ft.Row(
                spacing=0,
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    sidebar,
                    main_content,
                ],
            )
        ],
        padding=0,
    )
    page.views.clear()
    page.views.append(view)

    def _route_change(_event=None):
        route = page.route or "/"
        next_content = _content_for_route(route)
        view.route = route
        main_content.content = next_content
        sidebar.set_active_route(route)
        page.update()

    page.on_route_change = _route_change
    _route_change()
