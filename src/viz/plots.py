"""Conference Figures 1-6 and journal Figures 1-5 (fig7-fig11). Colour-blind-safe (Okabe-Ito), grayscale-friendly (line styles + markers), PDF + PNG output."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import io  # noqa: E402

from PIL import Image  # noqa: E402

from src.utils import ROOT, Paths  # noqa: E402

OI = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#0072B2", "#D55E00", "#CC79A7", "#F0E442"]
LS = ["-", "--", "-.", ":"]
MK = ["o", "s", "^", "D"]

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150, "savefig.bbox": "tight"})


def _save(fig, paths: Paths, name: str, tiff: bool = False) -> None:
    dirs = [paths.figures, paths.paper_figures]
    journal = ROOT / "paper_journal" / "figures"
    if tiff and not paths.synthetic:
        journal.mkdir(parents=True, exist_ok=True)
        dirs.append(journal)
    for d in dirs:
        fig.savefig(d / f"{name}.pdf")
    fig.savefig(paths.figures / f"{name}.png", dpi=150)
    if tiff:  # journal artwork (ASMBI): 600 dpi TIFF, LZW-compressed, RGB without an alpha channel
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=600, facecolor="white")
        img = Image.open(buf).convert("RGB")
        for d in [paths.figures] + ([journal] if journal in dirs else []):
            img.save(d / f"{name}.tif", compression="tiff_lzw", dpi=(600, 600))
    plt.close(fig)


def _shade(ax, cfg: dict, end: pd.Timestamp, label: bool = False, hatch: bool = False) -> None:
    """Mark the stress episodes: grey tint (conference figures) or hatching without tint (journal artwork)."""
    for i, (k, e) in enumerate(cfg["episodes"].items()):
        a = pd.Timestamp(e["start"])
        b = end if e["end"] == "latest" else pd.Timestamp(e["end"])
        if a <= end:
            lab = "Stress episodes" if (label and i == 0) else None
            if hatch:
                ax.axvspan(a, b, facecolor="none", edgecolor="0.55", hatch="////", lw=0, zorder=0, label=lab)
            else:
                ax.axvspan(a, b, color="0.85", lw=0, zorder=0, label=lab)


def fig1_levels(cfg: dict, paths: Paths, df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.2), sharex=True)
    end = df.index.max()
    ax = axes[0]
    _shade(ax, cfg, end, True)
    ax.plot(df.index, df["lvl_inr"], color=OI[0], lw=0.9, label="INR per USD")
    ax.set_ylabel("INR per USD")
    ax.legend(loc="upper left", frameon=False)
    ax = axes[1]
    _shade(ax, cfg, end)
    ax.plot(df.index, df["lvl_B1"], color=OI[4], lw=1.1, ls="-", label="Headline reserves (B1)")
    ax.plot(df.index, df["lvl_B4"], color=OI[5], lw=1.1, ls="--", label="Net-of-forward reserves (B4)")
    ax.set_ylabel("USD bn (as known at t-1)")
    ax.legend(loc="upper left", frameon=False)
    _save(fig, paths, "fig1_levels")


def fig2_process(cfg: dict, paths: Paths) -> None:
    c = pd.read_csv(paths.tables / "rq1_qr_coefficients.csv")
    ols = pd.read_csv(paths.tables / "rq1_ols.csv")
    outcomes = list(dict.fromkeys(c["outcome"]))
    G = cfg["global_shocks"]
    fig, axes = plt.subplots(len(outcomes), len(G), figsize=(7.0, 1.75 * len(outcomes) + 0.4), sharex=True)
    axes = np.atleast_2d(axes)
    for i, y in enumerate(outcomes):
        for j, s in enumerate(G):
            ax = axes[i, j]
            d = c[(c.outcome == y) & (c["var"] == s)].sort_values("tau")
            ax.fill_between(d.tau, d.lo, d.hi, color="0.8", lw=0)
            ax.plot(d.tau, d.est, color=OI[0], marker="o", ms=2.5, lw=1)
            o = ols[(ols.outcome == y) & (ols["var"] == s)]
            if len(o):
                ax.axhline(o.est.iloc[0], color=OI[5], ls="--", lw=0.9)
            ax.axhline(0, color="0.4", lw=0.5)
            if i == 0:
                ax.set_title(cfg["global_labels"][s])
            if j == 0:
                ax.set_ylabel(cfg["outcome_labels"][y].replace(" (-return)", "\n(-return)"), fontsize=8)
            if i == len(outcomes) - 1:
                ax.set_xlabel(r"$\tau$")
    fig.text(0.5, -0.02, "Solid: quantile-regression slope per 1 sd shock (95% block-bootstrap band); dashed: OLS.",
             ha="center", fontsize=7.5)
    fig.tight_layout()
    _save(fig, paths, "fig2_quantile_process")


def fig3_interactions(cfg: dict, paths: Paths) -> None:
    c = pd.read_csv(paths.tables / "rq2_interaction_coefficients.csv")
    c = c[c.outcome == "inr"]
    G = cfg["global_shocks"]
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 4.4), sharex=True)
    axes = axes.ravel()
    for j, s in enumerate(G):
        ax = axes[j]
        for k, (b, col, ls, mk) in enumerate((("B1", OI[4], "-", "o"), ("B4", OI[5], "--", "s"))):
            d = c[(c.buffer == b) & (c["var"] == f"x_{s}_z_{b}")].sort_values("tau")
            off = (-0.006 if k == 0 else 0.006)
            ax.errorbar(d.tau + off, d.est, yerr=[d.est - d.lo, d.hi - d.est], color=col, ls=ls, marker=mk, ms=3,
                        lw=1, capsize=1.5, label=cfg["buffers"]["labels"][b] + f" ({b})")
        ax.axhline(0, color="0.4", lw=0.5)
        ax.set_title(cfg["global_labels"][s] + r" $\times$ buffer")
        if j >= 2:
            ax.set_xlabel(r"$\tau$")
        if j % 2 == 0:
            ax.set_ylabel(r"$\gamma(\tau)$")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="lower center", ncol=2, fontsize=8)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    _save(fig, paths, "fig3_interactions")


def fig4_rolling(cfg: dict, paths: Paths) -> None:
    r = pd.read_csv(paths.tables / "rq4_rolling.csv", parse_dates=["date"])
    cpath = paths.tables / "rq4_rolling_centred.csv"
    n = 3 if cpath.exists() else 2
    fig, axes = plt.subplots(n, 1, figsize=(6.5, 2.0 * n + 0.4), sharex=True)
    end = r.date.max()
    cols = {0.05: OI[2], 0.5: OI[0], 0.95: OI[5]}
    for k, t in enumerate(sorted(r.tau.unique())):
        d = r[r.tau == t]
        axes[0].plot(d.date, d.TCI, color=cols.get(t, OI[k]), ls=LS[k], lw=0.9, label=fr"$\tau$={t:.2f}")
        axes[1].plot(d.date, d.GITSI, color=cols.get(t, OI[k]), ls=LS[k], lw=0.9, label=fr"$\tau$={t:.2f}")
    axes[0].set_ylabel("TCI (%)")
    axes[1].set_ylabel("GITSI (%)")
    axes[0].set_title("Total connectedness", loc="left")
    axes[1].set_title("Global-to-India spillover (uncentred quantile residuals)", loc="left")
    if n == 3:
        c = pd.read_csv(cpath, parse_dates=["date"])
        m = r[r.tau == 0.5]
        axes[2].plot(c.date, c.GITSI, color=OI[5], ls=LS[2], lw=0.9, label=r"$\tau$=0.95, centred")
        axes[2].plot(m.date, m.GITSI, color=OI[0], ls=LS[1], lw=0.9, label=r"$\tau$=0.50")
        axes[2].set_ylabel("GITSI (%)")
        axes[2].set_title("Global-to-India spillover, tail with centred residuals", loc="left")
    for ax in axes:
        _shade(ax, cfg, end)
    for ax in axes[:2]:  # legend sits in the empty band between the tail and median lines
        ax.legend(ncol=3, fontsize=7, loc="center right", frameon=False)
    if n == 3:
        axes[2].legend(frameon=False, ncol=2, fontsize=7, loc="upper left")
    fig.tight_layout()
    _save(fig, paths, "fig4_rolling_connectedness")


def fig5_episodes(cfg: dict, paths: Paths) -> None:
    t = pd.read_csv(paths.tables / "episode_table.csv")
    eps = [e for e in ["baseline", *cfg["episodes"]] if e in set(t.episode)]
    labels = ["Non-\nepisode" if e == "baseline" else cfg["episodes"][e]["label"].replace(" / ", "/\n")
              .replace("EM sell-off 2018", "EM sell-off\n2018").replace("Taper tantrum", "Taper\ntantrum") for e in eps]
    series = {r"$\tau$=0.50": [t[np.isclose(t.tau, 0.5) & (t.episode == e)].GITSI.iloc[0] for e in eps],
              r"$\tau$=0.95": [t[np.isclose(t.tau, 0.95) & (t.episode == e)].GITSI.iloc[0] for e in eps]}
    cpath = paths.tables / "rq4_rolling_centred.csv"
    if cpath.exists():
        from src.analysis.rolling_connectedness import episode_dummies
        c = pd.read_csv(cpath, parse_dates=["date"]).reset_index(drop=True)
        D = episode_dummies(cfg, c["date"])
        series[r"$\tau$=0.95, centred residuals"] = [
            c.loc[(D.sum(axis=1) == 0) if e == "baseline" else (D[e] == 1), "GITSI"].mean() for e in eps]
    fig, ax = plt.subplots(figsize=(6.5, 2.9))
    w = 0.8 / len(series)
    hatches = ["", "///", "..."]
    for k, (lab, v) in enumerate(series.items()):
        ax.bar(np.arange(len(eps)) + (k - (len(series) - 1) / 2) * w, v, w, color=["0.85", "0.45", "0.7"][k],
               hatch=hatches[k], edgecolor="black", lw=0.5, label=lab)
    ax.set_xticks(np.arange(len(eps)), labels, fontsize=7)
    ax.set_ylabel("Mean rolling GITSI (%)")
    ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7.5)
    _save(fig, paths, "fig5_episodes")


def fig6_buffer_vs_gitsi(cfg: dict, paths: Paths, df: pd.DataFrame) -> None:
    r = pd.read_csv(paths.tables / "rq4_rolling.csv", parse_dates=["date"])
    r = r[r.tau == cfg["tail_tau"]].set_index("date")
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(6.5, 4.0), sharex=True)
    for a in (ax, ax2):
        _shade(a, cfg, r.index.max())
    ax.plot(r.index, r.GITSI, color=OI[0], lw=0.9, label=r"GITSI($\tau$=0.95)")
    cpath = paths.tables / "rq4_rolling_centred.csv"
    if cpath.exists():
        c = pd.read_csv(cpath, parse_dates=["date"])
        ax.plot(c.date, c.GITSI, color=OI[5], lw=0.8, ls="-.", label=r"GITSI($\tau$=0.95), centred residuals")
    ax.set_ylabel("GITSI (%)")
    ax.legend(frameon=False, fontsize=7, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    ax2.plot(df.index, df["z_B1"], color=OI[4], lw=1, ls="--", label="Headline reserves (B1)")
    ax2.plot(df.index, df["z_B4"], color=OI[5], lw=1, ls=":", label="Net-of-forward reserves (B4)")
    ax2.axhline(0, color="0.4", lw=0.5)
    ax2.set_ylabel("Expanding z-score")
    ax2.legend(frameon=False, fontsize=7, ncol=2, loc="upper left")
    fig.tight_layout()
    _save(fig, paths, "fig6_buffer_vs_gitsi")


def all_figures(cfg: dict, paths: Paths, df: pd.DataFrame) -> None:
    fig1_levels(cfg, paths, df)
    fig2_process(cfg, paths)
    fig3_interactions(cfg, paths)
    fig4_rolling(cfg, paths)
    fig5_episodes(cfg, paths)
    fig6_buffer_vs_gitsi(cfg, paths, df)
    fig7_centring_sim(cfg, paths)
    fig8_centring_rolling(cfg, paths)
    fig9_bias_rolling(cfg, paths)
    fig10_tail_sim(cfg, paths)
    fig11_cgs(cfg, paths)


METHOD_STYLE = {"uncentred": (OI[5], LS[0], MK[0], "Uncentred"),
                "offset_only": (OI[0], LS[3], None, "Offset only (no dependence)"),
                "centred": (OI[4], LS[1], MK[1], "Centred"),
                "hit": (OI[3], LS[2], MK[2], "Hit correlation")}


def fig7_centring_sim(cfg: dict, paths: Paths) -> None:
    """Monte Carlo: mean GITSI(0.95) against the true dependence strength, by Sigma method."""
    f = paths.tables / "centring_sim.csv"
    if not f.exists():
        return
    a = pd.read_csv(f)
    tt = float(cfg["tail_tau"])
    a = a[np.isclose(a["tau"], tt)]
    dists = [d for d in ("gauss", "t") if d in set(a["dist"])]
    Ts = sorted(a["T"].unique())
    fig, axes = plt.subplots(len(dists), len(Ts), figsize=(6.5, 2.4 * len(dists)), sharey=True, squeeze=False)
    for i, d in enumerate(dists):
        for j, T in enumerate(Ts):
            ax = axes[i, j]
            sub = a[(a["dist"] == d) & (a["T"] == T)]
            for m, (col, ls, mk, lab) in METHOD_STYLE.items():
                g = sub[sub["method"] == m].sort_values("s")
                ax.plot(g["s"], g["GITSI_mean"], color=col, ls=ls, marker=mk, ms=3.5, lw=1.1, label=lab)
            t0 = sub.drop_duplicates("s").sort_values("s")
            ax.plot(t0["s"], t0["true_GITSI"], color="k", ls="-", lw=2.2, label="Linear population value")
            ax.set_title(f"{'Gaussian' if d == 'gauss' else 'Student-t (tail-dependent)'}, T = {T}",
                         loc="left")
            if i == len(dists) - 1:
                ax.set_xlabel("True global-to-India loading s")
            if j == 0:
                ax.set_ylabel(f"Mean GITSI({tt:.2f}) (%)")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="lower center", ncol=3, fontsize=7.5, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout()
    _save(fig, paths, "fig7_centring_sim", tiff=True)


def fig8_centring_rolling(cfg: dict, paths: Paths) -> None:
    """Rolling GITSI(0.95) on the India system: uncentred index against its offset-only benchmark, and the
    centred and hit-based indices."""
    f = paths.tables / "centring_rolling.csv"
    if not f.exists():
        return
    r = pd.read_csv(f, parse_dates=["date"])
    tt = float(cfg["tail_tau"])
    r = r[np.isclose(r["tau"], tt)]
    end = r["date"].max()
    fig, axes = plt.subplots(2, 1, figsize=(6.5, 4.4), sharex=True)
    for ax, ms in ((axes[0], ("uncentred", "offset_only")), (axes[1], ("centred", "hit"))):
        for m in ms:
            col, ls, _, lab = METHOD_STYLE[m]
            ax.plot(r["date"], r[f"GITSI_{m}"], color=col, ls=ls, lw=0.9, label=lab)
        _shade(ax, cfg, end, hatch=True)
        ax.set_ylabel(f"GITSI({tt:.2f}) (%)")
        ax.legend(frameon=False, ncol=2, fontsize=7, loc="lower left", bbox_to_anchor=(0.0, 1.0))
    fig.tight_layout()
    _save(fig, paths, "fig8_centring_rolling", tiff=True)


def fig9_bias_rolling(cfg: dict, paths: Paths) -> None:
    """Rolling centred GITSI(0.95): estimate, bootstrap bias-corrected estimate and 90% basic interval."""
    f = paths.tables / "ext_bias_rolling.csv"
    if not f.exists():
        return
    r = pd.read_csv(f, parse_dates=["date"])
    tt = float(cfg["tail_tau"])
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ax.plot(r["date"], r["est_centred"], color=OI[4], ls=LS[1], lw=0.8, label="Centred (estimate)")
    ax.plot(r["date"], r["bc_centred"], color=OI[0], ls=LS[0], lw=1.0, label="Bias-corrected")
    ax.plot(r["date"], r["basic_lo_centred"], color="k", ls=LS[3], lw=0.7, label="90% bootstrap interval")
    ax.plot(r["date"], r["basic_hi_centred"], color="k", ls=LS[3], lw=0.7)
    _shade(ax, cfg, r["date"].max(), hatch=True)
    ax.set_ylabel(f"GITSI({tt:.2f}) (%)")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, ncol=3, fontsize=7, loc="lower left", bbox_to_anchor=(0.0, 1.0))
    fig.tight_layout()
    _save(fig, paths, "fig9_bias_rolling", tiff=True)


def fig10_tail_sim(cfg: dict, paths: Paths) -> None:
    """Upper-tail-only dependence: GITSI(0.95) minus GITSI(0.05) against the upper-tail dependence coefficient."""
    f = paths.tables / "ext_tail_sim.csv"
    if not f.exists():
        return
    a = pd.read_csv(f)
    Ts = sorted(a["T"].unique())
    fig, axes = plt.subplots(1, len(Ts), figsize=(6.5, 2.5), sharey=True, squeeze=False)
    for j, T in enumerate(Ts):
        ax = axes[0, j]
        for m in ("uncentred", "centred", "hit"):
            col, ls, mk, lab = METHOD_STYLE[m]
            g = a[(a["T"] == T) & (a["method"] == m)].sort_values("lambda_upper")
            ax.plot(g["lambda_upper"], g["upper_minus_lower"], color=col, ls=ls, marker=mk, ms=3.5, lw=1.1, label=lab)
        ax.axhline(0, color="k", ls=LS[3], lw=0.6)
        ax.set_title(f"T = {T}", loc="left")
        ax.set_xlabel("Upper-tail dependence coefficient")
        if j == 0:
            ax.set_ylabel("GITSI(0.95) - GITSI(0.05)")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, loc="upper center", ncol=3, fontsize=7.5, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    _save(fig, paths, "fig10_tail_sim", tiff=True)


def fig11_cgs(cfg: dict, paths: Paths) -> None:
    """Chatziantoniou, Gabauer and Stenfors (2021) swap data: full-sample TCI across quantiles by residual matrix,
    and rolling TCI(0.95)."""
    fs, fr = paths.tables / "ext_cgs_static.csv", paths.tables / "ext_cgs_rolling.csv"
    if not (fs.exists() and fr.exists()):
        return
    s, r = pd.read_csv(fs), pd.read_csv(fr, parse_dates=["date"])
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.7), gridspec_kw={"width_ratios": [1, 1.6]})
    ax = axes[0]
    for m in ("uncentred", "offset_only", "centred", "hit"):
        col, ls, mk, lab = METHOD_STYLE[m]
        ax.plot(s["tau"], s[f"TCI_{m}"], color=col, ls=ls, marker=mk, ms=3, lw=1.1, label=lab)
    ax.set_xlabel("Quantile")
    ax.set_ylabel("TCI (%)")
    ax.set_title("Full sample", loc="left")
    ax = axes[1]
    r95, r50 = r[np.isclose(r["tau"], 0.95)], r[np.isclose(r["tau"], 0.5)]
    for m in ("uncentred", "offset_only", "centred"):
        col, ls, _, lab = METHOD_STYLE[m]
        ax.plot(r95["date"], r95[f"TCI_{m}"], color=col, ls=ls, lw=0.8, label=lab)
    ax.plot(r50["date"], r50["TCI_centred"], color="k", ls="-", lw=0.6, label="Median (centred)")
    ax.set_title("Rolling 200-day windows, quantile 0.95", loc="left")
    ax.set_xlabel("Window end date")
    h, l = axes[0].get_legend_handles_labels()
    h2, l2 = ax.get_legend_handles_labels()
    fig.legend(h + h2[-1:], l + l2[-1:], frameon=False, loc="upper center", ncol=5, fontsize=7,
               bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _save(fig, paths, "fig11_cgs", tiff=True)
