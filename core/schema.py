import pandas as pd
from dateutil import parser

def coerce_types(df: pd.DataFrame, column_types: dict) -> pd.DataFrame:
    out = df.copy()
    for col, typ in column_types.items():
        if col not in out.columns:
            continue
        if typ == 'date':
            out[col] = pd.to_datetime(
                out[col].map(lambda x: parser.parse(str(x), dayfirst=False, yearfirst=True)),
                errors='coerce'
            ).dt.date
        elif typ == 'datetime':
            out[col] = pd.to_datetime(
                out[col].map(lambda x: parser.parse(str(x), dayfirst=False, yearfirst=True)),
                errors='coerce'
            )
        elif typ == 'int':
            out[col] = pd.to_numeric(out[col], errors='coerce').astype('Int64')
        elif typ == 'float':
            out[col] = pd.to_numeric(out[col], errors='coerce')
        else:
            out[col] = out[col].astype('string')
    return out

def ensure_required_columns(df: pd.DataFrame, required: list):
    return [c for c in required if c not in df.columns]
