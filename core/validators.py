from __future__ import annotations
import pandas as pd
from datetime import date, timedelta

class RowCheckRunner:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    def run_expr(self, expr: str) -> pd.Series:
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
        cutoff = pd.Timestamp(date.today() - timedelta(days=int(days)))
        s = pd.to_datetime(self.df[column], errors='coerce')
        return s >= cutoff

class FileCheckRunner:
    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ---------- original aggregates ----------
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

    # ---------- NEW: rate_in_set ----------
    def rate_in_set(self, column: str, allowed: list) -> float:
        s = self.df[column]
        return s.isin(allowed).mean()

    # ---------- NEW: temp_drop_within ----------
    def temp_drop_rate(
        self,
        time_col: str,
        temp_col: str,
        window_seconds: int,
        drop_c: float,
    ) -> float:
        """
        Fraction of rows where there's a future sample within 'window_seconds'
        whose temperature <= current - drop_c.
        Implementation: reverse-time rolling min over a time-based window.
        """
        df = self.df.copy()
        t = pd.to_datetime(df[time_col], errors='coerce')
        x = pd.to_numeric(df[temp_col], errors='coerce')
        ok_mask = ~(t.isna() | x.isna())
        if ok_mask.sum() == 0:
            return 0.0

        w = df.loc[ok_mask, [time_col, temp_col]].copy()
        w[time_col] = pd.to_datetime(w[time_col], errors='coerce')
        w[temp_col] = pd.to_numeric(w[temp_col], errors='coerce')

        # sort ascending by time and set as DatetimeIndex
        w = w.sort_values(time_col)
        s = w.set_index(time_col)[temp_col]

        # forward-looking min via reverse + time-based rolling window
        rev = s.sort_index(ascending=False)
        future_min = rev.rolling(f"{int(window_seconds)}s").min()
        future_min = future_min.sort_index(ascending=True)  # align with original time order

        # Align back to original row order
        future_min_at_row_time = future_min.reindex(w.set_index(time_col).index, method='nearest', tolerance=pd.Timedelta(seconds=0))

        # condition: exists a future sample within window with temp <= current - drop
        cond = future_min_at_row_time <= (s - float(drop_c))
        rate = cond.mean()
        return float(rate)
