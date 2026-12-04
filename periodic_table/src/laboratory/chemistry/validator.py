"""Scientific consistency checks for catalog reaction models."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import Iterable

from laboratory.chemistry.models import ChemicalReaction
from laboratory.chemistry.redox import RedoxValidationError, analyze_redox


class ReactionValidationError(ValueError):
    """Raised when a reaction violates conservation or model invariants."""


def validate_reaction(reaction: ChemicalReaction) -> ChemicalReaction:
    if not reaction.id or not reaction.name:
        raise ReactionValidationError("Reaction ID and name are required.")
    if not reaction.provenance.strip() and not reaction.references:
        raise ReactionValidationError(
            f"{reaction.id}: scientific provenance or references are required."
        )
    if (
        reaction.scientific_verification_status.value != "unverified"
        and not reaction.references
    ):
        raise ReactionValidationError(
            f"{reaction.id}: verified status requires scientific references."
        )
    if not reaction.reactants or not reaction.products:
        raise ReactionValidationError("Reactants and products are required.")
    for label, participants in (
        ("reactants", reaction.reactants),
        ("products", reaction.products),
    ):
        identities = [item.species.identity for item in participants]
        if len(identities) != len(set(identities)):
            raise ReactionValidationError(
                f"{reaction.id}: duplicate species in {label}; combine their coefficients."
            )

    reactant_atoms = _atom_totals(reaction.reactants)
    product_atoms = _atom_totals(reaction.products)
    if reactant_atoms != product_atoms:
        raise ReactionValidationError(
            f"{reaction.id}: atom conservation failed; "
            f"reactants={reactant_atoms}, products={product_atoms}."
        )

    reactant_charge = sum(
        item.coefficient * item.species.charge for item in reaction.reactants
    )
    product_charge = sum(
        item.coefficient * item.species.charge for item in reaction.products
    )
    if reactant_charge != product_charge:
        raise ReactionValidationError(
            f"{reaction.id}: charge conservation failed "
            f"({reactant_charge} != {product_charge})."
        )

    if reaction.oxidation_state_changes:
        try:
            redox = analyze_redox(reaction)
        except RedoxValidationError as error:
            raise ReactionValidationError(str(error)) from error
        if redox.balanced is not True:
            raise ReactionValidationError(
                f"{reaction.id}: oxidation-state electron accounting is not balanced."
            )

    return replace(reaction, validation_status="validated")


def validate_catalog(
    reactions: Iterable[ChemicalReaction],
) -> tuple[ChemicalReaction, ...]:
    validated: list[ChemicalReaction] = []
    seen: set[str] = set()
    for reaction in reactions:
        if reaction.id in seen:
            raise ReactionValidationError(f"Duplicate reaction ID: {reaction.id}.")
        seen.add(reaction.id)
        validated.append(validate_reaction(reaction))
    return tuple(validated)


def _atom_totals(participants) -> dict[int, int]:
    totals: dict[int, int] = defaultdict(int)
    for item in participants:
        for number, count in item.species.composition.items():
            totals[number] += item.coefficient * count
    return dict(totals)
