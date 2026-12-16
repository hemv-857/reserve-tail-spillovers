"""Moving-block bootstrap for dependent data (Kunsch 1989), parallel and seeded.

Rows of the estimation matrix (outcome, regressors, lagged outcome) are resampled jointly in circular blocks,
so the within-row timing structure is preserved and serial dependence within blocks is retained.
"""
from __future__ import annotations

from functools import partial
from typing import Callable

import numpy as np
from joblib import Parallel, delayed
from scipy import stats


def mbb_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Circular moving-block bootstrap row indices of length n."""
    n_blocks = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=n_blocks)
    idx = (starts[:, None] + np.arange(block)[None, :]) % n
    return idx.ravel()[:n]


def _run_chunk(data: np.ndarray, stat_fn: Callable[[np.ndarray], np.ndarray], seeds: list[int], block: int) -> np.ndarray:
    out = []
    for s in seeds:
        idx = mbb_indices(len(data), block, np.random.default_rng(s))
        out.append(stat_fn(data[idx]))
    return np.asarray(out)


def block_bootstrap(data: np.ndarray, stat_fn: Callable[[np.ndarray], np.ndarray], reps: int, block: int,
                    seed: int, n_jobs: int = -1, chunk: int = 25) -> np.ndarray:
    """Return a (reps x len(stat)) array of bootstrap statistics. Deterministic given seed."""
    seeds = [seed * 100_003 + r for r in range(reps)]
    chunks = [seeds[i:i + chunk] for i in range(0, reps, chunk)]
    res = Parallel(n_jobs=n_jobs, backend="loky")(delayed(_run_chunk)(data, stat_fn, c, block) for c in chunks)
    return np.vstack(res)


def summarise(est: np.ndarray, draws: np.ndarray, level: float = 0.95) -> dict[str, np.ndarray]:
    """Bootstrap SE, two-sided normal p-value (H0: stat = 0) and percentile CI."""
    se = np.nanstd(draws, axis=0, ddof=1)
    z = est / se
    p = 2 * (1 - stats.norm.cdf(np.abs(z)))
    a = (1 - level) / 2
    lo, hi = np.nanquantile(draws, [a, 1 - a], axis=0)
    return {"est": est, "se": se, "z": z, "p": p, "lo": lo, "hi": hi}


# ---- picklable statistic builders --------------------------------------------------------------

def _qr_multi(data: np.ndarray, taus: tuple[float, ...]) -> np.ndarray:
    """data = [y | X]; returns concatenated coefficient vectors for each tau."""
    from src.models.quantreg import fit_qr
    y, X = data[:, 0], data[:, 1:]
    return np.concatenate([fit_qr(y, X, t) for t in taus])


def qr_stat(taus: tuple[float, ...]) -> Callable[[np.ndarray], np.ndarray]:
    return partial(_qr_multi, taus=tuple(taus))


def _qr_two_models(data: np.ndarray, k1: int, tau: float) -> np.ndarray:
    """data = [y | X1 (k1 cols) | X2]; returns [beta1, beta2] on the SAME resample."""
    from src.models.quantreg import fit_qr
    y, X1, X2 = data[:, 0], data[:, 1:1 + k1], data[:, 1 + k1:]
    return np.concatenate([fit_qr(y, X1, tau), fit_qr(y, X2, tau)])


def qr_two_models_stat(k1: int, tau: float) -> Callable[[np.ndarray], np.ndarray]:
    return partial(_qr_two_models, k1=k1, tau=tau)
