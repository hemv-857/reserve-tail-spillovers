"""Loaders with schema validation for manually downloaded CSVs (Plan Section 4.4) and auto files.

Every loader checks column names, parses ISO dates, coerces numerics, rejects duplicate or
non-monotone dates and fails with a clear message (SchemaError).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

MANUAL_SCHEMAS: dict[str, dict] = {
    "inr_reference_rate.csv": {"date": "date", "required": ["inr_per_usd"], "optional": []},
    "india_10y_yield.csv": {"date": "date", "required": ["yield_pct"], "optional": []},
    "nifty50.csv": {"date": "date", "required": ["close"], "optional": ["tri_close"]},
    "india_vix.csv": {"date": "date", "required": ["close"], "optional": []},
    "rbi_reserves_weekly.csv": {"date": "week_end_date", "required": ["total_reserves_usd_bn"],
                                "optional": ["fca_usd_bn", "gold_usd_bn", "sdr_usd_bn", "reserve_position_usd_bn"]},
    "rbi_forward_position.csv": {"date": "reference_month", "required": ["publication_date", "net_forward_usd_bn"],
                                 "optional": []},
    "imports_monthly.csv": {"date": "month", "required": ["imports_usd_bn"], "optional": []},
    "short_term_ext_debt.csv": {"date": "quarter_end", "required": ["publication_date", "std_residual_maturity_usd_bn"],
                                "optional": []},
}


class SchemaError(ValueError):
    """Raised when an input file does not match its declared schema."""


def validate_frame(df: pd.DataFrame, date_col: str, required: list[str], name: str,
                   date_cols: tuple[str, ...] = ()) -> pd.DataFrame:
    """Validate and normalise a frame: columns, ISO dates, numerics, unique and increasing dates."""
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in [date_col, *required] if c not in df.columns]
    if missing:
        raise SchemaError(f"{name}: missing column(s) {missing}; found {list(df.columns)}")
    for col in (date_col, *date_cols):
        try:
            df[col] = pd.to_datetime(df[col], format="%Y-%m-%d")
        except (ValueError, TypeError) as exc:
            raise SchemaError(f"{name}: column '{col}' must hold ISO dates YYYY-MM-DD ({exc})") from exc
    for col in required:
        if col in date_cols:
            continue
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].notna().sum() == 0:
            raise SchemaError(f"{name}: column '{col}' has no numeric values")
    if df[date_col].duplicated().any():
        dups = df.loc[df[date_col].duplicated(), date_col].dt.strftime("%Y-%m-%d").tolist()[:5]
        raise SchemaError(f"{name}: duplicate dates in '{date_col}', e.g. {dups}")
    if not df[date_col].is_monotonic_increasing:
        raise SchemaError(f"{name}: dates in '{date_col}' must be sorted in increasing order")
    return df


def load_manual(directory: Path, filename: str) -> pd.DataFrame | None:
    """Load one manual file if present (None if absent). Raises SchemaError if malformed."""
    path = Path(directory) / filename
    if not path.exists():
        return None
    spec = MANUAL_SCHEMAS[filename]
    df = pd.read_csv(path)
    date_cols = tuple(c for c in ("publication_date",) if c in spec["required"])
    keep = [spec["date"], *spec["required"], *[c for c in spec["optional"] if c in df.columns]]
    return validate_frame(df, spec["date"], spec["required"], filename, date_cols)[keep]


def load_auto_series(directory: Path, name: str) -> pd.DataFrame | None:
    """Load a downloaded daily series (date, value, source, source_id)."""
    path = Path(directory) / f"{name}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    return validate_frame(df, "date", ["value"], path.name)
