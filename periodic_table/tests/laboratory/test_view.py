import flet as ft

from laboratory.view import Laboratory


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
    assert laboratory._reaction_result.expand is True
    assert laboratory._reaction_result.visible is True
    assert laboratory._reaction_result.alignment == ft.Alignment.CENTER


def test_element_builder_starts_empty_and_runs_known_reaction():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    assert laboratory._selected_element_numbers == []
    assert laboratory._run_reaction_button.disabled is True
    assert len(laboratory._element_picker.options) == 118
    assert laboratory._add_element_button.disabled is False

    laboratory._element_picker.value = "8"
    laboratory._add_element_button.on_click(None)
    laboratory._element_picker.value = "1"
    laboratory._add_element_button.on_click(None)

    assert laboratory._selected_element_numbers == [8, 1]
    assert laboratory._run_reaction_button.disabled is False
    assert len(laboratory._selected_elements_row.controls) == 2
    laboratory._amount_fields[1].value = "4"
    laboratory._amount_fields[8].value = "3"

    laboratory._run_reaction_button.on_click(None)
    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Row)
    assert laboratory._reaction_result.visible is True
    assert laboratory._element_lab_status.visible is False
    assert result.opacity == 1
    assert result.scale == 1
    assert result.animate_opacity is not None
    assert result.animate_scale is not None
    diagram = result.controls[0]
    assert isinstance(diagram, ft.Stack)
    assert len(diagram.controls) == 4
    dots: list[ft.Container] = []
    for control in diagram.controls[2:]:
        if isinstance(control, ft.Container):
            dots.append(control)
    assert len(dots) == 2
    assert all(
        dot.animate_position is not None
        for dot in dots
    )
    assert [dot.left for dot in dots] == [145, 157]
    details = result.controls[1]
    assert isinstance(details, ft.Column)
    equation, product = details.controls[:2]
    assert isinstance(equation, ft.Text)
    assert isinstance(product, ft.Text)
    assert equation.value == "2H₂ + O₂ → 2H₂O"
    assert product.value == "H₂O: 2 mol (36.03 g)"
    assert any(
        isinstance(control, ft.Text)
        and control.value == "Limiting reactant: Hydrogen"
        for control in details.controls
    )
    assert any(
        isinstance(control, ft.Text)
        and control.value == "Unreacted: O: 1 mol atoms"
        for control in details.controls
    )


def test_ionic_reaction_transfers_electrons_in_the_correct_direction():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._element_picker.value = "17"
    laboratory._add_element_button.on_click(None)
    laboratory._element_picker.value = "11"
    laboratory._add_element_button.on_click(None)
    laboratory._run_reaction_button.on_click(None)

    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Row)
    diagram = result.controls[0]
    assert isinstance(diagram, ft.Stack)
    assert len(diagram.controls) == 3
    chlorine, sodium, electron = diagram.controls
    assert isinstance(chlorine, ft.Container)
    assert isinstance(sodium, ft.Container)
    assert isinstance(chlorine.content, ft.Column)
    assert isinstance(sodium.content, ft.Column)
    assert isinstance(chlorine.content.controls[0], ft.Text)
    assert isinstance(sodium.content.controls[0], ft.Text)
    assert chlorine.content.controls[0].value == "Cl⁻"
    assert sodium.content.controls[0].value == "Na⁺"
    assert isinstance(electron, ft.Container)
    assert electron.left == 84


def test_aluminium_oxide_model_shows_ion_charges_and_formula_unit_electrons():
    laboratory = Laboratory()
    laboratory.update = lambda: None
    for element_number in ("13", "8"):
        laboratory._element_picker.value = element_number
        laboratory._add_element_button.on_click(None)

    laboratory._run_reaction_button.on_click(None)
    result = laboratory._reaction_result.content
    assert isinstance(result, ft.Row)
    diagram = result.controls[0]
    assert isinstance(diagram, ft.Stack)
    aluminium, oxygen = diagram.controls[:2]
    assert isinstance(aluminium, ft.Container)
    assert isinstance(oxygen, ft.Container)
    assert isinstance(aluminium.content, ft.Column)
    assert isinstance(oxygen.content, ft.Column)
    assert aluminium.content.controls[0].value == "Al³⁺"
    assert oxygen.content.controls[0].value == "O²⁻"
    assert len(diagram.controls[2:]) == 6


def test_element_builder_does_not_guess_unsupported_reactions():
    laboratory = Laboratory()
    laboratory.update = lambda: None

    laboratory._element_picker.value = "6"
    laboratory._add_element_button.on_click(None)
    laboratory._element_picker.value = "6"
    laboratory._add_element_button.on_click(None)
    assert laboratory._selected_element_numbers == [6]
    assert "different element" in laboratory._element_lab_status.value

    laboratory._element_picker.value = "26"
    laboratory._add_element_button.on_click(None)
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

    for element_number in ("1", "8", "2"):
        laboratory._element_picker.value = element_number
        laboratory._add_element_button.on_click(None)

    assert laboratory._selected_element_numbers == [1, 8, 2]
    assert laboratory._element_count.value == "3 elements added"
    assert len(laboratory._selected_elements_row.controls) == 3

    laboratory._amount_fields[2].value = "0"
    laboratory._run_reaction_button.on_click(None)
    assert laboratory._element_lab_status.value == (
        "Each amount must be a positive finite number."
    )
    assert laboratory._element_lab_status.color == "#F87171"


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
    assert isinstance(result, ft.Column)
    displayed_text = [
        control.value for control in result.controls if isinstance(control, ft.Text)
    ]
    assert "2H₂ + O₂ → 2H₂O" in displayed_text
    assert any("Conditions Unknown" in value for value in displayed_text)
    assert any("H₂O: 4 mol" in value for value in displayed_text)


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
