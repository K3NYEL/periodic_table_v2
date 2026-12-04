"""Compatibility migration from the original 15-reaction catalog."""
from __future__ import annotations

from collections import defaultdict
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
    """Convert legacy equations and verify them against legacy atom counts.

    No legacy reaction is dropped. Any inconsistency aborts migration with
    the offending reaction ID so the source record can be corrected explicitly.
    """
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

        old_reactant_counts = dict(legacy.reactant_atom_counts)
        parsed_reactant_counts = _aggregate(reactants)
        if parsed_reactant_counts != old_reactant_counts:
            raise ValueError(
                f"{legacy.id}: equation reactants do not match the legacy "
                f"atom counts ({parsed_reactant_counts} != {old_reactant_counts})."
            )

        old_product_counts: dict[int, int] = defaultdict(int)
        for product in legacy.products:
            for number, count in product.atom_counts.items():
                old_product_counts[number] += product.coefficient * count
        parsed_product_counts = _aggregate(products)
        if parsed_product_counts != dict(old_product_counts):
            raise ValueError(
                f"{legacy.id}: equation products do not match the legacy "
                "product definitions."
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
                    "source equation and atom counts cross-validated."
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
    for term in side.split("+"):
        term = term.strip()
        if not term:
            raise ValueError(f"{reaction_id}: empty species in equation.")
        coefficient = 1
        pieces = term.split(maxsplit=1)
        if len(pieces) == 2 and pieces[0].isdigit():
            coefficient = int(pieces[0])
            formula = pieces[1]
        else:
            formula = term
        try:
            parsed = parse_formula(formula, symbols)
        except FormulaParseError as error:
            raise ValueError(f"{reaction_id}: cannot parse {formula!r}: {error}") from error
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
