"""Domain models for chemical elements, species, and reaction records."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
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


class ScientificVerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    SOURCE_VERIFIED = "source_verified"
    EXPERIMENTALLY_VALIDATED = "experimentally_validated"


@dataclass(frozen=True)
class ElementRecord:
    atomic_number: int
    symbol: str
    atomic_mass: float

    def __post_init__(self) -> None:
        if type(self.atomic_number) is not int or self.atomic_number <= 0:
            raise ValueError("Element atomic numbers must be positive integers.")
        if (
            not isinstance(self.symbol, str)
            or not self.symbol
            or not self.symbol[0].isupper()
        ):
            raise ValueError("Element symbols must be valid chemical symbols.")
        if (
            not isinstance(self.atomic_mass, (int, float))
            or isinstance(self.atomic_mass, bool)
            or not isfinite(self.atomic_mass)
            or self.atomic_mass <= 0
        ):
            raise ValueError("Atomic masses must be positive finite values.")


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
        if not isinstance(self.formula, str) or not self.formula.strip() or not self.composition:
            raise ValueError("A species requires a formula and composition.")
        if self.phase is not None:
            if not isinstance(self.phase, str):
                raise ValueError("Species phase must be text when provided.")
            phase_aliases = {
                "s": "solid",
                "solid": "solid",
                "l": "liquid",
                "liquid": "liquid",
                "g": "gas",
                "gas": "gas",
                "aq": "aqueous",
                "aqueous": "aqueous",
            }
            normalized_phase = self.phase.strip().casefold()
            if normalized_phase not in phase_aliases:
                raise ValueError("Species phase must be solid, liquid, gas, or aqueous.")
            object.__setattr__(self, "phase", phase_aliases[normalized_phase])
        if self.identity and not isinstance(self.identity, str):
            raise ValueError("Species identity must be text.")
        if any(
            type(number) is not int or number <= 0
            or type(count) is not int or count <= 0
            for number, count in self.composition.items()
        ):
            raise ValueError("Species composition must contain positive atom counts.")
        if type(self.charge) is not int:
            raise ValueError("Species charge must be an integer.")
        if self.molar_mass is not None and (
            not isinstance(self.molar_mass, (int, float))
            or isinstance(self.molar_mass, bool)
            or not isfinite(self.molar_mass)
            or self.molar_mass <= 0
        ):
            raise ValueError("Species molar mass must be positive and finite.")
        object.__setattr__(
            self, "composition",
            MappingProxyType(dict(sorted(self.composition.items()))),
        )
        if not self.identity:
            canonical_composition = ",".join(
                f"{number}:{count}" for number, count in sorted(self.composition.items())
            )
            object.__setattr__(
                self,
                "identity",
                f"{canonical_composition}|charge={self.charge}|phase={self.phase or '?'}",
            )


@dataclass(frozen=True)
class StoichiometricSpecies:
    species: ChemicalSpecies
    coefficient: int

    def __post_init__(self) -> None:
        if type(self.coefficient) is not int or self.coefficient <= 0:
            raise ValueError("Stoichiometric coefficients must be positive integers.")


@dataclass(frozen=True)
class OxidationStateChange:
    atomic_number: int
    reactant_species_identity: str
    product_species_identity: str
    initial_state: int
    final_state: int

    def __post_init__(self) -> None:
        if type(self.atomic_number) is not int or self.atomic_number <= 0:
            raise ValueError("Oxidation-state changes require a valid atomic number.")
        if not self.reactant_species_identity or not self.product_species_identity:
            raise ValueError("Oxidation-state changes require participant species.")
        if type(self.initial_state) is not int or type(self.final_state) is not int:
            raise ValueError("Oxidation states must be integers.")
        if self.initial_state == self.final_state:
            raise ValueError("An oxidation-state change must change the state.")


@dataclass(frozen=True)
class ReactionConditions:
    temperature_kelvin: float | None = None
    temperature_min_kelvin: float | None = None
    temperature_max_kelvin: float | None = None
    pressure_pascal: float | None = None
    pressure_min_pascal: float | None = None
    pressure_max_pascal: float | None = None
    catalyst: str | None = None
    solvent: str | None = None
    environment: str | None = None
    light_required: bool | None = None
    notes: str = ""

    def __post_init__(self) -> None:
        for label, value in (
            ("Catalyst", self.catalyst),
            ("Solvent", self.solvent),
            ("Environment", self.environment),
        ):
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{label} must be text when provided.")
        if self.light_required is not None and type(self.light_required) is not bool:
            raise ValueError("Light requirement must be boolean when provided.")
        if not isinstance(self.notes, str):
            raise ValueError("Reaction condition notes must be text.")

        numeric_values = (
            self.temperature_kelvin,
            self.temperature_min_kelvin,
            self.temperature_max_kelvin,
            self.pressure_pascal,
            self.pressure_min_pascal,
            self.pressure_max_pascal,
        )
        if any(
            value is not None
            and (not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value) or value <= 0)
            for value in numeric_values
        ):
            raise ValueError("Reaction temperature and pressure values must be positive and finite.")
        if (
            self.temperature_min_kelvin is not None
            and self.temperature_max_kelvin is not None
            and self.temperature_min_kelvin > self.temperature_max_kelvin
        ):
            raise ValueError("Minimum temperature cannot exceed maximum temperature.")
        if (
            self.pressure_min_pascal is not None
            and self.pressure_max_pascal is not None
            and self.pressure_min_pascal > self.pressure_max_pascal
        ):
            raise ValueError("Minimum pressure cannot exceed maximum pressure.")
        for label, exact, minimum, maximum in (
            (
                "temperature",
                self.temperature_kelvin,
                self.temperature_min_kelvin,
                self.temperature_max_kelvin,
            ),
            (
                "pressure",
                self.pressure_pascal,
                self.pressure_min_pascal,
                self.pressure_max_pascal,
            ),
        ):
            if exact is not None and (
                (minimum is not None and exact < minimum)
                or (maximum is not None and exact > maximum)
            ):
                raise ValueError(
                    f"Exact {label} must be within its configured range."
                )


@dataclass(frozen=True)
class ChemicalReaction:
    id: str
    name: str
    reactants: tuple[StoichiometricSpecies, ...]
    products: tuple[StoichiometricSpecies, ...]
    reaction_type: ReactionType = ReactionType.OTHER
    reversible: bool = False
    conditions: ReactionConditions = field(default_factory=ReactionConditions)
    oxidation_state_changes: tuple[OxidationStateChange, ...] = ()
    provenance: str = ""
    references: tuple[str, ...] = ()
    scientific_verification_status: ScientificVerificationStatus = (
        ScientificVerificationStatus.UNVERIFIED
    )
    safety_warnings: tuple[str, ...] = ()
    validation_status: str = "unvalidated"

    @property
    def equation(self) -> str:
        def render(items: tuple[StoichiometricSpecies, ...]) -> str:
            parts = []
            for item in items:
                coefficient = "" if item.coefficient == 1 else str(item.coefficient)
                phase_suffix = {
                    "solid": "(s)",
                    "liquid": "(l)",
                    "gas": "(g)",
                    "aqueous": "(aq)",
                }.get(item.species.phase, "")
                parts.append(f"{coefficient}{item.species.formula}{phase_suffix}")
            return " + ".join(parts)

        arrow = " ⇌ " if self.reversible else " → "
        return f"{render(self.reactants)}{arrow}{render(self.products)}"

    def __post_init__(self) -> None:
        if (
            not isinstance(self.id, str) or not self.id.strip()
            or not isinstance(self.name, str) or not self.name.strip()
        ):
            raise ValueError("Reaction ID and name must be non-empty strings.")
        if type(self.reversible) is not bool:
            raise ValueError("Reaction reversibility must be boolean.")
        if not self.reactants or not self.products:
            raise ValueError("A reaction requires reactants and products.")
        if not isinstance(self.reaction_type, ReactionType):
            raise ValueError("Reaction type must be a ReactionType value.")
        if not isinstance(self.conditions, ReactionConditions):
            raise ValueError("Reaction conditions must use ReactionConditions.")
        if not isinstance(
            self.scientific_verification_status, ScientificVerificationStatus
        ):
            raise ValueError("Scientific verification status must use its enum.")
        object.__setattr__(self, "reactants", tuple(self.reactants))
        object.__setattr__(self, "products", tuple(self.products))
        if any(not isinstance(item, StoichiometricSpecies) for item in (*self.reactants, *self.products)):
            raise ValueError("Reaction participants must be stoichiometric species.")
        object.__setattr__(self, "references", tuple(self.references))
        object.__setattr__(self, "safety_warnings", tuple(self.safety_warnings))
        object.__setattr__(self, "oxidation_state_changes", tuple(self.oxidation_state_changes))
        if not isinstance(self.provenance, str):
            raise ValueError("Reaction provenance must be text.")
        if any(not isinstance(reference, str) or not reference.strip() for reference in self.references):
            raise ValueError("Scientific references must be non-empty strings.")
        if any(not isinstance(warning, str) or not warning.strip() for warning in self.safety_warnings):
            raise ValueError("Safety warnings must be non-empty strings.")
        if any(
            not isinstance(change, OxidationStateChange)
            for change in self.oxidation_state_changes
        ):
            raise ValueError("Oxidation-state metadata must use OxidationStateChange records.")


def _validate_non_negative_finite(value: object, label: str) -> None:
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{label} must be a non-negative finite number.")


@dataclass(frozen=True)
class SpeciesAmount:
    """A positive amount of a concrete chemical species, expressed in moles."""

    species: ChemicalSpecies
    moles: float

    def __post_init__(self) -> None:
        if not isinstance(self.species, ChemicalSpecies):
            raise TypeError("Species amount requires a ChemicalSpecies.")
        if (
            not isinstance(self.moles, (int, float))
            or isinstance(self.moles, bool)
            or not isfinite(self.moles)
            or self.moles <= 0
        ):
            raise ValueError("Species amounts must be positive finite mole values.")


@dataclass(frozen=True)
class SpeciesYield:
    """A theoretical product amount; zero is valid when conditions prevent reaction."""

    species: ChemicalSpecies
    moles: float
    mass_grams: float | None

    def __post_init__(self) -> None:
        if not isinstance(self.species, ChemicalSpecies):
            raise TypeError("Species yield requires a ChemicalSpecies.")
        _validate_non_negative_finite(self.moles, "Product moles")
        if self.mass_grams is not None:
            _validate_non_negative_finite(self.mass_grams, "Product mass")


@dataclass(frozen=True)
class SpeciesSimulationResult:
    """Immutable stoichiometric result. Zero extent is valid when conditions fail."""

    reaction: ChemicalReaction
    support: ReactionSupport
    reaction_extent_moles: float
    limiting_reactants: tuple[str, ...]
    products: tuple[SpeciesYield, ...]
    excess_reactants: Mapping[str, float]
    input_mass_grams: float | None = None
    output_mass_grams: float | None = None
    mass_balance_error_grams: float | None = None
    mass_balance_valid: bool | None = None
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.reaction, ChemicalReaction):
            raise TypeError("Simulation result requires a ChemicalReaction.")
        if not isinstance(self.support, ReactionSupport):
            raise TypeError("Simulation support must use ReactionSupport.")
        _validate_non_negative_finite(
            self.reaction_extent_moles, "Reaction extent"
        )

        limiting = tuple(self.limiting_reactants)
        products = tuple(self.products)
        warnings = tuple(self.warnings)
        if any(not isinstance(item, str) or not item for item in limiting):
            raise ValueError("Limiting reactant identities must be non-empty strings.")
        if any(not isinstance(item, SpeciesYield) for item in products):
            raise TypeError("Products must contain SpeciesYield records.")
        if any(not isinstance(item, str) or not item for item in warnings):
            raise ValueError("Simulation warnings must be non-empty strings.")

        excess: dict[str, float] = {}
        for identity, amount in self.excess_reactants.items():
            if not isinstance(identity, str) or not identity:
                raise ValueError("Excess reactant identities must be non-empty strings.")
            _validate_non_negative_finite(amount, "Excess reactant amount")
            excess[identity] = float(amount)

        for label, value in (
            ("Input mass", self.input_mass_grams),
            ("Output mass", self.output_mass_grams),
        ):
            if value is not None:
                _validate_non_negative_finite(value, label)
        if self.mass_balance_error_grams is not None and (
            not isinstance(self.mass_balance_error_grams, (int, float))
            or isinstance(self.mass_balance_error_grams, bool)
            or not isfinite(self.mass_balance_error_grams)
        ):
            raise ValueError("Mass-balance error must be a finite number.")
        if self.mass_balance_valid is not None and type(self.mass_balance_valid) is not bool:
            raise TypeError("Mass-balance validity must be boolean or None.")

        object.__setattr__(self, "limiting_reactants", limiting)
        object.__setattr__(self, "products", products)
        object.__setattr__(self, "excess_reactants", MappingProxyType(excess))
        object.__setattr__(self, "warnings", warnings)
