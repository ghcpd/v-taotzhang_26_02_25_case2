"""
Test: Seed models with case-sensitive (camelCase) column names should work correctly
when the model dialect normalizes identifiers (e.g., postgres lowercases unquoted identifiers).

When a CSV has camelCase headers and the model definition specifies quoted camelCase columns
with a dialect like postgres, the rendered seed DataFrame should preserve the column names
from the model definition and correctly apply type conversions.
"""

import os
import sys
import subprocess
import tempfile
import traceback
from pathlib import Path

# Ensure the project root (basecode) is on the import path
PROJECT_ROOT = Path(__file__).resolve().parent / "basecode"
sys.path.insert(0, str(PROJECT_ROOT))


def _ensure_dependencies():
    """Install the project and its dependencies if key modules are missing."""
    try:
        import pandas  # noqa: F401
        import sqlglot  # noqa: F401
        import sqlmesh  # noqa: F401
    except ImportError:
        print("Missing dependencies detected. Installing from basecode/setup.py ...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-e", str(PROJECT_ROOT)],
            stdout=sys.stdout,
            stderr=sys.stderr,
        )


_ensure_dependencies()

import pandas as pd
from sqlglot import exp

from sqlmesh.core import dialect as d
from sqlmesh.core.model import load_sql_based_model, SeedKind
from sqlmesh.core.model.seed import Seed


def test_seed_camel_case_columns_with_normalizing_dialect():
    """
    A seed CSV with camelCase column headers, combined with a postgres-dialect model
    that declares quoted camelCase columns, should render a DataFrame whose columns
    match the model definition and have the correct types.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        csv_path = os.path.join(tmp_dir, "test_data.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write(
                "userId,userName,isActive,createdDate,updatedTimestamp\n"
                "1,Alice,false,2023-06-15,2023-06-15 10:30:00\n"
                "2,Bob,true,2023-07-20,2023-07-20 14:00:00\n"
            )

        # Use postgres dialect — it lowercases unquoted identifiers but preserves quoted ones.
        # The model declares quoted camelCase columns.
        expressions = d.parse(
            f"""
            MODEL (
                name db.test_seed,
                dialect postgres,
                kind SEED (
                    path '{csv_path.replace(os.sep, "/")}',
                ),
                columns (
                    "userId" int,
                    "userName" text,
                    "isActive" boolean,
                    "createdDate" date,
                    "updatedTimestamp" timestamp
                )
            );
            """
        )

        model = load_sql_based_model(
            expressions,
            path=Path("./examples/sushi/models/test_model.sql"),
        )

        # Basic model structure checks
        assert isinstance(model.kind, SeedKind), "Model kind should be SeedKind"
        assert model.seed is not None, "Model should have a seed"
        assert len(model.seed.content) > 0, "Seed content should not be empty"

        # columns_to_types should preserve the quoted camelCase names
        col_types = model.columns_to_types
        assert col_types is not None, "columns_to_types should not be None"

        expected_columns = ["userId", "userName", "isActive", "createdDate", "updatedTimestamp"]
        for col_name in expected_columns:
            assert col_name in col_types, (
                f"Column '{col_name}' missing from columns_to_types. "
                f"Got: {list(col_types.keys())}"
            )

        # Render the seed — this is where the bug manifests.
        # Pre-fix: KeyError because DataFrame columns are lowercased but code tries camelCase.
        df = next(model.render(context=None))

        # Verify all expected columns exist in the rendered DataFrame
        for col_name in expected_columns:
            assert col_name in df.columns, (
                f"Column '{col_name}' not found in rendered DataFrame. "
                f"Got columns: {list(df.columns)}"
            )

        # Verify data values are correct
        assert df["userId"].iloc[0] == 1
        assert df["userId"].iloc[1] == 2

        assert df["userName"].iloc[0] == "Alice"
        assert df["userName"].iloc[1] == "Bob"

        assert df["isActive"].dtype == "bool"
        assert df["isActive"].iloc[0] == False
        assert df["isActive"].iloc[1] == True

        assert "datetime64" in str(df["updatedTimestamp"].dtype)
        assert df["updatedTimestamp"].iloc[0] == pd.Timestamp("2023-06-15 10:30:00")


def test_seed_all_lowercase_columns_still_work():
    """
    Seed models with all-lowercase column names (no case sensitivity issues)
    should continue to work correctly regardless of dialect.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        csv_path = os.path.join(tmp_dir, "simple_data.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write(
                "id,name,score\n"
                "1,Alice,95.5\n"
                "2,Bob,87.3\n"
            )

        expressions = d.parse(
            f"""
            MODEL (
                name db.simple_seed,
                dialect postgres,
                kind SEED (
                    path '{csv_path.replace(os.sep, "/")}',
                ),
                columns (
                    id int,
                    name text,
                    score double
                )
            );
            """
        )

        model = load_sql_based_model(
            expressions,
            path=Path("./examples/sushi/models/test_model.sql"),
        )

        df = next(model.render(context=None))

        assert "id" in df.columns
        assert "name" in df.columns
        assert "score" in df.columns
        assert df["id"].iloc[0] == 1
        assert df["name"].iloc[0] == "Alice"


