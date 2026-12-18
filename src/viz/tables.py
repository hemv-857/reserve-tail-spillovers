"""LaTeX (booktabs) writers for conference Tables 1-7 and the macro file holding every number quoted in the text."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.utils import Paths


def f(x, d: int = 3) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    return f"{x:,.{d}f}".replace("-", "$-$") if isinstance(x, (float, np.floating)) else str(x)


def fp(p) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "--"
    return "$<$0.001" if p < 0.001 else f"{p:.3f}"


def stars(p) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return ""
    return "$^{***}$" if p < 0.01 else "$^{**}$" if p < 0.05 else "$^{*}$" if p < 0.10 else ""


def _write(paths: Paths, name: str, body: str) -> None:
    for d in (paths.tables, paths.paper_tables):
        (d / f"{name}.tex").write_text(body, encoding="utf-8")


def _wrap(tabular: str, size: str = "\\footnotesize") -> str:
    return f"{size}\n{tabular}\n"


VAR_LBL = {"inr": "INR depreciation (\\%)", "gsec": "G-sec 10Y change (bp)", "nifty": "Nifty stress ($-$return, \\%)",
           "vix": "$\\Delta$VIX (pts)", "us10y": "$\\Delta$US 10Y (bp)", "usd": "Dollar (\\% log chg.)",
           "brent": "Brent (\\% log chg.)", "pc1": "Global PC1"}
SH = {"vix": "VIX", "us10y": "US 10Y", "usd": "Dollar", "brent": "Brent", "pc1": "PC1"}


def table1(cfg: dict, paths: Paths) -> None:
    s = pd.read_csv(paths.tables / "table1_summary_full.csv")
    lines = ["\\begin{tabular}{lrrrrrrrr}", "\\toprule",
             "Variable & N & Mean & SD & P5 & Median & P95 & Skew. & Ex.\\ kurt. \\\\", "\\midrule"]
    for _, r in s.iterrows():
        lines.append(f"{VAR_LBL.get(r['var'], r['var'])} & {int(r.n):,} & {f(r['mean'])} & {f(r.sd)} & {f(r.p05)} & "
                     f"{f(r.p50)} & {f(r.p95)} & {f(r['skew'], 2)} & {f(r.exkurt, 1)} \\\\")
    c = pd.read_csv(paths.tables / "table1_correlations.csv", index_col=0)
    lines += ["\\midrule", "\\multicolumn{9}{l}{\\emph{Correlations}} \\\\"]
    cols = list(c.columns)
    lines.append("\\multicolumn{1}{l}{} & " + " & ".join({"inr": "INR", "gsec": "G-sec", "nifty": "Nifty"}.get(v, SH.get(v, v))
                                                     for v in cols) + (" & " * (8 - len(cols))) + " \\\\")
    for v in cols:
        vals = [f(c.loc[v, w], 2) if cols.index(w) <= cols.index(v) else "" for w in cols]
        lines.append(f"{VAR_LBL.get(v, v)} & " + " & ".join(vals) + (" & " * (8 - len(cols))) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table1_summary", _wrap("\n".join(lines)))


def table2(cfg: dict, paths: Paths) -> None:
    c = pd.read_csv(paths.tables / "rq1_qr_coefficients.csv")
    o = pd.read_csv(paths.tables / "rq1_ols.csv")
    eq = pd.read_csv(paths.tables / "rq1_tail_vs_median.csv")
    taus = [0.05, 0.5, 0.95]
    G = cfg["global_shocks"]
    lines = ["\\begin{tabular}{llrrrrr}", "\\toprule",
             "Outcome & Shock & $\\tau=0.05$ & $\\tau=0.50$ & $\\tau=0.95$ & OLS & $b(0.95)-b(0.50)$ \\\\", "\\midrule"]
    for y in dict.fromkeys(c.outcome):
        first = True
        for s in G:
            cells = []
            for t in taus:
                r = c[(c.outcome == y) & (c["var"] == s) & (np.isclose(c.tau, t))].iloc[0]
                cells.append(f"{f(r.est)}{stars(r.p)}")
            ro = o[(o.outcome == y) & (o["var"] == s)].iloc[0]
            e = eq[(eq.outcome == y) & (eq.shock == s)].iloc[0]
            name = VAR_LBL[y].split(" (")[0] if first else ""
            lines.append(f"{name} & {SH[s]} & " + " & ".join(cells) + f" & {f(ro.est)} & {f(e.diff_est)}{stars(e.diff_p)} \\\\")
            cis = []
            for t in taus:
                r = c[(c.outcome == y) & (c["var"] == s) & (np.isclose(c.tau, t))].iloc[0]
                cis.append(f"[{f(r.lo, 2)}, {f(r.hi, 2)}]")
            lines.append(" & & " + " & ".join(f"{{\\scriptsize {x}}}" for x in cis) +
                         f" & {{\\scriptsize ({f(ro.se, 3)})}} & {{\\scriptsize [{f(e.diff_lo, 2)}, {f(e.diff_hi, 2)}]}} \\\\")
            first = False
        n = int(c[c.outcome == y].n.iloc[0])
        lines.append(f"\\multicolumn{{7}}{{r}}{{\\scriptsize N = {n:,}}} \\\\")
        lines.append("\\midrule")
    lines[-1] = "\\bottomrule"
    lines.append("\\end{tabular}")
    _write(paths, "table2_qr", _wrap("\n".join(lines)))


def table_p1(cfg: dict, paths: Paths) -> None:
    p = pd.read_csv(paths.tables / "P1.csv")
    lines = ["\\begin{tabular}{lrrrrrrl}", "\\toprule",
             "Shock & $b(0.95)$ & $b(0.50)$ & Difference & Boot.\\ SE & $p$ & $p_{\\text{Holm}}$ & H1 \\\\", "\\midrule"]
    for _, r in p.iterrows():
        lines.append(f"{SH[r.shock]} & {f(r.b_tail)} & {f(r.b_median)} & {f(r.diff_est)} & {f(r.diff_se)} & {fp(r.diff_p)} & "
                     f"{fp(r.p_holm)} & {'supported' if r.supports_H1 else 'not supported'} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "tableP1", _wrap("\n".join(lines)))


def table3(cfg: dict, paths: Paths) -> None:
    c = pd.read_csv(paths.tables / "rq2_interaction_coefficients.csv")
    c = c[(c.outcome == "inr")]
    G = cfg["global_shocks"]
    lines = ["\\begin{tabular}{lrrrrrrrr}", "\\toprule",
             " & \\multicolumn{4}{c}{$\\gamma(0.95)$: shock $\\times$ buffer} & \\multicolumn{4}{c}{$\\gamma(0.50)$: shock $\\times$ buffer} \\\\",
             "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}",
             "Buffer & " + " & ".join(SH[s] for s in G) + " & " + " & ".join(SH[s] for s in G) + " \\\\", "\\midrule"]
    for b in cfg["buffers"]["names"]:
        cells, ses = [], []
        for t in (0.95, 0.5):
            for s in G:
                r = c[(c.buffer == b) & (c["var"] == f"x_{s}_z_{b}") & np.isclose(c.tau, t)].iloc[0]
                cells.append(f"{f(r.est)}{stars(r.p)}")
                ses.append(f"{{\\scriptsize ({f(r.se)})}}")
        lines.append(f"{b}: {cfg['buffers']['labels'][b]} & " + " & ".join(cells) + " \\\\")
        lines.append(" & " + " & ".join(ses) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table3_interactions", _wrap("\n".join(lines), "\\scriptsize"))


def table4(cfg: dict, paths: Paths) -> None:
    p2 = pd.read_csv(paths.tables / "P2.csv")
    p3 = pd.read_csv(paths.tables / "P3.csv")
    hr = pd.read_csv(paths.tables / "rq3_horse_race.csv")
    lines = ["\\begin{tabular}{llrrrrl}", "\\toprule",
             "Test & Shock & Estimate & Boot.\\ SE & $p$ & $p_{\\text{Holm}}$ & Verdict \\\\", "\\midrule",
             "\\multicolumn{7}{l}{\\emph{P2: $\\gamma(0.95)$ for INR (H0: $\\gamma=0$; family of 4)}} \\\\"]
    for _, r in p2.iterrows():
        lines.append(f"\\quad {r.buffer} & {SH[r.shock]} & {f(r.gamma)} & {f(r.se)} & {fp(r.p)} & {fp(r.p_holm)} & "
                     f"{'dampening' if r.supports_H2 else 'no reliable dampening'} \\\\")
    lines.append("\\multicolumn{7}{l}{\\emph{P3: $\\gamma_{B4}(0.95)-\\gamma_{B1}(0.95)$ (family of 2)}} \\\\")
    for _, r in p3.iterrows():
        lines.append(f"\\quad B4 $-$ B1 & {SH[r.shock]} & {f(r.est)} & {f(r.se)} & {fp(r.p)} & {fp(r.p_holm)} & "
                     f"{'net dampens more' if r.supports_H3 else 'no reliable difference'} \\\\")
    lines.append("\\midrule")
    lines.append("\\multicolumn{7}{l}{\\emph{Horse race (descriptive): both interactions in one model, $\\tau=0.95$}} \\\\")
    h = hr[np.isclose(hr.tau, 0.95)]
    for s in ("vix", "brent"):
        for b in ("B1", "B4"):
            r = h[h["var"] == f"x_{s}_z_{b}"].iloc[0]
            lines.append(f"\\quad {SH[s]} $\\times$ {b} & & {f(r.est)} & {f(r.se)} & {fp(r.p)} & & \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table4_p2p3", _wrap("\n".join(lines), "\\scriptsize"))


def table5(cfg: dict, paths: Paths) -> None:
    p4 = pd.read_csv(paths.tables / "P4.csv")
    et = pd.read_csv(paths.tables / "episode_table.csv")
    G = [c[4:] for c in et.columns if c.startswith("G2I_")]
    rr = pd.read_csv(paths.tables / "robustness_rolling.csv")
    cen = rr[rr.spec == "centred residuals"].set_index("episode")
    lines = ["\\begin{tabular}{lrrrrrrr" + "r" * len(G) + "}", "\\toprule",
             " & \\multicolumn{6}{c}{P4: GITSI($\\tau$=0.95), pre-registered} & Post hoc & \\multicolumn{" + str(len(G)) + "}{c}{Source of GITSI(0.95)} \\\\",
             "\\cmidrule(lr){2-7}\\cmidrule(lr){8-8}\\cmidrule(lr){9-" + str(8 + len(G)) + "}",
             "Episode & Windows & Mean & Diff. & HAC SE & $p$ & $p_{\\text{Holm}}$ & Centred diff. & " + " & ".join(SH[g] for g in G) + " \\\\",
             "\\midrule"]
    b = et[(np.isclose(et.tau, 0.95)) & (et.episode == "baseline")]
    if len(b):
        b = b.iloc[0]
        cb = f(cen.baseline_mean.iloc[0], 1) if len(cen) else ""
        lines.append(f"Non-episode & {int(b.n_windows)} & {f(b.GITSI, 1)} & & & & & ({cb}) & " + " & ".join(f(b[f'G2I_{g}'], 1) for g in G) + " \\\\")
    for _, r in p4.iterrows():
        e = et[(np.isclose(et.tau, 0.95)) & (et.episode == r.episode)]
        if r.n_windows == 0 or not len(e):
            lines.append(f"{r.label} & 0 & \\multicolumn{{{6 + len(G)}}}{{l}}{{no windows in sample}} \\\\")
            continue
        e = e.iloc[0]
        lines.append(f"{r.label} & {int(r.n_windows)} & {f(r.episode_mean, 1)} & {f(r['diff'], 1)} & {f(r.se_hac, 1)} & "
                     f"{fp(r.p)} & {fp(r.p_holm)} & " +
                     (f"{f(cen.loc[r.episode, 'diff'], 1)}{stars(cen.loc[r.episode, 'p'])}" if r.episode in cen.index else "") + " & " +
                     " & ".join(f(e[f'G2I_{g}'], 1) for g in G) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table5_p4", _wrap("\n".join(lines), "\\scriptsize"))


def table6(cfg: dict, paths: Paths) -> None:
    r = pd.read_csv(paths.tables / "robustness_long.csv")
    stats = ["b_vix(0.95)-b_vix(0.5)", "b_brent(0.95)-b_brent(0.5)", "g_vixxB4(0.95)", "g_vixxB1(0.95)",
             "g_brentxB4(0.95)", "g_brentxB1(0.95)"]
    hdr = ["$\\Delta b_{\\text{VIX}}$", "$\\Delta b_{\\text{Brent}}$", "$\\gamma_{\\text{VIX}}^{B4}$",
           "$\\gamma_{\\text{VIX}}^{B1}$", "$\\gamma_{\\text{Brent}}^{B4}$", "$\\gamma_{\\text{Brent}}^{B1}$"]
    lines = ["\\begin{tabular}{l" + "r" * len(stats) + "}", "\\toprule", "Check & " + " & ".join(hdr) + " \\\\", "\\midrule"]
    for chk in dict.fromkeys(r.check):
        sub = r[r.check == chk]
        if (sub.stat == "not run").all():
            lines.append(f"{chk} & \\multicolumn{{{len(stats)}}}{{l}}{{not run: {sub.note.iloc[0]}}} \\\\")
            continue
        cells = []
        for s in stats:
            s2 = s
            if "0.9)" in "".join(sub.stat) or "(0.99)" in "".join(sub.stat):  # alternative tail quantile rows
                tail = "0.9" if any("(0.9)" in x for x in sub.stat) else "0.99"
                s2 = s.replace("0.95", tail)
            if chk.startswith("7"):
                s2 = s2.replace("vix", "pc1") if "vix" in s2 else None
            m = sub[sub.stat == s2] if s2 else sub.iloc[0:0]
            cells.append(f"{f(m.est.iloc[0])}{stars(m.p.iloc[0])}" if len(m) else "")
        lines.append(f"{chk} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table6_robustness", _wrap("\n".join(lines), "\\scriptsize"))


def table6b_rolling(cfg: dict, paths: Paths) -> None:
    r = pd.read_csv(paths.tables / "robustness_rolling.csv")
    eps = list(cfg["episodes"])
    lines = ["\\begin{tabular}{l" + "r" * len(eps) + "}", "\\toprule",
             "Specification & " + " & ".join(cfg["episodes"][e]["label"].replace("Fed tightening / Russia-Ukraine", "Fed/Ukraine 2022")
                                             for e in eps) + " \\\\", "\\midrule"]
    for spec in dict.fromkeys(r.spec):
        sub = r[r.spec == spec].set_index("episode")
        cells = [f"{f(sub.loc[e, 'diff'], 1)}{stars(sub.loc[e, 'p'])}" if e in sub.index and sub.loc[e, "n_windows"] > 0 else "--"
                 for e in eps]
        lines.append(f"{spec} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table6b_rolling_robustness", _wrap("\n".join(lines), "\\scriptsize"))


def table7(cfg: dict, paths: Paths) -> None:
    prov = pd.read_csv(paths.processed / "provenance.csv").set_index("series")
    desc = {
        "vix": ("$\\Delta$VIX", "CBOE VIX close, first difference (points)"),
        "us10y": ("$\\Delta$US 10Y", "10-year Treasury constant-maturity yield, change (bp)"),
        "usd": ("Dollar", "Nominal broad dollar index (Fed), 100$\\times$log change"),
        "brent": ("Brent", "Brent crude price, 100$\\times$log change"),
        "inr": ("INR", "INR per USD, 100$\\times$log change (+ = depreciation)"),
        "nifty": ("Nifty stress", "Nifty 50 price index, $-$100$\\times$log change"),
        "india_vix": ("India VIX", "NSE India VIX (lagged control, robustness)"),
        "india10y": ("G-sec 10Y", "10-year benchmark yield, change (bp)"),
    }
    timing = {"us_close": "last obs.\\ dated $<t$", "london_close": "last obs.\\ dated $<t$", "india_close": "same day $t$"}
    lines = ["\\begin{tabular}{p{2.0cm}p{5.6cm}p{3.3cm}p{2.3cm}}", "\\toprule",
             "Variable & Definition & Source & Timing \\\\", "\\midrule"]
    for k, (n, d) in desc.items():
        if k in prov.index:
            src = prov.loc[k, "source"].replace("_", "\\_").replace("^", "\\textasciicircum{}")
            lines.append(f"{n} & {d} & {src} & {timing[prov.loc[k, 'timing']]} \\\\")
        else:
            lines.append(f"{n} & {d} & not available (manual file absent) & -- \\\\")
    lines += [
        "\\midrule",
        "B1 & Official reserve assets (USD bn) & IMF IRFCL (RBI), monthly & month-end + 35 days \\\\",
        "B2 & B1 / trailing 12-month average monthly imports (months) & IMF IMTS, monthly & month-end + 60 days \\\\",
        "B3 & B1 / short-term external debt, original maturity & QEDS (World Bank/IMF), quarterly & quarter-end + 100 days \\\\",
        "B4 & B1 + net forward position (short + long forwards/futures vs rupee, maturities up to one year only) & IMF IRFCL Sec.\\ II.2, monthly & month-end + 35 days \\\\",
        "\\bottomrule", "\\end{tabular}"]
    _write(paths, "table7_data", _wrap("\n".join(lines), "\\scriptsize"))


DL = {"broad": "Broad index (DTWEXBGS, main)", "afe": "AFE index (DTWEXAFEGS, excl.\\ India)",
      "exind": "Broad index, INR share removed"}


def table8_dollar(cfg: dict, paths: Paths) -> None:
    """Post hoc: rupee-dollar slopes with dollar indexes that exclude the rupee; dollar x buffer interactions."""
    fpath = paths.tables / "review_dollar.csv"
    if not fpath.exists():
        return
    d = pd.read_csv(fpath)
    di = pd.read_csv(paths.tables / "review_dollar_interactions.csv")
    lines = ["\\begin{tabular}{lrrrrrrrr}", "\\toprule",
             " & \\multicolumn{4}{c}{Dollar slope, INR} & \\multicolumn{4}{c}{Dollar $\\times$ buffer, $\\gamma(0.95)$} \\\\",
             "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}",
             "Dollar measure & $b(0.50)$ & $b(0.95)$ & Diff. & Ratio & B1 & B1 future & B4 & B4 future \\\\", "\\midrule"]
    for v in ("broad", "afe", "exind"):
        r = d[(d.dollar == v) & (d.shock == "usd")]
        if not len(r):
            continue
        r = r.iloc[0]
        cells = []
        for b in ("B1", "B4"):
            for tm in ("lagged", "future (placebo)"):
                m = di[(di.dollar == v) & (di.buffer == b) & (di.timing == tm) & (di.shock == "usd")]
                cells.append(f"{f(m.gamma.iloc[0])}{stars(m.p.iloc[0])}" if len(m) else "--")
        lines.append(f"{DL[v]} & {f(r.b_median)} & {f(r.b_tail)} & {f(r['diff'])}{stars(r.diff_p)} & {f(r.ratio, 2)} & " + " & ".join(cells) + " \\\\")
        lines.append(f" & & & {{\\scriptsize [{f(r.diff_lo, 2)}, {f(r.diff_hi, 2)}]}} & & & & & \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table8_dollar", _wrap("\n".join(lines), "\\scriptsize"))


def table9_nulls(cfg: dict, paths: Paths) -> None:
    """What the pre-registered P2/P3 nulls rule out."""
    fpath = paths.tables / "review_nulls.csv"
    if not fpath.exists():
        return
    nb = pd.read_csv(fpath)
    lines = ["\\begin{tabular}{llrrrrrr}", "\\toprule",
             "Test & Coefficient & Estimate & 95\\% CI & MDE (80\\%) & Tail slope $b(0.95)$ & Rules out damp.\\ & MDE / $b(0.95)$ \\\\", "\\midrule"]
    for _, r in nb.iterrows():
        lbl = f"{SH[r.shock]} $\\times$ {r.buffer}" if r.test == "P2" else f"{SH[r.shock]}: B4 $-$ B1"
        lines.append(f"{r.test} & {lbl} & {f(r.est)} & [{f(r.lo)}, {f(r.hi)}] & {f(r.mde80)} & {f(r.b_tail)} & "
                     f"$>${f(r.max_damp_excluded)} & {f(r.mde_rel_tail, 1)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table9_nulls", _wrap("\n".join(lines), "\\scriptsize"))


def table10_trend(cfg: dict, paths: Paths) -> None:
    """Trend diagnostics: buffer z-scores vs time; dollar/Brent/VIX interactions with lagged and future buffers."""
    fpath = paths.tables / "review_trend.csv"
    if not fpath.exists():
        return
    tr = pd.read_csv(fpath)
    tc = pd.read_csv(paths.tables / "review_trend_corr.csv")
    rows = [("B1", "level z-score"), ("B2", "level z-score"), ("B3", "level z-score"), ("B4", "level z-score"),
            ("B1", "detrended z-score"), ("B4", "detrended z-score")]
    lines = ["\\begin{tabular}{llrrrrrrr}", "\\toprule",
             " & & & \\multicolumn{3}{c}{Lagged buffer, $\\gamma(0.95)$} & \\multicolumn{3}{c}{Future buffer (placebo), $\\gamma(0.95)$} \\\\",
             "\\cmidrule(lr){4-6}\\cmidrule(lr){7-9}",
             "Buffer & Version & Corr.\\ with time & VIX & Dollar & Brent & VIX & Dollar & Brent \\\\", "\\midrule"]
    for b, kind in rows:
        c = tc[(tc.buffer == b) & (tc.kind == kind)]
        if not len(c):
            continue
        cells = []
        for tm in ("lagged", "future (placebo)"):
            for s in ("vix", "usd", "brent"):
                m = tr[(tr.buffer == b) & (tr.kind == kind) & (tr.timing == tm) & (tr.shock == s)]
                cells.append(f"{f(m.gamma.iloc[0])}{stars(m.p.iloc[0])}" if len(m) else "--")
        lines.append(f"{b} & {'level' if kind.startswith('level') else 'detrended'} & {f(c.corr_with_time.iloc[0], 2)} & " + " & ".join(cells) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    _write(paths, "table10_trend", _wrap("\n".join(lines), "\\scriptsize"))


def write_macros(paths: Paths, numbers: dict) -> None:
    """\\newcommand for every number quoted in the text (names: letters only)."""
    lines = ["% Auto-generated by src/viz/tables.py. Do not edit by hand."]
    for k, v in numbers.items():
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    body = "\n".join(lines) + "\n"
    for d in (paths.tables, paths.paper_tables):
        (d / "macros.tex").write_text(body, encoding="utf-8")
    (paths.tables / "key_numbers.json").write_text(json.dumps(numbers, indent=2), encoding="utf-8")


def all_tables(cfg: dict, paths: Paths) -> None:
    for fn in (table1, table2, table_p1, table3, table4, table5, table6, table6b_rolling, table7, table8_dollar,
               table9_nulls, table10_trend):
        fn(cfg, paths)
