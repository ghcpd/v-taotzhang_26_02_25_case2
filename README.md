# Seed Column Normalization Fix

## Background
When using seed models with a dialect that normalizes identifiers (e.g. Postgres
lowercases unquoted names), the CSV reader applied the same normalization to
header names. This meant that a CSV containing `camelCase` column headers would
be renamed to all lowercase when the `CsvSeedReader` loaded it.

If the model definition declared the columns using **quoted** identifiers
(`"camelCase"`), the in-memory mapping (`columns_to_types`) retained the
original case. During `SeedModel.render()` we then tried to access
`df["camelCase"]` even though the DataFrame only contained `camelcase`, leading
to `KeyError` exceptions (as reproduced by
`test_seed_column_case.py`).

Lowercase-only column names were unaffected by this issue, so existing behavior
remained unchanged.

## What Was Changed
1. **Mapping from normalized sheet to model names**:  In
   `sqlmesh/core/model/definition.py` we compute a mapping from the normalized
   column names produced by the reader back to the names declared in the model.
   This mapping is used to rename each batch of data _before_ performing type
   conversions, ensuring that the DataFrame columns always match the model
   expectations.

2. **Import of normalization helper**: Added an import for
   `normalize_identifiers` to enable the mapping logic.

   ```python
   from sqlglot.optimizer.normalize_identifiers import normalize_identifiers
   ```

3. **Documentation**: This README explains the bug and the rationale for the
   fix.

## Result
The included test script (`test_seed_column_case.py`) now passes entirely:

```
$ python test_seed_column_case.py
Results: 3 passed, 0 failed, 3 total
All tests passed!
```

The fix preserves the previous behavior for lowercase-only seeds and ensures
correct handling when CSV headers are normalized by the dialect but the model
uses quoted, case-sensitive column names.

If further edge cases arise (e.g. duplicate normalized names), the mapping
could be extended to warn or error, but the current approach resolves the
reported issue.
