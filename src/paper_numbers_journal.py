"""Numbers and tables for the journal manuscript (paper_journal/). Every number quoted in the text is a macro
written here from files produced by src/analysis/centring.py and the main pipeline. Run after the `centring`
stage: python -m src.paper_numbers_journal
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.stats import norm

from src.models.connectedness import offset_indices
from src.utils import ROOT, Paths, get_paths, load_config
from src.viz.tables import f, fp, stars

OUT = ROOT / "paper_journal" / "tables"
WORDS = {0.0: "Zero", 0.25: "Quarter", 0.5: "Half", 0.75: "ThreeQ"}
EP = {"taper_2013": "Taper", "em_2018": "Emerging", "covid_2020": "Covid", "fed_2022": "Fed",
      "westasia_2026": "Westasia"}
METH = {"uncentred": "Unc", "centred": "Cen", "hit": "Hit", "offset_only": "Off"}
BW = {"B1": "Bone", "B2": "Btwo", "B3": "Bthree", "B4": "Bfour"}
METH_LBL = {"uncentred": "Uncentred", "offset_only": "Offset only", "centred": "Centred", "hit": "Hit"}


def _n(x, d=1) -> str:
    return f(float(x), d)


def numbers(cfg: dict, paths: Paths) -> dict[str, str]:
    T = paths.tables
    out: dict[str, str] = {}
    c = cfg["centring"]["sim"]
    K, kg = int(c["k_global"]) + int(c["k_india"]), int(c["k_global"])

    # closed form (K = 6 system, 4 global sources)
    for tau, w in ((0.90, "Ninety"), (0.95, "NinetyFive"), (0.99, "NinetyNine")):
        cf = offset_indices(norm.ppf(tau), K, kg)
        out[f"cfTci{w}"] = _n(cf["TCI"])
        out[f"cfGitsi{w}"] = _n(cf["S2T"])
        out[f"cfR{w}"] = f(cf["r"], 3)
        out[f"cfZ{w}"] = f(norm.ppf(tau), 3)
    out["cfTciMax"] = _n(100 * (K - 1) / K)
    out["cfGitsiMax"] = _n(100 * kg / K)
    out["nVars"], out["nGlobal"], out["nIndia"] = str(K), str(kg), str(K - kg)

    # simulation
    a = pd.read_csv(T / "centring_sim.csv")
    out["simReps"] = str(int(c["reps"]))
    out["simRepsTotal"] = f"{int(c['reps']) * len(c['strengths']) * len(c['T']) * len(c['dists']):,}"
    out["simDf"] = str(int(c["t_df"]))
    out["simPersist"] = f(float(c["persistence"]), 1)
    out["simLagLoad"] = f(float(c["lag_load"]), 1)
    out["simSmax"] = f(max(c["strengths"]), 2)
    tt = float(cfg["tail_tau"])
    for _, r in a[np.isclose(a["tau"], tt)].iterrows():
        key = f"sim{METH[r['method']]}{'Gauss' if r['dist'] == 'gauss' else 'T'}{'Short' if r['T'] == 200 else 'Long'}{WORDS[r['s']]}"
        out[key] = _n(r["GITSI_mean"])
    for s in c["strengths"]:
        out[f"simTrue{WORDS[s]}"] = _n(a[(a["s"] == s)]["true_GITSI"].iloc[0])
    resp = pd.read_csv(T / "centring_sim_response.csv")
    rt = resp[np.isclose(resp["tau"], tt)]
    out["simRespUncMin"] = _n(rt[rt.method == "uncentred"]["response"].min())
    out["simRespUncMax"] = _n(rt[rt.method == "uncentred"]["response"].max())
    out["simRespCenMin"] = _n(rt[rt.method == "centred"]["response"].min())
    out["simRespCenMax"] = _n(rt[rt.method == "centred"]["response"].max())
    out["simRespHitMin"] = _n(rt[rt.method == "hit"]["response"].min())
    out["simRespHitMax"] = _n(rt[rt.method == "hit"]["response"].max())
    rm = resp[np.isclose(resp["tau"], 0.5)]
    out["simRespMedMin"] = _n(rm[rm.method == "uncentred"]["response"].min())
    out["simRespMedMax"] = _n(rm[rm.method == "uncentred"]["response"].max())

    # application
    with open(T / "centring_summary.json", encoding="utf8") as fh:
        sm = json.load(fh)
    with open(T / "rq4_summary.json", encoding="utf8") as fh:
        rq4 = json.load(fh)
    out["appNobs"] = f"{int(rq4['n_obs']):,}"
    out["appStart"] = pd.Timestamp(rq4["sample"][0]).strftime("%-d %B %Y") if False else \
        f"{pd.Timestamp(rq4['sample'][0]).day} {pd.Timestamp(rq4['sample'][0]):%B %Y}"
    out["appEnd"] = f"{pd.Timestamp(rq4['sample'][1]).day} {pd.Timestamp(rq4['sample'][1]):%B %Y}"
    out["appP"] = str(sm["p"])
    out["appWindows"] = str(sm["n_windows"])
    out["appWindow"] = str(cfg["qvar"]["window"])
    out["appStep"] = str(cfg["qvar"]["step"])
    out["appH"] = str(cfg["qvar"]["horizon"])
    out["appHac"] = str(cfg["qvar"]["hac_lags"])
    for k in ("uncentred", "offset_only", "centred", "hit"):
        out[f"appMean{METH[k]}"] = _n(sm[f"mean_{k}"])
    out["appOffShare"] = _n(100 * sm["mean_offset_only"] / sm["mean_uncentred"], 0)
    out["appCorrUncOff"] = f(sm["corr_uncentred_offset"], 2)
    st = pd.read_csv(T / "centring_static.csv")
    for _, r in st.iterrows():
        w = {0.05: "Five", 0.5: "Fifty", 0.95: "NinetyFive"}[round(float(r["tau"]), 2)]
        for k in ("uncentred", "centred", "hit", "offset_only"):
            out[f"st{METH[k]}Gitsi{w}"] = _n(r[f"GITSI_{k}"])
            out[f"st{METH[k]}Tci{w}"] = _n(r[f"TCI_{k}"])
        out[f"stZ{w}"] = f(r["z_offset_mean"], 2)
        out[f"stCfEmp{w}"] = _n(r["closed_form_GITSI_empirical_z"])
        out[f"stOffShare{w}"] = _n(100 * r["GITSI_offset_only"] / r["GITSI_uncentred"]) if r["GITSI_uncentred"] > 0 else "--"
    ep = pd.read_csv(T / "centring_episodes.csv")
    for _, r in ep.iterrows():
        tag = f"ep{METH[r['index']]}{EP[r['episode']]}"
        out[tag] = ("+" if round(r["diff"], 1) > 0 else "") + _n(r["diff"])
        out[tag + "Holm"] = fp(r["p_holm"])
        out[tag + "N"] = str(int(r["n_windows"]))
    for k in METH:
        b = ep[ep["index"] == k]["baseline_mean"].iloc[0]
        out[f"epBase{METH[k]}"] = _n(b)
    comp = pd.read_csv(T / "centring_composition.csv", index_col=0)
    for row, tag in (("non_episode", "Base"), ("westasia_2026", "Westasia"), ("fed_2022", "Fed"),
                     ("taper_2013", "Taper")):
        for g, gt in (("vix", "Vix"), ("us10y", "Usten"), ("usd", "Usd"), ("brent", "Brent")):
            out[f"comp{tag}{gt}"] = _n(comp.loc[row, g])
    rbf = T / "centring_robustness.csv"
    if rbf.exists():
        rb = pd.read_csv(rbf)
        words = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
        out["robSpecs"] = words[rb["spec"].nunique()]
        for m in ("centred", "uncentred", "hit"):
            for e, tag in EP.items():
                sub = rb[(rb["index"] == m) & (rb["episode"] == e)]
                pos = int(((sub["diff"] > 0) & (sub["p_holm"] < 0.05)).sum())
                neg = int(((sub["diff"] < 0) & (sub["p_holm"] < 0.05)).sum())
                out[f"rob{METH[m]}Pos{tag}"] = words[pos]
                out[f"rob{METH[m]}Neg{tag}"] = words[neg]
        cen = rb[(rb["index"] == "centred") & (rb["episode"] == "westasia_2026")]
        out["robCenWestasiaMin"] = _n(cen["diff"].min())
        out["robCenWestasiaMax"] = _n(cen["diff"].max())
        out["robCenWestasiaHolmMax"] = fp(cen["p_holm"].max())
        tp = rb[(rb["index"] == "centred") & (rb["episode"] == "taper_2013") & (rb["spec"] == "Window 250")]
        out["robCenTaperLong"] = _n(tp["diff"].iloc[0]) if len(tp) else "--"
        ts = rb[(rb["index"] == "centred") & (rb["episode"] == "taper_2013") & (rb["spec"] == "Window 150")]
        out["robCenTaperShort"] = _n(ts["diff"].iloc[0]) if len(ts) else "--"
        ws = rb[(rb["index"] == "centred") & (rb["episode"] == "westasia_2026") & (rb["spec"] == "Window 150")]
        out["robCenWestasiaShort"] = _n(ws["diff"].iloc[0]) if len(ws) else "--"
    bl = pd.read_csv(T / "centring_gitsi_on_buffer.csv")
    for _, r in bl.iterrows():
        tag = f"buf{METH[r['index']]}{BW[r['buffer']]}"
        out[tag] = f(r["slope"], 2)
        out[tag + "P"] = fp(r["p"])
        out[tag + "Se"] = f(r["se_hac"], 2)
    return out


def table_sim(cfg: dict, paths: Paths, tau: float | None = None) -> str:
    a = pd.read_csv(paths.tables / "centring_sim.csv")
    tt = float(cfg["tail_tau"]) if tau is None else tau
    a = a[np.isclose(a["tau"], tt)]
    S = sorted(a["s"].unique())
    lines = ["\\begin{tabular}{ll" + "r" * len(S) * 2 + "}", "\\toprule",
             " & & \\multicolumn{%d}{c}{Gaussian} & \\multicolumn{%d}{c}{Student-$t$} \\\\" % (len(S), len(S)),
             "\\cmidrule(lr){3-%d}\\cmidrule(lr){%d-%d}" % (2 + len(S), 3 + len(S), 2 + 2 * len(S)),
             "$T$ & $\\Sigma(\\tau)$ & " + " & ".join(f"$s={x:g}$" for x in S) * 1 + " & "
             + " & ".join(f"$s={x:g}$" for x in S) + " \\\\", "\\midrule"]
    tr = a.drop_duplicates("s").sort_values("s")["true_GITSI"].tolist()
    lines.append(" & Linear population & " + " & ".join(_n(x) for x in tr) + " & "
                 + " & ".join(_n(x) for x in tr) + " \\\\")
    for T in sorted(a["T"].unique()):
        lines.append("\\midrule")
        for k, m in enumerate(("uncentred", "offset_only", "centred", "hit")):
            vals = []
            for d in ("gauss", "t"):
                g = a[(a["T"] == T) & (a["dist"] == d) & (a["method"] == m)].sort_values("s")
                vals += [f"{_n(x)}" for x in g["GITSI_mean"]]
            lines.append(f"{T if k == 0 else ''} & {METH_LBL[m]} & " + " & ".join(vals) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def table_episodes(cfg: dict, paths: Paths) -> str:
    ep = pd.read_csv(paths.tables / "centring_episodes.csv")
    order = ["uncentred", "offset_only", "centred", "hit"]
    lines = ["\\begin{tabular}{l" + "rr" * len(order) + "}", "\\toprule",
             " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{METH_LBL[m]}}}" for m in order) + " \\\\",
             "".join(f"\\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(order))),
             "Episode (windows) & " + " & ".join(["Diff.", "$p_{\\text{Holm}}$"] * len(order)) + " \\\\",
             "\\midrule",
             "Non-episode mean & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{_n(ep[ep['index'] == m]['baseline_mean'].iloc[0])}}}"
                                               for m in order) + " \\\\"]
    for e, lab in [(k, v["label"]) for k, v in cfg["episodes"].items()]:
        cells = []
        for m in order:
            r = ep[(ep["index"] == m) & (ep["episode"] == e)].iloc[0]
            cells += [_n(r["diff"]) + stars(r["p_holm"]), fp(r["p_holm"])]
        n = int(ep[(ep["episode"] == e)]["n_windows"].iloc[0])
        lines.append(f"{lab} ({n}) & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def table_static(cfg: dict, paths: Paths) -> str:
    st = pd.read_csv(paths.tables / "centring_static.csv")
    order = ["uncentred", "offset_only", "centred", "hit"]
    lines = ["\\begin{tabular}{l" + "rr" * len(order) + "r}", "\\toprule",
             " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{METH_LBL[m]}}}" for m in order)
             + " & Mean $|\\hat z|$ \\\\",
             "".join(f"\\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(order))),
             "$\\tau$ & " + " & ".join(["TCI", "GITSI"] * len(order)) + " & \\\\", "\\midrule"]
    for _, r in st.iterrows():
        cells = []
        for m in order:
            cells += [_n(r[f"TCI_{m}"]), _n(r[f"GITSI_{m}"])]
        lines.append(f"{r['tau']:.2f} & " + " & ".join(cells) + f" & {f(r['z_offset_mean'], 2)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def table_robust(cfg: dict, paths: Paths) -> str:
    rb = pd.read_csv(paths.tables / "centring_robustness.csv")
    eps = list(cfg["episodes"])
    order = ["uncentred", "offset_only", "centred", "hit"]
    lines = ["\\begin{tabular}{ll" + "r" * (len(eps) + 1) + "}", "\\toprule",
             "Specification & $\\Sigma(\\tau)$ & Mean & " + " & ".join(cfg["episodes"][e]["label"] for e in eps)
             + " \\\\", "\\midrule"]
    for k, spec in enumerate(rb["spec"].unique()):
        if k:
            lines.append("\\midrule")
        for j, m in enumerate(order):
            sub = rb[(rb["spec"] == spec) & (rb["index"] == m)].set_index("episode")
            cells = [_n(sub.loc[e, "diff"]) + stars(sub.loc[e, "p_holm"]) if e in sub.index and pd.notna(sub.loc[e, "diff"])
                     else "--" for e in eps]
            lines.append(f"{spec if j == 0 else ''} & {METH_LBL[m]} & {_n(sub['mean_index'].iloc[0])} & "
                         + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def _pct(x) -> str:
    return f(100.0 * float(x), 0)


def ext_numbers(cfg: dict, paths: Paths) -> dict[str, str]:
    """Macros for the journal extensions (src/analysis/extensions.py)."""
    T, out = paths.tables, {}
    e = cfg["extensions"]
    words = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
    # tail-only dependence
    fp_ = T / "ext_tail_sim.csv"
    if fp_.exists():
        a = pd.read_csv(fp_)
        dep = a[a["theta"] > 0]
        for m, tag in (("hit", "Hit"), ("centred", "Cen"), ("uncentred", "Unc")):
            for Tn, tt in ((200, "Short"), (1000, "Long")):
                g = dep[(dep["method"] == m) & (dep["T"] == Tn)]["upper_minus_lower"]
                out[f"tailGap{tag}{tt}Min"], out[f"tailGap{tag}{tt}Max"] = _n(g.min()), _n(g.max())
        h = dep[dep["method"] == "hit"]["share_gap_positive"]
        out["tailHitSharePosMin"] = str(int(np.floor(100.0 * float(h.min()) + 1e-9)))   # a lower bound: round down
        out["tailReps"] = str(int(e["tail_sim"]["reps"]))
        th = sorted(x for x in e["tail_sim"]["thetas"] if x > 0)
        out["tailThetas"] = ", ".join(f"{x:g}" for x in th)
        lam = [2 ** (-1 / x) for x in th]
        out["tailLambdaMin"], out["tailLambdaMax"] = f(min(lam), 2), f(max(lam), 2)
        z = a[(a["theta"] == 0) & (a["method"] == "hit")]
        out["tailGapHitNull"] = _n(z["upper_minus_lower"].abs().max())
    # CGS (2021)
    fs, fj = T / "ext_cgs_static.csv", T / "ext_cgs_summary.json"
    if fs.exists() and fj.exists():
        st = pd.read_csv(fs)
        with open(fj, encoding="utf8") as fh:
            cs = json.load(fh)
        out["cgsNobs"] = f"{int(cs['n_obs']):,}"
        out["cgsStart"], out["cgsEnd"] = cs["start"][:4], cs["end"][:4]
        out["cgsWindows"] = str(cs["n_windows"])
        g = st.set_index(st["tau"].round(2))
        for t, w in ((0.05, "Five"), (0.5, "Fifty"), (0.95, "NinetyFive")):
            for k in ("uncentred", "centred", "hit", "offset_only"):
                out[f"cgsSt{METH[k]}{w}"] = _n(g.loc[t, f"TCI_{k}"])
            out[f"cgsStCfEmp{w}"] = _n(g.loc[t, "closed_form_TCI_empirical_z"])
            out[f"cgsStZ{w}"] = f(g.loc[t, "z_offset_mean"], 2)
        out["cgsStCenMin"], out["cgsStCenMax"] = _n(st["TCI_centred"].min()), _n(st["TCI_centred"].max())
        for t, w in ((0.05, "Five"), (0.95, "NinetyFive")):
            # full-sample tail excess of the uncentred TCI over its own median, and the uncentred-minus-centred gap
            out[f"cgsStExcessUnc{w}"] = _n(g.loc[t, "TCI_uncentred"] - g.loc[0.5, "TCI_uncentred"])
            out[f"cgsStGapUncCen{w}"] = _n(g.loc[t, "TCI_uncentred"] - g.loc[t, "TCI_centred"])
        for t, w in (("0.05", "Five"), ("0.50", "Fifty"), ("0.95", "NinetyFive")):
            for k in ("uncentred", "centred", "hit", "offset_only"):
                out[f"cgsRoll{METH[k]}{w}"] = _n(cs[f"mean_TCI_{k}_{t}"])
        for t, w in (("0.05", "Five"), ("0.95", "NinetyFive")):
            out[f"cgsTopDiff{w}"] = _pct(cs[f"top_transmitter_differs_{t}"])
            out[f"cgsGapCen{w}"] = _n(cs[f"mean_tail_minus_median_centred_{t}"])
            out[f"cgsGapUnc{w}"] = _n(cs[f"mean_tail_minus_median_uncentred_{t}"])
            out[f"cgsAboveCen{w}"] = _pct(cs[f"share_tail_above_median_centred_{t}"])
            flips = [v for k2, v in cs.items() if k2.startswith("net_sign_flip_") and k2.endswith(t)]
            out[f"cgsFlipMin{w}"], out[f"cgsFlipMax{w}"] = _pct(min(flips)), _pct(max(flips))
        out["cgsCorrUncOff"] = f(cs["corr_unc_offset_0.95"], 2)
    # rankings in the India system
    fr = T / "ext_rankings.csv"
    if fr.exists():
        r = pd.read_csv(fr).dropna(subset=["n_windows"])
        r = r[r["n_windows"] > 0].iloc[0]
        out["rankTopDiff"], out["rankRecvDiff"] = _pct(r["top_transmitter_differs"]), _pct(r["top_receiver_differs"])
        out["rankKendall"] = f(r["mean_kendall_tau"], 2)
        fl = r[[c for c in r.index if c.startswith("sign_flip_")]]
        out["rankFlipMin"], out["rankFlipMax"] = _pct(fl.min()), _pct(fl.max())
    # larger and weekly systems
    fsy = T / "ext_systems.csv"
    if fsy.exists():
        sy = pd.read_csv(fsy)
        for spec, tag in (("Seven variables (India VIX)", "Seven"), ("Weekly", "Weekly")):
            sub = sy[(sy["spec"] == spec)]
            for m in ("uncentred", "centred", "hit"):
                for ep, et in EP.items():
                    rr = sub[(sub["index"] == m) & (sub["episode"] == ep)].iloc[0]
                    out[f"sys{tag}{METH[m]}{et}"] = ("+" if round(rr["diff"], 1) > 0 else "") + _n(rr["diff"])
                    out[f"sys{tag}{METH[m]}{et}Holm"] = fp(rr["p_holm"])
            out[f"sys{tag}N"] = f"{int(sub['n_obs'].iloc[0]):,}"
            out[f"sys{tag}Window"] = str(int(sub["window"].iloc[0]))
            cen = sub[sub["index"] == "centred"]
            out[f"sys{tag}CenPos"] = words[int(((cen["diff"] > 0) & (cen["p_holm"] < 0.05)).sum())]
    # bootstrap bias correction
    fb = T / "ext_bias_sim.csv"
    if fb.exists():
        b = pd.read_csv(fb)
        c = b[b["method"] == "centred"]
        out["bcB"], out["bcBlock"] = str(int(e["bias_sim"]["B"])), str(int(e["bias_sim"]["block"]))
        out["bcReps"] = str(int(e["bias_sim"]["reps"]))
        for d, dt in (("gauss", "Gauss"), ("t", "T")):
            z = c[(c["dist"] == d) & (c["s"] == 0)].iloc[0]
            out[f"bcEst{dt}Zero"], out[f"bcBc{dt}Zero"] = _n(z["mean_est"]), _n(z["mean_bc"])
        bias_e = (c["mean_est"] - c["true"]).abs()
        bias_b = (c["mean_bc"] - c["true"]).abs()
        out["bcBiasEstMin"], out["bcBiasEstMax"] = _n(bias_e.min()), _n(bias_e.max())
        out["bcBiasBcMin"], out["bcBiasBcMax"] = _n(bias_b.min()), _n(bias_b.max())
        out["bcRmseRatioMin"] = _pct((c["rmse_bc"] / c["rmse_est"]).min())
        out["bcRmseRatioMax"] = _pct((c["rmse_bc"] / c["rmse_est"]).max())
        out["bcCoverBasicMin"], out["bcCoverBasicMax"] = _pct(c["cover_basic"].min()), _pct(c["cover_basic"].max())
        out["bcCoverPctMin"], out["bcCoverPctMax"] = _pct(c["cover_pct"].min()), _pct(c["cover_pct"].max())
        # Monte Carlo standard error of a coverage rate (percentage points), over the centred designs
        se = 100 * np.sqrt(c["cover_basic"] * (1 - c["cover_basic"]) / c["reps"])
        out["bcCoverSeMin"], out["bcCoverSeMax"] = _n(se.min()), _n(se.max())
        h = b[b["method"] == "hit"]
        if len(h):
            out["bcHitCoverBasicMin"], out["bcHitCoverBasicMax"] = _pct(h["cover_basic"].min()), _pct(h["cover_basic"].max())
            out["bcHitRmseRatioMin"] = _pct((h["rmse_bc"] / h["rmse_est"]).min())
            out["bcHitRmseRatioMax"] = _pct((h["rmse_bc"] / h["rmse_est"]).max())
    fa = T / "ext_bias_rolling.csv"
    if fa.exists():
        ra = pd.read_csv(fa)
        out["bcAppMeanEst"], out["bcAppMeanBc"] = _n(ra["est_centred"].mean()), _n(ra["bc_centred"].mean())
        out["bcAppMeanWidth"] = _n((ra["basic_hi_centred"] - ra["basic_lo_centred"]).mean())
        ep = pd.read_csv(T / "ext_bias_episodes.csv")
        for col, tag in (("bc_centred", "Bc"), ("est_centred", "Est"), ("bc_hit", "BcHit")):
            for e2, et in EP.items():
                rr = ep[(ep["index"] == col) & (ep["episode"] == e2)].iloc[0]
                out[f"bcEp{tag}{et}"] = ("+" if round(rr["diff"], 1) > 0 else "") + _n(rr["diff"])
                out[f"bcEp{tag}{et}Holm"] = fp(rr["p_holm"])
                out[f"bcEp{tag}{et}Se"] = _n(rr["se_hac"])
            out[f"bcEpBase{tag}"] = _n(ep[ep["index"] == col]["baseline_mean"].iloc[0])
        # windows in the 2026 episode whose bias-corrected interval lies wholly above the calm-period mean
        base = float(ep[ep["index"] == "bc_centred"]["baseline_mean"].iloc[0])
        d = pd.to_datetime(ra["date"])
        w26 = ra[d >= pd.Timestamp(cfg["episodes"]["westasia_2026"]["start"])]
        out["bcAppWestasiaAbove"] = _pct((w26["basic_lo_centred"] > base).mean()) if len(w26) else "--"
        out["bcAppSdEst"], out["bcAppSdBc"] = _n(ra["est_centred"].std()), _n(ra["bc_centred"].std())
        out["bcAppZeroEst"] = str(int((ra["bc_centred"] <= 0).sum()))
        out["bcAppZeroLo"] = str(int((ra["basic_lo_centred"] <= 0).sum()))
    return out


def table_bias(cfg: dict, paths: Paths) -> str:
    b0 = pd.read_csv(paths.tables / "ext_bias_sim.csv")
    lines = ["\\begin{tabular}{lllrrrrrrr}", "\\toprule",
             "Index & Innovations & $s$ & True & Estimate & Bias-corrected & RMSE & RMSE (b.c.) & Basic & Percentile \\\\",
             "\\midrule"]
    k = 0
    for meth, mlab in (("centred", "Centred"), ("hit", "Hit-based")):
      b = b0[b0["method"] == meth]
      for d, lab in (("gauss", "Gaussian"), ("t", "Student-$t$")):
        if k:
            lines.append("\\midrule")
        k += 1
        for j, (_, r) in enumerate(b[b["dist"] == d].sort_values("s").iterrows()):
            lines.append(f"{mlab if j == 0 else ''} & {lab if j == 0 else ''} & {r['s']:g} & {_n(r['true'])} & {_n(r['mean_est'])} & "
                         f"{_n(r['mean_bc'])} & {_n(r['rmse_est'])} & {_n(r['rmse_bc'])} & "
                         f"{_pct(r['cover_basic'])} & {_pct(r['cover_pct'])} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def table_systems(cfg: dict, paths: Paths) -> str:
    sy = pd.read_csv(paths.tables / "ext_systems.csv")
    eps = list(cfg["episodes"])
    lines = ["\\begin{tabular}{ll" + "r" * (len(eps) + 1) + "}", "\\toprule",
             "System & $\\Sigma(\\tau)$ & Mean & " + " & ".join(cfg["episodes"][e]["label"] for e in eps) + " \\\\",
             "\\midrule"]
    for k, spec in enumerate(sy["spec"].unique()):
        if k:
            lines.append("\\midrule")
        for j, m in enumerate(("uncentred", "centred", "hit")):
            sub = sy[(sy["spec"] == spec) & (sy["index"] == m)].set_index("episode")
            cells = [_n(sub.loc[e, "diff"]) + stars(sub.loc[e, "p_holm"]) if e in sub.index and pd.notna(sub.loc[e, "diff"])
                     else "--" for e in eps]
            lines.append(f"{spec if j == 0 else ''} & {METH_LBL[m]} & {_n(sub['mean_index'].iloc[0])} & "
                         + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def table_cgs(cfg: dict, paths: Paths) -> str:
    st = pd.read_csv(paths.tables / "ext_cgs_static.csv")
    order = ["uncentred", "offset_only", "centred", "hit"]
    lines = ["\\begin{tabular}{l" + "r" * (len(order) + 2) + "}", "\\toprule",
             "$\\tau$ & " + " & ".join(METH_LBL[m] for m in order) + " & Closed form & Mean $|\\hat z|$ \\\\",
             "\\midrule"]
    for _, r in st.iterrows():
        lines.append(f"{r['tau']:.2f} & " + " & ".join(_n(r[f'TCI_{m}']) for m in order)
                     + f" & {_n(r['closed_form_TCI_empirical_z'])} & {f(r['z_offset_mean'], 2)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\\footnotesize\n" + "\n".join(lines) + "\n"


def main() -> None:
    cfg = load_config()
    paths = get_paths(cfg)
    OUT.mkdir(parents=True, exist_ok=True)
    nums = numbers(cfg, paths)
    nums.update(ext_numbers(cfg, paths))
    body = "% Generated by src/paper_numbers_journal.py. Do not edit.\n" + "\n".join(
        f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(nums.items())) + "\n"
    (OUT / "macros.tex").write_text(body, encoding="utf-8")
    (OUT / "table_sim.tex").write_text(table_sim(cfg, paths), encoding="utf-8")
    (OUT / "table_episodes.tex").write_text(table_episodes(cfg, paths), encoding="utf-8")
    (OUT / "table_static.tex").write_text(table_static(cfg, paths), encoding="utf-8")
    (OUT / "table_sim_090.tex").write_text(table_sim(cfg, paths, 0.90), encoding="utf-8")
    (OUT / "table_sim_050.tex").write_text(table_sim(cfg, paths, 0.50), encoding="utf-8")
    if (paths.tables / "centring_robustness.csv").exists():
        (OUT / "table_robust.tex").write_text(table_robust(cfg, paths), encoding="utf-8")
    for name, fn, src in (("table_bias.tex", table_bias, "ext_bias_sim.csv"),
                          ("table_systems.tex", table_systems, "ext_systems.csv"),
                          ("table_cgs.tex", table_cgs, "ext_cgs_static.csv")):
        if (paths.tables / src).exists():
            (OUT / name).write_text(fn(cfg, paths), encoding="utf-8")
    import shutil
    figdir = ROOT / "paper_journal" / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    for name in ("fig7_centring_sim", "fig8_centring_rolling", "fig9_bias_rolling", "fig10_tail_sim", "fig11_cgs"):
        for ext in ("pdf", "tif"):
            if (paths.figures / f"{name}.{ext}").exists():
                shutil.copy2(paths.figures / f"{name}.{ext}", figdir / f"{name}.{ext}")
    print(f"wrote {len(nums)} macros and the tables to {OUT}")


if __name__ == "__main__":
    main()
