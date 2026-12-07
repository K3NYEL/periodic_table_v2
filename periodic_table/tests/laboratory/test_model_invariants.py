import math

import pytest

from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ReactionSupport,
    SpeciesAmount,
    SpeciesSimulationResult,
    SpeciesYield,
    StoichiometricSpecies,
)


def _species() -> ChemicalSpecies:
    return ChemicalSpecies("H", {1: 1}, molar_mass=1.008)


def _reaction(species: ChemicalSpecies) -> ChemicalReaction:
    participant = StoichiometricSpecies(species, 1)
    return ChemicalReaction(
        id="model-invariant-test",
        name="Model invariant test",
        reactants=(participant,),
        products=(participant,),
    )


@pytest.mark.parametrize("moles", [0, -1, math.nan, math.inf, -math.inf, True])
def test_species_amount_rejects_non_positive_or_non_finite_moles(moles):
    with pytest.raises(ValueError):
        SpeciesAmount(_species(), moles)


def test_species_amount_requires_a_chemical_species():
    with pytest.raises(TypeError):
        SpeciesAmount("H", 1)


def test_species_yield_allows_zero_but_rejects_invalid_quantities():
    species = _species()

    assert SpeciesYield(species, 0, 0).moles == 0
    with pytest.raises(ValueError):
        SpeciesYield(species, -1, 1)
    with pytest.raises(ValueError):
        SpeciesYield(species, 1, math.nan)


def test_simulation_result_freezes_collections_and_accepts_zero_extent():
    species = _species()
    result = SpeciesSimulationResult(
        reaction=_reaction(species),
        support=ReactionSupport.CONDITIONS_NOT_SATISFIED,
        reaction_extent_moles=0,
        limiting_reactants=[],
        products=[SpeciesYield(species, 0, 0)],
        excess_reactants={"hydrogen": 1},
        warnings=["Conditions are not satisfied."],
    )

    assert result.reaction_extent_moles == 0
    assert result.limiting_reactants == ()
    assert result.products[0].moles == 0
    assert result.warnings == ("Conditions are not satisfied.",)
    with pytest.raises(TypeError):
        result.excess_reactants["hydrogen"] = 2


@pytest.mark.parametrize("extent", [-1, math.nan, math.inf, True])
def test_simulation_result_rejects_invalid_extent(extent):
    species = _species()
    with pytest.raises(ValueError):
        SpeciesSimulationResult(
            reaction=_reaction(species),
            support=ReactionSupport.CONDITIONS_UNKNOWN,
            reaction_extent_moles=extent,
            limiting_reactants=(),
            products=(),
            excess_reactants={},
        )
