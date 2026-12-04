"""Species-based reaction matching and stoichiometry.

Only explicitly registered, validated reaction models are considered. The
engine does not infer products from elemental compatibility.
"""
from __future__ import annotations

from math import isclose, isfinite
from types import MappingProxyType
from typing import Iterable

from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ReactionSupport,
    SpeciesAmount,
    SpeciesSimulationResult,
    SpeciesYield,
)
from laboratory.chemistry.validator import validate_catalog


class UnsupportedReactionError(ValueError):
    """No validated reaction model matches the submitted species."""


class ChemicalReactionEngine:
    def __init__(self, reactions: Iterable[ChemicalReaction]):
        self._reactions = validate_catalog(reactions)
        self._by_id = {reaction.id: reaction for reaction in self._reactions}

    @property
    def reactions(self) -> tuple[ChemicalReaction, ...]:
        return self._reactions

    def identify(
        self,
        mixture: Iterable[SpeciesAmount],
    ) -> tuple[ChemicalReaction, ...]:
        amounts = self._normalize_mixture(mixture)
        supplied = set(amounts)
        return tuple(
            reaction for reaction in self._reactions
            if {item.species.identity for item in reaction.reactants} == supplied
        )

    def simulate(
        self,
        mixture: Iterable[SpeciesAmount],
        reaction_id: str | None = None,
        *,
        conditions_satisfied: bool | None = None,
    ) -> SpeciesSimulationResult:
        amounts = self._normalize_mixture(mixture)
        candidates = self.identify(
            SpeciesAmount(species, amount) for species, amount in amounts.values()
        )
        if reaction_id is not None:
            reaction = self._by_id.get(reaction_id)
            if reaction is None:
                raise UnsupportedReactionError(f"Unknown reaction ID: {reaction_id}.")
            if reaction not in candidates:
                raise UnsupportedReactionError(
                    f"Reaction {reaction_id} does not match the submitted species."
                )
        else:
            if not candidates:
                formulas = ", ".join(
                    sorted(item[0].formula for item in amounts.values())
                )
                raise UnsupportedReactionError(
                    "No validated reaction model supports this species mixture: "
                    f"{formulas}."
                )
            if len(candidates) > 1:
                ids = ", ".join(item.id for item in candidates)
                raise ValueError(f"Multiple reaction models match; select one: {ids}.")
            reaction = candidates[0]

        required = {
            item.species.identity: item.coefficient for item in reaction.reactants
        }
        extent_by_species = {
            identity: amount / required[identity]
            for identity, (species, amount) in amounts.items()
        }
        extent = min(extent_by_species.values())
        if conditions_satisfied is False:
            extent = 0.0
        limiting = tuple(
            identity for identity, value in extent_by_species.items()
            if extent > 0 and isclose(value, extent, rel_tol=1e-9, abs_tol=1e-12)
        )
        products = tuple(
            SpeciesYield(
                species=item.species,
                moles=extent * item.coefficient,
                mass_grams=(
                    extent * item.coefficient * item.species.molar_mass
                    if item.species.molar_mass is not None else None
                ),
            )
            for item in reaction.products
        )
        excess = {
            identity: max(0.0, amount - extent * required[identity])
            for identity, (species, amount) in amounts.items()
        }
        support = (
            ReactionSupport.CONDITIONS_SATISFIED
            if conditions_satisfied is True
            else ReactionSupport.CONDITIONS_NOT_SATISFIED
            if conditions_satisfied is False
            else ReactionSupport.CONDITIONS_UNKNOWN
        )
        warnings = list(reaction.safety_warnings)
        if support == ReactionSupport.CONDITIONS_UNKNOWN:
            warnings.append(
                "Reaction conditions were not supplied or verified; "
                "quantities are conditional theoretical stoichiometry."
            )
        elif support == ReactionSupport.CONDITIONS_NOT_SATISFIED:
            warnings.append(
                "The specified conditions are not satisfied; no reaction is predicted."
            )
        return SpeciesSimulationResult(
            reaction=reaction,
            support=support,
            reaction_extent_moles=extent,
            limiting_reactants=limiting,
            products=products,
            excess_reactants=MappingProxyType(excess),
            warnings=tuple(warnings),
        )

    @staticmethod
    def _normalize_mixture(
        mixture: Iterable[SpeciesAmount],
    ) -> dict[str, tuple[ChemicalSpecies, float]]:
        amounts: dict[str, tuple[ChemicalSpecies, float]] = {}
        for item in mixture:
            if not isinstance(item, SpeciesAmount):
                raise TypeError("Mixtures must contain SpeciesAmount records.")
            if (
                not isinstance(item.moles, (int, float))
                or isinstance(item.moles, bool)
                or not isfinite(item.moles)
                or item.moles <= 0
            ):
                raise ValueError("Species amounts must be positive finite mole values.")
            identity = item.species.identity
            current = amounts.get(identity, (item.species, 0.0))[1]
            total = current + float(item.moles)
            if not isfinite(total):
                raise ValueError("Combined species amount must be finite.")
            amounts[identity] = (item.species, total)
        if not amounts:
            raise ValueError("A mixture must contain at least one species.")
        return amounts
