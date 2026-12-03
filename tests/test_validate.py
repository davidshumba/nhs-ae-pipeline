import pandas as pd
import pytest

from conftest import PROVIDERS, make_csv, read_text
from nhs_ae.validate import DataValidationError, validate_month


def test_valid_month_is_cleaned(raw_month):
    df = validate_month(raw_month)
    assert len(df) == 3  # TOTAL row removed
    assert df["month"].iloc[0] == pd.Timestamp("2026-10-01")
    assert "period" not in df.columns
    assert df["region"].iloc[0] == "NHS ENGLAND LONDON"  # trailing space stripped
    assert df["att_type1"].dtype == "int64"
    assert df["att_type1"].sum() == 3000


def test_missing_column_is_reported(raw_month):
    with pytest.raises(DataValidationError, match="Missing: \\['Other emergency admissions'\\]"):
        validate_month(raw_month.drop(columns=["Other emergency admissions"]))


def test_renamed_column_is_reported(raw_month):
    renamed = raw_month.rename(columns={"Org name": "Organisation"})
    with pytest.raises(DataValidationError, match="Unexpected: \\['Organisation'\\]"):
        validate_month(renamed)


def test_missing_total_row(raw_month):
    with pytest.raises(DataValidationError, match="exactly one TOTAL row"):
        validate_month(raw_month[raw_month["Org Code"] != "TOTAL"])


def test_non_numeric_count(raw_month):
    raw_month.loc[0, "A&E attendances Type 1"] = "1,000"
    with pytest.raises(DataValidationError, match="att_type1"):
        validate_month(raw_month)


def test_blank_count(raw_month):
    raw_month.loc[1, "Attendances over 4hrs Type 1"] = ""
    with pytest.raises(DataValidationError, match="over4_type1"):
        validate_month(raw_month)


def test_blank_org_code(raw_month):
    raw_month.loc[0, "Org Code"] = " "
    with pytest.raises(DataValidationError, match="Blank org_code"):
        validate_month(raw_month)


def test_negative_count():
    rows = [r.copy() for r in PROVIDERS]
    rows[0][20] = -1  # other emergency admissions
    with pytest.raises(DataValidationError, match="Negative counts"):
        validate_month(read_text(make_csv(providers=rows)))


def test_mixed_periods(raw_month):
    raw_month.loc[0, "Period"] = "MSitAE-SEPTEMBER-2026"
    with pytest.raises(DataValidationError, match="one period per file"):
        validate_month(raw_month)


def test_unparseable_period():
    with pytest.raises(ValueError, match="Unrecognised period"):
        validate_month(read_text(make_csv(period="MSitAE-OCTEMBER-2026")))


def test_duplicate_org():
    rows = [r.copy() for r in PROVIDERS] + [PROVIDERS[0].copy()]
    with pytest.raises(DataValidationError, match="Duplicate org codes: \\['RAA'\\]"):
        validate_month(read_text(make_csv(providers=rows)))


def test_over4_cannot_exceed_attendances():
    rows = [r.copy() for r in PROVIDERS]
    rows[1][9] = 2001  # over4_type1 > att_type1 (2000)
    with pytest.raises(DataValidationError, match="over4_type1 exceeds att_type1 for \\['RBB'\\]"):
        validate_month(read_text(make_csv(providers=rows)))


def test_rows_must_reconcile_to_total(raw_month):
    last = raw_month.index[-1]
    raw_month.loc[last, "A&E attendances Type 1"] = "2999"
    with pytest.raises(DataValidationError, match="do not reconcile to TOTAL: \\{'att_type1': 1\\}"):
        validate_month(raw_month)
