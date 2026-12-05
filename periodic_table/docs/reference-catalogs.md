# Reference catalogs

The existing **Chart** route is the catalog page. It lists the built-in reference
models and manages user-created JSON catalogs.

## Important separation

User catalogs are **reference data only**. They are not parsed into
`ChemicalReaction` objects, are not registered with
`ChemicalReactionEngine`, and cannot change Laboratory simulation results.
The import format intentionally rejects executable recipe fields such as
`reactants`, `products`, `conditions`, `auto_balance`, and procedure data.

The enabled switch controls whether entries are shown in the catalog page. It
does not enable a model in the simulator. Imported entries are labeled
"Reference only · not simulated".

## JSON format

Choose a `.json` file with **Choose JSON file**, or paste a JSON object into Catalog > My reference catalogs > Catalog JSON:

```json
{
  "schema_version": 1,
  "name": "Class notes",
  "enabled": true,
  "entries": [
    {
      "id": "ionization-overview",
      "name": "Ionic compounds overview",
      "equation": "NaCl → Na⁺ + Cl⁻",
      "description": "Reference note about representing ions in a formula.",
      "source": "Class notes",
      "tags": ["ions", "formula"]
    }
  ]
}
```

Allowed entry fields:

- `id`: optional stable identifier.
- `name`: required display name.
- `equation`: optional plain-text reference equation.
- `description`: optional short explanatory note.
- `source`: optional source label.
- `tags`: optional list of text tags.

No scripts, Python expressions, serialized objects, or reaction-execution
instructions are accepted. Catalog JSON is limited to 256,000 bytes.

## Storage

Catalogs are stored as UTF-8 JSON under:

`~/.periodic_table/reference_catalogs/`

Writes use a temporary file in the same directory and an atomic replace. Invalid
or oversized files are skipped during loading so a damaged reference catalog
does not prevent the application from starting.

## Import and export

- **Choose JSON file** reads a `.json` file; **Import JSON** validates pasted JSON. Both assign a unique local slug.
- **Enable/disable** hides or shows the catalog's reference entries.
- **Export JSON** prepares the serialized JSON in a read-only field; **Save export as .json** opens the native save dialog.
- **Delete** asks for confirmation before removing the local file.
