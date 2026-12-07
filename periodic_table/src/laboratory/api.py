from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import isclose, isfinite
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal, Mapping, Sequence

if TYPE_CHECKING:
    from laboratory.chemistry.conditions import ReactionConditionObservation
    from laboratory.chemistry.engine import ChemicalReactionEngine
    from laboratory.chemistry.models import (
        ChemicalReaction,
        ChemicalSpecies,
        SpeciesAmount,
        SpeciesSimulationResult,
    )


@dataclass(frozen=True)
class ElementData:
    number: int
    symbol: str
    atomic_mass: float


@dataclass(frozen=True)
class ReactionProduct:
    formula: str
    coefficient: int
    atom_counts: Mapping[int, int]


@dataclass(frozen=True)
class Reaction:
    """Legacy elemental reaction record retained for API compatibility.

    electron_mode and electron_count are legacy display metadata; the
    species-aware engine does not use them for redox or bonding conclusions.
    """
    id: str
    name: str
    equation: str
    reactant_atom_counts: Mapping[int, int]
    products: tuple[ReactionProduct, ...]
    electron_mode: Literal["sharing", "transfer"]
    electron_count: int
    electron_source: int | None = None
    electron_target: int | None = None
    source_charge: int | None = None
    target_charge: int | None = None
    conditions: str = ""


@dataclass(frozen=True)
class ReactantAmount:
    element_number: int
    moles: float


@dataclass(frozen=True)
class Mixture:
    moles_by_element: Mapping[int, float]


@dataclass(frozen=True)
class ProductYield:
    formula: str
    moles: float
    molar_mass: float
    mass_grams: float


@dataclass(frozen=True)
class SimulationResult:
    reaction: Reaction
    reaction_extent_moles: float
    limiting_reactants: tuple[int, ...]
    products: tuple[ProductYield, ...]
    remaining_reactants: Mapping[int, float]


class UnsupportedMixtureError(ValueError):
    """Raised when the catalog has no exact reaction model for a mixture."""


