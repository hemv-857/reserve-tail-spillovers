"""centred_qconnect: quantile connectedness with a choice of residual matrix, in one file.

Drop-in companion to Varshney and Sharma (2026), "Spurious tail spillovers in quantile connectedness".
Requires numpy and statsmodels only.

    from centred_qconnect import quantile_connectedness
    res = quantile_connectedness(Y, tau=0.95, p=1, H=10, sigma="centred")
    res["TCI"], res["theta"], res["offset_only_TCI"]

``sigma`` chooses the matrix fed to the generalised FEVD:
    "uncentred"  E'E / T, as in the QVAR routine of the R package ConnectednessApproach. Equals C + m m', where
                 m is the mean quantile residual; the rank-one term m m' creates spillovers between unrelated
                 variables away from the median.
    "centred"    C, the covariance of the demeaned residuals (recommended).
    "hit"        D^1/2 R_hit D^1/2, with R_hit the correlation of the quantile-hit indicators 1{e < 0}.

Always report ``offset_only_TCI`` next to an uncentred index: it is the value the uncentred method gives for
variables with the same residual means and variances but no dependence of any kind.

The equivalent change in R (ConnectednessApproach, function QVAR) is to centre the residual matrix before
forming Q:
    Res <- scale(Res, center = TRUE, scale = FALSE)
    Q <- t(Res) %*% Res / nrow(Res)
"""
from __future__ import annotations

import warnings

import numpy as np

__all__ = ["fit_qvar", "residual_matrix", "gfevd", "quantile_connectedness", "offset_closed_form"]
__version__ = "1.0.0"


def fit_qvar(Y: np.ndarray, tau: float, p: int = 1) -> tuple[list[np.ndarray], np.ndarray]:
    """Equation-by-equation quantile VAR(p). Returns (list of p K x K slope matrices, T-p x K residuals)."""
    from statsmodels.regression.quantile_regression import QuantReg
    Y = np.asarray(Y, float)
    T, K = Y.shape
    X = np.hstack([np.ones((T - p, 1))] + [Y[p - l:T - l] for l in range(1, p + 1)])
    D = Y[p:]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        B = np.column_stack([QuantReg(D[:, i], X).fit(q=tau, max_iter=5000, p_tol=1e-6).params for i in range(K)])
    return [B[1 + l * K:1 + (l + 1) * K, :].T for l in range(p)], D - X @ B


def residual_matrix(E: np.ndarray, sigma: str = "centred") -> np.ndarray:
    m = E.mean(axis=0)
    Ec = E - m
    C = Ec.T @ Ec / len(E)
    if sigma == "uncentred":
        return E.T @ E / len(E)
    if sigma == "centred":
        return C
    if sigma == "hit":
        h = (E < 0).astype(float)
        h -= h.mean(axis=0)
        s = np.sqrt((h ** 2).mean(axis=0))
        R = np.eye(E.shape[1])
        ok = s > 0
        R[np.ix_(ok, ok)] = (h[:, ok] / s[ok]).T @ (h[:, ok] / s[ok]) / len(h)
        np.fill_diagonal(R, 1.0)
        d = np.sqrt(np.diag(C))
        return R * np.outer(d, d)
    raise ValueError("sigma must be 'uncentred', 'centred' or 'hit'")


def gfevd(phi: list[np.ndarray], S: np.ndarray, H: int = 10) -> np.ndarray:
    """Row-normalised generalised forecast-error variance decomposition (Pesaran-Shin; Diebold-Yilmaz)."""
    K = S.shape[0]
    A = [np.eye(K)]
    for h in range(1, H):
        A.append(sum(phi[l] @ A[h - 1 - l] for l in range(min(h, len(phi)))))
    num, den, sd = np.zeros((K, K)), np.zeros(K), np.diag(S)
    for Ah in A:
        AS = Ah @ S
        num += AS ** 2 / sd[None, :]
        den += np.diag(AS @ Ah.T)
    th = num / den[:, None]
    return th / th.sum(axis=1, keepdims=True)


def _tci(theta: np.ndarray) -> float:
    return float(100.0 * (theta.sum() - np.trace(theta)) / theta.shape[0])


def quantile_connectedness(Y: np.ndarray, tau: float, p: int = 1, H: int = 10, sigma: str = "centred") -> dict:
    """theta (K x K), TCI, the offset-only benchmark TCI and the mean standardised offset."""
    phi, E = fit_qvar(Y, tau, p)
    theta = gfevd(phi, residual_matrix(E, sigma), H)
    m, C = E.mean(axis=0), np.cov(E, rowvar=False, bias=True)
    K = len(m)
    bench = gfevd([np.zeros((K, K))], np.diag(np.diag(C)) + np.outer(m, m), 1)
    return {"theta": theta, "TCI": _tci(theta), "offset_only_TCI": _tci(bench),
            "z_offset": float(np.mean(np.abs(m) / np.sqrt(np.diag(C)))), "sigma": sigma, "tau": tau}


def offset_closed_form(z: float, K: int, n_source: int | None = None) -> dict:
    """Proposition 1: uncentred TCI (and source-to-target index) of K independent variables with a common
    standardised offset z (z = Phi^{-1}(tau) for Gaussian shocks)."""
    r = (z * z / (1.0 + z * z)) ** 2
    den = 1.0 + (K - 1) * r
    out = {"r": r, "TCI": 100.0 * (K - 1) * r / den}
    if n_source is not None:
        out["S2T"] = 100.0 * n_source * r / den
    return out
