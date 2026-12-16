"""Schema validation for manual CSVs fails loudly and clearly."""
import pandas as pd
import pytest

from src.data.load_manual import SchemaError, load_manual


def _write(tmp_path, name, text):
    (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def test_valid_file_loads(tmp_path):
    d = _write(tmp_path, "india_10y_yield.csv", "date,yield_pct\n2024-01-01,7.1\n2024-01-02,7.2\n")
    df = load_manual(d, "india_10y_yield.csv")
    assert df["yield_pct"].tolist() == [7.1, 7.2]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])


def test_missing_file_returns_none(tmp_path):
    assert load_manual(tmp_path, "nifty50.csv") is None


@pytest.mark.parametrize("text,msg", [
    ("day,yield_pct\n2024-01-01,7.1\n", "missing column"),
    ("date,yield_pct\n01/02/2024,7.1\n", "ISO dates"),
    ("date,yield_pct\n2024-01-01,7.1\n2024-01-01,7.2\n", "duplicate"),
    ("date,yield_pct\n2024-01-02,7.1\n2024-01-01,7.2\n", "sorted"),
    ("date,yield_pct\n2024-01-01,abc\n", "no numeric"),
])
def test_bad_files_rejected(tmp_path, text, msg):
    d = _write(tmp_path, "india_10y_yield.csv", text)
    with pytest.raises(SchemaError, match=msg):
        load_manual(d, "india_10y_yield.csv")


def test_forward_file_requires_publication_date(tmp_path):
    d = _write(tmp_path, "rbi_forward_position.csv", "reference_month,net_forward_usd_bn\n2024-01-31,-50\n")
    with pytest.raises(SchemaError, match="publication_date"):
        load_manual(d, "rbi_forward_position.csv")
