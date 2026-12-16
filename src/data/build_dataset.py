"""Build the aligned daily and weekly datasets (Plan Sections 4.3 and 4.5).

Timing rule. Rows are Indian trading days t (days with a Nifty 50 close). Every variable enters row t with the
last value known at the Indian close on t:
  * india_close series: the value dated t;
  * us_close / london_close series: the last value dated strictly before t (merge_asof, allow_exact_matches=False).
Changes are taken between consecutive Indian trading days, so moves over weekends and holidays cumulate.
The "same-day" sensitivity uses the last global value dated on or before t.
Stress signs: INR depreciation (+ = weaker rupee), yield change (+ = up), Nifty stress = -return.
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from src.data.load_manual import load_auto_series, load_manual
from src.utils import Paths, get_logger, get_paths, load_config

LEVEL_COLS = ["vix", "us10y", "usd", "brent", "inr", "india10y", "nifty", "india_vix"]


def align_to_calendar(calendar: pd.DatetimeIndex, series: pd.DataFrame, strict: bool,
                      max_stale_days: int) -> pd.Series:
    """Last observation of `series` (columns date, value) known on each calendar date.

    strict=True  -> uses observations dated strictly before the calendar date.
    strict=False -> uses observations dated on or before the calendar date.
    Observations older than `max_stale_days` calendar days are treated as missing.
    """
    left = pd.DataFrame({"t": calendar})
    right = series[["date", "value"]].dropna().rename(columns={"date": "obs_date"}).sort_values("obs_date")
    right["obs_date"] = right["obs_date"].astype("datetime64[ns]")
    left["t"] = left["t"].astype("datetime64[ns]")
    m = pd.merge_asof(left, right, left_on="t", right_on="obs_date", direction="backward",
                      allow_exact_matches=not strict)
    stale = (m["t"] - m["obs_date"]).dt.days > max_stale_days
    m.loc[stale, "value"] = np.nan
    return pd.Series(m["value"].to_numpy(), index=calendar)


def _transform(level: pd.Series, how: str) -> pd.Series:
    if how == "diff":
        return level.diff()
    if how == "diff_bp":
        return 100.0 * level.diff()
    if how == "logdiff_pct":
        return 100.0 * np.log(level).diff()
    if how == "neg_logdiff_pct":
        return -100.0 * np.log(level).diff()
    raise ValueError(f"unknown transform {how}")


def load_inputs(cfg: dict, paths: Paths) -> dict[str, tuple[pd.DataFrame, str, str]]:
    """Return {name: (frame[date,value], timing, provenance)} preferring manual files where configured."""
    log = get_logger("build", paths)
    out: dict[str, tuple[pd.DataFrame, str, str]] = {}
    for name, spec in cfg["series"].items():
        manual = spec.get("manual_file")
        mdf = load_manual(paths.raw_manual, manual) if manual else None
        if mdf is not None:
            value_col = {"inr_reference_rate.csv": "inr_per_usd", "india_10y_yield.csv": "yield_pct"}.get(manual, "close")
            df = mdf.rename(columns={"date": "date", value_col: "value"})[["date", "value"]]
            out[name] = (df, spec.get("manual_timing", spec["timing"]), f"manual:{manual}")
            if name == "nifty" and "tri_close" in mdf.columns:
                out["nifty_tri"] = (mdf.rename(columns={"tri_close": "value"})[["date", "value"]], "india_close",
                                    f"manual:{manual}:tri_close")
            continue
        adf = load_auto_series(paths.raw_auto, name)
        if adf is not None:
            out[name] = (adf[["date", "value"]], spec["timing"], f"{adf['source'].iloc[0]}:{adf['source_id'].iloc[0]}")
        else:
            log.warning("series %s unavailable (no manual file, no download)", name)
    return out


def build_levels(cfg: dict, inputs: dict, same_day: bool = False, freq: str = "D") -> pd.DataFrame:
    """Aligned levels on the Indian trading calendar (daily) or its weekly (last trading day of week) subset."""
    nifty = inputs["nifty"][0]
    cal = pd.DatetimeIndex(nifty["date"].sort_values().unique())
    hist_start = pd.Timestamp(cfg["sample"]["buffer_history_start"])
    cal = cal[(cal >= hist_start) & (cal <= pd.Timestamp(cfg["sample"]["end"]))]
    if freq == "W":
        s = pd.Series(cal, index=cal)
        cal = pd.DatetimeIndex(s.groupby(s.index.to_period("W-FRI")).max().to_numpy())
    max_stale = int(cfg["max_ffill_days"]) + 2 if freq == "D" else 10
    levels = {}
    for name, (df, timing, _) in inputs.items():
        strict = timing in ("us_close", "london_close") and not same_day
        levels[name] = align_to_calendar(cal, df, strict=strict, max_stale_days=max_stale)
    return pd.DataFrame(levels, index=cal).rename_axis("date")


def levels_to_changes(cfg: dict, levels: pd.DataFrame) -> pd.DataFrame:
    """Stress-signed changes. Outcome names: inr, gsec, nifty; global: vix, us10y, usd, brent."""
    tr = cfg["transform"]
    ch = pd.DataFrame(index=levels.index)
    for name in ("vix", "us10y", "usd", "usd_afe", "brent", "inr", "inr_yahoo", "nifty", "india_vix"):
        if name in levels:
            ch[name] = _transform(levels[name], tr[name])
    if "india10y" in levels and levels["india10y"].notna().sum() > 250:
        ch["gsec"] = _transform(levels["india10y"], tr["india10y"])
    if "nifty_tri" in levels:
        ch["nifty_tri"] = _transform(levels["nifty_tri"], "neg_logdiff_pct")
    return ch


def build(cfg: dict, paths: Paths) -> dict[str, pd.DataFrame]:
    log = get_logger("build", paths)
    inputs = load_inputs(cfg, paths)
    for k, (df, timing, prov) in inputs.items():
        log.info("input %-10s %-12s %s  %s..%s", k, timing, prov, df["date"].min().date(), df["date"].max().date())
    out = {}
    for tag, same_day, freq in (("daily", False, "D"), ("daily_sameday", True, "D"), ("weekly", False, "W")):
        lv = build_levels(cfg, inputs, same_day=same_day, freq=freq)
        ch = levels_to_changes(cfg, lv)
        df = lv.add_prefix("lvl_").join(ch)
        df.to_csv(paths.processed / f"{tag}.csv", date_format="%Y-%m-%d")
        out[tag] = df
        log.info("%s: %d rows, columns %s", tag, len(df), list(ch.columns))
    prov = pd.DataFrame([(k, t, p) for k, (_, t, p) in inputs.items()], columns=["series", "timing", "source"])
    prov.to_csv(paths.processed / "provenance.csv", index=False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    build(cfg, get_paths(cfg, args.synthetic))


if __name__ == "__main__":
    main()
