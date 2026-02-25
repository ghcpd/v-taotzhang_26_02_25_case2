# Seed Column Case Normalization Fix

## Problem

When using seed models with a dialect like PostgreSQL (which lowercases unquoted identifiers), a mismatch occurred between the CSV file's column names and the model's defined column names. This caused a `KeyError` when rendering seeds with camelCase column headers.

### Example Issue
- **CSV headers**: `userId, userName, isActive, createdDate, updatedTimestamp` (camelCase)
- **Model definition**: `"userId" int, "userName" text, ...` (quoted camelCase columns)
- **Error**: `KeyError: 'createdDate'` during seed rendering

### Root Cause

The issue occurred due to identifier normalization at different stages:

1. **CSV Reading**: When `CsvSeedReader` reads a CSV file, it normalizes all column names according to the dialect using `normalize_identifiers()`
   - For PostgreSQL: `userId` → `userid` (lowercased)
2. **Model Definition**: The model's `columns_to_types_` field preserves the column names as defined in the model
   - Original definition: `"userId"` (quoted, preserves case)
3. **Type Conversion**: The `render_seed()` method tried to access DataFrame columns using the model-defined names
   - Attempted: `df['userId']` 
   - Actual column name: `df['userid']`
   - Result: `KeyError`

## Solution

The fix adds a mapping between model-defined column names and their normalized counterparts in the DataFrame.

### Changes Made

**File**: `basecode/sqlmesh/core/model/definition.py`

1. **Added import**: 
   ```python
   from sqlglot.optimizer.normalize_identifiers import normalize_identifiers
   ```

2. **Updated `render_seed()` method**:
   - Creates a mapping from normalized DataFrame column names to original model-defined names
   - Normalizes each column name from `columns_to_types_` using the model's dialect  
   - Uses normalized names when accessing DataFrame columns for type conversions
   - Renames DataFrame columns back to original names before returning

### Key Implementation Details

```python
# Create mapping: normalized_name -> original_name
column_name_mapping = {}
for name, tpe in (self.columns_to_types_ or {}).items():
    # Normalize the model column name to match DataFrame column name
    normalized_name = normalize_identifiers(name, dialect=self.dialect).name
    column_name_mapping[normalized_name] = name
    # ... use normalized_name for type conversions

# After type conversions, rename columns back to original names
df = df.rename(columns=column_name_mapping)
```

## Testing

All tests pass successfully:

```
  PASS: Seed with camelCase columns + normalizing dialect
  PASS: Seed with all-lowercase columns (regression check)
  PASS: Seed with mixed-case columns + multiple types

Results: 3 passed, 0 failed, 3 total
```

### Test Coverage

1. **CamelCase with normalizing dialect**: Verifies that camelCase column names are properly handled with PostgreSQL dialect
2. **Lowercase columns**: Ensures backward compatibility with all-lowercase column names
3. **Mixed types**: Validates that various data types (int, text, date, boolean, timestamp) work correctly with case-sensitive columns

## Impact

- ✅ Seed models with camelCase columns now work correctly with case-normalizing dialects
- ✅ Backward compatible with existing lowercase-only seeds
- ✅ Type conversions (date, timestamp, boolean) work as expected
- ✅ No changes required to user-facing APIs or model definitions

## How to Verify

Run the test script:
```bash
python test_seed_column_case.py
```

Expected output: All 3 tests should pass.
