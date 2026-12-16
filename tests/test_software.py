"""The standalone software/centred_qconnect.py agrees with the pipeline implementation."""
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "software"))
import centred_qconnect as cq  # noqa: E402

from src.models.connectedness import gfevd, indices, offset_benchmark, offset_indices  # noqa: E402
from src.models.qvar import fit_var, residual_sigma  # noqa: E402


@pytest.mark.parametrize("method", ["uncentred", "centred", "hit"])
def test_standalone_matches_pipeline(method):
    y = np.random.default_rng(5).standard_normal((300, 4))
    names = list("abcd")
    f = fit_var(y, 1, 0.9)
    sig, *_ = residual_sigma(f.resid, method)
    ref = indices(gfevd(f.phi, sig, 10), names, names, names)["TCI"]
    out = cq.quantile_connectedness(y, 0.9, 1, 10, method)
    assert np.isclose(out["TCI"], ref, atol=1e-3)
    b = offset_benchmark(f.offset, f.cov_centred, names, names, names)["TCI"]
    assert np.isclose(out["offset_only_TCI"], b, atol=1e-3)


def test_standalone_closed_form():
    z = norm.ppf(0.95)
    assert np.isclose(cq.offset_closed_form(z, 6, 4)["S2T"], offset_indices(z, 6, 4)["S2T"])
