"""Species-aware chemical reaction engine."""
from laboratory.chemistry.engine import ChemicalReactionEngine, UnsupportedReactionError
from laboratory.chemistry.formula import FormulaParseError, ParsedFormula, parse_formula
from laboratory.chemistry.migration import migrate_legacy_catalog
from laboratory.chemistry.models import (
    ChemicalReaction,
    ChemicalSpecies,
    ElementRecord,
    ReactionConditions,
    ReactionSupport,
    ReactionType,
    SpeciesAmount,
    SpeciesSimulationResult,
    SpeciesYield,
    StoichiometricSpecies,
)
from laboratory.chemistry.validator import (
    ReactionValidationError,
    validate_catalog,
    validate_reaction,
)

__all__ = [
    "ChemicalReaction",
    "ChemicalReactionEngine",
    "ChemicalSpecies",
    "ElementRecord",
    "FormulaParseError",
    "ParsedFormula",
    "ReactionConditions",
    "ReactionSupport",
    "ReactionType",
    "ReactionValidationError",
    "SpeciesAmount",
    "SpeciesSimulationResult",
    "SpeciesYield",
    "StoichiometricSpecies",
    "UnsupportedReactionError",
    "migrate_legacy_catalog",
    "parse_formula",
    "validate_catalog",
    "validate_reaction",
]
