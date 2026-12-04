from dataclasses import dataclass
from enum import Enum


class Category(str, Enum):
    NOT_METAL = "Not metal"
    NOBLE_GAS = "Noble Gas"
    ALKALINE = "Alkaline"
    ALKALINE_EARTH = "Alkaline earth"
    METALLOID = "Metalloid"
    HALOGEN = "Halogen"
    POST_TRANSITION = "Post-Transition"
    TRANSITION = "Transition"
    LANTHANIDE = "Lanthanide"
    ACTINIDE = "Actinide"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            return next(
                (category for category in cls if category.value.casefold() == value.casefold()),
                None,
            )
        return None


class Phase(str, Enum):
    SOLID = "Solid"
    LIQUID = "Liquid"
    GAS = "Gas"


@dataclass(frozen=True)
class Element:
    number: int
    symbol: str
    name: str
    weight: float
    category: Category
    phase: Phase
    electronegativity: float | None
    melting_point: float | None
    group: int = 0
    period: int = 0
    block: str = ""
    boiling_point: float | None = None
    density: float | None = None
    density_unit: str = ""
    electron_configuration: str = ""
    sublimation_point: float | None = None

    @property
    def atomic_mass(self) -> float:
        return self.weight