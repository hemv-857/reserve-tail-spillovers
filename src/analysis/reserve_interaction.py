"""RQ2 / RQ3 (P2, P3): shock x lagged-buffer interactions, gross vs net, horse race, falsification, oil regime."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analysis.common import add_interactions, bootstrap_qr, coef_table, diff_test, load_frame, save_json
from src.models.bootstrap import summarise
from src.models.quantreg import design, pseudo_r2
from src.utils import Paths, get_logger, holm

PRIMARY_SHOCKS = ["vix", "brent"]


def interaction_spec(df: pd.DataFrame, cfg: dict, y: str, bcol: str, prefix: str = "x") -> list[str]:
    G = cfg["global_shocks"]
    inter = add_interactions(df, G, bcol, prefix)
    return G + inter + [bcol, f"lag_{y}"]


def run(cfg: dict, paths: Paths, df: pd.DataFrame | None = None) -> dict:
    log = get_logger("rq2", paths)
    df = load_frame(cfg, paths) if df is None else df
    G = cfg["global_shocks"]
    taus = cfg["quantiles"]
    tt = float(cfg["tail_tau"])
    B = cfg["buffers"]["names"]
    outcomes = [o for o in cfg["outcomes"] if o in df.columns]
    # common sample across all buffer models so that bootstrap draws are aligned (P3)
    need = [f"z_{b}" for b in B] + G + ["inr", "lag_inr"]
    df = df.dropna(subset=need).copy()
    results, rows, fits = {}, [], []
    for bi, b in enumerate(B):
        for oi, y in enumerate(outcomes):
            x = interaction_spec(df, cfg, y, f"z_{b}")
            t_use = taus if y == "inr" else [float(cfg["median_tau"]), tt]
            res = bootstrap_qr(df, y, x, t_use, cfg, seed_offset=500 + oi)  # same seed per outcome -> aligned draws
            results[(y, b)] = res
            ct = coef_table(res)
            ct.insert(0, "buffer", b)
            ct.insert(0, "outcome", y)
            rows.append(ct)
            d = df.dropna(subset=[y, *x])
            for ti, t in enumerate(t_use):
                fits.append({"outcome": y, "buffer": b, "tau": t,
                             "pseudo_r2": pseudo_r2(d[y].to_numpy(float), design(d, x), res["est"][ti], t)})
            log.info("interaction %s x %s done (n=%d)", y, b, res["n"])
    coefs = pd.concat(rows, ignore_index=True)
    coefs.to_csv(paths.tables / "rq2_interaction_coefficients.csv", index=False)
    pd.DataFrame(fits).to_csv(paths.tables / "rq2_pseudo_r2.csv", index=False)

    # P2: INR, tau = 0.95, B4 and B1, VIX and Brent interactions
    p2 = []
    for b in ("B4", "B1"):
        sub = coefs[(coefs.outcome == "inr") & (coefs.buffer == b) & (coefs.tau == tt)]
        for s in PRIMARY_SHOCKS:
            r = sub[sub["var"] == f"x_{s}_z_{b}"].iloc[0]
            p2.append({"buffer": b, "shock": s, "gamma": r.est, "se": r.se, "p": r.p, "lo": r.lo, "hi": r.hi})
    p2 = pd.DataFrame(p2)
    p2["p_holm"] = holm(p2["p"].to_numpy())
    p2["supports_H2"] = (p2["gamma"] < 0) & (p2["p_holm"] < 0.05)
    p2.to_csv(paths.tables / "P2.csv", index=False)

    # P3: gamma_B4 - gamma_B1 at tau = 0.95 (aligned draws)
    p3 = []
    for s in PRIMARY_SHOCKS:
        d = diff_test(results[("inr", "B4")], tt, f"x_{s}_z_B4", results[("inr", "B1")], tt, f"x_{s}_z_B1")
        p3.append({"shock": s, **d})
    p3 = pd.DataFrame(p3)
    p3["p_holm"] = holm(p3["p"].to_numpy())
    p3["supports_H3"] = (p3["est"] < 0) & (p3["p_holm"] < 0.05)
    p3.to_csv(paths.tables / "P3.csv", index=False)

    # Horse race (descriptive): both B1 and B4 interactions together, INR, tau 0.5 and 0.95
    hdf = df.copy()
    i1 = add_interactions(hdf, G, "z_B1")
    i4 = add_interactions(hdf, G, "z_B4")
    hx = G + i1 + i4 + ["z_B1", "z_B4", "lag_inr"]
    hres = bootstrap_qr(hdf, "inr", hx, [float(cfg["median_tau"]), tt], cfg, seed_offset=500)
    hr = coef_table(hres)
    hr.to_csv(paths.tables / "rq3_horse_race.csv", index=False)
    corr_b = float(df[["z_B1", "z_B4"]].corr().iloc[0, 1])

    # Falsification: future buffer (t + k) interactions, INR, B1 and B4
    fal = []
    for b in ("B1", "B4"):
        fdf = df.dropna(subset=[f"zlead_{b}"]).copy()
        x = interaction_spec(fdf, cfg, "inr", f"zlead_{b}")
        fres = bootstrap_qr(fdf, "inr", x, [tt], cfg, reps=int(cfg["bootstrap"]["reps_robustness"]), seed_offset=700)
        ct = coef_table(fres)
        ct.insert(0, "buffer", b)
        fal.append(ct)
    fal = pd.concat(fal, ignore_index=True)
    fal.to_csv(paths.tables / "rq3_falsification_future_buffer.csv", index=False)

    # Oil-regime triple interaction (exploratory)
    oil = []
    for b in ("B1", "B4"):
        odf = df.copy()
        x = interaction_spec(odf, cfg, "inr", f"z_{b}")
        odf["oil_x_b"] = odf["oil_shock"] * odf[f"z_{b}"]
        trip = []
        for s in PRIMARY_SHOCKS:
            odf[f"oil_{s}"] = odf["oil_shock"] * odf[s]
            odf[f"trip_{s}"] = odf["oil_shock"] * odf[s] * odf[f"z_{b}"]
            trip += [f"oil_{s}", f"trip_{s}"]
        x = x + ["oil_shock", "oil_x_b"] + trip
        ores = bootstrap_qr(odf, "inr", x, [tt], cfg, reps=int(cfg["bootstrap"]["reps_robustness"]), seed_offset=800)
        ct = coef_table(ores)
        ct.insert(0, "buffer", b)
        oil.append(ct)
    oil = pd.concat(oil, ignore_index=True)
    oil.to_csv(paths.tables / "rq3_oil_regime.csv", index=False)

    out = {"P2": p2.to_dict(orient="records"), "P3": p3.to_dict(orient="records"), "corr_zB1_zB4": corr_b,
           "n": int(results[("inr", "B1")]["n"]), "sample": [df.index.min(), df.index.max()]}
    save_json(out, paths.tables / "rq2_summary.json")
    log.info("P2:\n%s", p2.to_string())
    log.info("P3:\n%s", p3.to_string())
    return out
