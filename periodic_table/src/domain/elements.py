"""Canonical periodic-table records and validated supplemental properties."""

from collections.abc import Mapping
from dataclasses import dataclass
import json
from pathlib import Path
import re
from types import MappingProxyType

_ELEMENTS = (
    ("H", "Hydrogen", "1.008"),
    ("He", "Helium", "4.0026"),
    ("Li", "Lithium", "6.94"),
    ("Be", "Beryllium", "9.0122"),
    ("B", "Boron", "10.81"),
    ("C", "Carbon", "12.011"),
    ("N", "Nitrogen", "14.007"),
    ("O", "Oxygen", "15.999"),
    ("F", "Fluorine", "18.998"),
    ("Ne", "Neon", "20.180"),
    ("Na", "Sodium", "22.990"),
    ("Mg", "Magnesium", "24.305"),
    ("Al", "Aluminium", "26.982"),
    ("Si", "Silicon", "28.085"),
    ("P", "Phosphorus", "30.974"),
    ("S", "Sulfur", "32.06"),
    ("Cl", "Chlorine", "35.45"),
    ("Ar", "Argon", "39.948"),
    ("K", "Potassium", "39.098"),
    ("Ca", "Calcium", "40.078"),
    ("Sc", "Scandium", "44.956"),
    ("Ti", "Titanium", "47.867"),
    ("V", "Vanadium", "50.942"),
    ("Cr", "Chromium", "51.996"),
    ("Mn", "Manganese", "54.938"),
    ("Fe", "Iron", "55.845"),
    ("Co", "Cobalt", "58.933"),
    ("Ni", "Nickel", "58.693"),
    ("Cu", "Copper", "63.546"),
    ("Zn", "Zinc", "65.38"),
    ("Ga", "Gallium", "69.723"),
    ("Ge", "Germanium", "72.630"),
    ("As", "Arsenic", "74.922"),
    ("Se", "Selenium", "78.971"),
    ("Br", "Bromine", "79.904"),
    ("Kr", "Krypton", "83.798"),
    ("Rb", "Rubidium", "85.468"),
    ("Sr", "Strontium", "87.62"),
    ("Y", "Yttrium", "88.906"),
    ("Zr", "Zirconium", "91.224"),
    ("Nb", "Niobium", "92.906"),
    ("Mo", "Molybdenum", "95.95"),
    ("Tc", "Technetium", "(98)"),
    ("Ru", "Ruthenium", "101.07"),
    ("Rh", "Rhodium", "102.91"),
    ("Pd", "Palladium", "106.42"),
    ("Ag", "Silver", "107.87"),
    ("Cd", "Cadmium", "112.41"),
    ("In", "Indium", "114.82"),
    ("Sn", "Tin", "118.71"),
    ("Sb", "Antimony", "121.76"),
    ("Te", "Tellurium", "127.60"),
    ("I", "Iodine", "126.90"),
    ("Xe", "Xenon", "131.29"),
    ("Cs", "Caesium", "132.91"),
    ("Ba", "Barium", "137.33"),
    ("La", "Lanthanum", "138.91"),
    ("Ce", "Cerium", "140.12"),
    ("Pr", "Praseodymium", "140.91"),
    ("Nd", "Neodymium", "144.24"),
    ("Pm", "Promethium", "(145)"),
    ("Sm", "Samarium", "150.36"),
    ("Eu", "Europium", "151.96"),
    ("Gd", "Gadolinium", "157.25"),
    ("Tb", "Terbium", "158.93"),
    ("Dy", "Dysprosium", "162.50"),
    ("Ho", "Holmium", "164.93"),
    ("Er", "Erbium", "167.26"),
    ("Tm", "Thulium", "168.93"),
    ("Yb", "Ytterbium", "173.05"),
    ("Lu", "Lutetium", "174.97"),
    ("Hf", "Hafnium", "178.49"),
    ("Ta", "Tantalum", "180.95"),
    ("W", "Tungsten", "183.84"),
    ("Re", "Rhenium", "186.21"),
    ("Os", "Osmium", "190.23"),
    ("Ir", "Iridium", "192.22"),
    ("Pt", "Platinum", "195.08"),
    ("Au", "Gold", "196.97"),
    ("Hg", "Mercury", "200.59"),
    ("Tl", "Thallium", "204.38"),
    ("Pb", "Lead", "207.2"),
    ("Bi", "Bismuth", "208.98"),
    ("Po", "Polonium", "(209)"),
    ("At", "Astatine", "(210)"),
    ("Rn", "Radon", "(222)"),
    ("Fr", "Francium", "(223)"),
    ("Ra", "Radium", "(226)"),
    ("Ac", "Actinium", "(227)"),
    ("Th", "Thorium", "232.04"),
    ("Pa", "Protactinium", "231.04"),
    ("U", "Uranium", "238.03"),
    ("Np", "Neptunium", "(237)"),
    ("Pu", "Plutonium", "(244)"),
    ("Am", "Americium", "(243)"),
    ("Cm", "Curium", "(247)"),
    ("Bk", "Berkelium", "(247)"),
    ("Cf", "Californium", "(251)"),
    ("Es", "Einsteinium", "(252)"),
    ("Fm", "Fermium", "(257)"),
    ("Md", "Mendelevium", "(258)"),
    ("No", "Nobelium", "(259)"),
    ("Lr", "Lawrencium", "(266)"),
    ("Rf", "Rutherfordium", "(267)"),
    ("Db", "Dubnium", "(268)"),
    ("Sg", "Seaborgium", "(269)"),
    ("Bh", "Bohrium", "(270)"),
    ("Hs", "Hassium", "(277)"),
    ("Mt", "Meitnerium", "(278)"),
    ("Ds", "Darmstadtium", "(281)"),
    ("Rg", "Roentgenium", "(282)"),
    ("Cn", "Copernicium", "(285)"),
    ("Nh", "Nihonium", "(286)"),
    ("Fl", "Flerovium", "(289)"),
    ("Mc", "Moscovium", "(290)"),
    ("Lv", "Livermorium", "(293)"),
    ("Ts", "Tennessine", "(294)"),
    ("Og", "Oganesson", "(294)"),
)

