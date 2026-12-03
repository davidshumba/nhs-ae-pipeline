"""Small, hand-checkable sample files shaped exactly like NHS England's monthly CSV."""

from __future__ import annotations

import io

import pandas as pd
import pytest

from nhs_ae.schema import COLUMN_MAP

HEADER = list(COLUMN_MAP)

# org_code, region (note the trailing space, as published), org_name, then 18 counts.
PROVIDERS = [
    ["RAA", "NHS ENGLAND LONDON ", "ALPHA HOSPITALS NHS TRUST",
     1000, 0, 200, 10, 0, 5, 300, 0, 10, 2, 0, 0, 50, 5, 250, 0, 0, 40],
    ["RBB", "NHS ENGLAND MIDLANDS ", "BETA HOSPITALS NHS TRUST",
     2000, 0, 0, 20, 0, 0, 400, 0, 0, 4, 0, 0, 80, 10, 500, 0, 0, 60],
    ["NCC", "NHS ENGLAND MIDLANDS ", "GAMMA WALK-IN CENTRE",
     0, 0, 900, 0, 0, 30, 0, 0, 20, 0, 0, 1, 0, 0, 0, 0, 0, 0],
]


def make_csv(period: str = "MSitAE-OCTOBER-2026", providers=None) -> str:
    rows = providers if providers is not None else PROVIDERS
    totals = [sum(r[i] for r in rows) for i in range(3, 3 + 18)]
    lines = [",".join(HEADER)]
    for r in rows:
        lines.append(",".join([period, *map(str, r)]))
    lines.append(",".join(["TOTAL"] * 4 + [str(t) for t in totals]))
    return "\n".join(lines) + "\n"


def read_text(csv_text: str) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(csv_text), dtype=str, keep_default_na=False)


@pytest.fixture
def raw_month() -> pd.DataFrame:
    return read_text(make_csv())
