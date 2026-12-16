"""Quantile regression, bootstrap and Holm sanity checks."""
import numpy as np

from src.models.bootstrap import block_bootstrap, mbb_indices, qr_stat, summarise
from src.models.quantreg import fit_qr, pseudo_r2
from src.utils import holm


def test_qr_recovers_location_scale_slopes():
    rng = np.random.default_rng(3)
    n = 4000
    x = rng.normal(size=n)
    y = 1.0 + 0.5 * x + (1 + 0.5 * np.abs(x)) * rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    b50 = fit_qr(y, X, 0.5)
    assert abs(b50[1] - 0.5) < 0.08
    assert pseudo_r2(y, X, b50, 0.5) > 0


def test_mbb_indices_blocks_are_contiguous():
    idx = mbb_indices(100, 10, np.random.default_rng(0))
    assert len(idx) == 100
    assert all((idx[i + 1] - idx[i]) % 100 == 1 for i in range(9))


def test_bootstrap_is_deterministic():
    rng = np.random.default_rng(4)
    n = 600
    x = rng.normal(size=n)
    y = x + rng.standard_t(5, size=n)
    data = np.column_stack([y, np.ones(n), x])
    d1 = block_bootstrap(data, qr_stat((0.5,)), reps=20, block=10, seed=1, n_jobs=1)
    d2 = block_bootstrap(data, qr_stat((0.5,)), reps=20, block=10, seed=1, n_jobs=2)
    assert np.allclose(d1, d2)
    s = summarise(np.array([1.0, 1.0]), d1)
    assert s["p"][1] < 0.01


def test_holm():
    adj = holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])
    assert np.isnan(holm([np.nan, 0.02])[0])
