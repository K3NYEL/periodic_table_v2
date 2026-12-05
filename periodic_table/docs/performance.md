# Performance and benchmarking

## Runtime and development dependencies

Install the application runtime dependencies with:

```bash
python -m pip install -r requirements.txt
```

Install desktop/web tooling and test dependencies only for development with:

```bash
python -m pip install -r requirements-dev.txt
```

The `periodic_table/pyproject.toml` dependency groups remain the canonical setup for uv:

```bash
cd periodic_table
uv sync --locked
uv sync --locked --all-groups
```

## Local benchmark

Run from the `periodic_table` directory:

```bash
python tests/benchmarks/benchmark_interactions.py
```

The script reports wall-clock time, process CPU time, and peak traced Python allocations for setup allocation, repeated element search, element selection, cold chemical-engine initialization, and formula parsing. It is a diagnostic probe, not a pass/fail performance test. Compare runs on the same machine, Python version, and power profile. Run it several times and use the median rather than treating one run as a baseline.

Peak traced allocations are not total process RSS; use an OS-level profiler when resident memory is required.

## Interaction diagnostics

`ElementGrid` exposes the most recent search and selection durations through the internal diagnostic fields `_last_search_duration_ms` and `_last_selection_duration_ms`. These are local measurements only; no user or device data is transmitted.

## Optimization invariants

- Repeated layout events with an unchanged effective width must not resize all controls again.
- Filtering should update only cells whose visibility, enabled state, or selection state changed.
- Selecting an element should update only the previously selected and newly selected cells.
- Chemical symbol indexes should be built once per `ReactionAPI` instance and reused for formula parsing and reaction search.
- Laboratory cards should retain their controls while the corresponding species or element remains selected.

## Optimization plan status

- **Phase 1:** resize caching, selective cell updates, redundant picker update removal, cached symbol indexes, and search/selection timing diagnostics are implemented.
- **Phase 2:** species and selected-element card instances are reused. Runtime dependencies are separated from development tooling. Engine construction remains lazy; the benchmark records its cold initialization cost before any decision to preload it.
- **Model consolidation:** the table's `ElementInfo`, domain `Element`, and laboratory `ElementData` currently serve different boundaries and data shapes. They should not be collapsed into one type until the domain repository becomes the actual source for all 118 element records. That migration is intentionally not mixed into a performance-only change.
- **Phase 3:** the benchmark reports setup allocation, operation-level traced peak allocations, wall time, and process CPU time. No before/after performance claim is made until the benchmark is run on a controlled machine.
