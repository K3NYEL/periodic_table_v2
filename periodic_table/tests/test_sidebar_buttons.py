from types import SimpleNamespace

import flet as ft

from shell.sidebar import Sidebar
from shell import sidebar_buttons as navigation_buttons_module
from shell.sidebar_buttons import SidebarButtons
from pages.catalog.view import Chart
from pages.home.view import Home
from pages.settings.view import Settings
from pages.table.view import Table
from pages.laboratory.view import Laboratory
from periodic_app import _app


def _assert_active_route(navigation_buttons, active_route):
    assert navigation_buttons._active_route == active_route
    for route, button in navigation_buttons._buttons.items():
        icon, label = navigation_buttons._button_content[route]
        is_active = route == active_route
        expected_icon_color = (
            ft.Colors.PRIMARY if is_active else ft.Colors.ON_SURFACE_VARIANT
        )
        expected_label_color = (
            ft.Colors.ON_SURFACE
            if is_active
            else ft.Colors.ON_SURFACE_VARIANT
        )
        expected_background = (
            ft.Colors.with_opacity(0.14, ft.Colors.PRIMARY)
            if is_active
            else ft.Colors.TRANSPARENT
        )
        assert icon.color == expected_icon_color
        assert label.color == expected_label_color
        assert button.style.bgcolor[ft.ControlState.DEFAULT] == expected_background



def test_sidebar_buttons_navigate_to_their_routes():
    selected_routes = []
    sidebar_buttons = SidebarButtons(selected_routes.append)
    buttons = [
        control
        for control in sidebar_buttons.controls
        if isinstance(control, ft.OutlinedButton)
    ]

    for button in buttons:
        button.on_click(None)

    assert selected_routes == [
        "/",
        "/table",
        "/laboratory",
        "/chart",
        "/analysis",
        "/calculator",
        "/settings",
    ]


def test_navigation_buttons_mark_only_the_active_route():
    sidebar_buttons = SidebarButtons(lambda _: None)

    _assert_active_route(sidebar_buttons, "/")
    sidebar_buttons.set_active_route("/table")
    _assert_active_route(sidebar_buttons, "/table")


def test_sidebar_collapses_and_expands_with_animated_labels():
    sidebar = Sidebar(lambda _: None)
    sidebar.update = lambda: None
    navigation_buttons = sidebar._navigation_buttons

    sidebar.toggle_sidebar()
    assert sidebar.width == 72
    assert sidebar._menu_button.icon == ft.Icons.MENU
    assert navigation_buttons._rows["/"].controls[1].width == 0
    assert navigation_buttons._rows["/"].controls[1].opacity == 0
    assert navigation_buttons._buttons["/"].tooltip == "Home"

    sidebar.toggle_sidebar()
    assert sidebar.width == 250
    assert sidebar._menu_button.icon == ft.Icons.MENU_OPEN
    assert navigation_buttons._rows["/"].controls[1].width == 150
    assert navigation_buttons._rows["/"].controls[1].opacity == 1
    assert navigation_buttons._buttons["/"].tooltip is None


def test_sidebar_icon_slots_and_rows_keep_fixed_alignment():
    sidebar = Sidebar(lambda _: None)
    sidebar.update = lambda: None
    navigation_buttons = sidebar._navigation_buttons

    expanded_padding = navigation_buttons._buttons["/"].style.padding
    for collapsed in (True, False):
        navigation_buttons.set_collapsed(collapsed)
        row = navigation_buttons._rows["/"]
        icon_container, label_container = row.controls

        assert row.alignment == ft.MainAxisAlignment.START
        assert row.spacing == 0
        assert icon_container.width == navigation_buttons_module._ICON_SLOT_WIDTH
        assert label_container.animate_opacity is not None
        assert navigation_buttons._buttons["/"].style.padding == expanded_padding



