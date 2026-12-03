"""Download the monthly CSVs listed in data/sources.csv into data/raw/ as YYYY-MM.csv."""

from __future__ import annotations

import argparse
import csv
import urllib.request
from pathlib import Path

USER_AGENT = "nhs-ae-pipeline (+https://github.com/davidshumba/nhs-ae-pipeline)"


def download_all(sources: str | Path, raw_dir: str | Path, overwrite: bool = False) -> list[Path]:
    raw = Path(raw_dir)
    raw.mkdir(parents=True, exist_ok=True)
    saved = []
    with open(sources, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            target = raw / f"{row['month']}.csv"
            if target.exists() and not overwrite:
                continue
            request = urllib.request.Request(row["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                target.write_bytes(response.read())
            saved.append(target)
            print(f"  downloaded {target.name}")
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default="data/sources.csv")
    parser.add_argument("--raw", default="data/raw")
    parser.add_argument("--overwrite", action="store_true", help="re-download files already present")
    args = parser.parse_args()
    saved = download_all(args.sources, args.raw, args.overwrite)
    print(f"{len(saved)} new file(s) in {args.raw}")


if __name__ == "__main__":
    main()
