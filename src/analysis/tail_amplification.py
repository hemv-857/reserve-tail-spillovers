"""RQ1 / P1: baseline quantile regressions, quantile processes, tail-vs-median equality tests, OLS comparator."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.common import bootstrap_qr, coef_table, diff_test, load_frame, save_json
from src.models.quantreg import crossing_rate, ols, pseudo_r2, design
from src.utils import Paths, get_logger, holm


def run(cfg: dict, paths: Paths, df: pd.DataFrame | None = None) -> dict:
    log = get_logger("rq1", paths)
    df = load_frame(cfg, paths) if df is None else df
    G = cfg["global_shocks"]
    taus = cfg["quantiles"]
    tt, tm = float(cfg["tail_tau"]), float(cfg["median_tau"])
    outcomes = [o for o in cfg["outcomes"] if o in df.columns]
    out: dict = {"outcomes": outcomes, "sample": [df.index.min(), df.index.max()], "n": {}}
    coef_rows, eq_rows, ols_rows, fit_rows = [], [], [], []
    for k, y in enumerate(outcomes):
        x = G + [f"lag_{y}"]
        res = bootstrap_qr(df, y, x, taus, cfg, seed_offset=100 + k)
        ct = coef_table(res)
        ct.insert(0, "outcome", y)
        coef_rows.append(ct)
        out["n"][y] = res["n"]
        for s in G:
            d = diff_test(res, tt, s, res, tm, s)
            eq_rows.append({"outcome": y, "shock": s, "b_tail": res["est"][taus.index(tt), res["names"].index(s)],
                            "b_median": res["est"][taus.index(tm), res["names"].index(s)], **{f"diff_{a}": b for a, b in d.items()}})
        d = df.dropna(subset=[y, *x])
        b, se = ols(d, y, x)
        for j, n in enumerate(["const", *x]):
            ols_rows.append({"outcome": y, "var": n, "est": b[j], "se": se[j]})
        proc = pd.DataFrame(res["est"], index=taus, columns=res["names"])
        Y, X = d[y].to_numpy(float), design(d, x)
        for ti, t in enumerate(taus):
            fit_rows.append({"outcome": y, "tau": t, "pseudo_r2": pseudo_r2(Y, X, res["est"][ti], t)})
        out.setdefault("crossing_rate", {})[y] = crossing_rate(d, proc, x)
        log.info("%s: n=%d, crossing rate %.4f", y, res["n"], out["crossing_rate"][y])
    coefs = pd.concat(coef_rows, ignore_index=True)
    eq = pd.DataFrame(eq_rows)
    # P1: INR, VIX and Brent, Holm within family
    p1 = eq[(eq["outcome"] == "inr") & (eq["shock"].isin(["vix", "brent"]))].copy()
    p1["p_holm"] = holm(p1["diff_p"].to_numpy())
    p1["supports_H1"] = (p1["diff_est"] > 0) & (p1["p_holm"] < 0.05)
    # exploratory: Holm across the remaining equality tests, flagged as exploratory
    eq["p_holm_all"] = holm(eq["diff_p"].to_numpy())
    coefs.to_csv(paths.tables / "rq1_qr_coefficients.csv", index=False)
    eq.to_csv(paths.tables / "rq1_tail_vs_median.csv", index=False)
    p1.to_csv(paths.tables / "P1.csv", index=False)
    pd.DataFrame(ols_rows).to_csv(paths.tables / "rq1_ols.csv", index=False)
    pd.DataFrame(fit_rows).to_csv(paths.tables / "rq1_pseudo_r2.csv", index=False)
    out["P1"] = p1.to_dict(orient="records")
    out["shock_sd"] = df.attrs.get("shock_sd")
    save_json(out, paths.tables / "rq1_summary.json")
    log.info("P1:\n%s", p1[["shock", "b_tail", "b_median", "diff_est", "diff_p", "p_holm", "supports_H1"]].to_string())
    return out
