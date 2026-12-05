from types import SimpleNamespace

import flet as ft
import pytest

from pages.laboratory.view import Laboratory


def _add_element(laboratory: Laboratory, number: int) -> None:
    laboratory._select_element_suggestion(number)
    laboratory._add_element_button.on_click(None)


def test_laboratory_uses_full_space_for_the_element_lab():
    laboratory = Laboratory()
    title, lab_card = laboratory.content.controls
    assert title.value == "Laboratory"
    assert (
        lab_card.bgcolor
        == ft.Colors.SURFACE_CONTAINER_LOW
    )
    assert lab_card.expand is True
    assert lab_card.content.expand is True
    assert lab_card.content.horizontal_alignment == ft.CrossAxisAlignment.STRETCH
    assert laboratory.content.scroll == ft.ScrollMode.AUTO
    assert laboratory._reaction_result.expand is None
    assert laboratory._reaction_result.visible is False
    assert laboratory._reaction_result.alignment == ft.Alignment.CENTER
    assert not hasattr(laboratory, "_element_picker")
    assert laboratory._element_suggestions.visible is False
    assert laboratory._add_element_button.disabled is True


def test_laboratory_resizes_all_input_groups_for_compact_screens():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._on_laboratory_size_change(
        SimpleNamespace(width=390)
    )

    expected_width = 390 - 48 - 40
    assert laboratory._compact_layout is True
    assert laboratory._element_search.width == expected_width
    assert laboratory._element_suggestions.width == expected_width
    assert laboratory._species_formula_field.width == expected_width
    assert laboratory._species_amount_input.width == expected_width
    assert laboratory._condition_temperature_input.width == expected_width
    assert laboratory._condition_light_input.width == expected_width

    _add_element(laboratory, 8)
    assert laboratory._amount_fields[8].width == 112
    assert laboratory._element_cards[8].width == expected_width

    laboratory._species_formula_field.value = "H2"
    laboratory._add_species()
    species_identity = next(iter(laboratory._species_entries))
    assert laboratory._species_entries[species_identity][1].width == 105
    assert laboratory._species_cards[species_identity].width == expected_width


def test_laboratory_restores_desktop_field_widths_after_expanding():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._on_laboratory_size_change(
        SimpleNamespace(width=390)
    )
    laboratory._on_laboratory_size_change(
        SimpleNamespace(width=1200)
    )

    assert laboratory._compact_layout is False
    assert laboratory._species_formula_field.width == 250
    assert laboratory._species_amount_input.width == 150
    assert laboratory._condition_temperature_input.width == 145
    assert laboratory._condition_light_input.width == 175



def test_laboratory_accepts_an_initial_element_without_duplicating_it():
    laboratory = Laboratory(initial_element=8)
    laboratory.update = lambda: None

    assert laboratory._selected_element_numbers == [8]
    assert laboratory._element_count.value == "1 element added"
    assert len(laboratory._selected_elements_row.controls) == 1
    assert laboratory._run_reaction_button.disabled is True
    assert laboratory._clear_elements_button.disabled is False

    _add_element(laboratory, 8)
    assert laboratory._selected_element_numbers == [8]
    assert "different element" in laboratory._element_lab_status.value


def test_laboratory_rejects_unknown_initial_element():
    with pytest.raises(ValueError, match="Unknown element number"):
        Laboratory(initial_element=999)


def test_laboratory_loads_reactants_from_a_known_reaction_without_running_it():
    laboratory = Laboratory(initial_reaction_id="water-synthesis")
    laboratory.update = lambda: None

    assert laboratory._selected_element_numbers == [1, 8]
    assert laboratory._amount_fields[1].value == "4"
    assert laboratory._amount_fields[8].value == "2"
    assert laboratory._element_count.value == "2 elements added"
    assert laboratory._run_reaction_button.disabled is False
    assert laboratory._reaction_result.visible is False
    assert laboratory._element_lab_status.value == (
        "Loaded reactants from Water synthesis."
    )


