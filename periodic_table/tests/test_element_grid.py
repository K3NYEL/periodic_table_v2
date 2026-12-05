from types import SimpleNamespace

import flet as ft

from components.element_categories import CATEGORY_COLORS, PHASE_COLORS
from components.element_grid import ElementGrid
from components.navbar import Navbar
from components.sub_navbar import SubNavbar
from components.view.table_view import Table


def test_element_grid_contains_all_elements_in_eighteen_groups():
    grid = ElementGrid()
    table_content = grid.content.controls[0].content.controls[0]
    period_rows = table_content.controls[1:]
    element_cells = [
        cell
        for row in period_rows
        for cell in row.controls
        if isinstance(cell.data, int)
    ]

    assert len(period_rows) == 9
    assert len(table_content.controls) == 10
    assert all(len(row.controls) == 18 for row in period_rows)
    assert {cell.data for cell in element_cells} == set(range(1, 119))
    assert period_rows[0].controls[0].data == 1
    assert period_rows[0].controls[17].data == 2
    assert period_rows[5].controls[2].content.value == "57-71"
    assert period_rows[6].controls[2].content.value == "89-103"


def test_category_and_search_filters_combine():
    grid = ElementGrid()
    grid.update = lambda: None

    grid.set_category("Alkali metal")
    assert grid._matching_numbers == {3, 11, 19, 37, 55, 87}

    grid.set_query("sodium")
    assert grid._matching_numbers == {11}
    assert grid._selected_number == 11

    grid.set_query("no such element")
    assert grid._matching_numbers == set()
    assert grid._properties_panel.content.controls[0].value == "No matching elements"


def test_selecting_an_element_updates_its_properties():
    grid = ElementGrid()
    grid.update = lambda: None
    assert grid._properties_panel.bgcolor == ft.Colors.SURFACE_CONTAINER_LOW

    grid._cells[8].on_click(None)
    assert grid._cells[8].border.left.color == ft.Colors.BLUE
    assert grid._cells[1].border.left.color == ft.Colors.BLACK_12
    assert grid._cells[8].scale == 1.025
    assert grid._cells[1].scale == 1
    assert grid._cells[8].animate_scale is not None
    assert grid._cells[8].animate_opacity is not None

    properties = {
        card.content.controls[0].value: card.content.controls[1].value
        for card in grid._property_cards
    }
    assert properties["Atomic number"] == "8"
    assert properties["Atomic weight"] == "15.999"
    assert properties["Category"] == "Nonmetal"



def test_laboratory_action_is_optional_and_uses_the_selected_atomic_number():
    plain_grid = ElementGrid()
    assert plain_grid._open_in_lab_button is None
    assert all(
        not (
            isinstance(control, ft.OutlinedButton)
            and control.content == "Open in Laboratory"
        )
        for control in plain_grid._properties_panel.content.controls
    )

    opened_elements = []
    grid = ElementGrid(on_open_in_lab=opened_elements.append)
    grid.update = lambda: None
    assert grid._open_in_lab_button.content == "Open in Laboratory"
    assert grid._open_in_lab_button.icon == ft.Icons.SCIENCE_ROUNDED

    grid._cells[26].on_click(None)
    grid._open_in_lab_button.on_click(None)

    assert opened_elements == [26]


def test_properties_render_as_responsive_cards_instead_of_vertical_rows():
    grid = ElementGrid()
    grid.update = lambda: None

    grid._on_layout_size_change(SimpleNamespace(width=1200, height=700))
    side_by_side_widths = {card.width for card in grid._property_cards}
    assert len(grid._property_cards) == 7
    assert grid._properties_grid.wrap is True
    assert len(side_by_side_widths) == 1

    grid._on_layout_size_change(SimpleNamespace(width=850, height=700))
    stacked_widths = {card.width for card in grid._property_cards}
    assert len(stacked_widths) == 1
    assert next(iter(stacked_widths)) > next(iter(side_by_side_widths))
    assert all(
        card.content.controls[0].color == ft.Colors.ON_SURFACE_VARIANT
        and card.content.controls[1].weight == ft.FontWeight.W_600
        and card.content.controls[1].color == ft.Colors.ON_SURFACE
        for card in grid._property_cards
    )

def test_element_card_places_atomic_weight_at_top_right_and_centers_name():
    grid = ElementGrid()
    header, symbol_text, name_text = grid._cells[1].content.controls
    number_text, weight_text = header.controls

    assert number_text.value == "1"
    assert number_text.text_align == ft.TextAlign.LEFT
    assert weight_text.value == "1.008"
    assert weight_text.text_align == ft.TextAlign.RIGHT
    assert header.alignment == ft.MainAxisAlignment.SPACE_BETWEEN
    assert symbol_text.text_align == ft.TextAlign.CENTER
    assert name_text.text_align == ft.TextAlign.CENTER


