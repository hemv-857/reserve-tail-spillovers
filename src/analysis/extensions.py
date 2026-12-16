"""Journal-version extensions (DECISIONS D27). All exploratory, added after the pre-registered analysis.

  1. Bootstrap bias correction and confidence intervals for the centred (and hit-based) tail index:
     moving-block bootstrap of the window's observations, bias-corrected estimate 2 theta_hat - mean(theta*),
     basic and percentile intervals. Evaluated by Monte Carlo, then applied to the rolling India index.
  2. Tail-only dependence: innovations joined by a survival Clayton copula (upper-tail dependence, lower tails
     asymptotically independent). Which index detects the asymmetry between the two tails?
  3. Re-analysis of a published application: Chatziantoniou, Gabauer and Stenfors (2021), 1-year swap rates
     (data from the ConnectednessApproach package), with their settings (QVAR(1), 200-day windows, H = 20).
  4. Rankings: how often the net-transmitter ranking of the India system changes when the residuals are centred.
  5. Robustness of the India application: a seven-variable system with India VIX, and weekly data.
"""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import kendalltau, norm

from src.analysis.centring import dgp_matrices, simulate
from src.analysis.rolling_connectedness import episode_test, system_frame
from src.models.connectedness import gfevd, indices, offset_benchmark, offset_indices
from src.models.qvar import SIGMA_METHODS, fit_var, residual_sigma, select_lag
from src.utils import Paths, get_logger, holm

BOOT_METHODS = ("centred", "hit")