def test_laboratory_ignores_an_unknown_initial_reaction_id():
    laboratory = Laboratory(initial_reaction_id="not-a-known-reaction")
    laboratory.update = lambda: None

    assert laboratory._selected_element_numbers == []
    assert laboratory._amount_fields == {}
    assert laboratory._run_reaction_button.disabled is True
    assert laboratory._reaction_result.visible is False


def test_element_builder_starts_empty_and_runs_known_reaction():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    assert laboratory._selected_element_numbers == []
    assert laboratory._run_reaction_button.disabled is True
    assert laboratory._element_search.hint_text == (
        "Search by name, symbol, or atomic number"
    )

    _add_element(laboratory, 8)
    _add_element(laboratory, 1)

    assert laboratory._selected_element_numbers == [8, 1]
    assert laboratory._run_reaction_button.disabled is False
    assert len(laboratory._selected_elements_row.controls) == 2
    assert laboratory._reaction_result.visible is False
    assert laboratory._element_count.value == "2 elements added"
    laboratory._amount_fields[1].value = "4"
    laboratory._amount_fields[8].value = "3"

    laboratory._run_reaction_button.on_click(None)
    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Column)
    assert laboratory._reaction_result.visible is True
    assert laboratory._element_lab_status.visible is False
    assert result.opacity == 1
    assert result.scale == 1
    assert result.animate_opacity is not None
    assert result.animate_scale is not None
    header = result.controls[0]
    assert header.controls[0].controls[0].value == "Reaction report"
    assert header.controls[0].controls[1].value == "Water synthesis"
    assert header.controls[1].content.value == "2H₂ + O₂ → 2H₂O"

    sections = result.controls[2].controls
    assert len(sections) == 3
    input_summary, product_summary, analysis_summary = sections
    assert input_summary.content.controls[0].value == "Elemental quantities"
    input_labels = [
        control.value
        for control in input_summary.content.controls
        if isinstance(control, ft.Text)
    ]
    assert any("not molecular reactant amounts" in value for value in input_labels)
    assert "H  4 mol atoms" in input_labels
    assert "O  3 mol atoms" in input_labels
    assert product_summary.content.controls[0].value == "Theoretical products"
    assert product_summary.content.controls[1].value == "H₂O  ·  2 mol  ·  36.03 g"
    analysis_labels = [
        control.value
        for control in analysis_summary.content.controls
        if isinstance(control, ft.Text)
    ]
    assert "Limiting reactant: H₂" in analysis_labels
    assert "Unreacted: O₂: 0.5 mol" in analysis_labels
    assert result.controls[4].controls[0].value == "Conditions and limitations"
    assert laboratory._reaction_result.bgcolor == ft.Colors.SURFACE_CONTAINER_HIGH
    assert input_summary.bgcolor is None
    assert product_summary.bgcolor is None
    assert analysis_summary.bgcolor is None
    assert input_summary.width == laboratory._report_section_width()
    assert product_summary.width == laboratory._report_section_width()
    assert analysis_summary.width == laboratory._report_section_width()
    assert input_summary.border is None
    assert product_summary.border is not None
    assert analysis_summary.border is not None


def test_element_search_shows_matching_suggestions_without_a_table():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._element_search.on_change(
        SimpleNamespace(control=SimpleNamespace(value="oxygen"))
    )

    assert laboratory._element_suggestions.visible is True
    assert len(laboratory._element_suggestions.controls) == 1
    suggestion = laboratory._element_suggestions.controls[0].content
    assert isinstance(suggestion, ft.TextButton)
    displayed = suggestion.content.controls
    assert displayed[0].value == "O"
    assert displayed[1].controls[0].value == "Oxygen"

    suggestion.on_click(None)
    assert laboratory._pending_element_number == 8
    assert laboratory._element_search.value == "Oxygen (O)"
    assert laboratory._element_suggestions.visible is False
    assert laboratory._add_element_button.disabled is False


