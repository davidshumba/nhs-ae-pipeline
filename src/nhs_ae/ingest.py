"""Read NHS England monthly A&E CSV files into DataFrames."""

from __future__ import annotations

import calendar
import re
from datetime import date
from pathlib import Path

import pandas as pd

_PERIOD_RE = re.compile(r"^MSitAE-([A-Z]+)-(\d{4})$", re.IGNORECASE)
_MONTHS = {name.upper(): i for i, name in enumerate(calendar.month_name) if name}


def parse_period(value: str) -> date:
    """Turn NHS England's period code, e.g. 'MSitAE-OCTOBER-2026', into the first day of that month."""
    match = _PERIOD_RE.match(value.strip())
    month = match.group(1).upper() if match else None
    if month not in _MONTHS:
        raise ValueError(f"Unrecognised period code: {value!r}")
    return date(int(match.group(2)), _MONTHS[month], 1)


def read_month(path: str | Path) -> pd.DataFrame:
    """Read one monthly CSV exactly as published: every column as text, nothing dropped yet."""
    # dtype=str keeps org codes like '0A1' intact and leaves type conversion to validation,
    # where a bad value can be reported clearly instead of silently becoming NaN.
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def find_raw_files(raw_dir: str | Path) -> list[Path]:
    """All CSV files in the raw data folder, sorted by name."""
    files = sorted(Path(raw_dir).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found in {raw_dir}")
    return files