_PERIOD_LAYOUT = (
    {1: 1, 18: 2},
    {1: 3, 2: 4, 13: 5, 14: 6, 15: 7, 16: 8, 17: 9, 18: 10},
    {1: 11, 2: 12, 13: 13, 14: 14, 15: 15, 16: 16, 17: 17, 18: 18},
    {
        1: 19, 2: 20, 3: 21, 4: 22, 5: 23, 6: 24, 7: 25, 8: 26, 9: 27,
        10: 28, 11: 29, 12: 30, 13: 31, 14: 32, 15: 33, 16: 34, 17: 35,
        18: 36,
    },
    {
        1: 37, 2: 38, 3: 39, 4: 40, 5: 41, 6: 42, 7: 43, 8: 44, 9: 45,
        10: 46, 11: 47, 12: 48, 13: 49, 14: 50, 15: 51, 16: 52, 17: 53,
        18: 54,
    },
    {
        1: 55, 2: 56, 3: -1, 4: 72, 5: 73, 6: 74, 7: 75, 8: 76, 9: 77,
        10: 78, 11: 79, 12: 80, 13: 81, 14: 82, 15: 83, 16: 84, 17: 85,
        18: 86,
    },
    {
        1: 87, 2: 88, 3: -2, 4: 104, 5: 105, 6: 106, 7: 107, 8: 108, 9: 109,
        10: 110, 11: 111, 12: 112, 13: 113, 14: 114, 15: 115, 16: 116,
        17: 117, 18: 118,
    },
    {group: number for group, number in zip(range(3, 18), range(57, 72))},
    {group: number for group, number in zip(range(3, 18), range(89, 104))},
)

