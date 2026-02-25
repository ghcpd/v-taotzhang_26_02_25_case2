from __future__ import annotations

import typing as t

import numpy as np
import pandas as pd
from sqlglot import exp


PANDAS_TYPE_MAPPINGS = {
    np.dtype("int8"): exp.DataType.build("tinyint"),
    np.dtype("int16"): exp.DataType.build("smallint"),
    np.dtype("int32"): exp.DataType.build("int"),
    np.dtype("int64"): exp.DataType.build("bigint"),
    np.dtype("float16"): exp.DataType.build("float"),
    np.dtype("float32"): exp.DataType.build("float"),
    np.dtype("float64"): exp.DataType.build("double"),
    np.dtype("O"): exp.DataType.build("text"),
    # Some versions/configurations of pandas return a dtype whose name is
    # ``'str'`` when reading CSVs; map it to text as well.  This was exposed by
    # our new normalization logic but is otherwise harmless.
    np.dtype("str"): exp.DataType.build("text"),
    np.dtype("bool"): exp.DataType.build("boolean"),
    np.dtype("datetime64"): exp.DataType.build("timestamp"),
    np.dtype("datetime64[ns]"): exp.DataType.build("timestamp"),
    np.dtype("datetime64[us]"): exp.DataType.build("timestamp"),
    pd.Int8Dtype(): exp.DataType.build("tinyint"),
    pd.Int16Dtype(): exp.DataType.build("smallint"),
    pd.Int32Dtype(): exp.DataType.build("int"),
    pd.Int64Dtype(): exp.DataType.build("bigint"),
    pd.Float32Dtype(): exp.DataType.build("float"),
    pd.Float64Dtype(): exp.DataType.build("double"),
    pd.StringDtype(): exp.DataType.build("text"),  # type: ignore
    pd.BooleanDtype(): exp.DataType.build("boolean"),
}


def columns_to_types_from_df(df: pd.DataFrame) -> t.Dict[str, exp.DataType]:
    result = {}
    for column_name, column_type in df.dtypes.items():
        # ``column_type`` can be a numpy/pandas dtype object or just the string
        # name of the type (e.g. when pandas uses its nullable types).  To cover
        # all bases, first attempt a direct lookup and then fall back to using
        # ``str(column_type)``.
        exp_type = PANDAS_TYPE_MAPPINGS.get(column_type)
        if exp_type is None:
            exp_type = PANDAS_TYPE_MAPPINGS.get(np.dtype(str(column_type)))
        if exp_type is None:
            raise ValueError(f"Unsupported pandas type '{column_type}'")
        result[str(column_name)] = exp_type
    return result
