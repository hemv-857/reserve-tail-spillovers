"""The offset term in uncentred quantile connectedness: closed form, decomposition and finite-sample behaviour."""
import numpy as np
import pytest
from scipy.stats import norm

from src.models.connectedness import gfevd, indices, offset_benchmark, offset_indices, offset_ratio
from src.models.qvar import fit_var, hit_correlation, residual_sigma


@pytest.mark.parametrize("K,n_src", [(2, 1), (6, 4), (7, 4)])
@pytest.mark.parametrize("tau", [0.05, 0.10, 0.90, 0.95, 0.99])
def test_closed_form_matches_numerical_gfevd(K, n_src, tau):
    z = norm.ppf(tau)
    names = [f"v{i}" for i in range(K)]
    sigma = np.eye(K) + z ** 2 * np.ones((K, K))
    num = indices(gfevd([np.zeros((K, K))], sigma, 10), names, names[:n_src], names[n_src:])
    cf = offset_indices(z, K, n_src)
    assert np.isclose(num["TCI"], cf["TCI"])
    assert np.isclose(num["GITSI"], cf["S2T"])


def test_offset_is_symmetric_and_zero_at_median():
    assert np.isclose(offset_ratio(norm.ppf(0.05)), offset_ratio(norm.ppf(0.95)))
    assert offset_indices(0.0, 6, 4)["TCI"] == 0.0
    # monotone in |z|: more extreme quantiles give more spurious connectedness
    vals = [offset_indices(norm.ppf(t), 6, 4)["TCI"] for t in (0.6, 0.75, 0.9, 0.95, 0.99)]
    assert all(a < b for a, b in zip(vals, vals[1:]))


def test_uncentred_sigma_is_centred_plus_rank_one():
    rng = np.random.default_rng(0)
    E = rng.standard_normal((500, 4)) - np.array([1.6, 1.0, 0.2, 2.0])
    su, m, C = residual_sigma(E, "uncentred")
    sc, *_ = residual_sigma(E, "centred")
    assert np.allclose(su, C + np.outer(m, m))
    assert np.allclose(sc, C)
    sh, *_ = residual_sigma(E, "hit")
    assert np.allclose(np.diag(sh), np.diag(C))
    assert np.all(np.linalg.eigvalsh(sh) > -1e-10)


def test_hit_correlation_handles_constant_column():
    E = np.column_stack([np.ones(50), np.linspace(-1, 1, 50), -np.linspace(-1, 1, 50)])
    R = hit_correlation(E)
    assert np.allclose(np.diag(R), 1.0)
    assert R[0, 1] == 0.0 and np.isclose(R[1, 2], -1.0)


def test_benchmark_equals_closed_form_for_common_offset():
    z = norm.ppf(0.95)
    names = list("abcdef")
    b = offset_benchmark(np.full(6, -z), np.eye(6), names, list("abcd"), list("ef"))
    assert np.isclose(b["TCI"], offset_indices(z, 6, 4)["TCI"])


def test_independent_series_uncentred_tail_index_is_the_offset():
    """Six independent Gaussian AR(1) series, no connection at all. Uncentred tail TCI is near the closed form;
    centred tail TCI and the median TCI are near zero."""
    rng = np.random.default_rng(7)
    T, K = 2000, 6
    y = np.zeros((T, K))
    for t in range(1, T):
        y[t] = 0.2 * y[t - 1] + rng.standard_normal(K)
    y = y[100:]
    names = [f"v{i}" for i in range(K)]
    tci = {}
    for method in ("uncentred", "centred"):
        f = fit_var(y, 1, 0.95, sigma_method=method)
        tci[method] = indices(gfevd(f.phi, f.sigma, 10), names, names[:4], names[4:])["TCI"]
    cf = offset_indices(norm.ppf(0.95), K, 4)["TCI"]
    assert abs(tci["uncentred"] - cf) < 3.0
    assert tci["centred"] < 5.0


