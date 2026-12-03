from datetime import date

import pytest

from conftest import make_csv
from nhs_ae.ingest import find_raw_files, parse_period, read_month


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("MSitAE-OCTOBER-2026", date(2026, 10, 1)),
        ("MSitAE-APRIL-2025", date(2025, 4, 1)),
        ("  msitae-january-2026 ", date(2026, 1, 1)),
    ],
)
def test_parse_period(code, expected):
    assert parse_period(code) == expected


@pytest.mark.parametrize("code", ["MSitAE-OCTEMBER-2026", "OCTOBER-2026", "", "MSitAE-10-2026"])
def test_parse_period_rejects_bad_codes(code):
    with pytest.raises(ValueError):
        parse_period(code)


def test_read_month_keeps_everything_as_text(tmp_path):
    path = tmp_path / "oct.csv"
    path.write_text(make_csv(), encoding="utf-8")
    df = read_month(path)
    assert len(df) == 4  # three providers + TOTAL row, nothing dropped at read time
    assert df["A&E attendances Type 1"].iloc[0] == "1000"


def test_read_month_handles_byte_order_mark(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_text(make_csv(), encoding="utf-8-sig")
    assert read_month(path).columns[0] == "Period"


def test_find_raw_files_sorted_and_errors_when_empty(tmp_path):
    with pytest.raises(FileNotFoundError):
        find_raw_files(tmp_path)
    (tmp_path / "b.csv").write_text("x")
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "notes.txt").write_text("x")
    assert [p.name for p in find_raw_files(tmp_path)] == ["a.csv", "b.csv"]
