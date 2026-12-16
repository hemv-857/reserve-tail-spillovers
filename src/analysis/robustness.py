"""Robustness checks (Plan 5.8). One row per check x statistic; anything overturning a primary result is flagged."""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd

from src.analysis.common import add_interactions, bootstrap_qr, coef_table, diff_test, point_qr
from src.analysis.rolling_connectedness import episode_test, rolling, system_frame
from src.features.shocks import make_model_frame
from src.models.qvar import select_lag
from src.utils import Paths, get_logger

SHOCKS = ["vix", "brent"]


def key_stats(df: pd.DataFrame, cfg: dict, check: str, reps: int, block: int, tail: float = 0.95,
              median: float = 0.5, shocks: list[str] | None = None, buffers=("B4", "B1"), extra_controls=(),
              buffer_prefix: str = "z_", seed_offset: int = 900) -> list[dict]:
    """Baseline tail/median slopes and P1-type difference; P2-type interactions for B4 and B1 (INR)."""
    G = cfg["global_shocks"] if shocks is None else shocks
    rows = []
    x = G + ["lag_inr", *extra_controls]
    res = bootstrap_qr(df, "inr", x, [median, tail], cfg, reps=reps, block=block, seed_offset=seed_offset)
    ct = coef_table(res)
    for s in (SHOCKS if shocks is None else shocks):
        r = ct[(ct.tau == tail) & (ct["var"] == s)].iloc[0]
        rows.append({"check": check, "stat": f"b_{s}({tail})", "est": r.est, "se": r.se, "p": r.p, "n": res["n"]})
        d = diff_test(res, tail, s, res, median, s)
        rows.append({"check": check, "stat": f"b_{s}({tail})-b_{s}({median})", "est": d["est"], "se": d["se"],
                     "p": d["p"], "n": res["n"]})
    for b in buffers:
        bcol = f"{buffer_prefix}{b}"
        if bcol not in df or df[bcol].dropna().nunique() < 10:
            continue
        d2 = df.copy()
        inter = add_interactions(d2, G, bcol)
        xi = G + inter + [bcol, "lag_inr", *extra_controls]
        r2 = bootstrap_qr(d2, "inr", xi, [tail], cfg, reps=reps, block=block, seed_offset=seed_offset + 1)
        c2 = coef_table(r2)
        for s in (SHOCKS if shocks is None else shocks):
            r = c2[c2["var"] == f"x_{s}_{bcol}"].iloc[0]
            rows.append({"check": check, "stat": f"g_{s}x{b}({tail})", "est": r.est, "se": r.se, "p": r.p,
                         "n": r2["n"]})
    return rows


def _frame(cfg: dict, paths: Paths, tag: str = "daily", substitute: dict | None = None,
           cfg_over: dict | None = None) -> pd.DataFrame:
    c = copy.deepcopy(cfg)
    for k, v in (cfg_over or {}).items():
        sect, key = k.split(".")
        c[sect][key] = v
    ch = pd.read_csv(paths.processed / f"{tag}.csv", index_col=0, parse_dates=True)
    for dst, src in (substitute or {}).items():
        ch[dst] = ch[src]
    return make_model_frame(c, paths, ch)