@pytest.mark.parametrize("rho", [0.0, 0.3, 0.7, 1.0])
def test_equicorrelated_closed_form_and_compression(rho):
    """Proposition 2: Phi = 0, equicorrelation rho, common offset z. Uncentred off-diagonal share
    a = ((rho + z^2) / (1 + z^2))^2; centred a = rho^2. Uncentred TCI lies in [offset value, 100 (K-1)/K]."""
    K, z = 6, norm.ppf(0.95)
    C = (1 - rho) * np.eye(K) + rho * np.ones((K, K))
    names = [f"v{i}" for i in range(K)]
    for sigma, a in ((C + z ** 2 * np.ones((K, K)), ((rho + z ** 2) / (1 + z ** 2)) ** 2), (C, rho ** 2)):
        tci = indices(gfevd([np.zeros((K, K))], sigma, 5), names, names[:4], names[4:])["TCI"]
        assert np.isclose(tci, 100 * (K - 1) * a / (1 + (K - 1) * a))
    unc = indices(gfevd([np.zeros((K, K))], C + z ** 2 * np.ones((K, K)), 5), names, names[:4], names[4:])["TCI"]
    assert offset_indices(z, K, 4)["TCI"] - 1e-9 <= unc <= 100 * (K - 1) / K + 1e-9


def test_heterogeneous_offsets_closed_form():
    """Appendix S1: Phi = 0, P = I, offsets z_i. theta_ij = q_i q_j / (1 + q_i sum_{k != i} q_k), q = z^2/(1+z^2)."""
    z = np.array([1.2, 1.645, 0.8, 2.0, 1.5])
    sd = np.array([1.0, 2.0, 0.5, 3.0, 1.5])
    K = len(z)
    sigma = np.diag(sd ** 2) + np.outer(sd * z, sd * z)
    th = gfevd([np.zeros((K, K))], sigma, 3)
    q = z ** 2 / (1 + z ** 2)
    expected = np.outer(q, q) / (1 + q[:, None] * (q.sum() - q)[:, None])
    np.fill_diagonal(expected, 1 / (1 + q * (q.sum() - q)))
    assert np.allclose(th, expected)


@pytest.mark.parametrize("H", [1, 5, 20])
def test_closed_forms_hold_with_diagonal_dynamics(H):
    """Corollary 2: with diagonal Phi_l (own lags only) the MA matrices are diagonal and cancel in the GFEVD, so
    Propositions 1, 2 and S1 hold exactly at every horizon."""
    rng = np.random.default_rng(3)
    K, n_src = 6, 4
    names = [f"v{i}" for i in range(K)]
    phi = [np.diag(rng.uniform(-0.6, 0.6, K)), np.diag(rng.uniform(-0.3, 0.3, K))]
    z = norm.ppf(0.95)
    sigma = np.eye(K) + z ** 2 * np.ones((K, K))
    num = indices(gfevd(phi, sigma, H), names, names[:n_src], names[n_src:])
    cf = offset_indices(z, K, n_src)
    assert np.isclose(num["TCI"], cf["TCI"]) and np.isclose(num["GITSI"], cf["S2T"])
    # heterogeneous offsets and scales (Proposition S1)
    zs, sd = rng.uniform(0.5, 2.0, K), rng.uniform(0.5, 3.0, K)
    sig = np.diag(sd ** 2) + np.outer(zs * sd, zs * sd)
    q = zs ** 2 / (1 + zs ** 2)
    th = np.outer(q, q) / (1 + q * (q.sum() - q))[:, None]
    np.fill_diagonal(th, 1 / (1 + q * (q.sum() - q)))
    assert np.allclose(gfevd(phi, sig, H), th)
    # a non-diagonal Phi breaks the equality (the corollary is not vacuous)
    phi_nd = [phi[0] + 0.3 * (np.ones((K, K)) - np.eye(K))]
    assert not np.isclose(indices(gfevd(phi_nd, sigma, max(H, 2)), names, names[:n_src], names[n_src:])["TCI"],
                          cf["TCI"])


def test_survival_clayton_has_upper_but_not_lower_tail_dependence():
    from src.analysis.extensions import survival_clayton_normal
    y = survival_clayton_normal(200_000, 2, 2.0, np.random.default_rng(0))
    q_hi, q_lo = np.quantile(y, 0.99, axis=0), np.quantile(y, 0.01, axis=0)
    up = np.mean((y[:, 0] > q_hi[0]) & (y[:, 1] > q_hi[1])) / 0.01
    lo = np.mean((y[:, 0] < q_lo[0]) & (y[:, 1] < q_lo[1])) / 0.01
    assert up > 0.55 and lo < 0.25          # lambda_U = 2^(-1/2) = 0.71; lambda_L = 0
    assert np.allclose(y.std(0), 1, atol=0.02) and np.allclose(y.mean(0), 0, atol=0.02)


def test_block_bootstrap_indices():
    from src.analysis.extensions import block_indices
    ix = block_indices(203, 10, np.random.default_rng(1))
    assert len(ix) == 203 and ix.min() >= 0 and ix.max() < 203
    assert np.all((np.diff(ix[:10]) == 1) | (np.diff(ix[:10]) == -202))
