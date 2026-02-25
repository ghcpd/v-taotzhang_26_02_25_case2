# Seed Column Case Sensitivity Fix

## Problem
Seed models in SQLMesh read CSV files into Pandas DataFrames. The `CsvSeedReader` normalizes CSV header identifiers using the model dialect (for example, **Postgres lowercases unquoted identifiers**).

When a CSV uses camelCase headers but the model declares **quoted camelCase column names**, the normalization step lowercased the DataFrame columns (e.g. `createdDate` → `createddate`).

`SeedModel.render_seed()` then tried to cast and access columns by the *declared* names, leading to `KeyError`.

The included test `test_seed_column_case.py` reproduced this failure.

## What changed
### 1. Column alignment in `SeedModel`
File modified: `basecode/sqlmesh/core/model/definition.py`

- Added `normalize_identifiers` import.
- Added a helper method `SeedModel._align_seed_df_columns()`.
- This method:
  - Computes the normalized form of each declared column name (`columns_to_types_`) using the model dialect.
  - Finds matching normalized column names in the seed DataFrame.
  - Renames the DataFrame columns back to the **declared names**.
  - Detects and errors on multiple declared columns that would normalize to the same name.
- `render_seed()` now calls this helper before applying date/time/bool/string casts.
- `column_hashes` also aligns the cached DataFrame before hashing, so column casing is consistent throughout the model lifecycle.

### 2. Tests
- Ran `python test_seed_column_case.py` after the fix.
- All three tests pass:
  - camelCase columns + normalizing dialect
  - lowercase regression check
  - mixed-case columns + multiple types

## Why this approach
- CSV headers have no quoting information, so dialect normalization is still correct for reading the raw seed.
- The model schema **is authoritative** for column naming when it explicitly defines columns.
- Aligning the DataFrame to the schema preserves expected names for both users and downstream logic while keeping existing lowercase-only behavior unchanged.

## How to verify
From the workspace root:

```sh
python test_seed_column_case.py
```

Expected output shows all tests passing.
