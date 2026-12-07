import asyncio
from types import SimpleNamespace

import flet as ft

from shared.element_categories import CATEGORY_COLORS, PHASE_COLORS
from shared.element_grid import ElementGrid
from shared.element_search import build_entry
from pages.table.navbar import Navbar
from pages.table.sub_navbar import SubNavbar
from pages.table.view import Table


def test_element_grid_contains_all_elements_in_eighteen_groups():
    grid = ElementGrid()
    table_content = grid._table_content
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


def test_ranked_search_matches_expected_element_sets():
    cases = {
        "fe": {"Fe"},
        "au": {"Au"},
        "6": {"C"},
        "79": {"Au"},
        "na": {"Na"},
        "sodium": {"Na"},
        "group:8": {"Fe", "Ru", "Os", "Hs"},
        "phase:liquid": {"Br", "Hg"},
        "noble gas": {"He", "Ne", "Ar", "Kr", "Xe", "Rn", "Og"},
        "alkali metal": {"Li", "Na", "K", "Rb", "Cs", "Fr"},
        "davy": {"F", "Na", "Al", "K", "Ca"},
    }
    for query, expected in cases.items():
        grid = ElementGrid(True)
        grid.update = lambda: None
        grid.set_query(query)
        assert {
            grid._elements[number].symbol
            for number in grid._matching_numbers
        } == expected, query


def test_short_letter_searches_do_not_match_every_element():
    for query in ("h", "o", "c"):
        grid = ElementGrid(True)
        grid.update = lambda: None
        grid.set_query(query)
        assert 0 < len(grid._matching_numbers) < 10

    grid.set_query("h")
    assert {
        grid._elements[number].symbol for number in grid._matching_numbers
    } == {"H", "He", "Ho", "Hf", "Hs", "Hg"}


def test_period_and_block_queries_match_expected_counts():
    grid = ElementGrid(True)
    grid.update = lambda: None

    grid.set_query("period:4")
    assert len(grid._matching_numbers) == 18
    assert 26 in grid._matching_numbers

    grid.set_query("block:d")
    assert len(grid._matching_numbers) == 38
    assert 26 in grid._matching_numbers

def test_gas_search_includes_phase_and_appearance_matches():
    grid = ElementGrid(True)
    grid.update = lambda: None

    grid.set_query("gas")
    assert len(grid._matching_numbers) == 13


def test_search_does_not_match_summary_or_source_metadata():
    grid = ElementGrid(True)
    grid.update = lambda: None

    for query in ("wikipedia", "https"):
        grid.set_query(query)
        assert grid._matching_numbers == set()


def test_ranked_search_selects_best_match_not_lowest_atomic_number():
    grid = ElementGrid(True)
    grid.update = lambda: None
    grid.select_element(11)

    grid.set_query("fe")

    assert grid._matching_numbers == {26}
    assert grid._selected_number == 26
    assert grid._property_name.value == "Iron"
    assert grid._matches(grid._elements[26]) is True
    assert grid._matches(grid._elements[100]) is False
    assert grid._matches(grid._elements[11]) is False


def test_empty_search_restores_all_elements_and_no_match_hides_properties():
    grid = ElementGrid(True)
    grid.update = lambda: None

    grid.set_query("xyz")
    assert grid._matching_numbers == set()
    assert grid._properties_panel.visible is False

    grid.set_query("")
    assert grid._matching_numbers == set(range(1, 119))
    assert grid._properties_panel.visible is True


def test_search_index_contains_only_explicit_extra_fields():
    grid = ElementGrid(True)
    entry = grid._search_index[11]

    assert entry == build_entry(grid._elements[11])
    assert not hasattr(entry, "summary")
    assert not hasattr(entry, "source")
    assert entry.extras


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
    assert grid._properties_panel.visible is False
    assert grid._properties_status.visible is True


def test_search_selects_matching_element_when_current_selection_is_outside_results():
    grid = ElementGrid()
    grid.update = lambda: None

    assert grid._selected_number == 1
    grid.set_query("argon")

    assert grid._matching_numbers == {18}
    assert grid._selected_number == 18
    assert grid._properties_panel.visible is True
    assert grid._properties_status.visible is False
    assert grid._property_value_texts["Atomic number"].value == "18"
    assert grid._property_name.value == "Argon"


