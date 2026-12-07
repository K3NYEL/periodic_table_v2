# Chemical Reaction Engine

## Purpose and scientific boundary

The laboratory now contains a species-aware chemical engine alongside the original elemental-input API. It only matches reactions that have explicit, registered models. It does not infer products merely because two elements can bond, and it is not a universal reaction predictor.

A result with unknown conditions is reported as conditional theoretical stoichiometry. It is not evidence that a reaction will occur, and it is not an experimental yield.

## Element versus chemical species

The periodic table's element records and the engine's chemical species are separate models.

- `H` represents one hydrogen atom.
- `H₂` represents a diatomic hydrogen species.
- `H₂O` represents a water species.

They are not interchangeable. Species identity is based on atomic composition, electrical charge, and optional phase by default. Callers can provide an explicit identity for species that share a composition but have distinct chemical structures. This identity key does not identify or distinguish isomers automatically: structural isomers with the same composition, charge, and phase are treated as the same species unless the caller supplies distinct explicit identities. The engine does not parse molecular structure or validate isomerism.

The formula parser supports element symbols, numeric and Unicode subscripts, nested parentheses and square brackets, and common ionic charge suffixes (for example, `SO₄^2-`, `H⁺`, and `OH⁻`). It validates symbols against the element map supplied by the existing periodic table. It does not infer bonding, stability, or reactivity.

## Existing catalog migration

The original `laboratory.reaction_catalog.KNOWN_REACTIONS` remains intact. The new API lazily migrates every configured legacy reaction from its displayed equation, then cross-checks:

1. Parsed reactant composition against the legacy reactant atom counts.
2. Parsed product composition against the legacy product definitions.
3. Atom conservation and electrical-charge conservation in the new validator.
4. Unique reaction IDs.

A migration inconsistency raises an error naming the reaction. It does not silently drop the reaction or replace its source definition.

**Important verification distinction:** passing the engine's atom/charge and stoichiometric checks means the reaction model is internally balanced. It does not mean the reaction has been independently verified against a scientific publication or experimental dataset. The 15 migrated entries are explicitly marked `unverified` because the old catalog does not provide external scientific references. Simulation results carry a warning about this status. A verified status requires scientific references; it is never inferred from balance alone.

The existing elemental-input API remains available for backward compatibility. The laboratory view now keeps that legacy mode separate from the formula-based species mode. The legacy elemental mode does not establish molecular identity or oxidation-state changes.

## API usage

The existing `ReactionAPI` provides both the species API and a compatibility bridge for the application's existing elemental input. The bridge only interprets elements through explicit neutral single-element reactant species already present in a validated reaction model; it does not guess ionic charge or polyatomic reactants.

```python
from laboratory.api import ReactantAmount

result = api.simulate_elements(
    [
        ReactantAmount(element_number=1, moles=4.0),
        ReactantAmount(element_number=8, moles=3.0),
    ]
)
```

The laboratory's existing elemental-input panel uses this bridge. Formula-based species input remains available for polyatomic, ionic, or otherwise ambiguous reactants. The UI also accepts optional observed temperature, pressure, catalyst, solvent, environment, and light-presence values; the engine compares them only against structured requirements registered for the selected reaction.

The existing `ReactionAPI` also provides the species API without removing its original element API:

```python
from laboratory.api import ElementData, ReactionAPI
from laboratory.chemistry import SpeciesAmount

api = ReactionAPI(elements=periodic_table_element_data)

hydrogen = api.species_from_formula("H₂")
oxygen = api.species_from_formula("O₂")

result = api.simulate_species(
    [
        SpeciesAmount(hydrogen, 4.0),
        SpeciesAmount(oxygen, 3.0),
    ],
    reaction_id="water-synthesis",
)

print(result.reaction.equation)
print(result.support.value)
print(result.products)
```

Repeated additions of the same species identity are combined. An unregistered mixture raises `UnsupportedReactionError`; the engine does not invent products. Multiple matching models require an explicit reaction ID.

The engine calculates reaction extent, limiting reactants, theoretical product moles and masses, excess/remaining reactants, and total input/output mass balance when all molar masses are available. If conditions are explicitly assessed as not satisfied, reaction extent and product quantities are zero.

## Registering reactions

Use `ChemicalReaction`, `StoichiometricSpecies`, and `ChemicalSpecies` to define a reaction, then register it with `ReactionCatalog`. Registration validates atom and charge conservation and rejects duplicate IDs. Reaction conditions are structured in `ReactionConditions`; keep descriptive notes separate from machine-checkable fields.

