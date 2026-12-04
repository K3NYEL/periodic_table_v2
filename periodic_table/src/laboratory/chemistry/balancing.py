"""Exact integer balancing for a specified set of reactants and products."""
from __future__ import annotations

from fractions import Fraction
from functools import reduce
from math import gcd, lcm
from typing import Sequence

from laboratory.chemistry.models import ChemicalSpecies


class EquationBalancingError(ValueError):
    """The supplied equation cannot be balanced uniquely with positive terms."""


def balance_equation(
    reactants: Sequence[ChemicalSpecies],
    products: Sequence[ChemicalSpecies],
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Return smallest positive integer coefficients using exact rational RREF.

    The species on each side are fixed by the caller. The function balances
    atoms and, when any participant is charged, total electrical charge.
    It does not identify products or decide whether the reaction occurs.
    """
    if not reactants or not products:
        raise EquationBalancingError("Both reactants and products are required.")

    participants = (*reactants, *products)
    elements = sorted({
        atomic_number
        for species in participants
        for atomic_number in species.composition
    })
    include_charge = any(species.charge for species in participants)
    rows: list[list[Fraction]] = []

    for atomic_number in elements:
        rows.append([
            Fraction(
                species.composition.get(atomic_number, 0)
                * (1 if index < len(reactants) else -1)
            )
            for index, species in enumerate(participants)
        ])
    if include_charge:
        rows.append([
            Fraction(species.charge * (1 if index < len(reactants) else -1))
            for index, species in enumerate(participants)
        ])

    reduced, pivots = _rref(rows)
    free_columns = [
        column for column in range(len(participants))
        if column not in pivots
    ]
    if len(free_columns) != 1:
        raise EquationBalancingError(
            "The equation does not have a unique balancing ratio for the "
            "specified species; additional chemical constraints are required."
        )

    free_column = free_columns[0]
    solution = [Fraction(0) for _ in participants]
    solution[free_column] = Fraction(1)
    for row_index, pivot_column in enumerate(pivots):
        solution[pivot_column] = -reduced[row_index][free_column]

    if all(value < 0 for value in solution):
        solution = [-value for value in solution]
    if any(value <= 0 for value in solution):
        raise EquationBalancingError(
            "No strictly positive coefficient set balances the specified equation."
        )

    denominator = reduce(lcm, (value.denominator for value in solution), 1)
    integers = [int(value * denominator) for value in solution]
    divisor = reduce(gcd, integers)
    integers = [value // divisor for value in integers]
    split = len(reactants)
    return tuple(integers[:split]), tuple(integers[split:])


def _rref(
    matrix: list[list[Fraction]],
) -> tuple[list[list[Fraction]], list[int]]:
    if not matrix:
        raise EquationBalancingError("No conservation rows were generated.")
    values = [row[:] for row in matrix]
    row_count = len(values)
    column_count = len(values[0])
    pivot_columns: list[int] = []
    pivot_row = 0

    for column in range(column_count):
        candidate = next(
            (row for row in range(pivot_row, row_count) if values[row][column]),
            None,
        )
        if candidate is None:
            continue
        values[pivot_row], values[candidate] = values[candidate], values[pivot_row]
        pivot = values[pivot_row][column]
        values[pivot_row] = [value / pivot for value in values[pivot_row]]

        for row in range(row_count):
            if row == pivot_row:
                continue
            factor = values[row][column]
            if factor:
                values[row] = [
                    current - factor * pivot_value
                    for current, pivot_value in zip(values[row], values[pivot_row])
                ]

        pivot_columns.append(column)
        pivot_row += 1
        if pivot_row == row_count:
            break

    return values, pivot_columns
