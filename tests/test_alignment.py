"""No look-ahead in the timing rule; weekend/holiday accumulation."""
import numpy as np
import pandas as pd

from src.data.build_dataset import align_to_calendar, _transform


def _us(dates, values):
    return pd.DataFrame({"date": pd.to_datetime(dates), "value": values})


def test_strict_rule_uses_only_prior_dates():
    cal = pd.DatetimeIndex(pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]))
    us = _us(["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"], [1.0, 2.0, 3.0, 4.0])
    s = align_to_calendar(cal, us, strict=True, max_stale_days=7)
    # India day t sees the US value dated t-1, never the same day
    assert list(s.values) == [1.0, 2.0, 3.0]


def test_same_day_rule():
    cal = pd.DatetimeIndex(pd.to_datetime(["2024-01-02", "2024-01-03"]))
    us = _us(["2024-01-01", "2024-01-02", "2024-01-03"], [1.0, 2.0, 3.0])
    assert list(align_to_calendar(cal, us, strict=False, max_stale_days=7).values) == [2.0, 3.0]


def test_weekend_and_holiday_changes_cumulate():
    # Indian Monday (8 Jan) follows Friday (5 Jan); US trades Fri 5 Jan; India holiday on Tue 9 Jan
    cal = pd.DatetimeIndex(pd.to_datetime(["2024-01-05", "2024-01-08", "2024-01-10"]))
    us = _us(["2024-01-04", "2024-01-05", "2024-01-08", "2024-01-09"], [10.0, 11.0, 13.0, 16.0])
    lvl = align_to_calendar(cal, us, strict=True, max_stale_days=7)
    ch = lvl.diff()
    assert lvl.tolist() == [10.0, 11.0, 16.0]
    # change on 10 Jan covers both US moves of 8 and 9 Jan (13-11 and 16-13)
    assert ch.iloc[2] == 5.0
    assert np.isclose(ch.iloc[1:].sum(), 16.0 - 10.0)


def test_stale_observations_dropped():
    cal = pd.DatetimeIndex(pd.to_datetime(["2024-01-20"]))
    us = _us(["2024-01-01"], [1.0])
    assert np.isnan(align_to_calendar(cal, us, strict=True, max_stale_days=7).iloc[0])


def test_stress_sign_conventions():
    lv = pd.Series([100.0, 110.0])
    assert _transform(lv, "neg_logdiff_pct").iloc[1] < 0       # equity up -> stress down
    assert _transform(lv, "logdiff_pct").iloc[1] > 0           # INR per USD up -> depreciation
    assert np.isclose(_transform(pd.Series([7.0, 7.1]), "diff_bp").iloc[1], 10.0)
