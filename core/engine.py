from __future__ import annotations
import pandas as pd
from .config_loader import load_rules
from .schema import coerce_types, ensure_required_columns
from .validators import RowCheckRunner, FileCheckRunner

class ValidationResult:
    def __init__(self, df_result: pd.DataFrame, file_pass: bool, file_reasons: list, pass_rate: float):
        self.df_result = df_result
        self.file_pass = file_pass
        self.file_reasons = file_reasons
        self.pass_rate = pass_rate

class Engine:
    def __init__(self, rules_path: str = 'config/rules.yaml'):
        self.rules = load_rules(rules_path)

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        # 1) Required columns
        missing = ensure_required_columns(df, self.rules.rules_schema.required_columns)
        if missing:
            result = df.copy()
            result['__row_pass__'] = False
            result['__fail_reasons__'] = [f"Missing required columns: {', '.join(missing)}"] * len(result)
            return ValidationResult(result, False, [f"Missing columns: {', '.join(missing)}"], 0.0)

        # 2) Type coercion
        df = coerce_types(df, self.rules.rules_schema.column_types)

        # 3) Row checks
        row_runner = RowCheckRunner(df)
        all_masks = []
        fail_reasons = {idx: [] for idx in df.index}

        for chk in self.rules.row_checks:
            passed = None
            if chk.expr:
                passed = row_runner.run_expr(chk.expr)
            elif chk.in_set:
                passed = row_runner.run_in_set(chk.in_set['column'], chk.in_set['allowed'])
            elif chk.date_within:
                passed = row_runner.run_date_within(chk.date_within['column'], chk.date_within['days'])
            else:
                continue

            all_masks.append(passed)
            for idx, ok in passed.items():
                if not bool(ok):
                    fail_reasons[idx].append(chk.id)

        final_mask = all_masks[0] if all_masks else pd.Series([True]*len(df), index=df.index)
        for m in all_masks[1:]:
            final_mask = final_mask & m

        out = df.copy()
        out['__row_pass__'] = final_mask
        out['__fail_reasons__'] = out.index.map(lambda i: ", ".join(fail_reasons[i]) if fail_reasons[i] else "")

        pass_rate = float(final_mask.mean()) if len(out) else 0.0

        # 4) File checks
        file_runner = FileCheckRunner(out)
        file_reasons = []
        file_ok = True
        for chk in self.rules.file_checks:
            agg = file_runner.aggregate(
                chk.aggregate['fn'],
                chk.aggregate.get('column')
            )
            op = chk.aggregate['op']
            val = chk.aggregate['value']
            ok = (
                (op == '>=' and agg >= val) or
                (op == '>' and agg > val) or
                (op == '<=' and agg <= val) or
                (op == '<' and agg < val) or
                (op == '==' and agg == val) or
                (op == '!=' and agg != val)
            )
            if not ok:
                file_ok = False
                file_reasons.append(f"{chk.id} (got {agg}, expected {op} {val})")

        return ValidationResult(out, file_ok, file_reasons, pass_rate)
