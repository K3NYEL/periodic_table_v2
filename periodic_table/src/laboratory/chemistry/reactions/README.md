# Reaction recipes

Add one JSON recipe per file in this directory. The application loads these recipes into the species-aware laboratory engine after migrating and validating the original legacy catalog.

Use the schema at `periodic_table/docs/chemical-reaction-recipe.schema.json` and the guide at `periodic_table/docs/chemical-engine.md`.

- Recipe IDs must be unique across the legacy catalog and this directory.
- Every recipe must provide provenance or scientific references.
- Mark a recipe `source_verified` or `experimentally_validated` only after a human has reviewed its references.
- `auto_balance` is opt-in and balances only the species already declared in the recipe.
- Invalid recipes stop engine initialization with a filename-specific error; they are never silently skipped.

The directory intentionally contains no additional reaction recipes by default. The existing 15 reactions remain in the legacy catalog and are migrated at runtime. They are internally balance-validated but remain marked as externally unverified until source references are reviewed.
