# PeriodicTable app

## Run the app

### uv

From the application directory (`periodic_table/`), run as a desktop app:

```bash
cd periodic_table
uv run flet run
```

Run as a web app from the same directory:

```bash
uv run flet run --web
```

For more details on running the app, refer to the [Getting Started Guide](https://flet.dev/docs/).

## Project structure

- `src/main.py` starts the Flet application.
- `src/periodic_app.py` coordinates routes and the application shell.
- `src/shell/` contains the shared application shell and sidebar.
- `src/pages/` contains route-specific page views and page-local navigation.
- `src/shared/` contains reusable Flet components and presentation constants.
- `src/domain/elements.py` contains pure periodic-table element data.
- `src/pages/laboratory/view.py` contains the Laboratory page UI.
- `src/laboratory/` contains the legacy reaction catalog, compatibility API,
  and species-aware chemistry engine.
- `src/domain/` contains pure element data, domain models, and repository contracts.
- `src/services/` contains application services.
- `tests/` contains app and component tests.

## Application navigation\n\nRoute resolution, one-time handoffs, and page lifecycle are documented in [`periodic_table/docs/navigation-lifecycle.md`](periodic_table/docs/navigation-lifecycle.md).\n\n## Laboratory chemical reaction engine

The original 15 reactions remain in `src/laboratory/reaction_catalog.py`. The species-aware engine migrates them lazily through the existing `ReactionAPI`, cross-checks the equations against the original atom counts and product definitions, then validates atom and charge conservation. The old catalog is not deleted or overwritten.

The laboratory keeps two compatible input paths:

- **Elemental input:** `ReactionAPI.simulate_elements()` interprets elemental quantities only through explicit neutral single-element reactants in a registered reaction model. It does not guess polyatomic or charged reactants.
- **Species input:** `species_from_formula()` and `simulate_species()` accept chemical formulas and distinguish atoms, molecules, ions, and compounds (for example, `H`, `H₂`, and `H₂O`). By default, species identity uses composition, charge, and phase; structural isomers are not distinguished automatically. Supply explicit identities when separate structures must remain distinct.

The legacy `mix()` and `simulate()` methods remain available for existing callers.

The engine includes formula parsing, reaction validation, exact equation balancing, catalog registration and search, limiting-reactant and excess calculations, theoretical product masses, material-balance checks, structured condition assessment, and oxidation-state-based redox accounting. It only matches registered models; it does not predict arbitrary reactions.

**Scientific status:** internal balance validation is not the same as external scientific verification. The 15 migrated legacy entries are marked unverified because the old catalog does not include scientific references. Their results carry a warning until references are reviewed.

New JSON reaction recipes are loaded from `src/laboratory/chemistry/reactions/`. Use the schema at `periodic_table/docs/chemical-reaction-recipe.schema.json` and the implementation guide at `periodic_table/docs/chemical-engine.md`.

Example:

```python
from laboratory.api import ElementData, ReactionAPI
from laboratory.chemistry import SpeciesAmount

elements = {
    1: ElementData(1, "H", 1.008),
    8: ElementData(8, "O", 15.999),
}
api = ReactionAPI(elements)

hydrogen = api.species_from_formula("H₂")
oxygen = api.species_from_formula("O₂")
result = api.simulate_species(
    [
        SpeciesAmount(hydrogen, 4),
        SpeciesAmount(oxygen, 3),
    ],
    reaction_id="water-synthesis",
)
```

## Build the app

### Android

```bash
flet build apk -v
```

For more details on building and signing `.apk` or `.aab`, refer to the [Android Packaging Guide](https://flet.dev/docs/publish/android/).

### iOS

```bash
flet build ipa -v
```

For more details on building and signing `.ipa`, refer to the [iOS Packaging Guide](https://flet.dev/docs/publish/ios/).

### macOS

```bash
flet build macos -v
```

For more details on building macOS package, refer to the [macOS Packaging Guide](https://flet.dev/docs/publish/macos/).

### Linux

```bash
flet build linux -v
```

For more details on building Linux package, refer to the [Linux Packaging Guide](https://flet.dev/docs/publish/linux/).

### Windows

```bash
flet build windows -v
```

For more details on building Windows package, refer to the [Windows Packaging Guide](https://flet.dev/docs/publish/windows/).

### Web

```bash
flet build web -v
```

For more details on building Web app, refer to the [Web Packaging Guide](https://flet.dev/docs/publish/web/).
