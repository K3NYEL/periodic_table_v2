# PeriodicTable app

## Run the app

### uv

Run as a desktop app:

```bash
uv run flet run
```

Run as a web app:

```bash
uv run flet run --web
```

For more details on running the app, refer to the [Getting Started Guide](https://flet.dev/docs/).

## Project structure

- `src/main.py` starts the Flet application.
- `src/periodic_app.py` coordinates routes and the application shell.
- `src/components/` contains reusable UI components and page views.
- `src/laboratory/` contains the Laboratory page, reaction catalog, and
  stoichiometric simulation API.
- `src/domain/` contains domain models and repository contracts.
- `src/services/` contains application services.
- `tests/` contains app and component tests.

## Laboratory reaction API

The offline API is available from `laboratory.api`. Use
`ReactionAPI.mix()` to combine a sequence of
`ReactantAmount(element_number, moles)` values, then pass the resulting
mixture to `ReactionAPI.simulate()`; repeated additions of the same element
are combined, and amounts are moles of atoms. The result includes balanced
reaction details, limiting reactants, product amounts and masses, and
leftover reactants.
The catalog currently contains 15 explicit reaction models and validates
elemental balance on startup. It is an extensible offline catalog, not an
exhaustive database of all known chemistry. Combinations without a catalog
entry are rejected rather than predicted.
Reaction entries and API tests live under `src/laboratory/` and
`tests/laboratory/`.

```python
from laboratory.api import ElementData, ReactantAmount, ReactionAPI

elements = {
    1: ElementData(1, "H", 1.008),
    8: ElementData(8, "O", 15.999),
}
api = ReactionAPI(elements)
mixture = api.mix([ReactantAmount(1, 4), ReactantAmount(8, 3)])
result = api.simulate(mixture)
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
