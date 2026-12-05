import pytest

from components.element_grid import ELEMENTS_BY_NUMBER
from laboratory.api import (
    ElementData,
    ReactantAmount,
    Reaction,
    ReactionAPI,
    ReactionProduct,
    UnsupportedMixtureError,
)
from laboratory.reaction_catalog import KNOWN_REACTIONS


def _element_data() -> dict[int, ElementData]:
    return {
        number: ElementData(
            number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.weight.strip("()")),
        )
        for number, element in ELEMENTS_BY_NUMBER.items()
    }


def _catalog_api() -> ReactionAPI:
    return ReactionAPI(_element_data(), KNOWN_REACTIONS)


def test_catalog_is_balanced_and_simulates_every_registered_reaction():
    api = _catalog_api()

    assert len(api.reactions) == 15
    for reaction in api.reactions:
        result = api.simulate(
            [
                ReactantAmount(number, atom_count * 2)
                for number, atom_count in reaction.reactant_atom_counts.items()
            ],
            reaction_id=reaction.id,
        )
        assert result.reaction is reaction
        assert result.reaction_extent_moles == 2
        assert [
            product.moles for product in result.products
        ] == [
            product.coefficient * 2
            for product in reaction.products
        ]


def test_default_api_loads_the_builtin_reaction_catalog():
    assert len(ReactionAPI(_element_data()).reactions) == 15
    subset_api = ReactionAPI(
        {
            1: ElementData(1, "H", 1.008),
            8: ElementData(8, "O", 15.999),
        }
    )
    assert [reaction.id for reaction in subset_api.reactions] == [
        "water-synthesis"
    ]


def test_simulation_calculates_limiting_reactant_yield_and_excess():
    result = _catalog_api().simulate(
        [ReactantAmount(1, 4), ReactantAmount(8, 3)]
    )

    assert result.reaction.id == "water-synthesis"
    assert result.reaction_extent_moles == 1
    assert result.limiting_reactants == (1,)
    assert result.products[0].formula == "H₂O"
    assert result.products[0].moles == 2
    assert result.products[0].mass_grams == pytest.approx(36.03, rel=1e-3)
    assert result.remaining_reactants == {1: 0, 8: 1}


def test_mix_combines_repeated_element_additions():
    api = _catalog_api()

    mixture = api.mix(
        [
            ReactantAmount(1, 2),
            ReactantAmount(1, 2),
            ReactantAmount(8, 2),
        ]
    )
    result = api.simulate(mixture)

    assert mixture.moles_by_element == {1: 4, 8: 2}
    assert result.products[0].moles == 2
    assert result.limiting_reactants == (1, 8)


def test_api_accepts_a_reaction_with_three_different_reactants():
    reaction = Reaction(
        id="three-element-product",
        name="Three-element product",
        equation="2H + C + O → CH₂O",
        reactant_atom_counts={1: 2, 6: 1, 8: 1},
        products=(ReactionProduct("CH₂O", 1, {6: 1, 1: 2, 8: 1}),),
        electron_mode="sharing",
        electron_count=2,
    )
    api = ReactionAPI(_element_data(), (reaction,))

    result = api.simulate(
        [
            ReactantAmount(1, 4),
            ReactantAmount(6, 2),
            ReactantAmount(8, 1),
        ]
    )

    assert result.reaction_extent_moles == 1
    assert result.limiting_reactants == (8,)
    assert result.products[0].formula == "CH₂O"
    assert result.products[0].moles == 1
    assert result.remaining_reactants == {1: 2, 6: 1, 8: 0}


def test_unknown_mixture_is_explicitly_unsupported():
    with pytest.raises(UnsupportedMixtureError, match="No catalogued reaction"):
        _catalog_api().simulate(
            [ReactantAmount(1, 1), ReactantAmount(2, 1)]
        )


@pytest.mark.parametrize(
    "mixture",
    [
        [ReactantAmount(1, 0), ReactantAmount(8, 1)],
        [ReactantAmount(1, -1), ReactantAmount(8, 1)],
        [ReactantAmount(1, float("nan")), ReactantAmount(8, 1)],
        [ReactantAmount(True, 1), ReactantAmount(8, 1)],
        [ReactantAmount(1, 1)],
    ],
)
def test_invalid_mixtures_are_rejected(mixture):
    with pytest.raises(ValueError):
        _catalog_api().simulate(mixture)


def test_multiple_matching_models_require_an_explicit_reaction_id():
    first = Reaction(
        id="first",
        name="First",
        equation="H + O → HO",
        reactant_atom_counts={1: 1, 8: 1},
        products=(ReactionProduct("HO", 1, {1: 1, 8: 1}),),
        electron_mode="sharing",
        electron_count=1,
    )
    second = Reaction(
        id="second",
        name="Second",
        equation="H + O → HO",
        reactant_atom_counts={1: 1, 8: 1},
        products=(ReactionProduct("HO", 1, {1: 1, 8: 1}),),
        electron_mode="sharing",
        electron_count=1,
    )
    api = ReactionAPI(_element_data(), (first, second))
    mixture = [ReactantAmount(1, 1), ReactantAmount(8, 1)]

    with pytest.raises(ValueError, match="choose one"):
        api.simulate(mixture)
    assert api.simulate(mixture, reaction_id="second").reaction is second


def test_reaction_api_rejects_unbalanced_catalog_entries():
    unbalanced = Reaction(
        id="unbalanced",
        name="Unbalanced",
        equation="H₂ + O₂ → H₂O",
        reactant_atom_counts={1: 2, 8: 2},
        products=(ReactionProduct("H₂O", 1, {1: 2, 8: 1}),),
        electron_mode="sharing",
        electron_count=1,
    )

    with pytest.raises(ValueError, match="not balanced"):
        ReactionAPI(_element_data(), (unbalanced,))


def test_reaction_api_reuses_symbol_indexes_between_formula_parses():
    api = _catalog_api()
    symbol_index = api._numbers_by_symbol
    number_index = api._symbols_by_number

    first = api.species_from_formula("H2O")
    second = api.species_from_formula("CO2")

    assert first.composition == {1: 2, 8: 1}
    assert second.composition == {6: 1, 8: 2}
    assert api._numbers_by_symbol is symbol_index
    assert api._symbols_by_number is number_index
