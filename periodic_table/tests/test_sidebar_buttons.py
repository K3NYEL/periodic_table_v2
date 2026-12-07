from types import SimpleNamespace

import flet as ft

from shell.sidebar import Sidebar
from shell.sidebar_buttons import SidebarButtons
from pages.catalog.view import Chart
from pages.home.view import Home
from pages.settings.view import Settings
from pages.table.view import Table
from pages.laboratory.view import Laboratory
from periodic_app import _app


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
    indicators = sidebar_buttons._indicators

    assert indicators["/"].bgcolor == ft.Colors.PRIMARY
    assert indicators["/table"].bgcolor == ft.Colors.TRANSPARENT

    sidebar_buttons.set_active_route("/table")
    assert indicators["/"].bgcolor == ft.Colors.TRANSPARENT
    assert indicators["/table"].bgcolor == ft.Colors.PRIMARY


def test_sidebar_collapses_and_expands_without_animations():
    sidebar = Sidebar(lambda _: None)
    sidebar.update = lambda: None

    assert sidebar.animate_size is None
    assert sidebar.on_animation_end is None
    assert all(
        indicator.animate is None
        for indicator in sidebar._navigation_buttons._indicators.values()
    )

    sidebar.toggle_sidebar()
    assert sidebar.width == 72
    assert isinstance(sidebar._menu_button, ft.IconButton)
    assert sidebar._menu_button.icon == ft.Icons.MENU
    assert sidebar._menu_button.tooltip == "Expand menu"
    assert sidebar._sidebar_buttons.visible
    assert not sidebar._navigation_buttons._button_content["/"][1].visible
    assert sidebar._navigation_buttons._buttons["/"].tooltip == "Home"

    sidebar.toggle_sidebar()
    assert sidebar.width == 250
    assert sidebar._menu_button.icon == ft.Icons.MENU_OPEN
    assert sidebar._menu_button.tooltip == "Collapse menu"
    assert sidebar._navigation_buttons._button_content["/"][1].visible
    assert sidebar._navigation_buttons._buttons["/"].tooltip is None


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
    assert navigation_buttons._indicators["/"].bgcolor == ft.Colors.PRIMARY

    table_button = sidebar._sidebar_buttons.content.controls[1]
    table_button.on_click(None)

    assert page.views[0] is original_view
    assert page.views[0].route == "/table"
    assert isinstance(main_content.content, Table)
    cached_table = main_content.content
    assert navigation_buttons._indicators["/table"].bgcolor == ft.Colors.PRIMARY
    assert navigation_buttons._indicators["/"].bgcolor == ft.Colors.TRANSPARENT
    cached_home = main_content.content if isinstance(main_content.content, Home) else None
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
    assert table.navbar.properties_button.content == "Show properties"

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
    assert table.navbar.properties_button.content == "Hide properties"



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
    assert sidebar._navigation_buttons._indicators["/laboratory"].bgcolor == ft.Colors.PRIMARY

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
    assert main_content.content.content.controls[0].content.value == "Catalog"



def test_table_navbar_button_toggles_properties_panel_state():
    table = Table(initial_width=1100)
    table.element.update = lambda: None
    table.navbar.update = lambda: None

    assert table.navbar.properties_button.content == "Hide properties"
    table.navbar.properties_button.on_click(None)

    assert table.element._properties_expanded is False
    assert table.navbar.properties_button.content == "Show properties"

    table.navbar.properties_button.on_click(None)

    assert table.element._properties_expanded is True
    assert table.navbar.properties_button.content == "Hide properties"
