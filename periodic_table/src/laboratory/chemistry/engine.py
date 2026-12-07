"""Species-based reaction matching and stoichiometry.

Only explicitly registered, validated reaction models are considered. The
engine does not infer products from elemental compatibility.
"""
from __future__ import annotations

from math import isclose, isfinite
from pathlib import Path
from types import MappingProxyType
from typing import Iterable, Mapping

from laboratory.chemistry.catalog import ReactionCatalog
from laboratory.chemistry.conditions import (
    ReactionConditionObservation,
    assess_conditions,
)
from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ElementRecord,
    ReactionSupport,
    ScientificVerificationStatus,
    SpeciesAmount,
    SpeciesSimulationResult,
    SpeciesYield,
)


class UnsupportedReactionError(ValueError):
    """No validated reaction model matches the submitted species."""


class ChemicalReactionEngine:
    def __init__(self, reactions: Iterable[ChemicalReaction]):
        self._catalog = ReactionCatalog(reactions)
        self._reactions = self._catalog.reactions
        self._by_id = {reaction.id: reaction for reaction in self._reactions}

    @classmethod
    def from_directory(
        cls,
        directory: str | Path,
        elements: Mapping[int, ElementRecord],
    ) -> ChemicalReactionEngine:
        """Build an engine from validated JSON reaction recipe files."""
        catalog = ReactionCatalog.from_directory(directory, elements)
        return cls(catalog.reactions)

    @property
    def reactions(self) -> tuple[ChemicalReaction, ...]:
        return self._reactions

    def register_reaction(
        self,
        reaction: ChemicalReaction,
        *,
        auto_balance: bool = False,
    ) -> ChemicalReaction:
        validated = self._catalog.register(reaction, auto_balance=auto_balance)
        self._reactions = self._catalog.reactions
        self._by_id[validated.id] = validated
        return validated

    def search(
        self,
        query: str,
        element_symbols: Mapping[int, str] | None = None,
    ) -> tuple[ChemicalReaction, ...]:
        """Search the registered catalog by text and optional element symbols."""
        return self._catalog.search(query, element_symbols)

    def identify(
        self,
        mixture: Iterable[SpeciesAmount],
    ) -> tuple[ChemicalReaction, ...]:
        """Identify catalog reactions matching a normalized species mixture."""
        return self._identify_normalized(self._normalize_mixture(mixture))

    def _identify_normalized(
        self,
        amounts: Mapping[str, tuple[ChemicalSpecies, float]],
    ) -> tuple[ChemicalReaction, ...]:
        """Match an already validated mixture without normalizing it again."""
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
        condition_observation: ReactionConditionObservation | None = None,
    ) -> SpeciesSimulationResult:
        amounts = self._normalize_mixture(mixture)
        candidates = self._identify_normalized(amounts)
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
        if condition_observation is not None:
            assessment = assess_conditions(reaction, condition_observation)
            support = assessment.status
            condition_reasons = assessment.reasons
        else:
            support = ReactionSupport.CONDITIONS_UNKNOWN
            condition_reasons = ()
        if support == ReactionSupport.CONDITIONS_NOT_SATISFIED:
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
        mass_data_available = all(
            species.molar_mass is not None
            for species, amount in amounts.values()
        ) and all(product.mass_grams is not None for product in products)
        if mass_data_available:
            input_mass = sum(
                amount * species.molar_mass
                for species, amount in amounts.values()
            )
            remaining_mass = sum(
                excess[identity] * species.molar_mass
                for identity, (species, amount) in amounts.items()
            )
            product_mass = sum(product.mass_grams for product in products)
            output_mass = remaining_mass + product_mass
            mass_error = output_mass - input_mass
            mass_valid = isclose(input_mass, output_mass, rel_tol=1e-6, abs_tol=1e-8)
        else:
            input_mass = output_mass = mass_error = None
            mass_valid = None

        warnings = list(reaction.safety_warnings)
        warnings.extend(condition_reasons)
        if reaction.scientific_verification_status == ScientificVerificationStatus.UNVERIFIED:
            warnings.append(
                "This reaction passed internal balance checks but has no external "
                "scientific source verification."
            )
        if mass_valid is False:
            warnings.append(
                "Calculated product and remaining-reactant masses do not conserve input mass."
            )
        if support == ReactionSupport.CONDITIONS_UNKNOWN:
            warnings.append(
                "Reaction conditions were not supplied or verified; quantities are conditional theoretical stoichiometry."
            )
        elif support == ReactionSupport.CONDITIONS_NOT_SATISFIED:
            warnings.append("Conditions are not satisfied; no reaction is predicted.")
        return SpeciesSimulationResult(
            reaction=reaction,
            support=support,
            reaction_extent_moles=extent,
            limiting_reactants=limiting,
            products=products,
            excess_reactants=MappingProxyType(excess),
            input_mass_grams=input_mass,
            output_mass_grams=output_mass,
            mass_balance_error_grams=mass_error,
            mass_balance_valid=mass_valid,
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
