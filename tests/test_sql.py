"""Every analysis query runs against sample data, and the headline maths is checked by hand."""

from pathlib import Path

import pytest

from conftest import make_csv, read_text
from nhs_ae.load import connect, load_month
from nhs_ae.validate import validate_month

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


@pytest.fixture
def con():
    con = connect()
    for period in ("MSitAE-OCTOBER-2025", "MSitAE-SEPTEMBER-2026", "MSitAE-OCTOBER-2026"):
        load_month(con, validate_month(read_text(make_csv(period))))
    return con


@pytest.mark.parametrize("sql_file", sorted(SQL_DIR.glob("*.sql")), ids=lambda p: p.name)
def test_query_runs(con, sql_file):
    assert len(con.sql(sql_file.read_text()).fetchall()) > 0


def test_england_percentages_match_hand_calculation(con):
    row = con.sql((SQL_DIR / "01_england_monthly.sql").read_text()).df().iloc[-1]
    # Sample data: 4,165 attendances (all types, incl. booked), 737 over 4 hours.
    assert row["attendances"] == 4165
    assert row["pct_within_4h_all"] == round(100 * (1 - 737 / 4165), 1)
    # Type 1 only: 3,030 attendances, 706 over 4 hours.
    assert row["pct_within_4h_type1"] == round(100 * (1 - 706 / 3030), 1)


def test_small_units_excluded_from_trust_ranking(con):
    names = con.sql((SQL_DIR / "02_trust_type1_latest.sql").read_text()).df()["org_name"].tolist()
    assert "GAMMA WALK-IN CENTRE" not in names  # no Type 1 attendances
