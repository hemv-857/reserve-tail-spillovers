"""Tests added after the pre-submission review: IRLS against an exact LP solution, the zero floor of the
bootstrap bias correction, and line-ending-independent manifest hashes."""
import numpy as np
import pandas as pd
from scipy.optimize import linprog

from src.models.quantreg import fit_qr, FIT_STATS
from src.analysis import extensions
from src.utils import file_sha256


def _lp_qr(y, X, tau):
    """Exact quantile regression as a linear programme: min tau*1'u + (1-tau)*1'v, y = Xb + u - v."""
    n, k = X.shape
    c = np.r_[np.zeros(2 * k), tau * np.ones(n), (1 - tau) * np.ones(n)]
    A = np.hstack([X, -X, np.eye(n), -np.eye(n)])
    res = linprog(c, A_eq=A, b_eq=y, bounds=[(0, None)] * (2 * k + 2 * n), method="highs")
    return res.x[:k] - res.x[k:2 * k]


def test_irls_matches_lp():
    rng = np.random.default_rng(3)
    n = 300
    X = np.column_stack([np.ones(n), rng.standard_normal((n, 3))])
    y = X @ np.array([0.2, 0.5, -0.3, 0.1]) + rng.standard_t(5, n)
    for tau in (0.05, 0.5, 0.95):
        b_irls, b_lp = fit_qr(y, X, tau), _lp_qr(y, X, tau)
        loss = lambda b: np.sum((y - X @ b) * (tau - (y - X @ b < 0)))
        assert loss(b_irls) <= loss(b_lp) * (1 + 1e-6) + 1e-8
        assert np.max(np.abs(b_irls - b_lp)) < 1e-3
    assert FIT_STATS["fits"] >= 3


def test_bias_correction_floored_at_zero(monkeypatch):
    # point estimate 1, bootstrap draws around 5: the raw correction 2*1 - 5 = -3 must be floored at 0
    vals = iter([{"centred": 1.0, "hit": 1.0}] + [{"centred": 5.0 + 0.01 * b, "hit": 5.0} for b in range(9)])
    monkeypatch.setattr(extensions, "_gitsi", lambda *a, **k: next(vals))
    out = extensions.boot_window(np.zeros((50, 2)), 1, 0.95, 10, ["a", "b"], ["a"], ["b"], 9, 5, 0)
    assert out["bc_centred"] == 0.0
    assert out["basic_lo_centred"] == 0.0 and out["basic_hi_centred"] == 0.0
    assert out["pct_lo_centred"] > 4.9  # percentile bounds are not floored


def test_manifest_hash_ignores_line_endings(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_bytes(b"date,value\n2020-01-01,1\n")
    b.write_bytes(b"date,value\r\n2020-01-01,1\r\n")
    assert file_sha256(a) == file_sha256(b)