def test_element_search_supports_symbols_and_atomic_numbers():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._filter_element_suggestions("Fe")
    assert any(
        control.content.content.controls[0].value == "Fe"
        for control in laboratory._element_suggestions.controls
        if isinstance(control, ft.Container)
    )

    laboratory._filter_element_suggestions("8")
    assert len(laboratory._element_suggestions.controls) >= 1
    assert any(
        control.content.content.controls[1].controls[0].value == "Oxygen"
        for control in laboratory._element_suggestions.controls
        if isinstance(control, ft.Container)
    )


def test_element_search_shows_empty_state_for_unknown_query():
    laboratory = Laboratory()
    laboratory._filter_element_suggestions("not-an-element")

    assert laboratory._element_suggestions.visible is True
    assert len(laboratory._element_suggestions.controls) == 1
    assert laboratory._element_suggestions.controls[0].value == (
        "No matching elements found."
    )


def test_legacy_ionic_element_input_does_not_claim_electron_transfer():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    _add_element(laboratory, 17)
    _add_element(laboratory, 11)
    laboratory._run_reaction_button.on_click(None)

    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Column)
    sections = result.controls[2].controls
    input_summary = sections[0]
    labels = [
        control.value
        for control in input_summary.content.controls
        if isinstance(control, ft.Text)
    ]
    assert "Cl  1 mol atoms" in labels
    assert "Na  1 mol atoms" in labels
    assert result.controls[0].controls[1].content.value == "2Na + Cl₂ → 2NaCl"
    assert all(
        "electron" not in control.value.casefold()
        for control in sections[2].content.controls
        if isinstance(control, ft.Text)
    )


def test_legacy_aluminium_oxide_result_does_not_invent_ion_or_electron_details():
    laboratory = Laboratory()
    laboratory.update = lambda: None
    for element_number in (13, 8):
        _add_element(laboratory, element_number)

    laboratory._run_reaction_button.on_click(None)
    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Column)
    sections = result.controls[2].controls
    input_summary = sections[0]
    labels = [
        control.value
        for control in input_summary.content.controls
        if isinstance(control, ft.Text)
    ]
    assert "Al  1 mol atoms" in labels
    assert "O  1 mol atoms" in labels
    assert result.controls[0].controls[1].content.value == "4Al + 3O₂ → 2Al₂O₃"
    assert all(
        "electron" not in control.value.casefold()
        for control in sections[2].content.controls
        if isinstance(control, ft.Text)
    )


def test_element_builder_does_not_guess_unsupported_reactions():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    _add_element(laboratory, 6)
    _add_element(laboratory, 6)
    assert laboratory._selected_element_numbers == [6]
    assert "different element" in laboratory._element_lab_status.value

    _add_element(laboratory, 26)
    laboratory._run_reaction_button.on_click(None)

    assert isinstance(laboratory._reaction_result.content, ft.Text)
    assert "No catalogued reaction" in (
        laboratory._reaction_result.content.value
    )
    assert laboratory._reaction_result.visible is True
    laboratory._clear_elements_button.on_click(None)
    assert laboratory._selected_element_numbers == []
    assert laboratory._run_reaction_button.disabled is True


def test_element_builder_accepts_multiple_reactants_and_rejects_bad_amounts():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    for element_number in (1, 8, 2):
        _add_element(laboratory, element_number)

    assert laboratory._selected_element_numbers == [1, 8, 2]
    assert laboratory._element_count.value == "3 elements added"
    assert len(laboratory._selected_elements_row.controls) == 3

    laboratory._amount_fields[2].value = "0"
    laboratory._run_reaction_button.on_click(None)
    assert laboratory._element_lab_status.value == (
        "Each amount must be a positive finite number."
    )
    assert laboratory._element_lab_status.color == ft.Colors.ERROR


