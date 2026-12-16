"""Publication-lag handling and the expanding z-score use only past data."""
import numpy as np
import pandas as pd

from src.features.buffers import expanding_z, known_series


def test_value_unknown_until_after_publication():
    cal = pd.bdate_range("2024-01-01", "2024-03-29")
    known_from = pd.to_datetime(["2024-02-05"])  # e.g. January value + 35 days
    s = known_series(cal, known_from, [500.0])
    assert s.loc[:"2024-02-05"].isna().all()                  # not usable on publication day itself
    assert (s.loc["2024-02-06":] == 500.0).all()


def test_latest_published_value_used():
    cal = pd.bdate_range("2024-01-01", "2024-04-30")
    s = known_series(cal, pd.to_datetime(["2024-01-10", "2024-02-10", "2024-03-10"]), [1.0, 2.0, 3.0])
    assert s.loc["2024-02-12"] == 2.0 and s.loc["2024-03-11"] == 3.0


def test_expanding_z_has_no_lookahead():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.normal(size=300))
    z = expanding_z(x, min_periods=50)
    # changing the future must not change past z-scores
    x2 = x.copy()
    x2.iloc[200:] += 100.0
    z2 = expanding_z(x2, min_periods=50)
    pd.testing.assert_series_equal(z.iloc[:200], z2.iloc[:200])
    # z_t uses moments up to t-1 only
    t = 120
    mu, sd = x.iloc[:t].mean(), x.iloc[:t].std()
    assert np.isclose(z.iloc[t], (x.iloc[t] - mu) / sd)
    assert z.iloc[:50].isna().all()
