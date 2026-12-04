import pytest

from components.element_grid import ELEMENTS_BY_NUMBER
from laboratory.api import ElementData, ReactionAPI
from laboratory.chemistry import (
    FormulaParseError,
    ReactionSupport,
    SpeciesAmount,
    UnsupportedReactionError,
    parse_formula,
)


def _api() -> ReactionAPI:
    elements = {
        number: ElementData(
            number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.weight.strip("()")),
        )
        for number, element in ELEMENTS_BY_NUMBER.items()
    }
    return ReactionAPI(elements)


def test_element_atom_molecule_and_compound_are_distinct_species():
    api = _api()
    atom = api.species_from_formula("H")
    molecule_ascii = api.species_from_formula("H2")
    molecule_unicode = api.species_from_formula("H₂")
    compound = api.species_from_formula("H₂O")

    assert atom.composition == {1: 1}
    assert molecule_ascii.composition == {1: 2}
    assert molecule_ascii.identity == molecule_unicode.identity
    assert compound.composition == {1: 2, 8: 1}
    assert len({atom.identity, molecule_ascii.identity, compound.identity}) == 3


def test_formula_parser_supports_nested_groups_and_ionic_charge():
    symbols = {"Al": 13, "S": 16, "O": 8, "K": 19, "Fe": 26, "C": 6, "N": 7}
    sulfate = parse_formula("Al₂(SO₄)₃", symbols)
    complex_ion = parse_formula("K₄[Fe(CN)₆]", symbols)
    charged = parse_formula("SO₄^2-", symbols)

    assert sulfate.composition == {8: 12, 13: 2, 16: 3}
    assert complex_ion.composition == {6: 6, 7: 6, 19: 4, 26: 1}
    assert charged.composition == {8: 4, 16: 1}
    assert charged.charge == -2


@pytest.mark.parametrize("formula", ["", "H0", "Xx", "H(OH", "H2)", "2H"])
def test_formula_parser_rejects_invalid_or_unknown_formulas(formula):
    with pytest.raises(FormulaParseError):
        parse_formula(formula, {"H": 1, "O": 8})


def test_all_15_legacy_reactions_migrate_and_validate():
    api = _api()
    engine = api.chemical_engine

    assert len(engine.reactions) == 15
    assert len({reaction.id for reaction in engine.reactions}) == 15
    assert all(reaction.validation_status == "validated" for reaction in engine.reactions)
    assert all(reaction.provenance for reaction in engine.reactions)


def test_species_api_calculates_water_stoichiometry_without_losing_species_identity():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")

    result = api.simulate_species(
        [SpeciesAmount(hydrogen, 4), SpeciesAmount(oxygen, 3)],
        reaction_id="water-synthesis",
    )

    assert result.reaction.id == "water-synthesis"
    assert result.support == ReactionSupport.CONDITIONS_UNKNOWN
    assert result.reaction_extent_moles == 2
    assert result.products[0].species.formula == "H₂O"
    assert result.products[0].moles == 4
    assert result.products[0].mass_grams == pytest.approx(72.06, rel=1e-3)
    assert result.excess_reactants[oxygen.identity] == pytest.approx(1)
    assert any("conditions were not supplied" in warning for warning in result.warnings)


def test_repeated_species_additions_are_combined():
    api = _api()
    hydrogen = api.species_from_formula("H₂")
    oxygen = api.species_from_formula("O₂")

    result = api.simulate_species(
        [
            SpeciesAmount(hydrogen, 1),
            SpeciesAmount(hydrogen, 3),
            SpeciesAmount(oxygen, 2),
        ]
    )

    assert result.reaction_extent_moles == 2
    assert result.products[0].moles == 4


def test_unsatisfied_conditions_do_not_predict_products():
    api = _api()
    result = api.simulate_species(
        [
            SpeciesAmount(api.species_from_formula("H₂"), 4),
            SpeciesAmount(api.species_from_formula("O₂"), 2),
        ],
        reaction_id="water-synthesis",
        conditions_satisfied=False,
    )

    assert result.support == ReactionSupport.CONDITIONS_NOT_SATISFIED
    assert result.reaction_extent_moles == 0
    assert result.products[0].moles == 0
    assert result.products[0].mass_grams == 0
    assert result.limiting_reactants == ()


def test_engine_does_not_infer_unregistered_reactions_from_species():
    api = _api()
    with pytest.raises(UnsupportedReactionError):
        api.simulate_species(
            [
                SpeciesAmount(api.species_from_formula("H₂"), 1),
                SpeciesAmount(api.species_from_formula("Cl₂"), 1),
            ]
        )
