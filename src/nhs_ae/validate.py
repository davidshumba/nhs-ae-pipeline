"""Validation rules for one month of A&E data.

Every rule either fixes a known, harmless quirk of the published files (and says so in
the docstring) or raises DataValidationError with a message that points at the problem.
Nothing is silently dropped or coerced.
"""

from __future__ import annotations

import pandas as pd

from nhs_ae.ingest import parse_period
from nhs_ae.schema import (
    COLUMN_MAP,
    COUNT_COLUMNS,
    OVER4_PAIRS,
    TEXT_COLUMNS,
    TOTAL_MARKER,
)


class DataValidationError(ValueError):
    """Raised when a file breaks one of the validation rules."""


def check_schema(raw: pd.DataFrame) -> pd.DataFrame:
    """Columns must match the published contract exactly; rename them to snake_case."""
    actual = [c.strip() for c in raw.columns]
    missing = [c for c in COLUMN_MAP if c not in actual]
    unexpected = [c for c in actual if c not in COLUMN_MAP]
    if missing or unexpected:
        raise DataValidationError(f"Schema mismatch. Missing: {missing}. Unexpected: {unexpected}.")
    df = raw.copy()
    df.columns = actual
    return df.rename(columns=COLUMN_MAP)[list(COLUMN_MAP.values())]


def clean_text(df: pd.DataFrame) -> pd.DataFrame:
    """Strip stray whitespace from text columns (published region names carry trailing spaces)."""
    df = df.copy()
    for col in TEXT_COLUMNS:
        df[col] = df[col].str.strip()
    return df


def split_total_row(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Separate the provider rows from the single England TOTAL row at the bottom of each file."""
    is_total = df["org_code"].eq(TOTAL_MARKER)
    if is_total.sum() != 1:
        raise DataValidationError(f"Expected exactly one TOTAL row, found {int(is_total.sum())}.")
    return df[~is_total].reset_index(drop=True), df[is_total].iloc[0]


def check_required_text(df: pd.DataFrame) -> None:
    """Period, org code and org name must be present on every row."""
    for col in ("period", "org_code", "org_name"):
        blank = df[col].eq("")
        if blank.any():
            rows = df.index[blank].tolist()[:5]
            raise DataValidationError(f"Blank {col} on rows {rows}.")


def to_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Convert count columns to integers. Blanks are invalid; anything non-numeric is reported."""
    df = df.copy()
    for col in COUNT_COLUMNS:
        values = pd.to_numeric(df[col], errors="coerce")
        bad = values.isna()
        if bad.any():
            examples = df.loc[bad, ["org_code", col]].head(3).to_dict("records")
            raise DataValidationError(f"Non-numeric or blank values in {col}: {examples}")
        if (values % 1 != 0).any():
            raise DataValidationError(f"Non-whole numbers in count column {col}.")
        df[col] = values.astype("int64")
    return df


def check_non_negative(df: pd.DataFrame) -> None:
    """Counts of people cannot be negative."""
    negative = (df[COUNT_COLUMNS] < 0).any()
    if negative.any():
        raise DataValidationError(f"Negative counts in: {negative[negative].index.tolist()}")


def check_single_period(df: pd.DataFrame) -> str:
    """A file must cover exactly one month, and its period code must parse."""
    periods = df["period"].unique().tolist()
    if len(periods) != 1:
        raise DataValidationError(f"Expected one period per file, found {periods}.")
    parse_period(periods[0])
    return periods[0]


def check_unique_orgs(df: pd.DataFrame) -> None:
    """Each organisation should appear once per month."""
    dupes = df["org_code"][df["org_code"].duplicated()].unique().tolist()
    if dupes:
        raise DataValidationError(f"Duplicate org codes: {dupes}")


def check_over4_within_attendances(df: pd.DataFrame) -> None:
    """Patients waiting over 4 hours are a subset of attendances, so can never exceed them."""
    for over4, att in OVER4_PAIRS:
        bad = df[over4] > df[att]
        if bad.any():
            orgs = df.loc[bad, "org_code"].tolist()[:5]
            raise DataValidationError(f"{over4} exceeds {att} for {orgs}.")


def reconcile_with_total(df: pd.DataFrame, total: pd.Series) -> None:
    """Provider rows must add up to the published England TOTAL row, column by column."""
    total_counts = to_counts(total.to_frame().T)[COUNT_COLUMNS].iloc[0]
    sums = df[COUNT_COLUMNS].sum()
    diff = (sums - total_counts)[lambda s: s != 0]
    if not diff.empty:
        raise DataValidationError(f"Provider rows do not reconcile to TOTAL: {diff.to_dict()}")


def validate_month(raw: pd.DataFrame) -> pd.DataFrame:
    """Run every rule on one month's file and return clean provider-level rows."""
    df = clean_text(check_schema(raw))
    providers, total = split_total_row(df)
    check_required_text(providers)
    period_code = check_single_period(providers)
    providers = to_counts(providers)
    check_non_negative(providers)
    check_unique_orgs(providers)
    check_over4_within_attendances(providers)
    reconcile_with_total(providers, total)

    providers.insert(0, "month", pd.Timestamp(parse_period(period_code)))
    return providers.drop(columns=["period"])