def test_selecting_an_element_updates_its_properties():
    grid = ElementGrid()
    grid.update = lambda: None
    assert grid._properties_panel.bgcolor == ft.Colors.SURFACE

    grid._cells[8].on_click(None)
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY
    assert grid._cells[1].border.left.color == ft.Colors.OUTLINE_VARIANT
    assert grid._cells[8].scale is None
    assert grid._cells[8].animate_scale is None
    assert grid._cells[8].animate_opacity is None

    grid._cells[8].on_hover(SimpleNamespace(data="true"))
    assert grid._cells[8].border.left.width == 2
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY

    grid._cells[8].on_hover(SimpleNamespace(data="false"))
    assert grid._cells[8].border.left.width == 2
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY

    grid._cells[6].on_hover(SimpleNamespace(data="true"))
    assert grid._cells[6].border.left.width == 2
    assert grid._cells[6].border.left.color == ft.Colors.PRIMARY
    assert grid._cells[8].border.left.width == 2
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY

    grid._cells[6].on_hover(SimpleNamespace(data="false"))
    assert grid._cells[6].border.left.width == 1
    assert grid._cells[6].border.left.color == ft.Colors.OUTLINE_VARIANT
    assert grid._cells[8].border.left.width == 2
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY

    grid._cells[8].on_hover(SimpleNamespace(data="false"))
    assert grid._cells[8].border.left.width == 2
    assert grid._cells[8].border.left.color == ft.Colors.PRIMARY

    assert grid._property_value_texts["Atomic number"].value == "8"
    assert grid._property_value_texts["Atomic weight"].value == "15.999"
    assert grid._property_value_texts["Category"].value == "Nonmetal"
    assert grid._property_value_texts["Electronegativity (Pauling)"].value == "3.44"
    assert grid._property_value_texts["Electron configuration"].value == "[He] 2s2 2p4"
    assert "K" in grid._property_value_texts["Melting point"].value
    assert grid._property_value_texts["Density"].value.endswith("g/L")



def test_laboratory_action_is_optional_and_uses_the_selected_atomic_number():
    plain_grid = ElementGrid()
    assert plain_grid._open_in_lab_button is None
    assert plain_grid._open_in_lab_button is None

    opened_elements = []
    grid = ElementGrid(on_open_in_lab=opened_elements.append)
    grid.update = lambda: None
    assert isinstance(grid._open_in_lab_button, ft.IconButton)
    assert grid._open_in_lab_button.icon == ft.Icons.SCIENCE_ROUNDED
    assert grid._open_in_lab_button.tooltip == "Open in Laboratory"
    assert grid._open_in_lab_button not in grid._properties_scroll_content.controls
    name_row = grid._properties_identity_header.controls[0].controls[1].controls[0]
    assert grid._open_in_lab_button in name_row.controls
    assert all(
        not isinstance(control, ft.OutlinedButton)
        for control in grid._properties_scroll_content.controls
    )

    grid._cells[26].on_click(None)
    grid._open_in_lab_button.on_click(None)

    assert opened_elements == [26]


