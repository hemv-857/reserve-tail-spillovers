"""Quantile VAR(p): equation-by-equation quantile regression (Ando, Greenwood-Nimmo and Shin 2022 style).

y_t = c(tau) + sum_l Phi_l(tau) y_{t-l} + e_t(tau). tau = None gives the OLS VAR (DY benchmark).

Sigma(tau), the matrix fed to the GFEVD, can be built three ways (``sigma_method``):
  "uncentred"  e'e / T, as in the ConnectednessApproach R implementation (the pre-registered method). Quantile
               residuals have mean m_i(tau) != 0 away from the median, so this equals C + m m' (C the residual
               covariance) and contains a rank-one offset that creates spillovers between independent variables.
  "centred"    C, the covariance of demeaned residuals (Urjasz 2026). Removes the offset.
  "hit"        D^{1/2} R_hit D^{1/2}: centred variances D with the correlation matrix R_hit of the quantile-hit
               indicators 1{e_i(tau) < 0}, i.e. contemporaneous dependence measured at the quantile itself
               (quantile correlation). Exploratory; noisy in short windows at extreme tau.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.models.quantreg import check_loss, fit_qr


@dataclass
class VARFit:
    const: np.ndarray        # (K,)
    phi: list[np.ndarray]    # p matrices (K x K); phi[l][i, j] = effect of y_{j,t-l-1} on y_{i,t}
    sigma: np.ndarray        # (K x K)
    resid: np.ndarray        # (T-p x K)
    tau: float | None
    offset: np.ndarray | None = None   # (K,) mean quantile residual m(tau)
    cov_centred: np.ndarray | None = None  # (K x K) covariance of demeaned residuals C(tau)


SIGMA_METHODS = ("uncentred", "centred", "hit")


def hit_correlation(E: np.ndarray) -> np.ndarray:
    """Correlation matrix of the quantile-hit indicators 1{e < 0}; identity rows for variables with no variation."""
    h = (E < 0).astype(float)
    h = h - h.mean(axis=0)
    sd = np.sqrt((h ** 2).mean(axis=0))
    ok = sd > 0
    R = np.eye(E.shape[1])
    if ok.sum() > 1:
        hs = h[:, ok] / sd[ok]
        R[np.ix_(ok, ok)] = hs.T @ hs / len(h)
    np.fill_diagonal(R, 1.0)
    return R


def residual_sigma(E: np.ndarray, method: str = "uncentred") -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (Sigma for the GFEVD, offset m, centred covariance C) from quantile residuals E (T x K)."""
    if method not in SIGMA_METHODS:
        raise ValueError(f"sigma_method must be one of {SIGMA_METHODS}, got {method!r}")
    m = E.mean(axis=0)
    Ec = E - m
    C = Ec.T @ Ec / len(E)
    if method == "uncentred":
        sigma = E.T @ E / len(E)          # = C + m m'
    elif method == "centred":
        sigma = C
    else:
        d = np.sqrt(np.diag(C))
        sigma = hit_correlation(E) * np.outer(d, d)
    return sigma, m, C


def lag_matrix(y: np.ndarray, p: int) -> tuple[np.ndarray, np.ndarray]:
    """Return (Y_dep [T-p x K], X [T-p x (1 + K p)]) with X = [1, y_{t-1}, ..., y_{t-p}]."""
    T, K = y.shape
    X = [np.ones((T - p, 1))]
    for lag in range(1, p + 1):
        X.append(y[p - lag:T - lag])
    return y[p:], np.hstack(X)


def fit_var(y: np.ndarray, p: int, tau: float | None, centre: bool = False,
            sigma_method: str | None = None) -> VARFit:
    """Fit the (quantile) VAR. ``sigma_method`` overrides ``centre`` (kept for backward compatibility:
    centre=True is sigma_method="centred")."""
    method = sigma_method or ("centred" if centre else "uncentred")
    Y, X = lag_matrix(np.asarray(y, float), p)
    K = Y.shape[1]
    if tau is None:
        B, *_ = np.linalg.lstsq(X, Y, rcond=None)              # (1+Kp) x K
    else:
        B = np.column_stack([fit_qr(Y[:, i], X, tau) for i in range(K)])
    E = Y - X @ B
    sigma, m, C = residual_sigma(E, method)
    phi = [B[1 + l * K:1 + (l + 1) * K, :].T for l in range(p)]
    return VARFit(B[0], phi, sigma, E, tau, m, C)


def qr_sic(y: np.ndarray, p: int, tau: float = 0.5) -> float:
    """Schwarz criterion for quantile regression (Koenker), summed over equations: log(V/T) + k log(T)/(2T)."""
    Y, X = lag_matrix(np.asarray(y, float), p)
    T, K = Y.shape
    total = 0.0
    for i in range(K):
        b = fit_qr(Y[:, i], X, tau)
        v = check_loss(Y[:, i] - X @ b, tau) / T
        total += np.log(v) + X.shape[1] * np.log(T) / (2 * T)
    return total


def select_lag(y: np.ndarray, candidates: list[int], tau: float = 0.5, max_p: int | None = None) -> tuple[int, dict]:
    """Choose p by the SIC at the median on a common estimation sample (drop max_p initial rows)."""
    max_p = max_p or max(candidates)
    scores = {p: qr_sic(np.asarray(y)[max_p - p:], p, tau) for p in candidates}
    return min(scores, key=scores.get), scores
