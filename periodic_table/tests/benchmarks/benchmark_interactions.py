"""Repeatable local performance probe for grid interactions and chemistry parsing.

Run from the periodic_table directory:
    python tests/benchmarks/benchmark_interactions.py
"""
from __future__ import annotations

import json
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from domain.elements import ELEMENTS_BY_NUMBER
from shared.element_grid import ElementGrid
from laboratory.api import ElementData, ReactionAPI
from laboratory.reaction_catalog import KNOWN_REACTIONS


def measure(label, operation, iterations: int = 500) -> dict[str, float | int | str]:
    wall_started = time.perf_counter()
    cpu_started = time.process_time()
    tracemalloc.start()
    for index in range(iterations):
        operation(index)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    wall_seconds = time.perf_counter() - wall_started
    cpu_seconds = time.process_time() - cpu_started
    return {
        "operation": label,
        "iterations": iterations,
        "wall_ms_total": round(wall_seconds * 1000, 3),
        "wall_ms_per_operation": round(wall_seconds * 1000 / iterations, 5),
        "cpu_ms_total": round(cpu_seconds * 1000, 3),
        "traced_peak_kib": round(peak_bytes / 1024, 2),
    }


def main() -> None:
    setup_cpu_started = time.process_time()
    tracemalloc.start()
    grid = ElementGrid()
    grid.update = lambda: None
    grid._on_layout_size_change(type("Size", (), {"width": 1200, "height": 700})())

    element_data = {
        number: ElementData(
            number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.weight.strip("()")),
        )
        for number, element in ELEMENTS_BY_NUMBER.items()
    }
    api = ReactionAPI(element_data, KNOWN_REACTIONS)
    setup_current_bytes, setup_peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    setup_cpu_ms = (time.process_time() - setup_cpu_started) * 1000

    def select_element(index: int) -> None:
        grid.set_query("")
        grid.select_element((index % 118) + 1)

    results = [
        measure(
            "element_search",
            lambda index: grid.set_query(("oxygen", "carbon", "iron", "")[index % 4]),
        ),
        measure("element_selection", select_element),
        measure(
            "cold_engine_initialization",
            lambda index: ReactionAPI(element_data, KNOWN_REACTIONS).chemical_engine,
            iterations=30,
        ),
        measure(
            "formula_parsing",
            lambda index: api.species_from_formula(("H2O", "CO2", "NaCl", "Ca(OH)2")[index % 4]),
        ),
    ]
    print(
        json.dumps(
            {
                "setup": {
                    "cpu_ms": round(setup_cpu_ms, 3),
                    "traced_current_kib": round(setup_current_bytes / 1024, 2),
                    "traced_peak_kib": round(setup_peak_bytes / 1024, 2),
                },
                "operations": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
