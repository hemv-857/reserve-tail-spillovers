"""Methodological core for the journal version: the offset term in uncentred quantile connectedness.

Three parts (all exploratory, added after the pre-registered analysis; see DECISIONS D25):
  1. Closed form (src/models/connectedness.offset_indices): with uncentred quantile residuals, independent
     variables show TCI = 100 (K-1) r / (1 + (K-1) r), r = (z^2 / (1 + z^2))^2, z the standardised offset.
  2. Monte Carlo: how the uncentred, centred and hit-based indices respond to the true global-to-India
     dependence, under Gaussian and Student-t (tail-dependent) innovations.
  3. Application: rolling GITSI on the India system with the three Sigma choices plus the offset-only
     benchmark, and the P4 episode test re-run on each.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import norm

from src.analysis.rolling_connectedness import episode_dummies, episode_test, system_frame
from src.models.connectedness import gfevd, indices, offset_benchmark, offset_indices
from src.models.qvar import SIGMA_METHODS, fit_var, residual_sigma, select_lag
from src.utils import Paths, get_logger, holm

# ---------------------------------------------------------------------------------------------------------------
# Monte Carlo
# ---------------------------------------------------------------------------------------------------------------


def dgp_matrices(kg: int, ki: int, s: float, persistence: float, lag_load: float) -> tuple[np.ndarray, np.ndarray]:
    """VAR(1) coefficient matrix and contemporaneous loading matrix L (u = L v, v unit-variance, independent
    components for Gaussian innovations). India variables load on the average global shock with weight s
    (contemporaneous) and s * lag_load (one lag). Each u has unit variance."""
    K = kg + ki
    phi = persistence * np.eye(K)
    phi[kg:, :kg] = s * lag_load / kg
    L = np.eye(K)
    L[kg:, :kg] = s / np.sqrt(kg)
    for i in range(kg, K):
        L[i, i] = np.sqrt(1.0 - s ** 2)
    return phi, L


def simulate(phi: np.ndarray, L: np.ndarray, T: int, dist: str, df_t: float, rng: np.random.Generator,
             burn: int = 100) -> np.ndarray:
    """Simulate y_t = phi y_{t-1} + L v_t. dist="gauss": v ~ N(0, I). dist="t": v = sqrt(W) N(0, I) with a
    common inverse-gamma W (multivariate t, unit variance), so components are uncorrelated but tail dependent."""
    K = phi.shape[0]
    n = T + burn
    v = rng.standard_normal((n, K))
    if dist == "t":
        w = df_t / rng.chisquare(df_t, size=n)
        v = v * np.sqrt(w * (df_t - 2.0) / df_t)[:, None]
    u = v @ L.T
    y = np.zeros((n, K))
    for t in range(1, n):
        y[t] = phi @ y[t - 1] + u[t]
    return y[burn:]


def _one_rep(seed: int, phi, L, T, dist, df_t, taus, H, names, glob, india) -> list[dict]:
    rng = np.random.default_rng(seed)
    y = simulate(phi, L, T, dist, df_t, rng)
    y = (y - y.mean(0)) / y.std(0)
    rows = []
    for tau in taus:
        f = fit_var(y, 1, tau)
        for m in SIGMA_METHODS:
            sig, off, C = residual_sigma(f.resid, m)
            idx = indices(gfevd(f.phi, sig, H), names, glob, india)
            rows.append({"tau": tau, "method": m, "GITSI": idx["GITSI"], "TCI": idx["TCI"]})
        b = offset_benchmark(f.offset, f.cov_centred, names, glob, india)
        rows.append({"tau": tau, "method": "offset_only", "GITSI": b["GITSI"], "TCI": b["TCI"]})
    return rows


def run_simulation(cfg: dict, paths: Paths) -> pd.DataFrame:
    log = get_logger("centring", paths)
    c = cfg["centring"]["sim"]
    kg, ki = int(c["k_global"]), int(c["k_india"])
    names = [f"g{i}" for i in range(kg)] + [f"i{i}" for i in range(ki)]
    glob, india = names[:kg], names[kg:]
    H = int(cfg["qvar"]["horizon"])
    key = hashlib.sha1(json.dumps([c, H, cfg["seed"]], sort_keys=True).encode()).hexdigest()[:12]
    cache = paths.cache / f"centring_sim_{key}.csv"
    if cache.exists():
        raw = pd.read_csv(cache)
    else:
        jobs, meta = [], []
        seed = int(cfg["seed"])
        for dist in c["dists"]:
            for s in c["strengths"]:
                phi, L = dgp_matrices(kg, ki, float(s), float(c["persistence"]), float(c["lag_load"]))
                # population reference: linear (Gaussian DY) index from the true phi and Sigma = L L'
                true = indices(gfevd([phi], L @ L.T, H), names, glob, india)
                for T in c["T"]:
                    for r in range(int(c["reps"])):
                        seed += 1
                        jobs.append(delayed(_one_rep)(seed, phi, L, int(T), dist, float(c["t_df"]), c["taus"], H,
                                                      names, glob, india))
                        meta.append({"dist": dist, "s": s, "T": T, "rep": r, "true_GITSI": true["GITSI"],
                                     "true_TCI": true["TCI"]})
        log.info("centring simulation: %d replications", len(jobs))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=4)(jobs)
        raw = pd.DataFrame([{**m, **row} for m, rows in zip(meta, res) for row in rows])
        raw.to_csv(cache, index=False)
    raw.to_csv(paths.tables / "centring_sim_raw.csv", index=False)
    agg = (raw.groupby(["dist", "T", "tau", "method", "s"])
              .agg(GITSI_mean=("GITSI", "mean"), GITSI_sd=("GITSI", "std"), TCI_mean=("TCI", "mean"),
                   true_GITSI=("true_GITSI", "first"), reps=("GITSI", "size")).reset_index())
    cf = {t: offset_indices(norm.ppf(t), kg + ki, kg) for t in c["taus"]}
    agg["closed_form_GITSI"] = agg["tau"].map(lambda t: cf[t]["S2T"])
    agg.to_csv(paths.tables / "centring_sim.csv", index=False)
    # sensitivity: change in the mean index from s = 0 to s = max, per method (how much the index "sees")
    smin, smax = min(c["strengths"]), max(c["strengths"])
    piv = agg.pivot_table(index=["dist", "T", "tau", "method"], columns="s", values="GITSI_mean").reset_index()
    piv["response"] = piv[smax] - piv[smin]
    piv[["dist", "T", "tau", "method", smin, smax, "response"]].to_csv(paths.tables / "centring_sim_response.csv",
                                                                       index=False)
    log.info("centring simulation done")
    return agg


# ---------------------------------------------------------------------------------------------------------------
# Application to the India system
# ---------------------------------------------------------------------------------------------------------------


def _window(y: np.ndarray, p: int, taus, H, names, glob, india) -> list[dict]:
    out = []
    for tau in taus:
        f = fit_var(y, p, tau)
        row = {"tau": tau}
        for m in SIGMA_METHODS:
            sig, *_ = residual_sigma(f.resid, m)
            th = gfevd(f.phi, sig, H)
            idx = indices(th, names, glob, india)
            row[f"GITSI_{m}"], row[f"TCI_{m}"] = idx["GITSI"], idx["TCI"]
            if m == "centred":  # GITSI split by global source
                ii = [names.index(v) for v in india]
                for g in glob:
                    row[f"G2I_centred_{g}"] = 100.0 * th[ii, names.index(g)].sum() / len(ii)
        b = offset_benchmark(f.offset, f.cov_centred, names, glob, india)
        row["GITSI_offset_only"], row["TCI_offset_only"] = b["GITSI"], b["TCI"]
        sd = np.sqrt(np.diag(f.cov_centred))
        row["z_offset_mean"] = float(np.mean(np.abs(f.offset) / sd))   # average standardised offset
        out.append(row)
    return out


def run_application(cfg: dict, paths: Paths, df: pd.DataFrame) -> dict:
    log = get_logger("centring", paths)
    q, c = cfg["qvar"], cfg["centring"]
    sysdf, names, glob, india = system_frame(cfg, df)
    p, _ = select_lag(sysdf.to_numpy(), q["lag_candidates"])
    H, taus = int(q["horizon"]), [float(t) for t in c["taus_application"]]
    y = sysdf.to_numpy()

    static = pd.DataFrame(_window(y, p, taus, H, names, glob, india))
    K, kg = len(names), len(glob)
    static["closed_form_GITSI_gauss"] = [offset_indices(norm.ppf(t), K, kg)["S2T"] for t in static["tau"]]
    static["closed_form_GITSI_empirical_z"] = [offset_indices(z, K, kg)["S2T"] for z in static["z_offset_mean"]]
    static.to_csv(paths.tables / "centring_static.csv", index=False)

    window, step = int(q["window"]), int(q["step"])
    key = hashlib.sha1(json.dumps([names, p, window, step, taus, H, str(sysdf.index[0]), str(sysdf.index[-1]),
                                   float(sysdf.to_numpy().sum()), "centring_v2"]).encode()).hexdigest()[:12]
    cache = paths.cache / f"centring_rolling_{key}.csv"
    if cache.exists():
        roll = pd.read_csv(cache, parse_dates=["date"])
    else:
        ends = list(range(window, len(y) + 1, step))
        if ends[-1] != len(y):
            ends.append(len(y))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=8)(
            delayed(_window)(y[e - window:e], p, taus, H, names, glob, india) for e in ends)
        rows = [{**r, "date": sysdf.index[e - 1]} for e, lst in zip(ends, res) for r in lst]
        roll = pd.DataFrame(rows)
        roll.to_csv(cache, index=False, date_format="%Y-%m-%d")
    roll.to_csv(paths.tables / "centring_rolling.csv", index=False, date_format="%Y-%m-%d")

    # share of the rolling uncentred index reproduced by the offset alone, and its tracking
    tt = float(cfg["tail_tau"])
    r = roll[roll["tau"] == tt]
    summary = {"p": p, "tau": tt, "n_windows": int(len(r)),
               "mean_uncentred": float(r["GITSI_uncentred"].mean()),
               "mean_offset_only": float(r["GITSI_offset_only"].mean()),
               "mean_centred": float(r["GITSI_centred"].mean()),
               "mean_hit": float(r["GITSI_hit"].mean()),
               "corr_uncentred_offset": float(r["GITSI_uncentred"].corr(r["GITSI_offset_only"])),
               "sd_uncentred": float(r["GITSI_uncentred"].std()),
               "sd_offset_only": float(r["GITSI_offset_only"].std()),
               "sd_uncentred_minus_offset": float((r["GITSI_uncentred"] - r["GITSI_offset_only"]).std())}

    # P4 episode test on each version of the tail index (Holm within each version)
    tests = []
    for col in ("GITSI_uncentred", "GITSI_offset_only", "GITSI_centred", "GITSI_hit"):
        e = episode_test(cfg, roll.rename(columns={col: "_y"}), "_y", tt, int(q["hac_lags"]))
        ok = e["p"].notna()
        e["p_holm"] = np.nan
        e.loc[ok, "p_holm"] = holm(e.loc[ok, "p"].to_numpy())
        e.insert(0, "index", col.replace("GITSI_", ""))
        tests.append(e)
    tests = pd.concat(tests, ignore_index=True)
    # composition of the centred tail index: episode means of each global source's contribution
    src_cols = [c for c in r.columns if c.startswith("G2I_centred_")]
    D = episode_dummies(cfg, r["date"].reset_index(drop=True))
    comp = {"non_episode": r[src_cols].reset_index(drop=True)[D.sum(axis=1).to_numpy() == 0].mean()}
    for k in cfg["episodes"]:
        sel = D[k].to_numpy() == 1
        if sel.any():
            comp[k] = r[src_cols].reset_index(drop=True)[sel].mean()
    comp = pd.DataFrame(comp).T.rename(columns=lambda c: c.replace("G2I_centred_", ""))
    comp["total"] = comp.sum(axis=1)
    comp.to_csv(paths.tables / "centring_composition.csv")
    tests.to_csv(paths.tables / "centring_episodes.csv", index=False)
    summary["episodes"] = tests.to_dict(orient="records")

    # exploratory: does the tail index co-move with the lagged reserve buffer once the offset is removed?
    import statsmodels.api as sm
    rr = r.set_index("date")
    links = []
    for col in ("GITSI_uncentred", "GITSI_centred", "GITSI_hit"):
        for b in cfg["buffers"]["names"]:
            if f"z_{b}" not in df.columns:
                continue
            d = pd.concat([rr[col], df[f"z_{b}"].reindex(rr.index)], axis=1).dropna()
            fit = sm.OLS(d[col], sm.add_constant(d[f"z_{b}"])).fit(cov_type="HAC",
                                                                   cov_kwds={"maxlags": int(q["hac_lags"])})
            links.append({"index": col.replace("GITSI_", ""), "buffer": b, "slope": fit.params[f"z_{b}"],
                          "se_hac": fit.bse[f"z_{b}"], "p": fit.pvalues[f"z_{b}"], "n_windows": len(d)})
    pd.DataFrame(links).to_csv(paths.tables / "centring_gitsi_on_buffer.csv", index=False)
    summary["buffer_links"] = links
    with open(paths.tables / "centring_summary.json", "w", encoding="utf8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    log.info("centring application: %s", {k: v for k, v in summary.items() if k != "episodes"})
    return summary


def _rolling_all(cfg, paths, sysdf, names, glob, india, p, window, step, taus, tag="centring_v2") -> pd.DataFrame:
    H = int(cfg["qvar"]["horizon"])
    y = sysdf.to_numpy()
    key = hashlib.sha1(json.dumps([names, p, window, step, taus, H, str(sysdf.index[0]), str(sysdf.index[-1]),
                                   float(y.sum()), tag]).encode()).hexdigest()[:12]
    cache = paths.cache / f"centring_rolling_{window}_{step}_{p}_{key}.csv"
    if cache.exists():
        return pd.read_csv(cache, parse_dates=["date"])
    ends = list(range(window, len(y) + 1, step))
    if ends[-1] != len(y):
        ends.append(len(y))
    res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=8)(
        delayed(_window)(y[e - window:e], p, taus, H, names, glob, india) for e in ends)
    out = pd.DataFrame([{**r, "date": sysdf.index[e - 1]} for e, lst in zip(ends, res) for r in lst])
    out.to_csv(cache, index=False, date_format="%Y-%m-%d")
    return out


def run_robustness(cfg: dict, paths: Paths, df: pd.DataFrame) -> pd.DataFrame:
    """Episode tests on the tail index under alternative windows, steps and lag orders (Supporting Table S2)."""
    q = cfg["qvar"]
    sysdf, names, glob, india = system_frame(cfg, df)
    p, _ = select_lag(sysdf.to_numpy(), q["lag_candidates"])
    tt = float(cfg["tail_tau"])
    W, S = int(q["window"]), int(q["step"])
    specs = [("Main", W, S, p)] + [(f"Window {w}", int(w), S, p) for w in q["windows_sensitivity"]] + \
            [(f"Step {q['step_sensitivity']}", W, int(q["step_sensitivity"]), p),
             (f"Lag order {3 - p}", W, S, 3 - p)]
    rows = []
    for label, w, st, pp in specs:
        roll = _rolling_all(cfg, paths, sysdf, names, glob, india, pp, w, st, [tt])
        lags = max(1, int(round(w / st)))
        for col in ("GITSI_uncentred", "GITSI_offset_only", "GITSI_centred", "GITSI_hit"):
            e = episode_test(cfg, roll.rename(columns={col: "_y"}), "_y", tt, lags)
            ok = e["p"].notna()
            e["p_holm"] = np.nan
            e.loc[ok, "p_holm"] = holm(e.loc[ok, "p"].to_numpy())
            e.insert(0, "index", col.replace("GITSI_", ""))
            e.insert(0, "spec", label)
            e["mean_index"] = roll[col].mean()
            rows.append(e)
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(paths.tables / "centring_robustness.csv", index=False)
    get_logger("centring", paths).info("centring robustness: %d specs", len(specs))
    return out


def run(cfg: dict, paths: Paths, df: pd.DataFrame) -> None:
    run_simulation(cfg, paths)
    run_application(cfg, paths, df)
    run_robustness(cfg, paths, df)