def test_subnavbar_category_and_search_controls_are_connected():
    selected_categories = []
    subnavbar = SubNavbar(selected_categories.append)
    subnavbar.update = lambda: None
    subnavbar._buttons["Metalloid"].on_click(None)

    assert selected_categories == ["Metalloid"]
    assert (
        subnavbar._buttons["Metalloid"]
        .style.side[ft.ControlState.DEFAULT]
        .color
        == ft.Colors.BLUE
    )
    marker = subnavbar._buttons["Metalloid"].content.controls[0]
    assert marker.bgcolor == CATEGORY_COLORS["Metalloid"]

    searches = []
    properties_expanded = True

    def toggle_properties():
        nonlocal properties_expanded
        properties_expanded = not properties_expanded
        return properties_expanded

    navbar = Navbar(searches.append, toggle_properties)
    navbar.update = lambda: None
    navbar.search_field.on_change(
        SimpleNamespace(control=SimpleNamespace(value="Argon"))
    )
    assert searches == ["Argon"]
    assert navbar.content.wrap is True
    assert navbar.content.alignment == ft.MainAxisAlignment.SPACE_BETWEEN
    assert (
        navbar.content.vertical_alignment
        == ft.CrossAxisAlignment.CENTER
    )
    assert len(navbar.content.controls) == 3
    title_container, search_container, properties_container = (
        navbar.content.controls
    )
    assert title_container.width == properties_container.width
    assert search_container.content is navbar.search_field
    assert search_container.alignment == ft.Alignment.CENTER
    assert search_container.width == navbar._SEARCH_FIELD_WIDTH
    assert properties_container.content is navbar.properties_button
    assert properties_container.alignment == ft.Alignment.CENTER_RIGHT
    navbar.properties_button.on_click(None)
    assert properties_expanded is False
    assert navbar.properties_button.content == "Show properties"


def test_table_layout_adapts_to_available_width_and_properties_visibility():
    grid = ElementGrid()
    grid.update = lambda: None

    grid._on_layout_size_change(SimpleNamespace(width=1200, height=600))
    assert grid._table_column.col == 9
    assert grid._properties_column.col == 3
    side_by_side_table_width = grid._table_content.width
    assert grid._cells[1].width < 58

    assert grid.toggle_properties() is False
    assert grid._properties_column.visible is False
    assert grid._table_column.col == 12
    assert grid._table_content.width > side_by_side_table_width
    assert grid._cells[1].width > 58
    assert abs(grid._table_content.width - 1200) < 1

    assert grid.toggle_properties() is True
    assert grid._properties_column.visible is True
    assert grid._table_column.col == 9

    grid._on_layout_size_change(SimpleNamespace(width=850, height=600))
    assert grid._table_column.col == 12
    assert grid._properties_column.col == 12


def test_element_text_uses_high_contrast_colors():
    grid = ElementGrid()
    number_text, symbol_text, name_text, weight_text = grid._cell_texts[1]

    assert number_text.color == "#CBD5E1"
    assert symbol_text.color == PHASE_COLORS["Gas"]
    assert name_text.color == "#D1D5DB"
    assert weight_text.color == "#CBD5E1"
    assert grid._cell_texts[3][1].color == PHASE_COLORS["Solid"]
    assert grid._cell_texts[35][1].color == PHASE_COLORS["Liquid"]
    assert grid._cell_texts[104][1].color == PHASE_COLORS["Unknown"]


def test_navbar_uses_opaque_heading_and_phase_legend():
    navbar = Navbar(lambda _: None, lambda: True)
    title = navbar.content.controls[0].content
    assert title.opacity == 1
    assert title.color == ft.Colors.ON_SURFACE
    assert title.size == 30
    assert navbar.padding.left == 10

    subnavbar = SubNavbar(lambda _: None)
    phase_legend = subnavbar.content.controls[1]
    assert [
        entry.controls[1].value for entry in phase_legend.controls[1:]
    ] == ["Solid", "Liquid", "Gas", "Unknown"]


def test_table_stretches_its_contents_to_available_width():
    table = Table()
    assert (
        table.content.horizontal_alignment
        == ft.CrossAxisAlignment.STRETCH
    )



def test_grid_caches_resize_and_records_search_and_selection_timings():
    grid = ElementGrid()
    grid.update = lambda: None

    grid._on_layout_size_change(SimpleNamespace(width=1200, height=600))
    signature = grid._resize_signature
    assert signature is not None
    assert grid._resize_table() is False
    assert grid._resize_signature == signature

    grid.set_query("oxygen")
    assert grid._last_search_duration_ms >= 0
    grid.select_element(8)
    assert grid._last_selection_duration_ms >= 0
