"""Global shocks: standardisation, PC1 global risk index, collinearity diagnostics; final model frames."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.features.buffers import build_buffers
from src.utils import Paths, get_logger


def standardise(df: pd.DataFrame, cols: list[str]) -> tuple[pd.DataFrame, pd.Series]:
    """Divide each column by its sample sd (no centring), returning the scaled frame and the sds."""
    sd = df[cols].std()
    out = df.copy()
    out[cols] = df[cols] / sd
    return out, sd


def pc1_index(df: pd.DataFrame, cols: list[str]) -> tuple[pd.Series, np.ndarray, float]:
    """First principal component of standardised shocks, signed so that loadings sum positive (adverse)."""
    x = df[cols].dropna()
    z = (x - x.mean()) / x.std()
    vals, vecs = np.linalg.eigh(np.cov(z.T))
    w = vecs[:, np.argmax(vals)]
    if w.sum() < 0:
        w = -w
    pc = z @ w
    pc = pc / pc.std()
    share = float(vals.max() / vals.sum())
    return pd.Series(pc, index=x.index).reindex(df.index), w, share


def vif(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    x = df[cols].dropna()
    out = {}
    for c in cols:
        others = [o for o in cols if o != c]
        X = np.column_stack([np.ones(len(x)), x[others].to_numpy()])
        beta, *_ = np.linalg.lstsq(X, x[c].to_numpy(), rcond=None)
        resid = x[c].to_numpy() - X @ beta
        r2 = 1 - resid.var() / x[c].var(ddof=0)
        out[c] = 1.0 / (1.0 - r2)
    return pd.Series(out)


def make_model_frame(cfg: dict, paths: Paths, changes: pd.DataFrame, with_buffers: bool = True) -> pd.DataFrame:
    """Estimation frame on the main sample: scaled shocks, outcomes, lags, buffers, PC1, oil-regime flag."""
    log = get_logger("features", paths)
    g = cfg["global_shocks"]
    df = changes.copy()
    outcomes = [o for o in cfg["outcomes"] if o in df.columns]
    for o in outcomes + [c for c in ("india_vix", "nifty_tri") if c in df.columns]:
        df[f"lag_{o}"] = df[o].shift(1)
    if with_buffers:
        buf = build_buffers(cfg, paths, df.index)
        df = df.join(buf)
    df = df[(df.index >= pd.Timestamp(cfg["sample"]["start"])) & (df.index <= pd.Timestamp(cfg["sample"]["end"]))]
    df = df.dropna(subset=g + ["inr", "nifty"])
    if cfg.get("standardise_global", True):
        df, sd = standardise(df, g)
        df.attrs["shock_sd"] = sd.to_dict()
        log.info("global shock sds (raw units): %s", {k: round(v, 4) for k, v in sd.items()})
    pc, w, share = pc1_index(df, g)
    df["pc1"] = pc
    df.attrs["pc1_loadings"] = dict(zip(g, w.round(3)))
    df.attrs["pc1_share"] = share
    thr = df["brent"].quantile(float(cfg["oil_regime_quantile"]))
    df["oil_shock"] = (df["brent"] > thr).astype(float)
    df.attrs["outcomes"] = outcomes
    return df
