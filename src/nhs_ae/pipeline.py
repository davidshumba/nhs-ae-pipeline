"""Run the pipeline end to end: raw CSVs -> validation -> DuckDB."""

from __future__ import annotations

import argparse
from pathlib import Path

from nhs_ae.ingest import find_raw_files, read_month
from nhs_ae.load import TABLE, connect, load_month
from nhs_ae.validate import validate_month


def run(raw_dir: str | Path, db_path: str | Path) -> dict[str, int]:
    """Validate and load every file. Stops at the first invalid file and names it."""
    con = connect(db_path)
    loaded: dict[str, int] = {}
    try:
        for path in find_raw_files(raw_dir):
            try:
                month_df = validate_month(read_month(path))
            except Exception as exc:  # re-raise with the file name attached
                raise type(exc)(f"{path.name}: {exc}") from exc
            loaded[path.name] = load_month(con, month_df)
        con.execute("CHECKPOINT")
    finally:
        con.close()
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="Load NHS England monthly A&E CSVs into DuckDB.")
    parser.add_argument("--raw", default="data/raw", help="folder of monthly CSV files")
    parser.add_argument("--db", default="data/nhs_ae.duckdb", help="DuckDB database file")
    args = parser.parse_args()

    loaded = run(args.raw, args.db)
    for name, rows in loaded.items():
        print(f"  {name}: {rows} providers")
    print(f"Loaded {len(loaded)} months into {args.db} (table {TABLE}).")


if __name__ == "__main__":
    main()
