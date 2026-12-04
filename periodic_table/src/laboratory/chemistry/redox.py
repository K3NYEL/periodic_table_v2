"""Oxidation-state-based redox accounting for explicitly annotated reactions."""
from __future__ import annotations

from dataclasses import dataclass

from laboratory.chemistry.models import ChemicalReaction


class RedoxValidationError(ValueError):
    """Oxidation-state metadata is incomplete or internally inconsistent."""


@dataclass(frozen=True)
class RedoxAnalysis:
    status: str
    electrons_lost: int | None
    electrons_gained: int | None
    balanced: bool | None
    oxidized_species: tuple[str, ...] = ()
    reduced_species: tuple[str, ...] = ()
    oxidizing_agents: tuple[str, ...] = ()
    reducing_agents: tuple[str, ...] = ()
    explanation: str = ""


def analyze_redox(reaction: ChemicalReaction) -> RedoxAnalysis:
    changes = reaction.oxidation_state_changes
    if not changes:
        return RedoxAnalysis(
            status="unknown",
            electrons_lost=None,
            electrons_gained=None,
            balanced=None,
            explanation="No species-specific oxidation-state data is registered.",
        )

    lost = 0
    gained = 0
    oxidized: list[str] = []
    reduced: list[str] = []

    for change in changes:
        reactant = next(
            (
                item for item in reaction.reactants
                if item.species.identity == change.reactant_species_identity
            ),
            None,
        )
        product = next(
            (
                item for item in reaction.products
                if item.species.identity == change.product_species_identity
            ),
            None,
        )
        if reactant is None or product is None:
            raise RedoxValidationError(
                f"{reaction.id}: oxidation-state annotation references an unknown species."
            )
        reactant_atoms = (
            reactant.coefficient
            * reactant.species.composition.get(change.atomic_number, 0)
        )
        product_atoms = (
            product.coefficient
            * product.species.composition.get(change.atomic_number, 0)
        )
        if reactant_atoms <= 0 or product_atoms != reactant_atoms:
            raise RedoxValidationError(
                f"{reaction.id}: oxidation-state annotation does not track a conserved "
                "set of atoms between the specified species."
            )

        delta = change.final_state - change.initial_state
        electron_count = abs(delta) * reactant_atoms
        if delta > 0:
            lost += electron_count
            oxidized.append(reactant.species.formula)
        else:
            gained += electron_count
            reduced.append(reactant.species.formula)

    return RedoxAnalysis(
        status="redox" if lost or gained else "unknown",
        electrons_lost=lost,
        electrons_gained=gained,
        balanced=lost == gained,
        oxidized_species=tuple(dict.fromkeys(oxidized)),
        reduced_species=tuple(dict.fromkeys(reduced)),
        oxidizing_agents=tuple(dict.fromkeys(reduced)),
        reducing_agents=tuple(dict.fromkeys(oxidized)),
        explanation=(
            "Electron accounting is based on annotated oxidation-state changes "
            "and balanced stoichiometric coefficients."
        ),
    )