class ReactionAPI:
    def __init__(
        self,
        elements: Mapping[int, ElementData],
        reactions: Sequence[Reaction] | None = None,
        reaction_recipe_directory: str | Path | None = None,
    ):
        if reactions is None:
            from laboratory.reaction_catalog import KNOWN_REACTIONS

            available_numbers = set(elements)
            reactions = tuple(
                reaction
                for reaction in KNOWN_REACTIONS
                if set(reaction.reactant_atom_counts) <= available_numbers
                and all(
                    set(product.atom_counts) <= available_numbers
                    for product in reaction.products
                )
            )
        self._elements = dict(elements)
        self._symbols_by_number = {
            number: element.symbol for number, element in self._elements.items()
        }
        self._numbers_by_symbol = {
            symbol: number for number, symbol in self._symbols_by_number.items()
        }
        self._reactions = tuple(reactions)
        self._chemical_engine: ChemicalReactionEngine | None = None
        self._recipe_directory = (
            Path(reaction_recipe_directory)
            if reaction_recipe_directory is not None
            else Path(__file__).resolve().parent / "chemistry" / "reactions"
        )
        self._reactions_by_id = {
            reaction.id: reaction for reaction in self._reactions
        }
        if len(self._reactions_by_id) != len(self._reactions):
            raise ValueError("Reaction IDs must be unique.")

        for number, element in self._elements.items():
            if number != element.number:
                raise ValueError(
                    f"Element key {number} does not match its atomic number."
                )
            if (
                type(number) is not int
                or number <= 0
                or not element.symbol
                or not isinstance(element.atomic_mass, (int, float))
                or isinstance(element.atomic_mass, bool)
                or not isfinite(element.atomic_mass)
            ):
                raise ValueError(f"Element {number} has invalid atomic data.")
            if element.atomic_mass <= 0:
                raise ValueError(f"Element {number} must have positive mass.")

        for reaction in self._reactions:
            participants = set(reaction.reactant_atom_counts)
            if not reaction.id or not reaction.name or not reaction.equation:
                raise ValueError("Reaction ID, name, and equation are required.")
            if len(participants) < 2:
                raise ValueError(
                    f"Reaction {reaction.id} must have at least two elements."
                )
            if any(
                type(count) is not int or count <= 0
                for count in reaction.reactant_atom_counts.values()
            ):
                raise ValueError(
                    f"Reaction {reaction.id} has an invalid reactant ratio."
                )
            if not reaction.products:
                raise ValueError(f"Reaction {reaction.id} has no products.")
            if reaction.electron_mode not in {"sharing", "transfer"}:
                raise ValueError(
                    f"Reaction {reaction.id} has an unknown electron model."
                )
            if (
                type(reaction.electron_count) is not int
                or reaction.electron_count <= 0
            ):
                raise ValueError(
                    f"Reaction {reaction.id} must describe electron movement."
                )
            if any(number not in self._elements for number in participants):
                raise ValueError(
                    f"Reaction {reaction.id} references an unknown reactant."
                )
            for product in reaction.products:
                if (
                    type(product.coefficient) is not int
                    or product.coefficient <= 0
                    or not product.atom_counts
                ):
                    raise ValueError(
                        f"Reaction {reaction.id} has an invalid product."
                    )
                if any(
                    type(count) is not int or count <= 0
                    for count in product.atom_counts.values()
                ):
                    raise ValueError(
                        f"Reaction {reaction.id} has an invalid product formula."
                    )
                if any(number not in self._elements for number in product.atom_counts):
                    raise ValueError(
                        f"Reaction {reaction.id} references an unknown product element."
                    )
            product_atom_counts: dict[int, int] = {}
            for product in reaction.products:
                for number, atom_count in product.atom_counts.items():
                    product_atom_counts[number] = (
                        product_atom_counts.get(number, 0)
                        + product.coefficient * atom_count
                    )
            if product_atom_counts != dict(reaction.reactant_atom_counts):
                raise ValueError(
                    f"Reaction {reaction.id} is not balanced by element."
                )
            if reaction.electron_mode == "transfer" and (
                reaction.electron_source not in participants
                or reaction.electron_target not in participants
                or reaction.electron_source == reaction.electron_target
                or type(reaction.source_charge) is not int
                or reaction.source_charge <= 0
                or type(reaction.target_charge) is not int
                or reaction.target_charge >= 0
            ):
                raise ValueError(
                    f"Reaction {reaction.id} has invalid electron-transfer endpoints."
                )
            if reaction.electron_mode == "sharing" and (
                reaction.electron_source is not None
                or reaction.electron_target is not None
                or reaction.source_charge is not None
                or reaction.target_charge is not None
            ):
                raise ValueError(
                    f"Reaction {reaction.id} has transfer data for a sharing model."
                )

    @property
    def reactions(self) -> tuple[Reaction, ...]:
        return self._reactions

    @property
    def chemical_engine(self) -> ChemicalReactionEngine:
        """Return the species-aware engine migrated from this API's catalog."""
        if self._chemical_engine is None:
            from laboratory.chemistry.engine import ChemicalReactionEngine
            from laboratory.chemistry.migration import migrate_legacy_catalog
            from laboratory.chemistry.catalog import ReactionCatalog
            from laboratory.chemistry.models import ElementRecord

            element_records = {
                number: ElementRecord(
                    atomic_number=element.number,
                    symbol=element.symbol,
                    atomic_mass=float(element.atomic_mass),
                )
                for number, element in self._elements.items()
            }
            migrated = migrate_legacy_catalog(self._reactions, element_records)
            engine = ChemicalReactionEngine(migrated)
            if self._recipe_directory.exists():
                recipes = ReactionCatalog.from_directory(
                    self._recipe_directory,
                    element_records,
                )
                for reaction in recipes.reactions:
                    engine.register_reaction(reaction)
            self._chemical_engine = engine
        return self._chemical_engine

    def species_from_formula(
        self, formula: str, phase: str | None = None
    ) -> ChemicalSpecies:
        """Parse a chemical species without collapsing it into its elements."""
        from laboratory.chemistry.formula import parse_formula
        from laboratory.chemistry.models import ChemicalSpecies

        parsed = parse_formula(formula, self._numbers_by_symbol)
        molar_mass = sum(
            self._elements[number].atomic_mass * count
            for number, count in parsed.composition.items()
        )
        return ChemicalSpecies(
            formula=formula,
            composition=parsed.composition,
            charge=parsed.charge,
            phase=phase,
            molar_mass=molar_mass,
        )

    def simulate_species(
        self,
        reactants: Iterable[SpeciesAmount],
        reaction_id: str | None = None,
        *,
        condition_observation: ReactionConditionObservation | None = None,
    ) -> SpeciesSimulationResult:
        """Run a species-based simulation using only migrated validated models."""
        return self.chemical_engine.simulate(
            reactants,
            reaction_id=reaction_id,
            condition_observation=condition_observation,
        )

    def simulate_elements(
        self,
        reactants: Sequence[ReactantAmount],
        reaction_id: str | None = None,
        *,
        condition_observation: ReactionConditionObservation | None = None,
    ) -> SpeciesSimulationResult:
        """Use explicit catalog species to interpret legacy elemental inputs.

        This compatibility bridge is intentionally limited to reactions whose
        reactants are single-element species (for example H₂ and O₂). It never
        guesses a polyatomic reactant from an elemental mixture.
        """
        from laboratory.chemistry.models import SpeciesAmount

        mixture = self.mix(reactants)
        atom_moles = dict(mixture.moles_by_element)
        candidates = []

        for reaction in self.chemical_engine.reactions:
            atom_numbers: set[int] = set()
            supported = True
            for participant in reaction.reactants:
                if (
                    len(participant.species.composition) != 1
                    or participant.species.charge != 0
                ):
                    supported = False
                    break
                atomic_number, atoms_per_species = next(
                    iter(participant.species.composition.items())
                )
                if atomic_number in atom_numbers:
                    supported = False
                    break
                atom_numbers.add(atomic_number)
            if supported and atom_numbers == set(atom_moles):
                candidates.append(reaction)

        if reaction_id is not None:
            candidates = [
                reaction for reaction in candidates if reaction.id == reaction_id
            ]
        if not candidates:
            symbols = ", ".join(
                self._elements[number].symbol for number in sorted(atom_moles)
            )
            raise UnsupportedMixtureError(
                "No catalogued reaction model can interpret this elemental mixture: "
                f"{symbols}. Use explicit species formulas for polyatomic or ambiguous reactants."
            )
        if len(candidates) > 1:
            choices = ", ".join(reaction.id for reaction in candidates)
            raise ValueError(
                f"Multiple species-level models match this elemental mixture; "
                f"select one: {choices}."
            )

        reaction = candidates[0]
        species_amounts = []
        for participant in reaction.reactants:
            atomic_number, atoms_per_species = next(
                iter(participant.species.composition.items())
            )
            species_amounts.append(
                SpeciesAmount(
                    participant.species,
                    atom_moles[atomic_number] / atoms_per_species,
                )
            )
        return self.chemical_engine.simulate(
            species_amounts,
            reaction_id=reaction.id,
            condition_observation=condition_observation,
        )

    def search_reactions(self, query: str) -> tuple[ChemicalReaction, ...]:
        """Search registered reactions by name, equation, formula, or element."""
        return self.chemical_engine.search(query, self._symbols_by_number)

    def mix(self, reactants: Sequence[ReactantAmount]) -> Mixture:
        amounts: dict[int, float] = {}
        for reactant in reactants:
            if type(reactant.element_number) is not int:
                raise ValueError("Element numbers must be integers.")
            if reactant.element_number not in self._elements:
                raise ValueError(
                    f"Unknown element number: {reactant.element_number}."
                )
            amount = self._validate_amount(reactant.moles)
            total = amounts.get(reactant.element_number, 0.0) + amount
            if not isfinite(total):
                raise ValueError("The combined amount must be finite.")
            amounts[reactant.element_number] = total

        if len(amounts) < 2:
            raise ValueError("A mixture needs at least two different elements.")
        return Mixture(MappingProxyType(amounts))

    def simulate(
        self,
        mixture: Mixture | Sequence[ReactantAmount],
        reaction_id: str | None = None,
    ) -> SimulationResult:
        mixed = mixture if isinstance(mixture, Mixture) else self.mix(mixture)
        amounts = dict(mixed.moles_by_element)
        if len(amounts) < 2:
            raise ValueError("A mixture needs at least two different elements.")
        for number, moles in amounts.items():
            if type(number) is not int:
                raise ValueError("Element numbers must be integers.")
            if number not in self._elements:
                raise ValueError(f"Unknown element number: {number}.")
            self._validate_amount(moles)

        if reaction_id is not None:
            selected_reaction = self._reactions_by_id.get(reaction_id)
            if selected_reaction is None:
                raise ValueError(f"Unknown reaction ID: {reaction_id}.")
            if set(selected_reaction.reactant_atom_counts) != set(amounts):
                raise ValueError(
                    f"Reaction {reaction_id} does not match the mixture."
                )
            matching_reactions = [selected_reaction]
        else:
            matching_reactions = [
                reaction
                for reaction in self._reactions
                if set(reaction.reactant_atom_counts) == set(amounts)
            ]
        if not matching_reactions:
            symbols = ", ".join(
                self._elements[number].symbol for number in sorted(amounts)
            )
            raise UnsupportedMixtureError(
                f"No catalogued reaction is available for {symbols}."
            )
        if len(matching_reactions) > 1:
            choices = ", ".join(reaction.id for reaction in matching_reactions)
            raise ValueError(
                f"More than one reaction matches this mixture; choose one of: {choices}."
            )

        reaction = matching_reactions[0]
        batch_amounts = {
            number: amounts[number] / required_atoms
            for number, required_atoms in reaction.reactant_atom_counts.items()
        }
        extent = min(batch_amounts.values())
        limiting_reactants = tuple(
            number
            for number, batch_amount in batch_amounts.items()
            if isclose(batch_amount, extent, rel_tol=1e-9, abs_tol=1e-12)
        )
        remaining = {
            number: max(
                0.0,
                amount - extent * reaction.reactant_atom_counts[number],
            )
            for number, amount in amounts.items()
        }
        products = tuple(
            ProductYield(
                formula=product.formula,
                moles=extent * product.coefficient,
                molar_mass=sum(
                    self._elements[number].atomic_mass * atom_count
                    for number, atom_count in product.atom_counts.items()
                ),
                mass_grams=extent
                * product.coefficient
                * sum(
                    self._elements[number].atomic_mass * atom_count
                    for number, atom_count in product.atom_counts.items()
                ),
            )
            for product in reaction.products
        )
        return SimulationResult(
            reaction=reaction,
            reaction_extent_moles=extent,
            limiting_reactants=limiting_reactants,
            products=products,
            remaining_reactants=remaining,
        )

    @staticmethod
    def _validate_amount(amount: float) -> float:
        if not isinstance(amount, (int, float)) or isinstance(amount, bool):
            raise ValueError("Each amount must be a positive finite number.")
        if not isfinite(amount) or amount <= 0:
            raise ValueError("Each amount must be a positive finite number.")
        return float(amount)
