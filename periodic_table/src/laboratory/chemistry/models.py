"""Domain models for chemical elements, species, and reaction records."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Mapping


class ReactionType(str, Enum):
    SYNTHESIS = "synthesis"
    DECOMPOSITION = "decomposition"
    SINGLE_DISPLACEMENT = "single_displacement"
    DOUBLE_DISPLACEMENT = "double_displacement"
    COMBUSTION = "combustion"
    NEUTRALIZATION = "neutralization"
    PRECIPITATION = "precipitation"
    REDOX = "redox"
    ACID_BASE = "acid_base"
    COMPLEX_FORMATION = "complex_formation"
    OTHER = "other"


class ReactionSupport(str, Enum):
    DOCUMENTED = "documented"
    CONDITIONS_SATISFIED = "conditions_satisfied"
    CONDITIONS_UNKNOWN = "conditions_unknown"
    CONDITIONS_NOT_SATISFIED = "conditions_not_satisfied"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class ElementRecord:
    atomic_number: int
    symbol: str
    atomic_mass: float


@dataclass(frozen=True)
class ChemicalSpecies:
    """A chemical entity; distinct from the ElementRecord it contains."""

    formula: str
    composition: Mapping[int, int]
    charge: int = 0
    phase: str | None = None
    molar_mass: float | None = None
    identity: str = ""

    def __post_init__(self) -> None:
        if not self.formula or not self.composition:
            raise ValueError("A species requires a formula and composition.")
        if any(
            type(number) is not int or number <= 0
            or type(count) is not int or count <= 0
            for number, count in self.composition.items()
        ):
            raise ValueError("Species composition must contain positive atom counts.")
        if type(self.charge) is not int:
            raise ValueError("Species charge must be an integer.")
        if self.molar_mass is not None and self.molar_mass <= 0:
            raise ValueError("Species molar mass must be positive.")
        object.__setattr__(
            self, "composition",
            MappingProxyType(dict(sorted(self.composition.items()))),
        )
        if not self.identity:
            canonical_formula = self.formula.translate(
                str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
            )
            object.__setattr__(
                self,
                "identity",
                f"{canonical_formula}|charge={self.charge}|phase={self.phase or '?'}",
            )


@dataclass(frozen=True)
class StoichiometricSpecies:
    species: ChemicalSpecies
    coefficient: int

    def __post_init__(self) -> None:
        if type(self.coefficient) is not int or self.coefficient <= 0:
            raise ValueError("Stoichiometric coefficients must be positive integers.")


@dataclass(frozen=True)
class ReactionConditions:
    temperature_kelvin: float | None = None
    pressure_pascal: float | None = None
    catalyst: str | None = None
    solvent: str | None = None
    environment: str | None = None
    light_required: bool | None = None
    notes: str = ""


@dataclass(frozen=True)
class ChemicalReaction:
    id: str
    name: str
    reactants: tuple[StoichiometricSpecies, ...]
    products: tuple[StoichiometricSpecies, ...]
    reaction_type: ReactionType = ReactionType.OTHER
    reversible: bool = False
    conditions: ReactionConditions = field(default_factory=ReactionConditions)
    oxidation_state_changes: Mapping[int, tuple[int, int]] = field(default_factory=dict)
    provenance: str = ""
    safety_warnings: tuple[str, ...] = ()
    validation_status: str = "unvalidated"

    @property
    def equation(self) -> str:
        def render(items: tuple[StoichiometricSpecies, ...]) -> str:
            parts = []
            for item in items:
                coefficient = "" if item.coefficient == 1 else str(item.coefficient)
                parts.append(f"{coefficient}{item.species.formula}")
            return " + ".join(parts)

        arrow = " ⇌ " if self.reversible else " → "
        return f"{render(self.reactants)}{arrow}{render(self.products)}"

    def __post_init__(self) -> None:
        if not self.id or not self.name:
            raise ValueError("Reaction ID and name are required.")
        if not self.reactants or not self.products:
            raise ValueError("A reaction requires reactants and products.")
        object.__setattr__(
            self, "oxidation_state_changes",
            MappingProxyType(dict(self.oxidation_state_changes)),
        )


@dataclass(frozen=True)
class SpeciesAmount:
    species: ChemicalSpecies
    moles: float


@dataclass(frozen=True)
class SpeciesYield:
    species: ChemicalSpecies
    moles: float
    mass_grams: float | None


@dataclass(frozen=True)
class SpeciesSimulationResult:
    reaction: ChemicalReaction
    support: ReactionSupport
    reaction_extent_moles: float
    limiting_reactants: tuple[str, ...]
    products: tuple[SpeciesYield, ...]
    excess_reactants: Mapping[str, float]
    warnings: tuple[str, ...] = ()
