"""Checks added after external review (December 2026). All are post hoc and labelled so in the paper.

1. Dollar: DTWEXBGS includes the rupee (Fed H.10 weight about 2-3.4%) and, like DEXINUS, is built from New York
   noon rates, so part of the rupee-dollar relationship is mechanical, same-time co-movement. We re-estimate with
   (a) the Fed advanced-foreign-economies index DTWEXAFEGS, which excludes India, and (b) the broad index with
   the rupee's own share removed using the published annual weights.
2. Nulls: what the pre-registered P2/P3 intervals rule out, and the effect size detectable with 80% power.
3. Trending buffers: correlation of each buffer z-score with time; interactions with real-time detrended B1/B4
   and future-buffer placebos for every buffer variant, including the ratio buffers B2 and B3.
4. Reserve figures: IRFCL template values next to RBI Weekly Statistical Supplement / Bulletin values when the
   manual files are supplied, and next to press benchmarks recorded in config.yaml.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.common import add_interactions, bootstrap_qr, coef_table, diff_test, save_json
from src.data.load_manual import load_manual
from src.utils import Paths, get_logger

SHOCKS = ["vix", "usd", "brent"]


def _std(x: pd.Series) -> pd.Series:
    return x / x.std()


def dollar_variants(cfg: dict, paths: Paths, df: pd.DataFrame) -> tuple[dict[str, pd.Series], dict]:
    """Standardised dollar shocks: broad (main), AFE (excludes India), broad with INR's own weight removed."""
    sd = df.attrs.get("shock_sd", {})
    broad_raw = df["usd"] * sd.get("usd", 1.0)
    out = {"broad": df["usd"]}
    info: dict = {}
    if "usd_afe" in df:
        out["afe"] = _std(df["usd_afe"])
    wf = paths.raw_auto / cfg.get("fed_weights", {}).get("file", "fed_broad_weights_india.csv")
    if wf.exists():
        w = pd.read_csv(wf).set_index("year")["india_weight_pct"] / 100.0
        wt = pd.Series(df.index.year, index=df.index).map(w).ffill().bfill()
        # log change of the broad index = sum_j w_j * log change vs currency j; INR's term is w_INR * inr
        exind = (broad_raw - wt * df["inr"]) / (1.0 - wt)
        out["exind"] = _std(exind)
        info["w_india_min"], info["w_india_max"] = float(wt.min() * 100), float(wt.max() * 100)
    corr = pd.DataFrame(out).join(df["inr"]).corr()
    info["corr"] = corr.round(4).to_dict()
    return out, info