def test_property_rows_right_align_values_and_keep_summary_as_a_block():
    grid = ElementGrid()
    controls = grid._properties_scroll_content.controls

    panel_controls = grid._properties_panel.content.controls
    heading = panel_controls[0]
    assert heading.controls[0].value == "Properties"
    assert heading.controls[1] is grid._close_properties_button
    assert grid._close_properties_button.icon == ft.Icons.CLOSE
    identity_header = panel_controls[1]
    assert identity_header is grid._properties_identity_header
    assert isinstance(identity_header.controls[0], ft.Row)
    name_column = identity_header.controls[0].controls[1]
    name_row = name_column.controls[0]
    assert grid._property_name in name_row.controls
    assert name_column.controls[1] is grid._property_category
    assert grid._open_in_lab_button is None
    assert isinstance(identity_header.controls[1], ft.Divider)
    assert panel_controls[2] is grid._properties_scroll_content

    for label in ("Atomic number", "Melting point", "Electron configuration"):
        value_text = grid._property_value_texts[label]
        row = next(
            control
            for control in controls
            if isinstance(control, ft.Row)
            and len(control.controls) == 2
            and isinstance(control.controls[1], ft.Container)
            and control.controls[1].content is value_text
        )
        value_container = row.controls[1]
        assert value_text.text_align == ft.TextAlign.RIGHT
        assert value_container.expand is True
        assert value_container.alignment == ft.Alignment.CENTER_RIGHT
        assert row.spacing == 12
        assert row.vertical_alignment == ft.CrossAxisAlignment.START

    summary_text = grid._property_value_texts["Summary"]
    assert summary_text.text_align == ft.TextAlign.LEFT
    assert summary_text.selectable is True
    summary_index = controls.index(summary_text)
    assert isinstance(controls[summary_index - 1], ft.Text)
    assert controls[summary_index - 1].value == "Summary"
    assert not any(isinstance(control, ft.ResponsiveRow) for control in controls)
    assert grid._properties_panel.height == 560
    assert grid._properties_panel.content.scroll is None
    panel_controls = grid._properties_panel.content.controls
    assert panel_controls[0].controls[0].value == "Properties"
    assert panel_controls[0].controls[1] is grid._close_properties_button
    assert panel_controls[1] is grid._properties_identity_header
    assert isinstance(panel_controls[1].controls[1], ft.Divider)
    assert panel_controls[2] is grid._properties_scroll_content
    assert grid._properties_scroll_content.scroll == ft.ScrollMode.AUTO
    assert len(grid._property_value_texts) >= 25
    assert grid._open_in_lab_button is None


def test_element_clicks_open_properties_without_toggling_them_closed():
    grid = ElementGrid()
    grid.update = lambda: None

    assert grid._properties_expanded is True
    assert grid._vertical_scroll.scroll is None

    grid._cells[1].on_click(None)
    assert grid._properties_expanded is True
    assert grid._properties_column.visible is True
    assert grid._vertical_scroll.scroll is None

    grid._cells[8].on_click(None)
    assert grid._selected_number == 8
    assert grid._properties_expanded is True
    assert grid._properties_column.visible is True
    assert grid._properties_panel.visible is True
    assert grid._property_name.value == "Oxygen"
    assert grid._vertical_scroll.scroll is None

    grid._cells[8].on_click(None)
    assert grid._properties_expanded is True
    assert grid._properties_column.visible is True
    assert grid._property_name.value == "Oxygen"
    assert grid._repeat_selection_warning.visible is True
    assert grid._repeat_selection_warning.value == (
        "This element is already selected."
    )
    assert grid._repeat_selection_warning.color == ft.Colors.RED

    grid._cells[6].on_click(None)
    assert grid._selected_number == 6
    assert grid._properties_expanded is True
    assert grid._property_name.value == "Carbon"
    assert grid._repeat_selection_warning.visible is False


def test_properties_close_button_hides_the_panel():
    grid = ElementGrid()
    grid.update = lambda: None

    assert grid._properties_column.visible is True
    grid._close_properties_button.on_click(None)

    assert grid._properties_expanded is False
    assert grid._properties_column.visible is False
    assert grid._vertical_scroll.scroll == ft.ScrollMode.AUTO

    grid._cells[8].on_click(None)
    assert grid._properties_expanded is True
    assert grid._vertical_scroll.scroll is None


def test_repeat_selection_warning_hides_after_ten_seconds(monkeypatch):
    grid = ElementGrid()
    grid.update = lambda: None
    grid.select_element(1)
    grid.select_element(1)
    generation = grid._warning_task_generation

    async def immediate_sleep(seconds):
        assert seconds == 10

    monkeypatch.setattr(asyncio, "sleep", immediate_sleep)
    asyncio.run(grid._hide_repeat_selection_warning(generation))

    assert grid._repeat_selection_warning.visible is False


