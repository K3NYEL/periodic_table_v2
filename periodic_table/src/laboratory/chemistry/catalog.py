"""Validated, searchable reaction catalog."""
from __future__ import annotations

from dataclasses import replace
from typing import Iterable, Mapping

from laboratory.chemistry.balancing import balance_equation
from laboratory.chemistry.models import ChemicalReaction, StoichiometricSpecies
from laboratory.chemistry.validator import validate_reaction


class DuplicateReactionError(ValueError):
    """A reaction ID is already registered."""


class ReactionCatalog:
    def __init__(self, reactions: Iterable[ChemicalReaction] = ()):
        self._reactions: dict[str, ChemicalReaction] = {}
        for reaction in reactions:
            self.register(reaction)

    @property
    def reactions(self) -> tuple[ChemicalReaction, ...]:
        return tuple(self._reactions.values())

    def register(
        self,
        reaction: ChemicalReaction,
        *,
        auto_balance: bool = False,
    ) -> ChemicalReaction:
        if reaction.id in self._reactions:
            raise DuplicateReactionError(f"Reaction ID already registered: {reaction.id}.")
        if auto_balance:
            reactant_coefficients, product_coefficients = balance_equation(
                [item.species for item in reaction.reactants],
                [item.species for item in reaction.products],
            )
            reaction = replace(
                reaction,
                reactants=tuple(
                    StoichiometricSpecies(item.species, coefficient)
                    for item, coefficient in zip(reaction.reactants, reactant_coefficients)
                ),
                products=tuple(
                    StoichiometricSpecies(item.species, coefficient)
                    for item, coefficient in zip(reaction.products, product_coefficients)
                ),
            )
        validated = validate_reaction(reaction)
        self._reactions[validated.id] = validated
        return validated

    def get(self, reaction_id: str) -> ChemicalReaction | None:
        return self._reactions.get(reaction_id)

    def search(
        self,
        query: str,
        element_symbols: Mapping[int, str] | None = None,
    ) -> tuple[ChemicalReaction, ...]:
        needle = query.strip().casefold()
        if not needle:
            return self.reactions
        results = []
        for reaction in self._reactions.values():
            searchable = [
                reaction.id,
                reaction.name,
                reaction.equation,
                reaction.reaction_type.value,
                *(item.species.formula for item in reaction.reactants),
                *(item.species.formula for item in reaction.products),
            ]
            if element_symbols:
                numbers = {
                    number
                    for participant in (*reaction.reactants, *reaction.products)
                    for number in participant.species.composition
                }
                searchable.extend(
                    element_symbols[number]
                    for number in numbers
                    if number in element_symbols
                )
            if any(needle in value.casefold() for value in searchable):
                results.append(reaction)
        return tuple(results)

    def by_element(self, atomic_number: int) -> tuple[ChemicalReaction, ...]:
        return tuple(
            reaction for reaction in self._reactions.values()
            if any(
                atomic_number in participant.species.composition
                for participant in (*reaction.reactants, *reaction.products)
            )
        )