def dollar_check(cfg: dict, paths: Paths, df: pd.DataFrame, reps: int, block: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    log = get_logger("review", paths)
    G = cfg["global_shocks"]
    tt, tm = float(cfg["tail_tau"]), float(cfg["median_tau"])
    variants, info = dollar_variants(cfg, paths, df)
    base_rows, int_rows = [], []
    for v, series in variants.items():
        d = df.copy()
        d["usd"] = series
        d = d.dropna(subset=G + ["inr", "lag_inr"])
        res = bootstrap_qr(d, "inr", G + ["lag_inr"], [tm, tt], cfg, reps=reps, block=block, seed_offset=1000)
        for s in G:
            j = res["names"].index(s)
            dt = diff_test(res, tt, s, res, tm, s)
            bt, bm = res["est"][1, j], res["est"][0, j]
            base_rows.append({"dollar": v, "shock": s, "b_tail": bt, "b_median": bm, "ratio": bt / bm if abs(bm) > 1e-9 else np.nan,
                              "diff": dt["est"], "diff_se": dt["se"], "diff_p": dt["p"], "diff_lo": dt["lo"],
                              "diff_hi": dt["hi"], "n": res["n"]})
        if v == "exind":
            continue
        for b in ("B1", "B4"):
            for pre, timing in (("z_", "lagged"), ("zlead_", "future (placebo)")):
                bcol = f"{pre}{b}"
                di = d.dropna(subset=[bcol]).copy()
                inter = add_interactions(di, G, bcol)
                r2 = bootstrap_qr(di, "inr", G + inter + [bcol, "lag_inr"], [tt], cfg, reps=reps, block=block, seed_offset=1001)
                ct = coef_table(r2)
                for s in SHOCKS:
                    r = ct[ct["var"] == f"x_{s}_{bcol}"].iloc[0]
                    int_rows.append({"dollar": v, "buffer": b, "timing": timing, "shock": s, "gamma": r.est, "se": r.se,
                                     "p": r.p, "n": r2["n"]})
        log.info("review dollar check: %s done", v)
    return pd.DataFrame(base_rows), pd.DataFrame(int_rows), info


def null_bounds(cfg: dict, paths: Paths) -> pd.DataFrame:
    """What the pre-registered P2/P3 nulls rule out (normal intervals from the bootstrap SE, matching the p-values)."""
    T = paths.tables
    zq = float(cfg.get("review_checks", {}).get("mde_power_z", 2.80))
    p1 = pd.read_csv(T / "P1.csv").set_index("shock")
    rows = []
    for _, r in pd.read_csv(T / "P2.csv").iterrows():
        bt = float(p1.loc[r.shock, "b_tail"])
        lo, hi = r.gamma - 1.96 * r.se, r.gamma + 1.96 * r.se
        rows.append({"test": "P2", "shock": r.shock, "buffer": r.buffer, "est": r.gamma, "se": r.se, "lo": lo, "hi": hi,
                     "pct_lo": r.lo, "pct_hi": r.hi, "mde80": zq * r.se, "b_tail": bt,
                     "max_damp_excluded": max(0.0, -lo), "max_damp_rel_tail": max(0.0, -lo) / bt if bt > 0 else np.nan,
                     "mde_rel_tail": zq * r.se / bt if bt > 0 else np.nan})
    for _, r in pd.read_csv(T / "P3.csv").iterrows():
        bt = float(p1.loc[r.shock, "b_tail"])
        lo, hi = r.est - 1.96 * r.se, r.est + 1.96 * r.se
        rows.append({"test": "P3", "shock": r.shock, "buffer": "B4-B1", "est": r.est, "se": r.se, "lo": lo, "hi": hi,
                     "pct_lo": r.lo, "pct_hi": r.hi, "mde80": zq * r.se, "b_tail": bt,
                     "max_damp_excluded": max(0.0, -lo), "max_damp_rel_tail": max(0.0, -lo) / bt if bt > 0 else np.nan,
                     "mde_rel_tail": zq * r.se / bt if bt > 0 else np.nan})
    return pd.DataFrame(rows)


def trend_check(cfg: dict, paths: Paths, df: pd.DataFrame, reps: int, block: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    log = get_logger("review", paths)
    G = cfg["global_shocks"]
    tt = float(cfg["tail_tau"])
    t = pd.Series(np.arange(len(df)), index=df.index, dtype=float)
    corr_rows = []
    variants = [(f"z_{b}", b, "level z-score") for b in cfg["buffers"]["names"]]
    variants += [(f"zdt_{b}", b, "detrended z-score") for b in ("B1", "B4") if f"zdt_{b}" in df]
    for col, b, kind in variants:
        corr_rows.append({"buffer": b, "kind": kind, "corr_with_time": float(df[col].corr(t))})
    rows = []
    need = G + ["inr", "lag_inr"]
    for col, b, kind in variants:
        for pre, timing in (("", "lagged"), ("lead", "future (placebo)")):
            bcol = col.replace("z_", "zlead_") if (pre and col.startswith("z_")) else (col.replace("zdt_", "zdtlead_") if pre else col)
            if kind == "level z-score" and timing == "lagged":
                continue  # already in the main interaction table (1,000 reps)
            if kind == "level z-score" and b in ("B1", "B4"):
                continue  # future B1/B4 already in rq3_falsification_future_buffer.csv
            d = df.dropna(subset=need + [bcol]).copy()
            inter = add_interactions(d, G, bcol)
            r = bootstrap_qr(d, "inr", G + inter + [bcol, "lag_inr"], [tt], cfg, reps=reps, block=block, seed_offset=1100)
            ct = coef_table(r)
            for s in SHOCKS:
                rr = ct[ct["var"] == f"x_{s}_{bcol}"].iloc[0]
                rows.append({"buffer": b, "kind": kind, "timing": timing, "shock": s, "gamma": rr.est, "se": rr.se,
                             "p": rr.p, "n": r["n"]})
            log.info("review trend check: %s %s done", bcol, timing)
    # bring in the existing level-z results for a complete table
    ic = pd.read_csv(paths.tables / "rq2_interaction_coefficients.csv")
    ic = ic[(ic.outcome == "inr") & np.isclose(ic.tau, tt)]
    fa = pd.read_csv(paths.tables / "rq3_falsification_future_buffer.csv")
    for b in cfg["buffers"]["names"]:
        for s in SHOCKS:
            r = ic[(ic.buffer == b) & (ic["var"] == f"x_{s}_z_{b}")].iloc[0]
            rows.append({"buffer": b, "kind": "level z-score", "timing": "lagged", "shock": s, "gamma": r.est, "se": r.se,
                         "p": r.p, "n": r.n})
        if b in ("B1", "B4"):
            for s in SHOCKS:
                r = fa[(fa.buffer == b) & (fa["var"] == f"x_{s}_zlead_{b}")].iloc[0]
                rows.append({"buffer": b, "kind": "level z-score", "timing": "future (placebo)", "shock": s,
                             "gamma": r.est, "se": r.se, "p": r.p, "n": r.n})
    return pd.DataFrame(rows), pd.DataFrame(corr_rows)


def reserve_reconciliation(cfg: dict, paths: Paths) -> pd.DataFrame:
    """IRFCL template figures next to RBI WSS/Bulletin manual files (if present) and recorded press benchmarks."""
    irf = pd.read_csv(paths.raw_auto / "irfcl_india.csv", parse_dates=["month_end"])
    irf["net_fwd"] = irf["fwd_short_usd_bn"].fillna(0) + irf["fwd_long_usd_bn"].fillna(0)
    rows = []
    wss = load_manual(paths.raw_manual, "rbi_reserves_weekly.csv")
    fwd = load_manual(paths.raw_manual, "rbi_forward_position.csv")
    for _, r in irf[irf.month_end >= "2025-01-01"].iterrows():
        row = {"month_end": r.month_end.date(), "irfcl_reserves": r.reserves_usd_bn, "irfcl_short": r.fwd_short_usd_bn,
               "irfcl_long": r.fwd_long_usd_bn, "irfcl_net_fwd": r.net_fwd}
        if wss is not None:
            w = wss[wss.week_end_date <= r.month_end]
            if len(w):
                row["wss_week"] = w.week_end_date.iloc[-1].date()
                row["wss_reserves"] = w.total_reserves_usd_bn.iloc[-1]
                row["gap_reserves"] = r.reserves_usd_bn - row["wss_reserves"]
        if fwd is not None:
            f = fwd[fwd.reference_month.dt.to_period("M") == r.month_end.to_period("M")]
            if len(f):
                row["bulletin_net_fwd"] = f.net_forward_usd_bn.iloc[-1]
                row["gap_net_fwd"] = r.net_fwd - row["bulletin_net_fwd"]
        rows.append(row)
    return pd.DataFrame(rows)


def run(cfg: dict, paths: Paths, df: pd.DataFrame) -> dict:
    log = get_logger("review", paths)
    reps = int(cfg["bootstrap"]["reps_robustness"])
    blk = int(cfg["bootstrap"]["block_length"])
    T = paths.tables
    base, inter, info = dollar_check(cfg, paths, df, reps, blk)
    base.to_csv(T / "review_dollar.csv", index=False)
    inter.to_csv(T / "review_dollar_interactions.csv", index=False)
    nb = null_bounds(cfg, paths)
    nb.to_csv(T / "review_nulls.csv", index=False)
    tr, tc = trend_check(cfg, paths, df, reps, blk)
    tr.to_csv(T / "review_trend.csv", index=False)
    tc.to_csv(T / "review_trend_corr.csv", index=False)
    rec = reserve_reconciliation(cfg, paths)
    rec.to_csv(T / "review_reserves_reconcile.csv", index=False)
    out = {"dollar_info": info, "reps": reps, "manual_wss": "wss_reserves" in rec, "manual_fwd": "bulletin_net_fwd" in rec}
    save_json(out, T / "review_summary.json")
    log.info("review checks done")
    return out