def run(cfg: dict, paths: Paths, df: pd.DataFrame) -> pd.DataFrame:
    log = get_logger("robustness", paths)
    reps = int(cfg["bootstrap"]["reps_robustness"])
    blk = int(cfg["bootstrap"]["block_length"])
    rows: list[dict] = []

    def add(check: str, frame: pd.DataFrame, **kw) -> None:
        try:
            rows.extend(key_stats(frame, cfg, check, kw.pop("reps", reps), kw.pop("block", blk), **kw))
            log.info("robustness: %s done", check)
        except Exception as exc:  # noqa: BLE001 - a failed check is reported, not hidden
            log.warning("robustness: %s failed: %s", check, exc)
            rows.append({"check": check, "stat": "not run", "note": str(exc)[:120]})

    add("0 Main specification (300 reps)", df)
    # 1 weekly
    wk = _frame(cfg, paths, "weekly", cfg_over={"buffers.zscore_min_periods": 100, "buffers.falsification_lead_days": 13})
    add("1 Weekly frequency", wk, block=4)
    # 2 same-day alignment
    add("2 Same-day alignment", _frame(cfg, paths, "daily_sameday"))
    # 3 alternative quantiles
    add("3a tau = 0.90", df, tail=0.90)
    add("3b tau = 0.99 (caution)", df, tail=0.99, buffers=())
    # 5 excluding COVID window
    cv = cfg["robustness"]["covid_exclude"]
    add("5 Excluding COVID window", df[(df.index < cv["start"]) | (df.index > cv["end"])])
    # 6 excluding 2026 / 2026 alone (baseline only, kernel SEs: too few tail observations to bootstrap blocks)
    add("6a Excluding 2026", df[df.index < "2026-01-01"])
    d26 = df[df.index >= "2026-01-01"]
    for s in (SHOCKS if len(d26) > 60 else []):
        b, se, n = point_qr(d26, "inr", cfg["global_shocks"] + ["lag_inr"], cfg["tail_tau"])
        j = 1 + cfg["global_shocks"].index(s)
        rows.append({"check": "6b 2026 only (kernel SE)", "stat": f"b_{s}(0.95)", "est": b[j], "se": se[j],
                     "p": np.nan, "n": n})
    # 7 global PC1 index
    add("7 Global risk index (PC1)", df, shocks=["pc1"])
    # 10 inflation-targeting split
    it = cfg["robustness"]["it_break"]
    add("10a Pre inflation targeting", df[df.index < it])
    add("10b Post inflation targeting", df[df.index >= it])
    # 11 falsification: future buffer
    add("11 Future buffer (falsification)", df, buffer_prefix="zlead_")
    # extra: block length sensitivity, lagged India VIX control, INR source
    for bl in cfg["bootstrap"]["block_lengths_sensitivity"]:
        add(f"12 Block length {bl}", df, block=int(bl))
    add("13 Lagged India VIX control", df, extra_controls=("lag_india_vix",))
    if "inr_yahoo" in pd.read_csv(paths.processed / "daily.csv", nrows=1).columns:
        add("14 INR from Yahoo INR=X (London close)", _frame(cfg, paths, substitute={"inr": "inr_yahoo"}))
    # 9 total return / peer panel: not available
    rows.append({"check": "9 Equity total return", "stat": "not run", "note": "TRI not available (DECISIONS D10)"})
    rows.append({"check": "15 Peer-EM panel", "stat": "not run", "note": "stretch goal cut (DECISIONS D12)"})
    out = pd.DataFrame(rows)
    out.to_csv(paths.tables / "robustness_long.csv", index=False)
    return out


def rolling_robustness(cfg: dict, paths: Paths, df: pd.DataFrame, main_p: int) -> pd.DataFrame:
    """Check 4: alternative windows, step and lag order for the P4 episode differences in GITSI(0.95)."""
    log = get_logger("robustness", paths)
    sysdf, names, glob, india = system_frame(cfg, df)
    q = cfg["qvar"]
    tt = float(cfg["tail_tau"])
    other_p = [p for p in q["lag_candidates"] if p != main_p][0]
    specs = [(int(q["window"]), int(q["step"]), main_p, "main", False)]
    specs += [(int(w), int(q["step"]), main_p, f"window {w}", False) for w in q["windows_sensitivity"]]
    specs += [(int(q["window"]), int(q["step_sensitivity"]), main_p, f"step {q['step_sensitivity']}", False),
              (int(q["window"]), int(q["step"]), other_p, f"lag order p={other_p}", False),
              (int(q["window"]), int(q["step"]), main_p, "centred residuals", True)]
    rows = []
    for w, st, p, label, centre in specs:
        roll = rolling(cfg, paths, sysdf, names, glob, india, p, w, st, taus=[tt], centre=centre)
        if centre:
            roll.to_csv(paths.tables / "rq4_rolling_centred.csv", index=False, date_format="%Y-%m-%d")
        e = episode_test(cfg, roll, "GITSI", tt, max(1, int(round(w / st))))
        e.insert(0, "spec", label)
        rows.append(e)
        log.info("rolling robustness %s done", label)
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(paths.tables / "robustness_rolling.csv", index=False)
    return out
