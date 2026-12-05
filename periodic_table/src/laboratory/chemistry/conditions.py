"""Explicit reaction-condition assessment; missing data remains unknown."""
from __future__ import annotations

from dataclasses import dataclass
from math import isclose, isfinite

from laboratory.chemistry.models import ChemicalReaction, ReactionSupport


@dataclass(frozen=True)
class ReactionConditionObservation:
    temperature_kelvin: float | None = None
    pressure_pascal: float | None = None
    catalyst: str | None = None
    solvent: str | None = None
    environment: str | None = None
    light_present: bool | None = None

    def __post_init__(self) -> None:
        for label, value in (
            ("Catalyst", self.catalyst),
            ("Solvent", self.solvent),
            ("Environment", self.environment),
        ):
            if value is not None and not isinstance(value, str):
                raise ValueError(f"Observed {label.lower()} must be text.")
        for value in (self.temperature_kelvin, self.pressure_pascal):
            if value is not None and (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not isfinite(value)
                or value <= 0
            ):
                raise ValueError("Observed temperature and pressure must be positive and finite.")
        if self.light_present is not None and type(self.light_present) is not bool:
            raise ValueError("Observed light presence must be boolean.")


@dataclass(frozen=True)
class ConditionAssessment:
    status: ReactionSupport
    reasons: tuple[str, ...]


def assess_conditions(
    reaction: ChemicalReaction,
    observed: ReactionConditionObservation,
) -> ConditionAssessment:
    required = reaction.conditions
    checks = (
        ("catalyst", required.catalyst, observed.catalyst),
        ("solvent", required.solvent, observed.solvent),
        ("environment", required.environment, observed.environment),
        ("light", required.light_required, observed.light_present),
    )
    has_requirements = any(value is not None for _, value, _ in checks) or any(
        value is not None
        for value in (
            required.temperature_kelvin,
            required.temperature_min_kelvin,
            required.temperature_max_kelvin,
            required.pressure_pascal,
            required.pressure_min_pascal,
            required.pressure_max_pascal,
        )
    )
    if not has_requirements:
        return ConditionAssessment(
            ReactionSupport.CONDITIONS_UNKNOWN,
            ("No structured reaction-condition requirements are registered.",),
        )

    missing: list[str] = []
    failures: list[str] = []
    for label, expected, actual in checks:
        if expected is None:
            continue
        if actual is None:
            missing.append(label)
        elif isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            if not isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-9):
                failures.append(f"{label} does not match the registered requirement")
        elif actual != expected:
            failures.append(f"{label} does not match the registered requirement")

    numeric_checks = (
        (
            "temperature",
            observed.temperature_kelvin,
            required.temperature_min_kelvin,
            required.temperature_max_kelvin,
            required.temperature_kelvin,
        ),
        (
            "pressure",
            observed.pressure_pascal,
            required.pressure_min_pascal,
            required.pressure_max_pascal,
            required.pressure_pascal,
        ),
    )
    for label, actual, minimum, maximum, exact in numeric_checks:
        if minimum is None and maximum is None and exact is None:
            continue
        if actual is None:
            missing.append(label)
            continue
        if exact is not None and not isclose(actual, exact, rel_tol=1e-6, abs_tol=1e-9):
            failures.append(f"{label} does not match the registered value")
        if minimum is not None and actual < minimum:
            failures.append(f"{label} is below the registered minimum")
        if maximum is not None and actual > maximum:
            failures.append(f"{label} is above the registered maximum")

    if failures:
        return ConditionAssessment(ReactionSupport.CONDITIONS_NOT_SATISFIED, tuple(failures))
    if missing:
        return ConditionAssessment(
            ReactionSupport.CONDITIONS_UNKNOWN,
            tuple(f"Missing observed {item}" for item in missing),
        )
    return ConditionAssessment(
        ReactionSupport.CONDITIONS_SATISFIED,
        ("All registered reaction conditions are satisfied.",),
    )
