"""Synthetic data with the same file schemas as the real inputs (`--synthetic` mode).

The data-generating process has known features so that the pipeline can be checked end to end:
- Indian outcomes load on global shocks with location-scale errors, so tail (tau = 0.95) slopes exceed
  median slopes (tail amplification is TRUE by construction for VIX).
- The INR loading on VIX shrinks with the lagged net buffer (dampening is TRUE for B4 by construction).
- US and Indian calendars differ (random Indian holidays), so alignment code is exercised.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils import Paths, get_logger, get_paths, load_config, rng


def generate(cfg: dict, paths: Paths) -> None:
    log = get_logger("synthetic", paths)
    g = rng(cfg, 7)
    n = int(cfg["synthetic"]["n_days"])
    us_days = pd.bdate_range(cfg["synthetic"]["start"], periods=n)
    india_days = us_days[g.random(n) > 0.04]  # ~4% Indian holidays

    # Monthly buffers: reserves trend up; forward book swings; imports and ST debt grow
    months = pd.date_range(us_days[0] - pd.DateOffset(years=3), us_days[-1], freq="ME")
    m = len(months)
    reserves = 250 + np.cumsum(g.normal(2.0, 6.0, m))
    fwd_short = -np.clip(np.cumsum(g.normal(0, 3.0, m)) + 10, 0, None)
    fwd_long = np.clip(np.cumsum(g.normal(0, 2.0, m)) + 5, 0, None)
    imports = 30 + np.cumsum(g.normal(0.15, 1.0, m)).clip(-20, None)
    net = reserves + fwd_short + fwd_long
    znet_m = pd.Series((net - net.mean()) / net.std(), index=months)

    # Global shocks (US calendar), fat tails
    T = len(us_days)
    e = g.standard_t(4, size=(T, 4)) * np.array([1.5, 5.0, 0.3, 2.0])
    e[:, 2] += 0.15 * e[:, 0] / 1.5   # dollar co-moves with VIX
    levels = {
        "vix": np.clip(18 + np.cumsum(e[:, 0]) * 0.3, 9, 80),
        "us10y": 2.5 + np.cumsum(e[:, 1]) / 100 * 0.3,
        "usd": 100 * np.exp(np.cumsum(e[:, 2]) / 100),
        "brent": 70 * np.exp(np.cumsum(e[:, 3]) / 100 * 0.8),
    }
    us = pd.DataFrame(levels, index=us_days)
    dus = pd.DataFrame({"vix": us["vix"].diff(), "us10y": us["us10y"].diff() * 100,
                        "usd": 100 * np.log(us["usd"]).diff(), "brent": 100 * np.log(us["brent"]).diff()}).fillna(0)
    sdu = dus.std()
    # shocks dated d hit India on the next Indian day: build India-day outcomes from cumulated US changes
    dus_cum = dus.cumsum()
    prev_us = dus_cum.reindex(india_days - pd.Timedelta(days=1), method="ffill").to_numpy()
    shock = np.vstack([np.zeros(4), np.diff(prev_us, axis=0)]) / sdu.to_numpy()
    zb = znet_m.reindex(india_days - pd.DateOffset(months=2), method="ffill").fillna(0).to_numpy()
    u = g.standard_t(5, size=(len(india_days), 3))
    vixs, brs = shock[:, 0], shock[:, 3]
    # INR: location-scale in VIX (tail amplification) with scale dampened by buffer
    zbc = np.clip(zb, -2, 2)
    scale_inr = 0.25 * (1 + 0.35 * np.tanh(vixs) * np.exp(-0.4 * zbc))   # slope rises with tau; buffer shrinks it
    inr_ret = 0.10 * vixs + 0.05 * shock[:, 2] + 0.04 * brs + scale_inr * u[:, 0] * 0.6
    gsec_bp = 1.5 * shock[:, 1] + 0.8 * brs + 3.0 * (1 + 0.3 * np.tanh(vixs)) * u[:, 1] * 0.5
    nifty_stress = 0.45 * vixs + 0.1 * brs + 0.8 * (1 + 0.4 * np.tanh(vixs)) * u[:, 2] * 0.7

    def save(name: str, dates, values, extra=None) -> None:
        df = pd.DataFrame({"date": dates, "value": values})
        if extra is not None:
            df = df.assign(**extra)
        df.to_csv(paths.raw_auto / f"{name}.csv", index=False, date_format="%Y-%m-%d")

    for k in ("vix", "us10y", "usd", "brent"):
        save(k, us_days, us[k].to_numpy(), {"source": "synthetic", "source_id": k})
    # INR is written as the FBIL-style manual file (India-close timing), exercising the manual-file path
    pd.DataFrame({"date": india_days, "inr_per_usd": 45 * np.exp(np.cumsum(inr_ret) / 100)}).to_csv(
        paths.raw_manual / "inr_reference_rate.csv", index=False, date_format="%Y-%m-%d")
    save("nifty", india_days, 5000 * np.exp(-np.cumsum(nifty_stress) / 100), {"source": "synthetic", "source_id": "nifty"})
    save("india_vix", india_days, np.clip(20 + np.cumsum(g.normal(0, 0.8, len(india_days))) * 0.2, 10, 70),
         {"source": "synthetic", "source_id": "india_vix"})
    pd.DataFrame({"date": india_days, "yield_pct": 7.5 + np.cumsum(gsec_bp) / 100}).to_csv(
        paths.raw_manual / "india_10y_yield.csv", index=False, date_format="%Y-%m-%d")
    pd.DataFrame({"month_end": months, "reserves_usd_bn": reserves, "fwd_long_usd_bn": fwd_long,
                  "fwd_short_usd_bn": fwd_short}).to_csv(paths.raw_auto / "irfcl_india.csv", index=False,
                                                         date_format="%Y-%m-%d")
    pd.DataFrame({"month": months, "imports_usd_bn": imports}).to_csv(paths.raw_auto / "imports_monthly.csv",
                                                                       index=False, date_format="%Y-%m-%d")
    q = months[months.month % 3 == 0]
    pd.DataFrame({"quarter_end": q, "std_usd_bn": np.linspace(40, 150, len(q)) + g.normal(0, 3, len(q))}).to_csv(
        paths.raw_auto / "short_term_ext_debt.csv", index=False, date_format="%Y-%m-%d")
    log.info("synthetic data written to %s (%d US days, %d Indian days)", paths.raw_auto.parent, T, len(india_days))


def synthetic_config(cfg: dict) -> dict:
    """Shift the sample window to the synthetic calendar."""
    c = {**cfg, "sample": dict(cfg["sample"])}
    start = pd.Timestamp(cfg["synthetic"]["start"])
    end = pd.bdate_range(start, periods=int(cfg["synthetic"]["n_days"]))[-1]
    c["sample"]["buffer_history_start"] = str((start - pd.DateOffset(years=3)).date())
    c["sample"]["start"] = str((start + pd.DateOffset(years=2)).date())
    c["sample"]["end"] = str(end.date())
    return c


if __name__ == "__main__":
    c = load_config()
    generate(c, get_paths(c, synthetic=True))
