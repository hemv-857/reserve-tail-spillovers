"""Descriptive statistics (Table 1), collinearity diagnostics, and the episode comparison table."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from src.analysis.common import load_frame, save_json
from src.analysis.rolling_connectedness import episode_dummies
from src.features.shocks import vif
from src.utils import Paths, get_logger


def _episode_mask(cfg: dict, idx: pd.DatetimeIndex, key: str) -> np.ndarray:
    e = cfg["episodes"][key]
    end = idx.max() if e["end"] == "latest" else pd.Timestamp(e["end"])
    return (idx >= pd.Timestamp(e["start"])) & (idx <= end)


def describe(cfg: dict, paths: Paths, df: pd.DataFrame | None = None) -> dict:
    log = get_logger("descriptives", paths)
    df = load_frame(cfg, paths) if df is None else df
    G = cfg["global_shocks"]
    outcomes = [o for o in cfg["outcomes"] if o in df.columns]
    # raw-unit shocks for descriptives (undo the sd scaling)
    sd = df.attrs.get("shock_sd", {g: 1.0 for g in G})
    raw = df[outcomes].copy()
    for g in G:
        raw[g] = df[g] * sd[g]
    cols = outcomes + G
    rows = []
    for c in cols:
        x = raw[c].dropna()
        rows.append({"var": c, "n": len(x), "mean": x.mean(), "sd": x.std(), "min": x.min(), "p05": x.quantile(0.05),
                     "p50": x.median(), "p95": x.quantile(0.95), "max": x.max(), "skew": stats.skew(x),
                     "exkurt": stats.kurtosis(x)})
    summ = pd.DataFrame(rows)
    summ.to_csv(paths.tables / "table1_summary_full.csv", index=False)
    ep_rows = []
    for k, e in cfg["episodes"].items():
        m = _episode_mask(cfg, raw.index, k)
        for c in cols:
            x = raw.loc[m, c].dropna()
            ep_rows.append({"episode": k, "label": e["label"], "var": c, "n": len(x), "mean": x.mean(), "sd": x.std(),
                            "p95": x.quantile(0.95) if len(x) else np.nan})
    pd.DataFrame(ep_rows).to_csv(paths.tables / "table1_summary_episodes.csv", index=False)
    corr = raw[cols].corr()
    corr.to_csv(paths.tables / "table1_correlations.csv")
    v = vif(df, G)
    v.to_csv(paths.tables / "vif_global.csv", header=["vif"])
    out = {"n": len(df), "start": df.index.min(), "end": df.index.max(), "vif_max": float(v.max()),
           "pc1_loadings": df.attrs.get("pc1_loadings"), "pc1_share": df.attrs.get("pc1_share"),
           "max_abs_corr_global": float((corr.loc[G, G] - np.eye(len(G))).abs().to_numpy().max()),
           "shock_sd": sd}
    # buffer levels: latest and summary
    blev = df[[f"lvl_{b}" for b in cfg["buffers"]["names"]] + ["lvl_net_forward"]]
    out["buffer_last"] = blev.iloc[-1].to_dict()
    out["buffer_min_net_forward"] = float(blev["lvl_net_forward"].min())
    out["buffer_min_net_forward_date"] = blev["lvl_net_forward"].idxmin()
    save_json(out, paths.tables / "descriptives_summary.json")
    log.info("descriptives: n=%d, VIF max %.2f, max |corr| among global %.2f", out["n"], out["vif_max"],
             out["max_abs_corr_global"])
    return out


def episode_table(cfg: dict, paths: Paths, df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Mean rolling GITSI by tau, global-source decomposition, TCI, and buffer levels per episode vs baseline."""
    df = load_frame(cfg, paths) if df is None else df
    roll = pd.read_csv(paths.tables / "rq4_rolling.csv", parse_dates=["date"])
    glob = [c[4:] for c in roll.columns if c.startswith("G2I_")]
    rows = []
    for t, r in roll.groupby("tau"):
        r = r.reset_index(drop=True)
        D = episode_dummies(cfg, r["date"])
        base = D.sum(axis=1) == 0
        groups = {"baseline": base, **{k: D[k] == 1 for k in cfg["episodes"]}}
        for k, m in groups.items():
            if m.sum() == 0:
                continue
            row = {"tau": t, "episode": k, "n_windows": int(m.sum()), "GITSI": r.loc[m, "GITSI"].mean(),
                   "TCI": r.loc[m, "TCI"].mean()}
            for g in glob:
                row[f"G2I_{g}"] = r.loc[m, f"G2I_{g}"].mean()
            rows.append(row)
    tab = pd.DataFrame(rows)
    # buffer levels (daily frame) by episode
    lv = []
    for k in ["baseline", *cfg["episodes"]]:
        if k == "baseline":
            D = episode_dummies(cfg, pd.Series(df.index, index=df.index))
            m = (D.sum(axis=1) == 0).to_numpy()
        else:
            m = _episode_mask(cfg, df.index, k)
        if m.sum() == 0:
            continue
        lv.append({"episode": k, "B1_mean": df.loc[m, "lvl_B1"].mean(), "B4_mean": df.loc[m, "lvl_B4"].mean(),
                   "net_fwd_mean": df.loc[m, "lvl_net_forward"].mean(), "B2_mean": df.loc[m, "lvl_B2"].mean(),
                   "inr_p95": df.loc[m, "inr"].quantile(0.95), "inr_mean": df.loc[m, "inr"].mean(),
                   "n_days": int(m.sum())})
    lv = pd.DataFrame(lv)
    tab = tab.merge(lv, on="episode", how="left")
    tab.to_csv(paths.tables / "episode_table.csv", index=False)
    return tab