_PERIOD_BY_ROW = {
        1: 1,
        2: 2,
        3: 3,
        4: 4,
        5: 5,
        6: 6,
        7: 7,
        8: 6,
        9: 7,
}

_ALKALI_METALS = {3, 11, 19, 37, 55, 87}
_ALKALINE_EARTH_METALS = {4, 12, 20, 38, 56, 88}
_METALLOIDS = {5, 14, 32, 33, 51, 52, 84}
_POST_TRANSITION_METALS = {13, 31, 49, 50, 81, 82, 83, 113, 114, 115, 116}
_GASEOUS_ELEMENTS = {1, 2, 7, 8, 9, 10, 17, 18, 36, 54, 86}
_LIQUID_ELEMENTS = {35, 80}


@dataclass(frozen=True)
class ElementInfo:
    number: int
    symbol: str
    name: str
    weight: str
    group: int | None
    period: int
    block: str
    category: str
    phase: str
    properties: Mapping[str, object]


def _load_element_properties() -> dict[int, dict[str, object]]:
    """Load supplemental element data; malformed or unreadable files are errors."""
    path = Path(__file__).with_name("element_properties.json")
    try:
        raw_payload = path.read_text(encoding="utf-8")
        payload = json.loads(raw_payload)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Unable to load element properties from {path}: {error}"
        ) from error

    if not isinstance(payload, dict) or not isinstance(payload.get("elements"), list):
        raise ValueError(
            f"Element properties file {path} must contain an 'elements' list."
        )

    properties: dict[int, dict[str, object]] = {}
    for index, element in enumerate(payload["elements"]):
        if not isinstance(element, dict):
            raise ValueError(
                f"Element properties entry {index} in {path} must be an object."
            )
        number = element.get("number")
        if type(number) is not int or not 1 <= number <= 118:
            raise ValueError(
                f"Element properties entry {index} has an invalid atomic number."
            )
        if number in properties:
            raise ValueError(
                f"Duplicate properties entry for atomic number {number} in {path}."
            )
        properties[number] = element
    return properties


def _freeze_property(value: object) -> object:
    """Recursively make JSON-derived property values immutable."""
    if isinstance(value, dict):
        return MappingProxyType(
            {key: _freeze_property(item) for key, item in value.items()}
        )
    if isinstance(value, list):
        return tuple(_freeze_property(item) for item in value)
    return value