The catalog supports searching by ID, name, equation, formula, reaction classification, and element symbol. Registration requires source provenance or references. A reaction marked source-verified or experimentally validated must include scientific references.

For data-driven expansion, `ReactionCatalog.from_directory(path, elements)` and `ChemicalReactionEngine.from_directory(path, elements)` load one JSON recipe per file. A recipe defines `id`, `name`, `reactants`, `products`, `reaction_type`, `reversible`, structured `conditions`, `provenance`, optional `references`, `scientific_verification_status`, `safety_warnings`, and optional `auto_balance`. Each participant entry contains a `formula`, positive integer `coefficient`, and optional `phase`. JSON redox annotations refer to reactant and product participants by formula (and optional phase); the loader resolves those labels to internal species identities. Unknown recipe fields and invalid models are rejected with the filename in the error. The JSON Schema for editor-side validation is `docs/chemical-reaction-recipe.schema.json`.

Set `auto_balance: true` only when the reactant and product species are already known and the coefficient ratio is mathematically unique. This option balances the supplied species; it never invents products.

## Balancing

`balance_equation(reactants, products)` uses exact rational row reduction to find the smallest positive integer coefficients for a supplied set of species. It includes charge conservation when any participant is charged.

Balancing is not product prediction. If the supplied species have multiple independent balancing ratios, the function reports an ambiguous equation rather than selecting one arbitrarily.

## Conditions and uncertainty

`ReactionConditions` supports exact or bounded temperature and pressure, catalyst, solvent, environment, and light requirements. `assess_conditions` returns one of:

- `conditions_satisfied`
- `conditions_unknown`
- `conditions_not_satisfied`

Missing observations remain unknown. Free-form notes are not treated as machine-checkable conditions.
Condition labels and notes must be text, and light requirements must be boolean.
An exact temperature or pressure must also fall within any configured
minimum/maximum bounds; contradictory requirements are rejected when the model
is created.

The migrated 15 reactions currently carry their original condition text as notes. Their structured conditions are therefore unknown until documented requirements and observations are added. The engine does not claim kinetic or equilibrium predictions.

## Redox

Redox accounting is separate from bonding and reaction classification. It requires species-specific `OxidationStateChange` annotations. Electron loss and gain are calculated from oxidation-state differences multiplied by the balanced number of atoms. The validator rejects inconsistent electron accounting.

The old catalog's `electron_mode` and `electron_count` fields remain only for legacy compatibility; the species engine does not treat those fields as scientific redox evidence. Without oxidation-state metadata, redox analysis returns unknown.

## Current limitations

- The 15 original reactions are migrated and regression-tested, but their condition notes and reaction provenance have not yet been expanded into an externally verified scientific database.
- Existing migrated entries are currently classified as synthesis; more detailed classifications require reaction-by-reaction review.
- No general kinetics, equilibrium, thermodynamic, or experimental-yield model is included.
- The current safety-warning migration is a conservative text-based warning carryover, not a complete hazard assessment.
- Formula parsing does not yet cover every advanced notation (isotopic labels, hydrate dot notation, coordination notation, or arbitrary stereochemical descriptors).
- Automatic balancing only balances a supplied reactant/product set; it does not choose products.
- A successful stoichiometric calculation does not establish that a reaction is feasible or will proceed.

## Tests

From the project directory:

```bash
uv run pytest -q
```

The chemistry tests cover formula parsing, the original 15-reaction migration, species identity, stoichiometry, unsupported mixtures, charge and atom conservation, balancing, catalog registration/search, condition assessment, and oxidation-state electron accounting.


## Implementation status and remaining scientific work

Implemented in this branch:

- Formula-aware species models and parser for all 118 element symbols.
- Migration and regression validation of all 15 legacy reactions without deleting the original catalog.
- Atom/charge validation, opt-in exact balancing, stoichiometry, limiting/excess reactants, product masses, and material balance.
- Searchable catalog, runtime JSON recipe loading, and duplicate-ID protection.
- Structured condition observations in the API and laboratory UI.
- Species-specific redox accounting and explicit unknown status when oxidation-state data is absent.
- Separate elemental-input compatibility and formula-based species UI paths.

Still intentionally pending:

- Independent source review and scientific references for each of the 15 legacy reactions. They remain marked `unverified` until that work is completed.
- Curated external reaction/property datasets. The engine currently uses the project's periodic-table atomic masses and its existing reaction catalog.
- Validated kinetic, equilibrium, thermodynamic, and experimental-yield models. No such predictions are currently made.
- Broader reaction identification beyond the explicit catalog and its registered models.

These limitations are part of the implementation contract, not temporary hidden assumptions. A reaction is not marked scientifically verified merely because its equation balances.
