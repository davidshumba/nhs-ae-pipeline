"""Store validated months in DuckDB."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

TABLE = "ae_monthly"


def connect(db_path: str | Path = ":memory:") -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(db_path))


def load_month(con: duckdb.DuckDBPyConnection, month_df: pd.DataFrame) -> int:
    """Replace one month's rows. Safe to re-run: a revised file overwrites the earlier version."""
    months = month_df["month"].unique()
    if len(months) != 1:
        raise ValueError("load_month expects exactly one month of data")
    con.register("incoming_raw", month_df)
    # Store the month as a DATE rather than a timestamp: it is a reporting period, not a moment.
    con.execute("CREATE OR REPLACE TEMP VIEW incoming AS "
                "SELECT CAST(month AS DATE) AS month, * EXCLUDE (month) FROM incoming_raw")
    con.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} AS SELECT * FROM incoming LIMIT 0")
    con.execute(f"DELETE FROM {TABLE} WHERE month = CAST(? AS DATE)", [months[0]])
    con.execute(f"INSERT INTO {TABLE} SELECT * FROM incoming")
    con.execute("DROP VIEW incoming")
    con.unregister("incoming_raw")
    return len(month_df)