def _validate_elements(elements: dict[int, ElementInfo]) -> None:
    if len(_ELEMENTS) != 118 or len(elements) != 118:
        raise ValueError(
            f"Expected 118 element definitions, got {len(_ELEMENTS)} source "
            f"records and {len(elements)} built records."
        )
    if set(elements) != set(range(1, 119)):
        raise ValueError("Element atomic numbers must be exactly 1 through 118.")

    symbols: set[str] = set()
    names: set[str] = set()
    expected_periods: dict[int, int] = {}
    expected_groups: dict[int, int] = {}
    for row_index, positions in enumerate(_PERIOD_LAYOUT, start=1):
        for group, atomic_number in positions.items():
            if atomic_number > 0:
                expected_periods[atomic_number] = _PERIOD_BY_ROW[row_index]
                expected_groups[atomic_number] = group

    symbol_pattern = re.compile(r"^[A-Z][a-z]?$")
    weight_pattern = re.compile(r"^(?:\d+(?:\.\d+)?|\(\d+\))$")

    for number, element in elements.items():
        if type(element.number) is not int or element.number != number:
            raise ValueError(
                f"Element dictionary key {number} does not match its record."
            )
        if not isinstance(element.symbol, str) or not symbol_pattern.fullmatch(element.symbol):
            raise ValueError(f"Element {number} has invalid symbol {element.symbol!r}.")
        if element.symbol in symbols:
            raise ValueError(f"Duplicate element symbol: {element.symbol}.")
        symbols.add(element.symbol)

        if not isinstance(element.name, str) or not element.name.strip():
            raise ValueError(f"Element {number} has an invalid name.")
        normalized_name = element.name.casefold()
        if normalized_name in names:
            raise ValueError(f"Element {number} has a duplicate name.")
        names.add(normalized_name)

        if not isinstance(element.weight, str) or not weight_pattern.fullmatch(element.weight):
            raise ValueError(f"Element {number} has invalid atomic weight data.")
        if type(element.period) is not int or element.period != expected_periods[number]:
            raise ValueError(f"Element {number} has an invalid period.")
        expected_group = None if _is_f_block(number) else expected_groups[number]
        if element.group is not None and type(element.group) is not int:
            raise ValueError(f"Element {number} has an invalid group.")
        if element.group != expected_group:
            raise ValueError(f"Element {number} has an invalid group.")
        if element.block != _block_for(number, expected_groups[number]):
            raise ValueError(f"Element {number} has an invalid block.")
        if element.category != _category_for(number, expected_groups[number]):
            raise ValueError(f"Element {number} has an invalid category.")
        if element.phase != _phase_for(number):
            raise ValueError(f"Element {number} has an invalid phase.")
        if not isinstance(element.properties, Mapping):
            raise ValueError(f"Element {number} properties must be a mapping.")

        source_symbol, source_name, source_weight = _ELEMENTS[number - 1]
        if (element.symbol, element.name, element.weight) != (
            source_symbol, source_name, source_weight
        ):
            raise ValueError(
                f"Element {number} does not match its canonical source record."
            )

_ELEMENT_PROPERTIES = _load_element_properties()


def _category_for(number: int, group: int) -> str:
    if 57 <= number <= 71:
        return "Lanthanoid"
    if 89 <= number <= 103:
        return "Actinoid"
    if number in _ALKALI_METALS:
        return "Alkali metal"
    if number in _ALKALINE_EARTH_METALS:
        return "Alkaline earth metal"
    if group == 18:
        return "Noble gas"
    if group == 17:
        return "Halogen"
    if group in range(3, 13):
        return "Transition metal"
    if number in _METALLOIDS:
        return "Metalloid"
    if number in _POST_TRANSITION_METALS:
        return "Post-transition metal"
    return "Nonmetal"

def _is_f_block(number: int) -> bool:
    return 57 <= number <= 71 or 89 <= number <= 103


def _block_for(number: int, group: int) -> str:
    if _is_f_block(number):
        return "f"
    if group <= 2 or number in {1, 2}:
        return "s"
    if group <= 12:
        return "d"
    return "p"


def _phase_for(number: int) -> str:
    if number > 103:
        return "Unknown"
    if number in _GASEOUS_ELEMENTS:
        return "Gas"
    if number in _LIQUID_ELEMENTS:
        return "Liquid"
    return "Solid"


def _build_element_info() -> dict[int, ElementInfo]:
    elements: dict[int, ElementInfo] = {}

    for row_index, positions in enumerate(_PERIOD_LAYOUT, start=1):
        period = _PERIOD_BY_ROW[row_index]

        for group, number in positions.items():
            if number is None or number < 1:
                continue

            symbol, name, weight = _ELEMENTS[number - 1]
            is_f_block = _is_f_block(number)

            elements[number] = ElementInfo(
                number=number,
                symbol=symbol,
                name=name,
                weight=weight,
                group=None if is_f_block else group,
                period=period,
                block=_block_for(number, group),
                category=_category_for(number, group),
                phase=_phase_for(number),
                properties=_freeze_property(_ELEMENT_PROPERTIES.get(number, {})),
            )

    return elements


ELEMENTS_BY_NUMBER = _build_element_info()

_validate_elements(ELEMENTS_BY_NUMBER)

if not set(_ELEMENT_PROPERTIES) <= set(ELEMENTS_BY_NUMBER):
    raise ValueError("Element properties contain unknown atomic numbers.")