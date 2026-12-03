import pandas as pd

from conftest import PROVIDERS, make_csv, read_text
from nhs_ae.load import TABLE, connect, load_month
from nhs_ae.validate import validate_month


def month(period="MSitAE-OCTOBER-2026", providers=None):
    return validate_month(read_text(make_csv(period, providers)))


def test_load_creates_table_and_inserts():
    con = connect()
    assert load_month(con, month()) == 3
    assert con.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0] == 3


def test_reloading_a_month_replaces_it():
    con = connect()
    load_month(con, month())
    revised = [r.copy() for r in PROVIDERS]
    revised[0][3] = 1100  # revised attendance figure
    load_month(con, month(providers=revised))
    rows = con.execute(f"SELECT count(*), sum(att_type1) FROM {TABLE}").fetchone()
    assert rows == (3, 3100)


def test_months_accumulate():
    con = connect()
    load_month(con, month("MSitAE-SEPTEMBER-2026"))
    load_month(con, month("MSitAE-OCTOBER-2026"))
    months = con.execute(f"SELECT DISTINCT month FROM {TABLE} ORDER BY 1").fetchall()
    assert [m[0] for m in months] == [pd.Timestamp("2026-09-01").date(), pd.Timestamp("2026-10-01").date()]
