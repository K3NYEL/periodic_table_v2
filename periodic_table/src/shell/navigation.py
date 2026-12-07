"""Route resolution and one-shot navigation state for the application shell."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from pages.catalog.view import Chart
from pages.home.view import Home
from pages.laboratory.view import Laboratory
from pages.settings.view import Settings
from pages.table.view import Table
from shared.theme import is_dark
from shell.sidebar import Sidebar


class NavigationController:
    """Own route content creation, cached catalog state, and one-time handoffs."""

    def __init__(
        self,
        page: ft.Page,
        sidebar: Sidebar,
        main_content: ft.Container,
        view: ft.View,
        set_theme_mode: Callable[[ft.ThemeMode], None],
    ) -> None:
        self.page = page
        self.sidebar = sidebar
        self.main_content = main_content
        self.view = view
        self.set_theme_mode = set_theme_mode
        self.properties_expanded = True
        self.pending_laboratory_element: int | None = None
        self.pending_laboratory_reaction_id: str | None = None
        self._chart_content: Chart | None = None

    def open_element_in_lab(self, number: int) -> None:
        """Queue one selected element and navigate to the laboratory."""
        self.pending_laboratory_element = number
        self.page.navigate("/laboratory")

    def open_reaction_in_lab(self, reaction_id: str) -> None:
        """Queue one selected reaction and navigate to the laboratory."""
        self.pending_laboratory_reaction_id = reaction_id
        self.page.pop_dialog()
        self.page.navigate("/laboratory")

    def set_default_properties_expanded(self, expanded: bool) -> None:
        self.properties_expanded = expanded

    def content_for_route(self, route: str) -> ft.Control:
        """Create route content and consume transient handoff data exactly once."""
        if route == "/":
            return Home(self.page.navigate)
        if route == "/table":
            initial_width = max(
                0,
                float(getattr(self.page, "width", 0) or 0)
                - float(getattr(self.sidebar, "width", 250) or 250)
                - 40,
            )
            return Table(
                self.properties_expanded,
                on_open_in_lab=self.open_element_in_lab,
                initial_width=initial_width,
                is_dark=is_dark(self.page),
            )
        if route == "/laboratory":
            initial_element = self.pending_laboratory_element
            initial_reaction_id = self.pending_laboratory_reaction_id
            self.pending_laboratory_element = None
            self.pending_laboratory_reaction_id = None
            return Laboratory(
                initial_element=initial_element,
                initial_reaction_id=initial_reaction_id,
                is_dark=is_dark(self.page),
            )
        if route == "/chart":
            if self._chart_content is None:
                self._chart_content = Chart(
                    self.page,
                    on_open_in_lab=self.open_reaction_in_lab,
                )
            return self._chart_content
        if route == "/settings":
            return Settings(
                self.page.theme_mode or ft.ThemeMode.SYSTEM,
                self.set_theme_mode,
                self.properties_expanded,
                self.set_default_properties_expanded,
            )

        page_titles = {
            "/analysis": "Analysis",
            "/calculator": "Calculator",
        }
        title = page_titles.get(route, "Page not found")
        message = (
            f"The {title.lower()} page is coming soon."
            if route in page_titles
            else f"No page is registered for {route}."
        )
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

    def route_change(self, _event=None) -> None:
        """Resolve the current route and update the persistent shell view."""
        route = self.page.route or "/"
        self.main_content.content = self.content_for_route(route)
        self.view.route = route
        self.sidebar.set_active_route(route)
        self.page.update()
