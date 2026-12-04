"""Compatibility migration from the original 15-reaction catalog."""
from __future__ import annotations

from collections import defaultdict
import re
from typing import Mapping, Sequence

from laboratory.api import Reaction as LegacyReaction
from laboratory.chemistry.formula import FormulaParseError, parse_formula
from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ElementRecord,
    ReactionConditions,
    ReactionType,
    StoichiometricSpecies,
)


def migrate_legacy_catalog(
    legacy_reactions: Sequence[LegacyReaction],
    elements: Mapping[int, ElementRecord],
) -> tuple[ChemicalReaction, ...]:
    """Convert equations and cross-check them against the original atom counts."""
    symbols = {element.symbol: number for number, element in elements.items()}
    migrated: list[ChemicalReaction] = []
    seen_ids: set[str] = set()

    for legacy in legacy_reactions:
        if legacy.id in seen_ids:
            raise ValueError(f"Duplicate legacy reaction ID: {legacy.id}.")
        seen_ids.add(legacy.id)
        arrow = "⇌" if "⇌" in legacy.equation else "→"
        if legacy.equation.count(arrow) != 1:
            raise ValueError(f"{legacy.id}: equation must contain one reaction arrow.")
        left, right = legacy.equation.split(arrow)
        reactants = _parse_side(left, symbols, elements, legacy.id)
        products = _parse_side(right, symbols, elements, legacy.id)

        parsed_reactant_counts = _aggregate(reactants)
        if parsed_reactant_counts != dict(legacy.reactant_atom_counts):
            raise ValueError(
                f"{legacy.id}: equation reactants do not match legacy atom counts "
                f"({parsed_reactant_counts} != {dict(legacy.reactant_atom_counts)})."
            )

        old_product_counts: dict[int, int] = defaultdict(int)
        for product in legacy.products:
            for number, count in product.atom_counts.items():
                old_product_counts[number] += product.coefficient * count
        parsed_product_counts = _aggregate(products)
        if parsed_product_counts != dict(old_product_counts):
            raise ValueError(
                f"{legacy.id}: equation products do not match legacy product definitions."
            )

        migrated.append(
            ChemicalReaction(
                id=legacy.id,
                name=legacy.name,
                reactants=reactants,
                products=products,
                reaction_type=ReactionType.SYNTHESIS,
                reversible=arrow == "⇌",
                conditions=ReactionConditions(notes=legacy.conditions),
                provenance=(
                    "Migrated from laboratory.reaction_catalog.KNOWN_REACTIONS; "
                    "equation and atom counts cross-validated."
                ),
                safety_warnings=_safety_warnings(legacy.conditions),
                validation_status="migrated_pending_validation",
            )
        )
    return tuple(migrated)


def _parse_side(
    side: str,
    symbols: Mapping[str, int],
    elements: Mapping[int, ElementRecord],
    reaction_id: str,
) -> tuple[StoichiometricSpecies, ...]:
    result: list[StoichiometricSpecies] = []
    for term in re.split(r"\\s+\\+\\s+", side.strip()):
        term = term.strip()
        if not term:
            raise ValueError(f"{reaction_id}: empty species in equation.")
        match = re.match(r"^(\d+)\s*(.+)$", term)
        coefficient = int(match.group(1)) if match else 1
        formula = match.group(2).strip() if match else term
        if coefficient <= 0:
            raise ValueError(f"{reaction_id}: coefficients must be positive.")
        try:
            parsed = parse_formula(formula, symbols)
        except FormulaParseError as error:
            raise ValueError(
                f"{reaction_id}: cannot parse {formula!r}: {error}"
            ) from error
        molar_mass = sum(
            elements[number].atomic_mass * count
            for number, count in parsed.composition.items()
        )
        species = ChemicalSpecies(
            formula=formula,
            composition=parsed.composition,
            charge=parsed.charge,
            molar_mass=molar_mass,
        )
        result.append(StoichiometricSpecies(species, coefficient))
    return tuple(result)


def _aggregate(
    participants: Sequence[StoichiometricSpecies],
) -> dict[int, int]:
    counts: dict[int, int] = defaultdict(int)
    for participant in participants:
        for number, atom_count in participant.species.composition.items():
            counts[number] += participant.coefficient * atom_count
    return dict(counts)


def _safety_warnings(conditions: str) -> tuple[str, ...]:
    text = conditions.casefold()
    warning_terms = ("explosive", "violently", "highly exothermic", "toxic", "corrosive")
    if any(term in text for term in warning_terms):
        return (
            "This catalog entry carries a safety warning. It is a reference model, "
            "not an experimental procedure.",
        )
    return ()
