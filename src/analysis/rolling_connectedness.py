"""RQ4 / P4: static and rolling quantile connectedness; GITSI episode tests with HAC errors."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from joblib import Parallel, delayed

from src.analysis.common import load_frame, save_json
from src.models.connectedness import gfevd, indices
from src.models.qvar import fit_var, select_lag
from src.utils import Paths, get_logger, holm


def system_frame(cfg: dict, df: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str], list[str]]:
    """Stress-signed system, standardised to unit variance (connectedness is scale invariant)."""
    q = cfg["qvar"]
    names = [v for v in q["system"] if v in df.columns]
    glob = [v for v in q["global"] if v in names]
    india = [v for v in q["india"] if v in names]
    s = df[names].dropna()
    return (s - s.mean()) / s.std(), names, glob, india


def _window_stats(y: np.ndarray, p: int, taus: list[float], H: int, names, glob, india, centre: bool = False) -> list[dict]:
    out = []
    for t in taus:
        fit = fit_var(y, p, t, centre=centre)
        th = gfevd(fit.phi, fit.sigma, H)
        idx = indices(th, names, glob, india)
        # GITSI decomposed by global source
        ii = [names.index(v) for v in india]
        for g in glob:
            idx[f"G2I_{g}"] = 100.0 * th[ii, names.index(g)].sum() / len(ii)
        for i in india:  # global share in each Indian variable
            idx[f"GLOBAL_TO_{i}"] = 100.0 * th[names.index(i), [names.index(g) for g in glob]].sum()
        idx["tau"] = t
        out.append(idx)
    return out


def rolling(cfg: dict, paths: Paths, sysdf: pd.DataFrame, names, glob, india, p: int, window: int, step: int,
            taus: list[float] | None = None, centre: bool = False) -> pd.DataFrame:
    """Rolling-window QVAR connectedness; cached on disk by a hash of inputs and settings."""
    log = get_logger("rq4", paths)
    taus = taus or cfg["qvar"]["taus"]
    H = int(cfg["qvar"]["horizon"])
    key = hashlib.sha1(json.dumps([names, p, window, step, taus, H, str(sysdf.index[0]), str(sysdf.index[-1]),
                                   float(sysdf.to_numpy().sum())] + (["centre"] if centre else [])).encode()).hexdigest()[:12]
    cache = paths.cache / f"rolling_{window}_{step}_{p}{'_c' if centre else ''}_{key}.csv"
    if cache.exists():
        return pd.read_csv(cache, parse_dates=["date"])
    y = sysdf.to_numpy()
    ends = list(range(window, len(y) + 1, step))
    if ends[-1] != len(y):
        ends.append(len(y))
    res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=8)(
        delayed(_window_stats)(y[e - window:e], p, taus, H, names, glob, india, centre) for e in ends)
    rows = []
    for e, lst in zip(ends, res):
        for r in lst:
            r["date"] = sysdf.index[e - 1]
            rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(cache, index=False, date_format="%Y-%m-%d")
    log.info("rolling window=%d step=%d p=%d: %d windows", window, step, p, len(ends))
    return out


def episode_dummies(cfg: dict, dates: pd.Series) -> pd.DataFrame:
    out = pd.DataFrame(index=dates.index)
    for k, e in cfg["episodes"].items():
        end = dates.max() if e["end"] == "latest" else pd.Timestamp(e["end"])
        out[k] = ((dates >= pd.Timestamp(e["start"])) & (dates <= end)).astype(float)
    return out


def episode_test(cfg: dict, roll: pd.DataFrame, col: str, tau: float, lags: int) -> pd.DataFrame:
    """Regress the rolling index on episode dummies with Newey-West errors; coefficient = episode - baseline."""
    r = roll[roll["tau"] == tau].reset_index(drop=True)
    D = episode_dummies(cfg, r["date"])
    keep = [c for c in D.columns if D[c].sum() > 0]
    X = sm.add_constant(D[keep])
    fit = sm.OLS(r[col].to_numpy(), X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    rows = []
    for k in cfg["episodes"]:
        if k in keep:
            rows.append({"episode": k, "label": cfg["episodes"][k]["label"], "baseline_mean": fit.params["const"],
                         "episode_mean": fit.params["const"] + fit.params[k], "diff": fit.params[k],
                         "se_hac": fit.bse[k], "p": fit.pvalues[k], "n_windows": int(D[k].sum())})
        else:
            rows.append({"episode": k, "label": cfg["episodes"][k]["label"], "n_windows": 0})
    return pd.DataFrame(rows)


def run(cfg: dict, paths: Paths, df: pd.DataFrame | None = None) -> dict:
    log = get_logger("rq4", paths)
    df = load_frame(cfg, paths) if df is None else df
    q = cfg["qvar"]
    sysdf, names, glob, india = system_frame(cfg, df)
    p, sic = select_lag(sysdf.to_numpy(), q["lag_candidates"])
    log.info("QVAR system %s; lag order p=%d (SIC %s)", names, p, {k: round(v, 4) for k, v in sic.items()})

    # full-sample (static) connectedness tables
    static = {}
    for t in q["taus"]:
        fit = fit_var(sysdf.to_numpy(), p, t)
        th = gfevd(fit.phi, fit.sigma, int(q["horizon"]))
        static[t] = pd.DataFrame(100 * th, index=names, columns=names)
        static[t].to_csv(paths.tables / f"rq4_static_gfevd_tau{t:.2f}.csv")
    static_idx = pd.DataFrame([{**indices(static[t].to_numpy() / 100, names, glob, india), "tau": t} for t in q["taus"]])
    static_idx.to_csv(paths.tables / "rq4_static_indices.csv", index=False)
    # robustness: centred quantile residuals in Sigma(tau) (Urjasz 2026)
    cen = []
    for t in q["taus"]:
        fc = fit_var(sysdf.to_numpy(), p, t, centre=True)
        cen.append({**indices(gfevd(fc.phi, fc.sigma, int(q["horizon"])), names, glob, india), "tau": t})
    pd.DataFrame(cen).to_csv(paths.tables / "rq4_static_indices_centred.csv", index=False)
    ols_fit = fit_var(sysdf.to_numpy(), p, None)
    ols_idx = indices(gfevd(ols_fit.phi, ols_fit.sigma, int(q["horizon"])), names, glob, india)

    roll = rolling(cfg, paths, sysdf, names, glob, india, p, int(q["window"]), int(q["step"]))
    roll.to_csv(paths.tables / "rq4_rolling.csv", index=False, date_format="%Y-%m-%d")

    tt = float(cfg["tail_tau"])
    p4 = episode_test(cfg, roll, "GITSI", tt, int(q["hac_lags"]))
    ok = p4["p"].notna() if "p" in p4 else pd.Series(False, index=p4.index)
    p4["p_holm"] = np.nan
    p4.loc[ok, "p_holm"] = holm(p4.loc[ok, "p"].to_numpy())
    p4["supports_H4"] = (p4.get("diff", np.nan) > 0) & (p4["p_holm"] < 0.05)
    p4.to_csv(paths.tables / "P4.csv", index=False)

    # exploratory: same test at other quantiles and for TCI
    expl = []
    for t in q["taus"]:
        for col in ("GITSI", "TCI"):
            e = episode_test(cfg, roll, col, t, int(q["hac_lags"]))
            e.insert(0, "index", col)
            e.insert(0, "tau", t)
            expl.append(e)
    pd.concat(expl, ignore_index=True).to_csv(paths.tables / "rq4_episode_tests_all.csv", index=False)

    # exploratory: GITSI(0.95) on the lagged buffer at the window end (HAC)
    r = roll[roll["tau"] == tt].set_index("date")
    links = []
    for b in cfg["buffers"]["names"]:
        z = df[f"z_{b}"].reindex(r.index)
        d = pd.concat([r["GITSI"], z], axis=1).dropna()
        fit = sm.OLS(d["GITSI"], sm.add_constant(d[f"z_{b}"])).fit(cov_type="HAC", cov_kwds={"maxlags": int(q["hac_lags"])})
        links.append({"buffer": b, "slope": fit.params[f"z_{b}"], "se_hac": fit.bse[f"z_{b}"],
                      "p": fit.pvalues[f"z_{b}"], "n_windows": len(d)})
    pd.DataFrame(links).to_csv(paths.tables / "rq4_gitsi_on_buffer.csv", index=False)

    out = {"names": names, "global": glob, "india": india, "p": p, "sic": sic, "P4": p4.to_dict(orient="records"),
           "static": static_idx.to_dict(orient="records"), "ols_static": ols_idx, "n_obs": len(sysdf),
           "sample": [sysdf.index.min(), sysdf.index.max()]}
    save_json(out, paths.tables / "rq4_summary.json")
    log.info("P4:\n%s", p4.to_string())
    return out
