"""Generalised FEVD connectedness (Diebold-Yilmaz 2012; Pesaran-Shin 1998) for (quantile) VARs.

theta_ij(H) = sigma_jj^{-1} sum_{h<H} (e_i' A_h Sigma e_j)^2 / sum_{h<H} (e_i' A_h Sigma A_h' e_i),
rows normalised to one. theta_ij = share of the H-step forecast-error variance of variable i due to shocks to j.
"""
from __future__ import annotations

import numpy as np


def ma_coefficients(phi: list[np.ndarray], H: int) -> list[np.ndarray]:
    """A_0 = I, A_h = sum_{l=1}^{min(h,p)} Phi_l A_{h-l}, for h = 0..H-1."""
    K = phi[0].shape[0]
    A = [np.eye(K)]
    for h in range(1, H):
        A.append(sum(phi[l] @ A[h - 1 - l] for l in range(min(h, len(phi)))))
    return A


def gfevd(phi: list[np.ndarray], sigma: np.ndarray, H: int, normalise: bool = True) -> np.ndarray:
    A = ma_coefficients(phi, H)
    K = sigma.shape[0]
    num = np.zeros((K, K))
    den = np.zeros(K)
    sd = np.diag(sigma)
    for Ah in A:
        AS = Ah @ sigma
        num += AS ** 2 / sd[None, :]
        den += np.diag(AS @ Ah.T)
    theta = num / den[:, None]
    if normalise:
        theta = theta / theta.sum(axis=1, keepdims=True)
    return theta


def indices(theta: np.ndarray, names: list[str], global_vars: list[str], india_vars: list[str]) -> dict[str, float]:
    """TCI, directional TO/FROM/NET per variable, and the Global-to-India Tail Spillover Index (GITSI)."""
    K = len(names)
    off = theta - np.diag(np.diag(theta))
    out = {"TCI": 100.0 * off.sum() / K}
    to = 100.0 * off.sum(axis=0)
    frm = 100.0 * off.sum(axis=1)
    for k, n in enumerate(names):
        out[f"TO_{n}"] = to[k]
        out[f"FROM_{n}"] = frm[k]
        out[f"NET_{n}"] = to[k] - frm[k]
    gi = [names.index(v) for v in global_vars]
    ii = [names.index(v) for v in india_vars]
    out["GITSI"] = 100.0 * theta[np.ix_(ii, gi)].sum() / len(ii)
    out["IGTSI"] = 100.0 * theta[np.ix_(gi, ii)].sum() / len(gi)   # India-to-Global (reverse direction)
    return out


# ---------------------------------------------------------------------------------------------------------------
# The offset term in uncentred quantile connectedness
# ---------------------------------------------------------------------------------------------------------------
def offset_ratio(z: float | np.ndarray) -> float | np.ndarray:
    """r(z) = (z^2 / (1 + z^2))^2, the unnormalised H=1 GFEVD share any variable receives from any other when the
    variables are independent, have unit-variance innovations and all quantile residuals carry the same
    standardised offset z (for Gaussian innovations z = Phi^{-1}(tau))."""
    z2 = np.asarray(z, float) ** 2
    return (z2 / (1.0 + z2)) ** 2


def offset_indices(z: float, K: int, n_source: int) -> dict[str, float]:
    """Closed-form TCI and source-to-target spillover index produced by the offset alone (Proposition 1).

    Phi = 0, independent unit-variance innovations, common standardised offset z, H = 1 (with Phi = 0 the
    horizon does not matter). Sigma = I + z^2 11'. Then theta_ij = r / (1 + (K-1) r) for i != j, so
        TCI = 100 (K-1) r / (1 + (K-1) r),   S->T index = 100 n_source r / (1 + (K-1) r).
    """
    r = float(offset_ratio(z))
    den = 1.0 + (K - 1) * r
    return {"r": r, "TCI": 100.0 * (K - 1) * r / den, "S2T": 100.0 * n_source * r / den}


def offset_benchmark(offset: np.ndarray, cov_centred: np.ndarray, names: list[str], global_vars: list[str],
                     india_vars: list[str]) -> dict[str, float]:
    """Indices implied by the offset alone: Phi = 0 and Sigma = diag(C) + m m' (no dependence of any kind).

    This is the value the uncentred index takes for variables that are completely unconnected but have the
    estimated residual offsets m and variances diag(C). It generalises offset_indices to heterogeneous offsets."""
    K = len(names)
    sigma = np.diag(np.diag(cov_centred)) + np.outer(offset, offset)
    return indices(gfevd([np.zeros((K, K))], sigma, 1), names, global_vars, india_vars)
