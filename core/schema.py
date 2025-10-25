import pandas as pd
from dateutil import parser

def coerce_types(df: pd.DataFrame, column_types: dict) -> pd.DataFrame:
    """
    Coerce dataframe columns to the types declared in rules.yaml -> schema.column_types.
    Supported types: int, float, str, date.
    Missing columns are skipped safely.
    """
    out = df.copy()
    for col, typ in column_types.items():
        if col not in out.columns:
            continue
        if typ == 'date':
            # Robust parse; invalid parses become NaT -> .dt.date yields NaT as well
            out[col] = pd.to_datetime(
                out[col].map(lambda x: parser.parse(str(x), dayfirst=False, yearfirst=True)),
                errors='coerce'
            ).dt.date
        elif typ == 'int':
            out[col] = pd.to_numeric(out[col], errors='coerce').astype('Int64')
        elif typ == 'float':
            out[col] = pd.to_numeric(out[col], errors='coerce')
        else:
            out[col] = out[col].astype('string')
    return out

def ensure_required_columns(df: pd.DataFrame, required: list):
    """
    Return a list of missing required columns (empty list means OK).
    """
    return [c for c in required if c not in df.columns]
