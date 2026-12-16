"""Shared analysis helpers: loading model frames, running bootstrapped quantile regressions, saving results."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.shocks import make_model_frame
from src.models.bootstrap import block_bootstrap, qr_stat, summarise
from src.models.quantreg import design, fit_qr, fit_qr_kernel
from src.utils import Paths


def load_frame(cfg: dict, paths: Paths, tag: str = "daily", with_buffers: bool = True) -> pd.DataFrame:
    ch = pd.read_csv(paths.processed / f"{tag}.csv", index_col=0, parse_dates=True)
    return make_model_frame(cfg, paths, ch, with_buffers=with_buffers)


def add_interactions(df: pd.DataFrame, shocks: list[str], bcol: str, prefix: str = "x") -> list[str]:
    """Create shock x buffer columns; returns their names."""
    names = []
    for s in shocks:
        n = f"{prefix}_{s}_{bcol}"
        df[n] = df[s] * df[bcol]
        names.append(n)
    return names


def bootstrap_qr(df: pd.DataFrame, y: str, xcols: list[str], taus: list[float], cfg: dict, reps: int | None = None,
                 block: int | None = None, seed_offset: int = 0) -> dict:
    """Point estimates and moving-block bootstrap draws for a QR at several taus.

    Returns dict with 'names', 'taus', 'est' (n_tau x k), 'draws' (reps x n_tau x k), 'kernel_se' (n_tau x k), 'n'.
    The same seed and row count always produce the same resamples, so draws from different models estimated
    on the same rows are aligned (used for cross-model difference tests).
    """
    d = df.dropna(subset=[y, *xcols])
    Y, X = d[y].to_numpy(float), design(d, xcols)
    est, kse = [], []
    for t in taus:
        b, se = fit_qr_kernel(Y, X, t)
        est.append(b)
        kse.append(se)
    reps = reps or int(cfg["bootstrap"]["reps"])
    block = block or int(cfg["bootstrap"]["block_length"])
    data = np.column_stack([Y, X])
    draws = block_bootstrap(data, qr_stat(tuple(taus)), reps=reps, block=block,
                            seed=int(cfg["seed"]) + seed_offset, n_jobs=int(cfg["bootstrap"]["n_jobs"]))
    k = X.shape[1]
    return {"names": ["const", *xcols], "taus": list(taus), "est": np.array(est), "kernel_se": np.array(kse),
            "draws": draws.reshape(reps, len(taus), k), "n": len(d), "index": d.index}


def coef_table(res: dict, level: float = 0.95) -> pd.DataFrame:
    """Long table: tau, variable, est, boot se, p, CI, kernel se."""
    rows = []
    for ti, t in enumerate(res["taus"]):
        s = summarise(res["est"][ti], res["draws"][:, ti, :], level)
        for j, n in enumerate(res["names"]):
            rows.append({"tau": t, "var": n, "est": s["est"][j], "se": s["se"][j], "p": s["p"][j],
                         "lo": s["lo"][j], "hi": s["hi"][j], "kernel_se": res["kernel_se"][ti, j], "n": res["n"]})
    return pd.DataFrame(rows)


def diff_test(res_a: dict, ta: float, var_a: str, res_b: dict, tb: float, var_b: str) -> dict:
    """Test est_a - est_b = 0 using aligned bootstrap draws."""
    ia, ib = res_a["taus"].index(ta), res_b["taus"].index(tb)
    ja, jb = res_a["names"].index(var_a), res_b["names"].index(var_b)
    est = res_a["est"][ia, ja] - res_b["est"][ib, jb]
    dr = res_a["draws"][:, ia, ja] - res_b["draws"][:, ib, jb]
    s = summarise(np.array([est]), dr[:, None])
    return {"est": est, "se": float(s["se"][0]), "p": float(s["p"][0]), "lo": float(s["lo"][0]), "hi": float(s["hi"][0])}


def point_qr(df: pd.DataFrame, y: str, xcols: list[str], tau: float) -> tuple[np.ndarray, np.ndarray, int]:
    d = df.dropna(subset=[y, *xcols])
    b, se = fit_qr_kernel(d[y].to_numpy(float), design(d, xcols), tau)
    return b, se, len(d)


def save_json(obj: dict, path: Path) -> None:
    def conv(o):
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (pd.Timestamp,)):
            return str(o.date())
        raise TypeError(type(o))
    path.write_text(json.dumps(obj, indent=2, default=conv), encoding="utf-8")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def qr_fit_only(df: pd.DataFrame, y: str, xcols: list[str], tau: float) -> np.ndarray:
    d = df.dropna(subset=[y, *xcols])
    return fit_qr(d[y].to_numpy(float), design(d, xcols), tau)
