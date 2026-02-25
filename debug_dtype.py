import pandas as pd
from io import StringIO
from sqlglot.optimizer.normalize_identifiers import normalize_identifiers

content="""key,value,ds,bool
1,one,2022-01-01,true
"""

df = pd.read_csv(StringIO(content), index_col=False, on_bad_lines="error", low_memory=False)
print('before dtypes', df.dtypes)
df = df.rename(columns={col: normalize_identifiers(col, dialect='snowflake').name for col in df.columns})
print('after dtypes', df.dtypes)
print(df)