def test_seed_mixed_case_multiple_types():
    """
    A broader check: seed with mixed-case columns covering various data types
    should render correctly with a case-normalizing dialect.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        csv_path = os.path.join(tmp_dir, "mixed_data.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write(
                "orderId,customerName,orderDate,isShipped\n"
                "100,Charlie,2024-01-10,true\n"
                "101,Diana,2024-02-14,false\n"
            )

        expressions = d.parse(
            f"""
            MODEL (
                name db.mixed_seed,
                dialect postgres,
                kind SEED (
                    path '{csv_path.replace(os.sep, "/")}',
                ),
                columns (
                    "orderId" int,
                    "customerName" text,
                    "orderDate" date,
                    "isShipped" boolean
                )
            );
            """
        )

        model = load_sql_based_model(
            expressions,
            path=Path("./examples/sushi/models/test_model.sql"),
        )

        df = next(model.render(context=None))

        # Column names should match the quoted model definition
        assert "orderId" in df.columns, f"Expected 'orderId', got {list(df.columns)}"
        assert "customerName" in df.columns, f"Expected 'customerName', got {list(df.columns)}"
        assert "orderDate" in df.columns, f"Expected 'orderDate', got {list(df.columns)}"
        assert "isShipped" in df.columns, f"Expected 'isShipped', got {list(df.columns)}"

        assert df["orderId"].iloc[0] == 100
        assert df["customerName"].iloc[1] == "Diana"
        assert df["isShipped"].dtype == "bool"
        assert df["isShipped"].iloc[0] == True
        assert df["isShipped"].iloc[1] == False


def test_columns_to_types_str_dtype():
    """
    Regression for pandas returning a ``'str'`` dtype when reading a CSV.  The
    basecode test suite previously exercised this and failed after our
    normalization change; ensure the mapping now succeeds.
    """
    content = """key,value,ds,bool
1,one,2022-01-01,true
"""
    seed = Seed(content=content)
    reader = seed.reader(dialect="snowflake")
    # The dtype of ``value`` and ``ds`` may come back as 'str' under some
    # pandas versions; we simply assert that calling ``columns_to_types`` doesn't
    # raise and returns the expected uppercase column names.
    col_types = reader.columns_to_types
    assert set(col_types.keys()) == {"KEY", "VALUE", "DS", "BOOL"}


def main():
    tests = [
        ("Seed with camelCase columns + normalizing dialect", test_seed_camel_case_columns_with_normalizing_dialect),
        ("Seed with all-lowercase columns (regression check)", test_seed_all_lowercase_columns_still_work),
        ("Seed with mixed-case columns + multiple types", test_seed_mixed_case_multiple_types),
        ("CSV 'str' dtype columns_to_types regression", test_columns_to_types_str_dtype),
    ]

    passed = 0
    failed = 0

    for name, test_fn in tests:
        try:
            test_fn()
            print(f"  PASS: {name}")
            passed += 1
        except Exception as e:
            print(f"  FAIL: {name}")
            traceback.print_exc()
            print()
            failed += 1

    print(f"\nResults: {passed} passed, {failed} failed, {passed + failed} total")

    if failed > 0:
        sys.exit(1)
    else:
        print("All tests passed!")
        sys.exit(0)


if __name__ == "__main__":
    main()
