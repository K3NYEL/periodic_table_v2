"""Validated, searchable reaction catalog."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from typing import Iterable, Mapping

from laboratory.chemistry.balancing import balance_equation
from laboratory.chemistry.formula import parse_formula
from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ElementRecord,
    OxidationStateChange,
    ReactionConditions,
    ReactionType,
    ScientificVerificationStatus,
    StoichiometricSpecies,
)
from laboratory.chemistry.validator import validate_reaction


class DuplicateReactionError(ValueError):
    """A reaction ID is already registered."""


class ReactionCatalog:
    def __init__(self, reactions: Iterable[ChemicalReaction] = ()):
        self._reactions: dict[str, ChemicalReaction] = {}
        for reaction in reactions:
            self.register(reaction)

    @classmethod
    def from_directory(
        cls,
        directory: str | Path,
        elements: Mapping[int, ElementRecord],
    ) -> "ReactionCatalog":
        """Load one JSON recipe per file and validate every registered model."""
        root = Path(directory)
        if not root.exists() or not root.is_dir():
            raise ValueError(f"Reaction recipe directory does not exist: {root}")

        catalog = cls()
        symbols = {element.symbol: number for number, element in elements.items()}
        for recipe_path in sorted(root.glob("*.json")):
            try:
                payload = json.loads(recipe_path.read_text(encoding="utf-8"))
                reaction = _reaction_from_payload(payload, elements, symbols)
                catalog.register(
                    reaction,
                    auto_balance=payload.get("auto_balance", False),
                )
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid reaction recipe {recipe_path.name}: {error}"
                ) from error
        return catalog

    @property
    def reactions(self) -> tuple[ChemicalReaction, ...]:
        return tuple(self._reactions.values())

    def register(
        self,
        reaction: ChemicalReaction,
        *,
        auto_balance: bool = False,
    ) -> ChemicalReaction:
        if type(auto_balance) is not bool:
            raise ValueError("auto_balance must be boolean.")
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


def _reaction_from_payload(
    payload: Mapping[str, object],
    elements: Mapping[int, ElementRecord],
    symbols: Mapping[str, int],
) -> ChemicalReaction:
    if not isinstance(payload, dict):
        raise ValueError("A reaction recipe must be a JSON object.")
    allowed = {
        "id", "name", "reactants", "products", "reaction_type", "reversible",
        "conditions", "oxidation_state_changes", "provenance", "references",
        "scientific_verification_status", "safety_warnings", "auto_balance",
    }
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError(f"Unknown recipe fields: {', '.join(sorted(unknown))}.")

    def participants(key: str) -> tuple[StoichiometricSpecies, ...]:
        entries = payload.get(key)
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"{key} must be a non-empty list.")
        result = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError(f"Each {key} entry must be a JSON object.")
            if set(entry) - {"formula", "coefficient", "phase"}:
                raise ValueError(f"Unknown fields in {key} entry.")
            formula = entry["formula"]
            parsed = parse_formula(formula, symbols)
            molar_mass = sum(
                elements[number].atomic_mass * count
                for number, count in parsed.composition.items()
            )
            species = ChemicalSpecies(
                formula=formula,
                composition=parsed.composition,
                charge=parsed.charge,
                phase=entry.get("phase"),
                molar_mass=molar_mass,
            )
            result.append(
                StoichiometricSpecies(
                    species=species,
                    coefficient=entry.get("coefficient", 1),
                )
            )
        return tuple(result)

    reversible = payload.get("reversible", False)
    auto_balance = payload.get("auto_balance", False)
    if type(reversible) is not bool or type(auto_balance) is not bool:
        raise ValueError("reversible and auto_balance must be booleans.")
    conditions_data = payload.get("conditions", {})
    if not isinstance(conditions_data, dict):
        raise ValueError("conditions must be a JSON object.")
    oxidation_data = payload.get("oxidation_state_changes", [])
    if not isinstance(oxidation_data, list):
        raise ValueError("oxidation_state_changes must be a list.")
    references = payload.get("references", [])
    warnings = payload.get("safety_warnings", [])
    if (
        not isinstance(references, list)
        or any(not isinstance(value, str) or not value.strip() for value in references)
    ):
        raise ValueError("references must be a list of non-empty strings.")
    if (
        not isinstance(warnings, list)
        or any(not isinstance(value, str) or not value.strip() for value in warnings)
    ):
        raise ValueError("safety_warnings must be a list of non-empty strings.")

    reactants = participants("reactants")
    products = participants("products")

    def resolve_identity(
        side: tuple[StoichiometricSpecies, ...],
        formula: str,
        phase: str | None,
        label: str,
    ) -> str:
        if not isinstance(formula, str) or not formula.strip():
            raise ValueError(f"{label} formula must be non-empty text.")
        if phase is not None and not isinstance(phase, str):
            raise ValueError(f"{label} phase must be text.")
        phase_aliases = {
            "s": "solid", "solid": "solid",
            "l": "liquid", "liquid": "liquid",
            "g": "gas", "gas": "gas",
            "aq": "aqueous", "aqueous": "aqueous",
        }
        normalized_phase = (
            phase_aliases.get(phase.strip().casefold(), phase.strip().casefold())
            if phase is not None else None
        )
        matches = [
            item.species for item in side
            if item.species.formula == formula
            and (normalized_phase is None or item.species.phase == normalized_phase)
        ]
        if len(matches) != 1:
            raise ValueError(
                f"{label} formula {formula!r} does not resolve to exactly one participant."
            )
        return matches[0].identity

    oxidation_changes = []
    for item in oxidation_data:
        if not isinstance(item, dict):
            raise ValueError("Each oxidation-state change must be an object.")
        if "reactant_formula" in item or "product_formula" in item:
            allowed_change_fields = {
                "atomic_number", "reactant_formula", "product_formula",
                "reactant_phase", "product_phase", "initial_state", "final_state",
            }
            if set(item) - allowed_change_fields:
                raise ValueError("Unknown formula-based oxidation-state fields.")
            oxidation_changes.append(
                OxidationStateChange(
                    atomic_number=item["atomic_number"],
                    reactant_species_identity=resolve_identity(
                        reactants,
                        item["reactant_formula"],
                        item.get("reactant_phase"),
                        "Reactant",
                    ),
                    product_species_identity=resolve_identity(
                        products,
                        item["product_formula"],
                        item.get("product_phase"),
                        "Product",
                    ),
                    initial_state=item["initial_state"],
                    final_state=item["final_state"],
                )
            )
        else:
            oxidation_changes.append(OxidationStateChange(**item))

    return ChemicalReaction(
        id=payload["id"],
        name=payload["name"],
        reactants=reactants,
        products=products,
        reaction_type=ReactionType(payload.get("reaction_type", "other")),
        reversible=reversible,
        conditions=ReactionConditions(**conditions_data),
        oxidation_state_changes=tuple(oxidation_changes),
        provenance=payload.get("provenance", ""),
        references=tuple(references),
        scientific_verification_status=ScientificVerificationStatus(
            payload.get("scientific_verification_status", "unverified")
        ),
        safety_warnings=tuple(warnings),
    )
