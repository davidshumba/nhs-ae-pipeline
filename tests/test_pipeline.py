import duckdb
import pytest

from conftest import make_csv
from nhs_ae.pipeline import run
from nhs_ae.validate import DataValidationError


def test_end_to_end(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "2026-09.csv").write_text(make_csv("MSitAE-SEPTEMBER-2026"))
    (raw / "2026-10.csv").write_text(make_csv("MSitAE-OCTOBER-2026"))
    db = tmp_path / "ae.duckdb"

    loaded = run(raw, db)

    assert loaded == {"2026-09.csv": 3, "2026-10.csv": 3}
    with duckdb.connect(str(db)) as con:
        assert con.execute("SELECT count(*) FROM ae_monthly").fetchone()[0] == 6


def test_bad_file_is_named_in_the_error(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "broken.csv").write_text(make_csv().replace("Org name", "Organisation"))
    with pytest.raises(DataValidationError, match="broken.csv: Schema mismatch"):
        run(raw, tmp_path / "ae.duckdb")