def test_species_lab_distinguishes_atoms_molecules_and_runs_registered_models():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._species_formula_field.value = "H"
    laboratory._add_species()
    laboratory._species_formula_field.value = "H₂"
    laboratory._add_species()

    assert len(laboratory._species_entries) == 2
    assert laboratory._run_species_button.disabled is False

    laboratory._clear_species()
    laboratory._species_formula_field.value = "H₂"
    laboratory._species_amount_input.value = "4"
    laboratory._add_species()
    laboratory._species_formula_field.value = "O₂"
    laboratory._species_amount_input.value = "3"
    laboratory._add_species()
    laboratory._run_species_simulation()

    result = laboratory._species_result.content
    assert isinstance(result, ft.Row)
    assert result.wrap is False
    details, balance = result.controls
    assert isinstance(details, ft.Column)
    assert isinstance(balance, ft.Container)
    displayed_text = [
        control.value for control in details.controls if isinstance(control, ft.Text)
    ]
    assert "2H₂ + O₂ → 2H₂O" in displayed_text
    assert any("Conditions Unknown" in value for value in displayed_text)
    assert any("H₂O: 4 mol" in value for value in displayed_text)
    balance_text = [
        control.value
        for control in balance.content.controls
        if isinstance(control, ft.Text)
    ]
    assert balance_text[0] == "Material balance"
    assert balance_text[1].startswith("Input: ")
    assert balance_text[2].startswith("Output: ")
    assert balance_text[3].startswith("Difference: ")
    assert balance.width == 240
    assert balance.border is not None

    laboratory._available_card_width = 500
    laboratory._compact_layout = True
    laboratory._layout_species_result()
    compact_result = laboratory._species_result.content
    assert isinstance(compact_result, ft.Column)
    assert compact_result.controls == [details, balance]
    assert balance.width is None
    assert balance.border is None

    laboratory._available_card_width = 900
    laboratory._compact_layout = False
    laboratory._layout_species_result()
    wide_result = laboratory._species_result.content
    assert isinstance(wide_result, ft.Row)
    assert wide_result.wrap is False
    assert balance.width == 240
    assert balance.border is not None


def test_species_lab_does_not_infer_products_for_unsupported_mixture():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    for formula in ("H₂", "Cl₂"):
        laboratory._species_formula_field.value = formula
        laboratory._add_species()

    laboratory._run_species_simulation()

    assert isinstance(laboratory._species_result.content, ft.Text)
    assert "No products have been inferred" in (
        laboratory._species_result.content.value
    )


def test_laboratory_collects_structured_condition_observations():
    laboratory = Laboratory()
    laboratory.update = lambda: None
    laboratory._condition_temperature_input.value = "600"
    laboratory._condition_pressure_input.value = "150000"
    laboratory._condition_catalyst_input.value = "documented-catalyst"
    laboratory._condition_solvent_input.value = "water"
    laboratory._condition_environment_input.value = "aqueous"
    laboratory._condition_light_input.value = "false"

    observation = laboratory._read_condition_observation()

    assert observation.temperature_kelvin == 600
    assert observation.pressure_pascal == 150000
    assert observation.catalyst == "documented-catalyst"
    assert observation.solvent == "water"
    assert observation.environment == "aqueous"
    assert observation.light_present is False


def test_laboratory_rejects_invalid_condition_input():
    laboratory = Laboratory()
    laboratory.update = lambda: None
    laboratory._condition_temperature_input.value = "hot"

    with pytest.raises(ValueError, match="Temperature must be numeric"):
        laboratory._read_condition_observation()


def test_laboratory_reuses_existing_species_and_element_cards():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    _add_element(laboratory, 8)
    first_element_card = laboratory._selected_elements_row.controls[0]
    laboratory._refresh_element_lab()
    assert laboratory._selected_elements_row.controls[0] is first_element_card

    laboratory._species_formula_field.value = "H2"
    laboratory._add_species()
    first_species_card = laboratory._species_row.controls[0]
    laboratory._species_formula_field.value = "O2"
    laboratory._add_species()
    assert laboratory._species_row.controls[0] is first_species_card
