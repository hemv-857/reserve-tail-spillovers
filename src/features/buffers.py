"""Reserve buffers B1-B4 with publication-date handling and expanding-window z-scores (Plan 4.3, 4.5).

Every monthly/quarterly observation gets a `known_from` date (reference period end + publication lag, or the
actual publication date when a manual file provides it). On Indian trading day t the buffer equals the latest
value with known_from strictly before t, i.e. information available at the end of t-1.

B1 headline reserves (USD bn)
B2 import cover = reserves / trailing-12-month average monthly imports (months)
B3 reserves / short-term external debt (ratio)
B4 net-of-forward reserves = reserves + net forward position (USD bn; net forward < 0 when RBI is net short USD)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.data.load_manual import load_manual
from src.utils import Paths, get_logger


def known_series(calendar: pd.DatetimeIndex, known_from: pd.Series, values: pd.Series) -> pd.Series:
    """Value known on each calendar day t: latest value whose known_from date is strictly before t."""
    right = pd.DataFrame({"kf": pd.to_datetime(known_from).astype("datetime64[ns]").to_numpy(),
                          "v": np.asarray(values, dtype=float)})
    right = right.dropna().sort_values("kf").drop_duplicates("kf", keep="last")
    left = pd.DataFrame({"t": calendar.astype("datetime64[ns]")})
    m = pd.merge_asof(left, right, left_on="t", right_on="kf", direction="backward", allow_exact_matches=False)
    return pd.Series(m["v"].to_numpy(), index=calendar)


def expanding_z(x: pd.Series, min_periods: int) -> pd.Series:
    """z_t = (x_t - mean(x_s, s < t)) / sd(x_s, s < t): moments use only data up to t-1."""
    mu = x.expanding(min_periods=min_periods).mean().shift(1)
    sd = x.expanding(min_periods=min_periods).std().shift(1)
    return (x - mu) / sd


def raw_buffer_inputs(cfg: dict, paths: Paths) -> dict[str, pd.DataFrame]:
    """Monthly/quarterly inputs with known_from dates. Manual files override API downloads."""
    log = get_logger("buffers", paths)
    src = cfg["buffers_sources"]
    out: dict[str, pd.DataFrame] = {}

    irf = pd.read_csv(paths.raw_auto / "irfcl_india.csv", parse_dates=["month_end"])
    lag_irf = pd.Timedelta(days=int(src["irfcl"]["publication_lag_days"]))
    wk = load_manual(paths.raw_manual, src["weekly_reserves_manual"])
    if wk is not None:
        out["reserves"] = pd.DataFrame({
            "known_from": wk["week_end_date"] + pd.Timedelta(days=int(src["weekly_reserves_publication_lag_days"])),
            "value": wk["total_reserves_usd_bn"]})
        log.info("B1 reserves: manual weekly RBI WSS file")
    else:
        out["reserves"] = pd.DataFrame({"known_from": irf["month_end"] + lag_irf, "value": irf["reserves_usd_bn"]})

    fwd_manual = load_manual(paths.raw_manual, "rbi_forward_position.csv")
    if fwd_manual is not None:
        out["net_forward"] = pd.DataFrame({"known_from": fwd_manual["publication_date"],
                                           "value": fwd_manual["net_forward_usd_bn"]})
        log.info("B4 forward book: manual RBI Bulletin file")
    else:
        short = irf["fwd_short_usd_bn"].copy()
        first_short = short.first_valid_index()
        # Months before the first reported short position are treated as nil (DECISIONS D13).
        before = short.index < (first_short if first_short is not None else len(short))
        short[before] = short[before].fillna(0.0)
        long_ = irf["fwd_long_usd_bn"].fillna(0.0)
        out["net_forward"] = pd.DataFrame({"known_from": irf["month_end"] + lag_irf, "value": short + long_})
        out["net_forward_parts"] = pd.DataFrame({"month_end": irf["month_end"], "short": short, "long": long_})

    imp_manual = load_manual(paths.raw_manual, "imports_monthly.csv")
    imp = imp_manual if imp_manual is not None else pd.read_csv(paths.raw_auto / "imports_monthly.csv", parse_dates=["month"])
    imp = imp.sort_values("month")
    trail = imp["imports_usd_bn"].rolling(int(cfg["buffers"]["imports_trailing_months"]),
                                          min_periods=int(cfg["buffers"]["imports_trailing_months"])).mean()
    out["imports_avg"] = pd.DataFrame({"known_from": imp["month"] + pd.Timedelta(days=int(src["imts"]["publication_lag_days"])),
                                       "value": trail})

    std_manual = load_manual(paths.raw_manual, "short_term_ext_debt.csv")
    if std_manual is not None:
        out["std"] = pd.DataFrame({"known_from": std_manual["publication_date"],
                                   "value": std_manual["std_residual_maturity_usd_bn"]})
        log.info("B3: manual residual-maturity short-term debt file")
    else:
        std = pd.read_csv(paths.raw_auto / "short_term_ext_debt.csv", parse_dates=["quarter_end"])
        out["std"] = pd.DataFrame({"known_from": std["quarter_end"] + pd.Timedelta(days=int(src["qeds"]["publication_lag_days"])),
                                   "value": std["std_usd_bn"]})
    return out


def build_buffers(cfg: dict, paths: Paths, calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """Daily buffer levels (known at t-1), their expanding z-scores, and k-day-ahead (future) z-scores."""
    inp = raw_buffer_inputs(cfg, paths)
    k = {name: known_series(calendar, df["known_from"], df["value"])
         for name, df in inp.items() if "known_from" in df}
    lev = pd.DataFrame(index=calendar)
    lev["B1"] = k["reserves"]
    lev["B2"] = k["reserves"] / k["imports_avg"]
    lev["B3"] = k["reserves"] / k["std"]
    lev["B4"] = k["reserves"] + k["net_forward"]
    lev["net_forward"] = k["net_forward"]
    mp = int(cfg["buffers"]["zscore_min_periods"])
    lead = int(cfg["buffers"]["falsification_lead_days"])
    out = lev.add_prefix("lvl_")
    for b in cfg["buffers"]["names"]:
        z = expanding_z(lev[b], mp)
        out[f"z_{b}"] = z
        out[f"zlead_{b}"] = z.shift(-lead)  # FUTURE buffer: falsification only, never used in main models
    # Detrended buffers (review check): log level minus its trailing one-year mean of the *known* series, so the
    # trend is removed in real time (no future data); then the same expanding z-score.
    w = int(cfg.get("review_checks", {}).get("detrend_window_days", 252))
    for b in ("B1", "B4"):
        lg = np.log(lev[b].where(lev[b] > 0))
        dt = lg - lg.rolling(w, min_periods=w).mean()
        zdt = expanding_z(dt, mp)
        out[f"zdt_{b}"] = zdt
        out[f"zdtlead_{b}"] = zdt.shift(-lead)
    return out
