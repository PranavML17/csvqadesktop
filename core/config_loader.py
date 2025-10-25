from __future__ import annotations
from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional, Literal, Dict, Any
from pathlib import Path
import yaml

# ---------- Pydantic models ----------

class SchemaCfg(BaseModel):
    required_columns: List[str]
    # add 'datetime' support
    column_types: Dict[str, Literal['int','float','str','date','datetime']] = {}

class RowCheckExpr(BaseModel):
    id: str
    description: str
    expr: Optional[str] = None
    in_set: Optional[Dict[str, Any]] = None
    date_within: Optional[Dict[str, Any]] = None

class FileCheck(BaseModel):
    id: str
    description: str
    # original aggregate shape (kept for backward compatibility)
    aggregate: Optional[Dict[str, Any]] = None
    # NEW: rate of values in a set (e.g., 0/1) must be >= min_rate
    rate_in_set: Optional[Dict[str, Any]] = None
    # NEW: temperature drop within a time window
    temp_drop_within: Optional[Dict[str, Any]] = None

class Rules(BaseModel):
    # renamed to avoid BaseModel.schema() collision
    rules_schema: SchemaCfg
    row_checks: List[RowCheckExpr] = Field(default_factory=list)
    file_checks: List[FileCheck] = Field(default_factory=list)

class AppCfg(BaseModel):
    title: str = "CSV Quality Checker"
    brand: str = "Your Company"
    logo_path: str = "assets/logo.png"
    pdf_footer: str = ""
    pass_threshold: float = 0.99

# ---------- Helpers ----------

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RULES = ROOT / "config" / "rules.yaml"
DEFAULT_APP = ROOT / "config" / "app.yaml"

def _read_yaml_file(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"YAML file not found: {path}")
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text)
    if not isinstance(data, dict) or not data:
        raise ValueError(f"YAML at {path} parsed to empty/invalid object. Check indentation and content.")
    return data

# ---------- Public API ----------

def load_rules(path: str | Path = None) -> Rules:
    rules_path = Path(path) if path else DEFAULT_RULES
    data = _read_yaml_file(rules_path)
    # migrate key: schema -> rules_schema
    if "rules_schema" not in data and "schema" in data:
        data["rules_schema"] = data.pop("schema")
    try:
        return Rules(**data)
    except ValidationError as e:
        raise RuntimeError(f"Invalid rules.yaml at {rules_path}:\n{e}") from e

def load_app_cfg(path: str | Path = None) -> AppCfg:
    app_path = Path(path) if path else DEFAULT_APP
    data = _read_yaml_file(app_path)
    try:
        return AppCfg(**data)
    except ValidationError as e:
        raise RuntimeError(f"Invalid app.yaml at {app_path}:\n{e}") from e