def test_new_repeat_selection_resets_previous_warning_timeout(monkeypatch):
    grid = ElementGrid()
    grid.update = lambda: None
    grid.select_element(1)
    grid.select_element(1)
    old_generation = grid._warning_task_generation
    grid.select_element(1)
    new_generation = grid._warning_task_generation

    async def immediate_sleep(seconds):
        assert seconds == 10

    monkeypatch.setattr(asyncio, "sleep", immediate_sleep)
    asyncio.run(grid._hide_repeat_selection_warning(old_generation))

    assert new_generation > old_generation
    assert grid._repeat_selection_warning.visible is True
    asyncio.run(grid._hide_repeat_selection_warning(new_generation))
    assert grid._repeat_selection_warning.visible is False


def test_select_element_reuses_property_text_controls_and_alignment():
    grid = ElementGrid()
    grid.update = lambda: None
    original_texts = {
        label: id(value_text)
        for label, value_text in grid._property_value_texts.items()
    }

    grid.select_element(8)

    assert {
        label: id(value_text)
        for label, value_text in grid._property_value_texts.items()
    } == original_texts
    for label, value_text in grid._property_value_texts.items():
        expected = ft.TextAlign.LEFT if label == "Summary" else ft.TextAlign.RIGHT
        assert value_text.text_align == expected


def test_element_property_dataset_covers_all_118_elements():
    from domain.elements import ELEMENTS_BY_NUMBER

    assert len(ELEMENTS_BY_NUMBER) == 118
    assert all(element.properties for element in ELEMENTS_BY_NUMBER.values())
    assert ELEMENTS_BY_NUMBER[118].properties["number"] == 118


def test_element_card_uses_one_rich_text_and_keeps_weight_in_tooltip():
    grid = ElementGrid()
    text = grid._cells[1].content

    assert [span.text for span in text.spans] == ["1\n", "H\n", "Hydrogen"]
    assert text.text_align == ft.TextAlign.CENTER
    assert "1.008" in grid._cells[1].tooltip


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
        == ft.Colors.PRIMARY
    )
    marker = subnavbar._buttons["Metalloid"].content.controls[0]
    assert marker.bgcolor == CATEGORY_COLORS["Metalloid"]

    searches = []
    properties_expanded = True

    def toggle_properties():
        nonlocal properties_expanded
        properties_expanded = not properties_expanded
        return properties_expanded

    navbar = Navbar(searches.append)
    navbar.search_field.on_change(
        SimpleNamespace(control=SimpleNamespace(value="Argon"))
    )
    assert searches == ["Argon"]
    assert navbar.search_field.hint_text == (
        "Name, symbol, number, group:8, period:4, block:d"
    )
    assert navbar.content.controls == [navbar.search_field]


def test_table_layout_adapts_to_available_width_and_properties_visibility():
    grid = ElementGrid()
    grid.update = lambda: None

    grid._on_layout_size_change(SimpleNamespace(width=1200, height=600))
    assert grid._table_column.col == 8
    assert grid._properties_column.col == 4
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
    assert grid._table_column.col == 8
    assert grid._properties_column.col == 4

    grid._on_layout_size_change(SimpleNamespace(width=850, height=600))
    assert grid._table_column.col == 12
    assert grid._properties_column.col == 12


def test_element_text_uses_high_contrast_colors():
    grid = ElementGrid()
    text = grid._cell_texts[1]

    assert text.spans[0].style.color == "#CBD5E1"
    assert text.spans[1].style.color == PHASE_COLORS["Gas"]
    assert text.spans[2].style.color == "#D1D5DB"
    assert grid._cell_texts[3].spans[1].style.color == PHASE_COLORS["Solid"]
    assert grid._cell_texts[35].spans[1].style.color == PHASE_COLORS["Liquid"]
    assert grid._cell_texts[104].spans[1].style.color == PHASE_COLORS["Unknown"]


def test_navbar_contains_only_the_search_field():
    navbar = Navbar(lambda _: None)
    assert navbar.content.controls == [navbar.search_field]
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
