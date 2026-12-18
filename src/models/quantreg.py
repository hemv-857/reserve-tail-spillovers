"""Quantile-regression wrappers: single fits, quantile processes, pseudo-R2, crossing and rearrangement."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.regression.quantile_regression import QuantReg
from statsmodels.tools.sm_exceptions import ConvergenceWarning, IterationLimitWarning

MAX_ITER = 5000
P_TOL = 1e-6


def design(df: pd.DataFrame, xcols: list[str]) -> np.ndarray:
    return np.column_stack([np.ones(len(df)), df[xcols].to_numpy(dtype=float)])


# Fits that stopped at the iteration limit, counted per process so that non-convergence is visible
# (statsmodels warns once per fit; the warnings are captured rather than printed for every window).
FIT_STATS = {"fits": 0, "iteration_limit": 0}


def fit_qr(y: np.ndarray, X: np.ndarray, tau: float) -> np.ndarray:
    """Koenker-Bassett quantile regression coefficients (statsmodels IRLS, at most MAX_ITER iterations,
    relative tolerance P_TOL). Fits that reach the iteration limit are counted in FIT_STATS."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", (ConvergenceWarning, IterationLimitWarning))
        warnings.simplefilter("ignore", RuntimeWarning)
        beta = QuantReg(y, X).fit(q=tau, max_iter=MAX_ITER, p_tol=P_TOL).params
    FIT_STATS["fits"] += 1
    if any(issubclass(w.category, (ConvergenceWarning, IterationLimitWarning)) for w in caught):
        FIT_STATS["iteration_limit"] += 1
    return beta


def fit_qr_kernel(y: np.ndarray, X: np.ndarray, tau: float) -> tuple[np.ndarray, np.ndarray]:
    """Coefficients and Koenker kernel (Epanechnikov, Hall-Sheather bandwidth) standard errors."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", (ConvergenceWarning, IterationLimitWarning, RuntimeWarning))
        r = QuantReg(y, X).fit(q=tau, max_iter=MAX_ITER, p_tol=P_TOL, vcov="robust", kernel="epa",
                               bandwidth="hsheather")
    return r.params, r.bse


def check_loss(u: np.ndarray, tau: float) -> float:
    return float(np.sum(u * (tau - (u < 0))))


def pseudo_r2(y: np.ndarray, X: np.ndarray, beta: np.ndarray, tau: float) -> float:
    """Koenker-Machado (1999) R1(tau) = 1 - V(full) / V(intercept only)."""
    v_full = check_loss(y - X @ beta, tau)
    v_null = check_loss(y - np.quantile(y, tau), tau)
    return 1.0 - v_full / v_null


def quantile_process(df: pd.DataFrame, y: str, xcols: list[str], taus: list[float]) -> pd.DataFrame:
    """Coefficients b(tau) for all taus: rows = tau, columns = ['const', *xcols]."""
    Y, X = df[y].to_numpy(float), design(df, xcols)
    rows = [fit_qr(Y, X, t) for t in taus]
    return pd.DataFrame(rows, index=pd.Index(taus, name="tau"), columns=["const", *xcols])


def ols(df: pd.DataFrame, y: str, xcols: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """OLS coefficients with HC1 standard errors (comparator)."""
    Y, X = df[y].to_numpy(float), design(df, xcols)
    beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
    e = Y - X @ beta
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    meat = (X * e[:, None] ** 2).T @ X
    v = xtx_inv @ meat @ xtx_inv * n / (n - k)
    return beta, np.sqrt(np.diag(v))


def crossing_rate(df: pd.DataFrame, process: pd.DataFrame, xcols: list[str]) -> float:
    """Share of in-sample observations whose fitted quantiles are not monotone in tau."""
    X = design(df, xcols)
    q = X @ process.to_numpy().T  # n x n_tau
    return float(np.mean(np.any(np.diff(q, axis=1) < -1e-12, axis=1)))


def rearrange(fitted_quantiles: np.ndarray) -> np.ndarray:
    """Chernozhukov-Fernandez-Val-Galichon (2010) rearrangement on a tau grid: sort each row."""
    return np.sort(fitted_quantiles, axis=1)
