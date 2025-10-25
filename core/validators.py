from __future__ import annotations
import pandas as pd
from datetime import date, timedelta

class RowCheckRunner:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def run_expr(self, expr: str) -> pd.Series:
        """
        Evaluate a pandas-safe boolean expression against the dataframe.
        Returns a boolean Series; invalid expressions mark rows as False.
        """
        try:
            return pd.eval(
                expr,
                engine='python',
                parser='pandas',
                target=self.df,
                local_dict={c: self.df[c] for c in self.df.columns},
            )
        except Exception:
            return pd.Series([False] * len(self.df), index=self.df.index)

    def run_in_set(self, column: str, allowed: list) -> pd.Series:
        return self.df[column].isin(allowed)

    def run_date_within(self, column: str, days: int) -> pd.Series:
        cutoff = date.today() - timedelta(days=int(days))
        s = pd.to_datetime(self.df[column], errors='coerce')
        return s.dt.date >= cutoff

class FileCheckRunner:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def aggregate(self, fn: str, column: str | None = None):
        if fn == 'count':
            return len(self.df)
        if column is None:
            raise ValueError('column required for aggregate other than count')
        if fn == 'sum':
            return pd.to_numeric(self.df[column], errors='coerce').sum()
        if fn == 'mean':
            return pd.to_numeric(self.df[column], errors='coerce').mean()
        raise ValueError(f'Unknown aggregate {fn}')
