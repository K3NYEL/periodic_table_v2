"""Chemical formula parsing with element-aware composition and charge support.

The parser handles ordinary element symbols, integer subscripts, nested
parentheses/brackets, Unicode subscripts, and common ionic charge suffixes.
It deliberately does not infer bonding, stability, or reaction behavior.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from types import MappingProxyType
from typing import Mapping


_SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_TOKEN = re.compile(r"[A-Z][a-z]?|\d+|[()\[\]]")
_CHARGE = re.compile(r"(?:\^(\d+)?([+-])|([+-])(\d*)?)$")


class FormulaParseError(ValueError):
    """Raised when a chemical formula cannot be parsed unambiguously."""


@dataclass(frozen=True)
class ParsedFormula:
    formula: str
    composition: Mapping[int, int]
    charge: int = 0


def parse_formula(
    formula: str,
    element_numbers: Mapping[str, int],
) -> ParsedFormula:
    """Parse a formula into atomic-number counts and net electrical charge."""
    if not isinstance(formula, str) or not formula.strip():
        raise FormulaParseError("A chemical formula must be a non-empty string.")

    source = formula.strip().translate(_SUBSCRIPTS).replace(" ", "")
    source = source.replace("⁺", "+").replace("⁻", "-")
    superscript_charge = re.search(r"([⁰¹²³⁴⁵⁶⁷⁸⁹]+)([+-])$", source)
    if superscript_charge:
        magnitude = superscript_charge.group(1).translate(_SUPERSCRIPT_DIGITS)
        source = source[:superscript_charge.start()] + "^" + magnitude + superscript_charge.group(2)
    charge = 0
    charge_match = _CHARGE.search(source)
    if charge_match:
        if charge_match.group(2):
            magnitude = int(charge_match.group(1) or "1")
            sign = charge_match.group(2)
        else:
            sign = charge_match.group(3)
            magnitude = int(charge_match.group(4) or "1")
        charge = magnitude if sign == "+" else -magnitude
        source = source[:charge_match.start()]

    if not source:
        raise FormulaParseError("A formula must contain at least one element.")

    tokens = _TOKEN.findall(source)
    if "".join(tokens) != source:
        raise FormulaParseError(f"Invalid token in chemical formula: {formula!r}.")

    stack: list[dict[int, int]] = [{}]
    group_openers: list[str] = []
    index = 0

    while index < len(tokens):
        token = tokens[index]
        if token in ("(", "["):
            stack.append({})
            group_openers.append(token)
            index += 1
            continue

        if token in (")", "]"):
            if len(stack) == 1:
                raise FormulaParseError("Unexpected closing group in formula.")
            opener = group_openers.pop()
            if (opener, token) not in (("(", ")"), ("[", "]")):
                raise FormulaParseError("Mismatched group delimiters in formula.")
            group = stack.pop()
            if not group:
                raise FormulaParseError("Empty groups are not valid in a chemical formula.")
            index += 1
            multiplier, index = _read_multiplier(tokens, index)
            _merge_counts(stack[-1], group, multiplier)
            continue

        if token.isdigit():
            raise FormulaParseError("A multiplier must follow an element or group.")

        if token not in element_numbers:
            raise FormulaParseError(f"Unknown element symbol: {token}.")

        atomic_number = element_numbers[token]
        if type(atomic_number) is not int or atomic_number <= 0:
            raise FormulaParseError(f"Invalid atomic number for {token}.")

        index += 1
        multiplier, index = _read_multiplier(tokens, index)
        stack[-1][atomic_number] = stack[-1].get(atomic_number, 0) + multiplier

    if len(stack) != 1:
        raise FormulaParseError("Unclosed group in chemical formula.")
    if not stack[0]:
        raise FormulaParseError("A formula must contain at least one element.")

    return ParsedFormula(
        formula=formula.strip(),
        composition=MappingProxyType(dict(sorted(stack[0].items()))),
        charge=charge,
    )


def _read_multiplier(tokens: list[str], index: int) -> tuple[int, int]:
    if index < len(tokens) and tokens[index].isdigit():
        multiplier = int(tokens[index])
        if multiplier <= 0:
            raise FormulaParseError("Formula multipliers must be positive.")
        return multiplier, index + 1
    return 1, index


def _merge_counts(
    destination: dict[int, int],
    source: Mapping[int, int],
    multiplier: int,
) -> None:
    for atomic_number, count in source.items():
        destination[atomic_number] = (
            destination.get(atomic_number, 0) + count * multiplier
        )