def test_home_and_table_routes_show_separate_content_without_replacing_view():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    page = FakePage()
    _app(page)
    assert page.theme_mode == ft.ThemeMode.SYSTEM
    original_view = page.views[0]
    sidebar = original_view.controls[0].controls[0]
    main_content = original_view.controls[0].controls[1]
    assert isinstance(main_content, ft.Container)
    assert not isinstance(main_content, ft.AnimatedSwitcher)
    navigation_buttons = sidebar._navigation_buttons

    assert isinstance(main_content.content, Home)
    cached_home = main_content.content
    _assert_active_route(navigation_buttons, "/")

    table_button = sidebar._sidebar_buttons.content.controls[1]
    table_button.on_click(None)

    assert page.views[0] is original_view
    assert page.views[0].route == "/table"
    assert isinstance(main_content.content, Table)
    cached_table = main_content.content
    _assert_active_route(navigation_buttons, "/table")
    _assert_active_route(navigation_buttons, "/table")
    page.navigate("/")
    assert main_content.content is cached_home
    page.navigate("/table")
    assert main_content.content is cached_table
    page.navigate("/laboratory")
    assert isinstance(main_content.content, Laboratory)
    assert page.views[0].route == "/laboratory"

    page.navigate("/settings")
    assert isinstance(main_content.content, Settings)
    settings = main_content.content
    cached_settings = settings
    settings.update = lambda: None
    settings._theme_buttons[ft.ThemeMode.LIGHT].on_click(None)
    assert page.theme_mode == ft.ThemeMode.LIGHT
    settings._theme_buttons[ft.ThemeMode.SYSTEM].on_click(None)
    assert page.theme_mode == ft.ThemeMode.SYSTEM
    settings._theme_buttons[ft.ThemeMode.DARK].on_click(None)
    assert page.theme_mode == ft.ThemeMode.DARK

    settings._properties_switch.on_change(
        SimpleNamespace(control=SimpleNamespace(value=False))
    )
    page.navigate("/table")
    table = main_content.content
    assert table is cached_table
    assert table.element._properties_expanded is False
    assert table.element._properties_column.visible is False

    page.navigate("/settings")
    settings = main_content.content
    assert settings is cached_settings
    settings.update = lambda: None
    settings._theme_buttons[ft.ThemeMode.LIGHT].on_click(None)
    assert page.theme_mode == ft.ThemeMode.LIGHT
    settings._restore_defaults()
    assert page.theme_mode == ft.ThemeMode.SYSTEM
    page.navigate("/table")
    table = main_content.content
    assert table is cached_table
    assert table.element._properties_expanded is True
    assert table.element._properties_column.visible is True



def test_opening_selected_element_in_laboratory_is_a_one_time_handoff():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change(SimpleNamespace(route=route))

        def update(self):
            pass

    page = FakePage()
    _app(page)
    page.navigate("/table")

    view = page.views[0]
    sidebar = view.controls[0].controls[0]
    main_content = view.controls[0].controls[1]
    table = main_content.content
    assert isinstance(table, Table)

    table.element.update = lambda: None
    table.element._cells[8].on_click(None)
    assert table.element._properties_panel.content.controls[1].controls[0].controls[1].controls[0].controls[0].value == "Oxygen"
    table.element._open_in_lab_button.on_click(None)

    laboratory = main_content.content
    assert isinstance(laboratory, Laboratory)
    assert laboratory._selected_element_numbers == [8]
    assert page.route == "/laboratory"
    _assert_active_route(sidebar._navigation_buttons, "/laboratory")

    page.navigate("/table")
    page.navigate("/laboratory")
    reopened_laboratory = main_content.content
    assert reopened_laboratory is laboratory
    assert reopened_laboratory._selected_element_numbers == [8]



def test_integrated_reaction_dialog_loads_reactants_into_laboratory_once():
    class FakePage:
        def __init__(self):
            self.route = "/chart"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None
            self.services = []
            self.dialog = None

        def navigate(self, route):
            self.route = route
            self.on_route_change(SimpleNamespace(route=route))

        def show_dialog(self, dialog):
            self.dialog = dialog

        def pop_dialog(self):
            self.dialog = None

        def update(self):
            pass

    page = FakePage()
    _app(page)
    main_content = page.views[0].controls[0].controls[1]
    chart = main_content.content
    assert isinstance(chart, Chart)

    reaction_card = next(
        card.content
        for card in chart._integrated_list.controls
        if card.content.content.data == "water-synthesis"
    )
    reaction_card.on_tap(None)
    assert page.dialog is not None
    page.dialog.actions[1].on_click(None)

    laboratory = main_content.content
    assert isinstance(laboratory, Laboratory)
    assert page.dialog is None
    assert page.route == "/laboratory"
    assert laboratory._selected_element_numbers == [1, 8]
    assert laboratory._amount_fields[1].value == "4"
    assert laboratory._amount_fields[8].value == "2"
    assert laboratory._reaction_result.visible is False

    page.navigate("/chart")
    assert main_content.content is chart
    page.navigate("/laboratory")
    reopened_laboratory = main_content.content
    assert reopened_laboratory is laboratory
    assert reopened_laboratory._selected_element_numbers == [1, 8]
    assert reopened_laboratory._amount_fields[1].value == "4"
    assert reopened_laboratory._amount_fields[8].value == "2"


def test_route_change_callback_accepts_flet_route_event():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change(SimpleNamespace(route=route))

        def update(self):
            pass

    page = FakePage()
    _app(page)
    page.navigate("/laboratory")

    main_content = page.views[0].controls[0].controls[1]
    assert page.views[0].route == "/laboratory"
    assert isinstance(main_content.content, Laboratory)


def test_chart_route_uses_the_catalog_page():
    class FakePage:
        def __init__(self):
            self.route = "/chart"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None
            self.services = []

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    page = FakePage()
    _app(page)

    main_content = page.views[0].controls[0].controls[1]
    assert isinstance(main_content.content, Chart)
    assert main_content.content._integrated_list.controls



def test_table_has_no_properties_toggle_in_navbar():
    table = Table()
    table.element.update = lambda: None
    assert table.navbar.content.controls == [table.navbar.search_field]
    assert table.element._close_properties_button.icon == ft.Icons.CLOSE
    assert table.element._properties_column.visible is True
    table.element._close_properties_button.on_click(None)
    assert table.element._properties_column.visible is False
