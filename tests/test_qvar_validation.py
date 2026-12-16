"""Connectedness validation: closed form at H = 1; tau = 0.5 QVAR vs OLS Diebold-Yilmaz on Gaussian VAR data."""
import numpy as np

from src.models.connectedness import gfevd, indices, ma_coefficients
from src.models.qvar import fit_var, select_lag


def _simulate_var(T=6000, seed=1):
    rng = np.random.default_rng(seed)
    phi = np.array([[0.4, 0.2, 0.0], [0.1, 0.3, 0.2], [0.0, 0.25, 0.35]])
    L = np.array([[1.0, 0, 0], [0.5, 1.0, 0], [0.3, 0.4, 1.0]])
    y = np.zeros((T, 3))
    for t in range(1, T):
        y[t] = phi @ y[t - 1] + L @ rng.standard_normal(3)
    return y[200:], phi, L @ L.T


def test_gfevd_closed_form_horizon_one():
    sigma = np.array([[1.0, 0.5, 0.2], [0.5, 2.0, 0.3], [0.2, 0.3, 1.5]])
    theta = gfevd([np.zeros((3, 3))], sigma, H=1, normalise=False)
    expected = sigma ** 2 / np.outer(np.diag(sigma), np.diag(sigma))
    assert np.allclose(theta, expected)


def test_rows_normalised_and_index_identities():
    y, phi, sigma = _simulate_var(T=1500)
    th = gfevd([phi], sigma, H=10)
    assert np.allclose(th.sum(axis=1), 1.0)
    idx = indices(th, ["a", "b", "c"], ["a"], ["b", "c"])
    # sum of NET is zero; TCI equals mean FROM
    assert abs(sum(idx[f"NET_{n}"] for n in "abc")) < 1e-9
    assert np.isclose(idx["TCI"], np.mean([idx[f"FROM_{n}"] for n in "abc"]))


def test_ma_coefficients_var1_are_powers():
    phi = np.array([[0.5, 0.1], [0.0, 0.3]])
    A = ma_coefficients([phi], 4)
    assert np.allclose(A[3], np.linalg.matrix_power(phi, 3))


def test_median_qvar_matches_ols_dy_on_gaussian_var():
    y, phi_true, sigma_true = _simulate_var()
    ols = fit_var(y, 1, None)
    med = fit_var(y, 1, 0.5)
    tci_ols = indices(gfevd(ols.phi, ols.sigma, 10), list("abc"), ["a"], ["b", "c"])["TCI"]
    tci_med = indices(gfevd(med.phi, med.sigma, 10), list("abc"), ["a"], ["b", "c"])["TCI"]
    tci_true = indices(gfevd([phi_true], sigma_true, 10), list("abc"), ["a"], ["b", "c"])["TCI"]
    assert abs(tci_ols - tci_true) < 2.0
    assert abs(tci_med - tci_ols) < 2.0      # percentage points of TCI
    assert np.allclose(med.phi[0], ols.phi[0], atol=0.05)


def test_lag_selection_picks_true_order():
    y, *_ = _simulate_var(T=3000)
    p, _ = select_lag(y, [1, 2])
    assert p == 1