def _key(*parts) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------------------------------------------
# 1. Moving-block bootstrap bias correction
# ---------------------------------------------------------------------------------------------------------------
def block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Circular moving-block bootstrap: n row indices made of blocks of length ``block``."""
    starts = rng.integers(0, n, size=int(np.ceil(n / block)))
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n


def _gitsi(y, p, tau, H, names, glob, india, methods=SIGMA_METHODS) -> dict:
    f = fit_var(y, p, tau)
    out = {}
    for m in methods:
        sig, *_ = residual_sigma(f.resid, m)
        out[m] = indices(gfevd(f.phi, sig, H), names, glob, india)["GITSI"]
    return out


def boot_window(y: np.ndarray, p: int, tau: float, H: int, names, glob, india, B: int, block: int,
                seed: int, level: float = 0.90) -> dict:
    """Point estimate, bootstrap bias correction and intervals for the centred and hit-based GITSI."""
    rng = np.random.default_rng(seed)
    est = _gitsi(y, p, tau, H, names, glob, india)
    draws = {m: np.empty(B) for m in BOOT_METHODS}
    for b in range(B):
        d = _gitsi(y[block_indices(len(y), block, rng)], p, tau, H, names, glob, india, BOOT_METHODS)
        for m in BOOT_METHODS:
            draws[m][b] = d[m]
    a = (1.0 - level) / 2.0
    out = {f"est_{m}": v for m, v in est.items()}
    for m in BOOT_METHODS:
        x, th = draws[m], est[m]
        lo, hi = np.quantile(x, [a, 1.0 - a])
        out[f"boot_mean_{m}"] = float(x.mean())
        out[f"bc_{m}"] = max(0.0, 2.0 * th - x.mean())
        out[f"pct_lo_{m}"], out[f"pct_hi_{m}"] = float(lo), float(hi)
        out[f"basic_lo_{m}"], out[f"basic_hi_{m}"] = max(0.0, 2.0 * th - hi), max(0.0, 2.0 * th - lo)
    return out


def _bc_rep(seed, phi, L, T, dist, df_t, tau, H, names, glob, india, B, block) -> dict:
    rng = np.random.default_rng(seed)
    y = simulate(phi, L, T, dist, df_t, rng)
    y = (y - y.mean(0)) / y.std(0)
    return boot_window(y, 1, tau, H, names, glob, india, B, block, seed + 7_919_000)


def run_bias_sim(cfg: dict, paths: Paths) -> pd.DataFrame:
    log = get_logger("extensions", paths)
    c, e = cfg["centring"]["sim"], cfg["extensions"]["bias_sim"]
    kg, ki = int(c["k_global"]), int(c["k_india"])
    names = [f"g{i}" for i in range(kg)] + [f"i{i}" for i in range(ki)]
    glob, india = names[:kg], names[kg:]
    H, tau = int(cfg["qvar"]["horizon"]), float(e["tau"])
    cache = paths.cache / f"ext_bias_sim_{_key(c, e, H, cfg['seed'])}.csv"
    if cache.exists():
        raw = pd.read_csv(cache)
    else:
        jobs, meta, seed = [], [], int(cfg["seed"]) + 500_000
        for dist in c["dists"]:
            for s in c["strengths"]:
                phi, L = dgp_matrices(kg, ki, float(s), float(c["persistence"]), float(c["lag_load"]))
                true = indices(gfevd([phi], L @ L.T, H), names, glob, india)["GITSI"]
                for T in e["T"]:
                    for r in range(int(e["reps"])):
                        seed += 1
                        jobs.append(delayed(_bc_rep)(seed, phi, L, int(T), dist, float(c["t_df"]), tau, H, names,
                                                     glob, india, int(e["B"]), int(e["block"])))
                        meta.append({"dist": dist, "s": s, "T": T, "rep": r, "true_GITSI": true})
        log.info("bias-correction simulation: %d replications x %d bootstrap draws", len(jobs), int(e["B"]))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=2)(jobs)
        raw = pd.DataFrame([{**m, **r} for m, r in zip(meta, res)])
        raw.to_csv(cache, index=False)
    raw.to_csv(paths.tables / "ext_bias_sim_raw.csv", index=False)
    rows = []
    for (dist, T, s), g in raw.groupby(["dist", "T", "s"]):
        t = g["true_GITSI"].iloc[0]
        for m in BOOT_METHODS:
            rows.append({"dist": dist, "T": T, "s": s, "method": m, "true": t,
                         "mean_est": g[f"est_{m}"].mean(), "mean_bc": g[f"bc_{m}"].mean(),
                         "rmse_est": float(np.sqrt(((g[f"est_{m}"] - t) ** 2).mean())),
                         "rmse_bc": float(np.sqrt(((g[f"bc_{m}"] - t) ** 2).mean())),
                         "cover_pct": float(((g[f"pct_lo_{m}"] <= t) & (t <= g[f"pct_hi_{m}"])).mean()),
                         "cover_basic": float(((g[f"basic_lo_{m}"] <= t) & (t <= g[f"basic_hi_{m}"])).mean()),
                         "reps": len(g)})
    agg = pd.DataFrame(rows)
    agg.to_csv(paths.tables / "ext_bias_sim.csv", index=False)
    log.info("bias-correction simulation done")
    return agg


def run_bias_application(cfg: dict, paths: Paths, df: pd.DataFrame) -> pd.DataFrame:
    """Rolling centred and hit-based GITSI(0.95) with bootstrap bias correction and 90% intervals."""
    log = get_logger("extensions", paths)
    q, e = cfg["qvar"], cfg["extensions"]["bias_app"]
    sysdf, names, glob, india = system_frame(cfg, df)
    p, _ = select_lag(sysdf.to_numpy(), q["lag_candidates"])
    H, tau, W, S = int(q["horizon"]), float(cfg["tail_tau"]), int(q["window"]), int(q["step"])
    y = sysdf.to_numpy()
    cache = paths.cache / f"ext_bias_app_{_key(names, p, W, S, tau, H, e, str(sysdf.index[-1]), float(y.sum()))}.csv"
    if cache.exists():
        roll = pd.read_csv(cache, parse_dates=["date"])
    else:
        ends = list(range(W, len(y) + 1, S))
        if ends[-1] != len(y):
            ends.append(len(y))
        log.info("bootstrap rolling index: %d windows x %d draws", len(ends), int(e["B"]))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=2)(
            delayed(boot_window)(y[t - W:t], p, tau, H, names, glob, india, int(e["B"]), int(e["block"]),
                                 int(cfg["seed"]) + t) for t in ends)
        roll = pd.DataFrame([{**r, "date": sysdf.index[t - 1]} for t, r in zip(ends, res)])
        roll.to_csv(cache, index=False, date_format="%Y-%m-%d")
    roll.to_csv(paths.tables / "ext_bias_rolling.csv", index=False, date_format="%Y-%m-%d")
    tests = []
    for col in ("est_centred", "bc_centred", "est_hit", "bc_hit"):
        d = roll.rename(columns={col: "_y"}).assign(tau=tau)
        t = episode_test(cfg, d, "_y", tau, int(q["hac_lags"]))
        ok = t["p"].notna()
        t["p_holm"] = np.nan
        t.loc[ok, "p_holm"] = holm(t.loc[ok, "p"].to_numpy())
        t.insert(0, "index", col)
        tests.append(t)
    tests = pd.concat(tests, ignore_index=True)
    tests.to_csv(paths.tables / "ext_bias_episodes.csv", index=False)
    return roll


# ---------------------------------------------------------------------------------------------------------------
# 2. Tail-only dependence (survival Clayton copula)
# ---------------------------------------------------------------------------------------------------------------
def survival_clayton_normal(n: int, K: int, theta: float, rng: np.random.Generator) -> np.ndarray:
    """n draws of K standard-normal margins joined by a survival Clayton copula with parameter theta
    (Marshall-Olkin construction). Upper-tail dependence 2^(-1/theta); lower tails asymptotically independent.
    theta = 0 gives independence."""
    if theta <= 0:
        return rng.standard_normal((n, K))
    v = rng.gamma(1.0 / theta, 1.0, size=(n, 1))
    u = (1.0 + rng.exponential(1.0, size=(n, K)) / v) ** (-1.0 / theta)   # Clayton: lower-tail dependent
    return norm.ppf(1.0 - u)                                               # survival: upper-tail dependent


def _tail_rep(seed, K, theta, T, taus, H, names, glob, india) -> list[dict]:
    rng = np.random.default_rng(seed)
    y = survival_clayton_normal(T, K, theta, rng)
    y = (y - y.mean(0)) / y.std(0)
    rows = []
    for tau in taus:
        f = fit_var(y, 1, tau)
        for m in SIGMA_METHODS:
            sig, *_ = residual_sigma(f.resid, m)
            rows.append({"tau": tau, "method": m, "GITSI": indices(gfevd(f.phi, sig, H), names, glob, india)["GITSI"]})
        b = offset_benchmark(f.offset, f.cov_centred, names, glob, india)
        rows.append({"tau": tau, "method": "offset_only", "GITSI": b["GITSI"]})
    return rows


def run_tail_sim(cfg: dict, paths: Paths) -> pd.DataFrame:
    log = get_logger("extensions", paths)
    c, e = cfg["centring"]["sim"], cfg["extensions"]["tail_sim"]
    kg, ki = int(c["k_global"]), int(c["k_india"])
    K = kg + ki
    names = [f"g{i}" for i in range(kg)] + [f"i{i}" for i in range(ki)]
    glob, india = names[:kg], names[kg:]
    H = int(cfg["qvar"]["horizon"])
    cache = paths.cache / f"ext_tail_sim_{_key(c, e, H, cfg['seed'])}.csv"
    if cache.exists():
        raw = pd.read_csv(cache)
    else:
        jobs, meta, seed = [], [], int(cfg["seed"]) + 900_000
        for theta in e["thetas"]:
            for T in e["T"]:
                for r in range(int(e["reps"])):
                    seed += 1
                    jobs.append(delayed(_tail_rep)(seed, K, float(theta), int(T), e["taus"], H, names, glob, india))
                    meta.append({"theta": theta, "T": T, "rep": r})
        log.info("tail-dependence simulation: %d replications", len(jobs))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=4)(jobs)
        raw = pd.DataFrame([{**m, **row} for m, rows in zip(meta, res) for row in rows])
        raw.to_csv(cache, index=False)
    agg = raw.groupby(["theta", "T", "method", "tau"])["GITSI"].mean().unstack("tau").reset_index()
    agg.columns = [f"tau_{c:.2f}" if isinstance(c, float) else c for c in agg.columns]
    agg["upper_minus_lower"] = agg["tau_0.95"] - agg["tau_0.05"]
    # sampling uncertainty of the tail gap, per replication
    w = raw.pivot_table(index=["theta", "T", "rep", "method"], columns="tau", values="GITSI").reset_index()
    w["gap"] = w[0.95] - w[0.05]
    sd = w.groupby(["theta", "T", "method"])["gap"].agg(["std", lambda x: (x > 0).mean()]).reset_index()
    sd.columns = ["theta", "T", "method", "gap_sd", "share_gap_positive"]
    agg = agg.merge(sd, on=["theta", "T", "method"])
    agg["lambda_upper"] = [2.0 ** (-1.0 / t) if t > 0 else 0.0 for t in agg["theta"]]
    agg["kendall_tau"] = [t / (t + 2.0) for t in agg["theta"]]
    agg.to_csv(paths.tables / "ext_tail_sim.csv", index=False)
    log.info("tail-dependence simulation done")
    return agg


# ---------------------------------------------------------------------------------------------------------------
# 3. Chatziantoniou, Gabauer and Stenfors (2021)
# ---------------------------------------------------------------------------------------------------------------
def _cgs_window(y, p, taus, H, names) -> list[dict]:
    out = []
    for tau in taus:
        f = fit_var(y, p, tau)
        row = {"tau": tau}
        for m in SIGMA_METHODS:
            sig, *_ = residual_sigma(f.resid, m)
            idx = indices(gfevd(f.phi, sig, H), names, names, names)
            row[f"TCI_{m}"] = idx["TCI"]
            for n in names:
                row[f"NET_{n}_{m}"] = idx[f"NET_{n}"]
        b = offset_benchmark(f.offset, f.cov_centred, names, names, names)
        row["TCI_offset_only"] = b["TCI"]
        row["z_offset_mean"] = float(np.mean(np.abs(f.offset) / np.sqrt(np.diag(f.cov_centred))))
        out.append(row)
    return out


def run_cgs(cfg: dict, paths: Paths) -> dict:
    log = get_logger("extensions", paths)
    e = cfg["extensions"]["cgs2021"]
    f = paths.raw_auto / "cgs2021.csv"
    if not f.exists():
        from src.data.load_cgs2021 import load, record
        record(paths, load(f.parent)[1])
    data = pd.read_csv(f, index_col=0, parse_dates=True)
    names = list(data.columns)
    y = ((data - data.mean()) / data.std()).to_numpy()
    p, H, W, S = int(e["p"]), int(e["horizon"]), int(e["window"]), int(e["step"])
    K = len(names)
    static = pd.DataFrame(_cgs_window(y, p, e["taus_static"], H, names))
    static["closed_form_TCI_gauss"] = [offset_indices(norm.ppf(t), K, K)["TCI"] for t in static["tau"]]
    static["closed_form_TCI_empirical_z"] = [offset_indices(z, K, K)["TCI"] for z in static["z_offset_mean"]]
    static.to_csv(paths.tables / "ext_cgs_static.csv", index=False)
    cache = paths.cache / f"ext_cgs_rolling_{_key(e, names, float(y.sum()))}.csv"
    if cache.exists():
        roll = pd.read_csv(cache, parse_dates=["date"])
    else:
        ends = list(range(W, len(y) + 1, S))
        res = Parallel(n_jobs=int(cfg["bootstrap"]["n_jobs"]), backend="loky", batch_size=8)(
            delayed(_cgs_window)(y[t - W:t], p, e["taus_rolling"], H, names) for t in ends)
        roll = pd.DataFrame([{**r, "date": data.index[t - 1]} for t, lst in zip(ends, res) for r in lst])
        roll.to_csv(cache, index=False, date_format="%Y-%m-%d")
    roll.to_csv(paths.tables / "ext_cgs_rolling.csv", index=False, date_format="%Y-%m-%d")
    summ = {"n_obs": len(data), "start": str(data.index[0].date()), "end": str(data.index[-1].date()),
            "n_windows": int(roll["date"].nunique())}
    for tau in e["taus_rolling"]:
        r = roll[roll["tau"] == tau]
        k = f"{tau:.2f}"
        for m in ("uncentred", "centred", "hit", "offset_only"):
            summ[f"mean_TCI_{m}_{k}"] = float(r[f"TCI_{m}"].mean())
        summ[f"corr_unc_offset_{k}"] = float(r["TCI_uncentred"].corr(r["TCI_offset_only"]))
        # net roles: share of windows where a currency's net sign differs between uncentred and centred
        for n in names:
            a, b = np.sign(r[f"NET_{n}_uncentred"]), np.sign(r[f"NET_{n}_centred"])
            summ[f"net_sign_flip_{n}_{k}"] = float((a != b).mean())
        top_u = r[[f"NET_{n}_uncentred" for n in names]].to_numpy().argmax(1)
        top_c = r[[f"NET_{n}_centred" for n in names]].to_numpy().argmax(1)
        summ[f"top_transmitter_differs_{k}"] = float((top_u != top_c).mean())
    # the paper's headline: tail connectedness above the median ("U-shape"), per method
    for m in ("uncentred", "centred", "hit", "offset_only"):
        med = roll.loc[roll["tau"] == 0.5, f"TCI_{m}"].to_numpy()
        for tau in (0.05, 0.95):
            if tau in e["taus_rolling"]:
                tl = roll.loc[roll["tau"] == tau, f"TCI_{m}"].to_numpy()
                summ[f"share_tail_above_median_{m}_{tau:.2f}"] = float((tl > med).mean())
                summ[f"mean_tail_minus_median_{m}_{tau:.2f}"] = float((tl - med).mean())
    with open(paths.tables / "ext_cgs_summary.json", "w", encoding="utf8") as fh:
        json.dump(summ, fh, indent=2)
    log.info("CGS (2021) re-analysis: %s", {k: round(v, 3) if isinstance(v, float) else v for k, v in summ.items()
                                             if k.startswith("mean_TCI")})
    return summ


# ---------------------------------------------------------------------------------------------------------------
# 4. Net-transmitter rankings in the India system
# ---------------------------------------------------------------------------------------------------------------
def run_rankings(cfg: dict, paths: Paths) -> pd.DataFrame:
    u = pd.read_csv(paths.tables / "rq4_rolling.csv", parse_dates=["date"])
    c = pd.read_csv(paths.tables / "rq4_rolling_centred.csv", parse_dates=["date"])
    names = [col[4:] for col in u.columns if col.startswith("NET_")]
    rows = []
    for tau in sorted(u["tau"].unique()):
        a = u[u["tau"] == tau].set_index("date")
        b = c[c["tau"] == tau].set_index("date").reindex(a.index)
        A, Bm = a[[f"NET_{n}" for n in names]].to_numpy(), b[[f"NET_{n}" for n in names]].to_numpy()
        ok = ~np.isnan(Bm).any(1)
        if not ok.any():          # the centred rolling index is computed at the tail quantile only
            continue
        A, Bm = A[ok], Bm[ok]
        kt = [kendalltau(x, z).statistic for x, z in zip(A, Bm)]
        row = {"tau": tau, "n_windows": int(ok.sum()), "mean_kendall_tau": float(np.nanmean(kt)),
               "top_transmitter_differs": float((A.argmax(1) != Bm.argmax(1)).mean()),
               "top_receiver_differs": float((A.argmin(1) != Bm.argmin(1)).mean())}
        for k, n in enumerate(names):
            row[f"sign_flip_{n}"] = float((np.sign(A[:, k]) != np.sign(Bm[:, k])).mean())
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(paths.tables / "ext_rankings.csv", index=False)
    return out


# ---------------------------------------------------------------------------------------------------------------
# 5. Larger system and weekly data
# ---------------------------------------------------------------------------------------------------------------
def _roll_methods(y, p, tau, H, names, glob, india, W, S, dates, n_jobs) -> pd.DataFrame:
    ends = list(range(W, len(y) + 1, S))
    if ends[-1] != len(y):
        ends.append(len(y))
    res = Parallel(n_jobs=n_jobs, backend="loky", batch_size=8)(
        delayed(_gitsi)(y[t - W:t], p, tau, H, names, glob, india) for t in ends)
    return pd.DataFrame([{**{f"GITSI_{m}": v for m, v in r.items()}, "date": dates[t - 1], "tau": tau}
                         for t, r in zip(ends, res)])


def run_systems(cfg: dict, paths: Paths, df: pd.DataFrame) -> pd.DataFrame:
    from src.analysis.common import load_frame
    log = get_logger("extensions", paths)
    q, e = cfg["qvar"], cfg["extensions"]["systems"]
    tau, H = float(cfg["tail_tau"]), int(q["horizon"])
    specs = []
    # (a) seven variables: India VIX added as a third Indian target
    c7 = json.loads(json.dumps(cfg))
    c7["qvar"]["system"] = list(q["system"]) + ["india_vix"]
    c7["qvar"]["india"] = list(q["india"]) + ["india_vix"]
    specs.append(("Seven variables (India VIX)", c7, df, int(q["window"]), int(q["step"])))
    # (b) weekly data
    wk = load_frame(cfg, paths, "weekly", with_buffers=False)
    specs.append(("Weekly", cfg, wk, int(e["weekly_window"]), int(e["weekly_step"])))
    rows = []
    for label, cc, frame, W, S in specs:
        sysdf, names, glob, india = system_frame(cc, frame)
        sysdf = sysdf.loc[str(cfg["sample"]["start"]):]
        p, _ = select_lag(sysdf.to_numpy(), q["lag_candidates"])
        y = sysdf.to_numpy()
        cache = paths.cache / f"ext_sys_{_key(label, names, p, W, S, tau, H, str(sysdf.index[-1]), float(y.sum()))}.csv"
        if cache.exists():
            roll = pd.read_csv(cache, parse_dates=["date"])
        else:
            roll = _roll_methods(y, p, tau, H, names, glob, india, W, S, sysdf.index, int(cfg["bootstrap"]["n_jobs"]))
            roll.to_csv(cache, index=False, date_format="%Y-%m-%d")
        lags = max(1, int(round(W / S)))
        for col in ("GITSI_uncentred", "GITSI_centred", "GITSI_hit"):
            t = episode_test(cfg, roll.rename(columns={col: "_y"}), "_y", tau, lags)
            ok = t["p"].notna()
            t["p_holm"] = np.nan
            t.loc[ok, "p_holm"] = holm(t.loc[ok, "p"].to_numpy())
            t.insert(0, "index", col.replace("GITSI_", ""))
            t.insert(0, "spec", label)
            t["mean_index"] = roll[col].mean()
            t["K"], t["p_lag"], t["n_obs"], t["window"] = len(names), p, len(y), W
            rows.append(t)
        log.info("system %s: K=%d, p=%d, n=%d, %d windows", label, len(names), p, len(y), len(roll))
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(paths.tables / "ext_systems.csv", index=False)
    return out


def run(cfg: dict, paths: Paths, df: pd.DataFrame, parts: tuple[str, ...] | None = None) -> None:
    parts = parts or ("tail", "cgs", "rankings", "systems", "bias_sim", "bias_app")
    if "tail" in parts:
        run_tail_sim(cfg, paths)
    if "cgs" in parts:
        run_cgs(cfg, paths)
    if "rankings" in parts:
        run_rankings(cfg, paths)
    if "systems" in parts:
        run_systems(cfg, paths, df)
    if "bias_sim" in parts:
        run_bias_sim(cfg, paths)
    if "bias_app" in parts:
        run_bias_application(cfg, paths, df)
