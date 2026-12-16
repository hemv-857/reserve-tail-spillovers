"""Collect every number quoted in the paper text from result files into LaTeX macros (no typed numbers).

Naming: letters only. Taus: Five, Ten, TwentyFive, Fifty, SeventyFive, Ninety, NinetyFive, NinetyNine.
Outcomes: Inr, Nifty, Gsec. Shocks: Vix, Usten, Usd, Brent, Pcone. Buffers: Bone..Bfour.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.utils import Paths

TW = {0.05: "Five", 0.1: "Ten", 0.25: "TwentyFive", 0.5: "Fifty", 0.75: "SeventyFive", 0.9: "Ninety",
      0.95: "NinetyFive", 0.99: "NinetyNine"}
SW = {"vix": "Vix", "us10y": "Usten", "usd": "Usd", "brent": "Brent", "pc1": "Pcone"}
OW = {"inr": "Inr", "nifty": "Nifty", "gsec": "Gsec"}
BW = {"B1": "Bone", "B2": "Btwo", "B3": "Bthree", "B4": "Bfour"}
EW = {"taper_2013": "Taper", "em_2018": "Emerging", "covid_2020": "Covid", "fed_2022": "Fed", "westasia_2026": "Westasia"}


def num(x, d: int = 3) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "n/a"
    s = f"{x:,.{d}f}"
    return s.replace("-", "$-$")


def pv(p) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "n/a"
    return "$<$ 0.001" if p < 0.001 else f"= {p:.3f}"


def key_numbers(cfg: dict, paths: Paths) -> dict[str, str]:
    T = paths.tables
    n: dict[str, str] = {}
    ld = lambda f: json.loads((T / f).read_text(encoding="utf-8"))  # noqa: E731

    d = ld("descriptives_summary.json")
    n["sampleStart"] = pd.Timestamp(d["start"]).strftime("%d %B %Y").lstrip("0")
    n["sampleEnd"] = pd.Timestamp(d["end"]).strftime("%d %B %Y").lstrip("0")
    n["nObs"] = f"{d['n']:,}"
    sd = d["shock_sd"]
    n["sdVix"], n["sdUsten"], n["sdUsd"], n["sdBrent"] = num(sd["vix"], 2), num(sd["us10y"], 1), num(sd["usd"], 2), num(sd["brent"], 2)
    n["vifMax"] = num(d["vif_max"], 2)
    n["maxCorrGlobal"] = num(d["max_abs_corr_global"], 2)
    n["pcShare"] = num(100 * d["pc1_share"], 0)

    irf = pd.read_csv(paths.raw_auto / "irfcl_india.csv", parse_dates=["month_end"])
    i_min = irf["fwd_short_usd_bn"].idxmin()
    n["irfclShortMax"] = num(-irf.loc[i_min, "fwd_short_usd_bn"], 1)
    n["irfclShortMaxDate"] = irf.loc[i_min, "month_end"].strftime("%B %Y")
    last = irf.dropna(subset=["fwd_short_usd_bn"]).iloc[-1]
    n["irfclShortLast"] = num(-last["fwd_short_usd_bn"], 1)
    n["irfclNetLast"] = num(-(last["fwd_short_usd_bn"] + last["fwd_long_usd_bn"]), 1)
    n["irfclLastMonth"] = last["month_end"].strftime("%B %Y")
    n["irfclResLast"] = num(last["reserves_usd_bn"], 1)
    pk = irf["reserves_usd_bn"].idxmax()
    n["irfclResMax"] = num(irf.loc[pk, "reserves_usd_bn"], 1)
    n["irfclResMaxDate"] = irf.loc[pk, "month_end"].strftime("%B %Y")

    if (paths.raw_auto / "inr.csv").exists():
        inr = pd.read_csv(paths.raw_auto / "inr.csv", parse_dates=["date"])
    else:  # synthetic runs supply the rupee only as the manual reference-rate file
        inr = pd.read_csv(paths.raw_manual / "inr_reference_rate.csv", parse_dates=["date"]).rename(columns={"inr_per_usd": "value"})
    inr = inr[inr.date <= pd.Timestamp(cfg["sample"]["end"])]
    im = inr["value"].idxmax()
    n["inrMax"], n["inrMaxDate"] = num(inr.loc[im, "value"], 2), inr.loc[im, "date"].strftime("%d %B %Y").lstrip("0")
    n["inrPrevMax"] = num(inr.loc[inr.date < "2026-01-01", "value"].max(), 2)

    # RQ1
    c = pd.read_csv(T / "rq1_qr_coefficients.csv")
    for _, r in c.iterrows():
        if r["var"] in SW and r.outcome in OW and r.tau in TW:
            k = f"b{OW[r.outcome]}{SW[r['var']]}{TW[r.tau]}"
            n[k], n[k + "Lo"], n[k + "Hi"], n[k + "P"] = num(r.est), num(r.lo), num(r.hi), pv(r.p)
    o = pd.read_csv(T / "rq1_ols.csv")
    for _, r in o.iterrows():
        if r["var"] in SW:
            n[f"ols{OW[r.outcome]}{SW[r['var']]}"] = num(r.est)
    eq = pd.read_csv(T / "rq1_tail_vs_median.csv")
    for _, r in eq.iterrows():
        k = f"d{OW[r.outcome]}{SW[r.shock]}"
        n[k], n[k + "P"], n[k + "Lo"], n[k + "Hi"] = num(r.diff_est), pv(r.diff_p), num(r.diff_lo), num(r.diff_hi)
        n[k + "Ratio"] = num(r.b_tail / r.b_median, 1) if abs(r.b_median) > 1e-9 else "n/a"
    p1 = pd.read_csv(T / "P1.csv")
    for _, r in p1.iterrows():
        n[f"pone{SW[r.shock]}Holm"] = pv(r.p_holm)
    n["poneNumSupported"] = str(int(p1.supports_H1.sum()))
    pr = pd.read_csv(T / "rq1_pseudo_r2.csv")
    for _, r in pr.iterrows():
        if r.tau in (0.5, 0.95):
            n[f"rsq{OW[r.outcome]}{TW[r.tau]}"] = num(r.pseudo_r2, 3)
    s1 = ld("rq1_summary.json")
    n["crossInr"] = num(100 * s1["crossing_rate"]["inr"], 2)
    n["crossNifty"] = num(100 * s1["crossing_rate"].get("nifty", np.nan), 2)

    # RQ2 / RQ3
    ic = pd.read_csv(T / "rq2_interaction_coefficients.csv")
    for _, r in ic.iterrows():
        if r["var"].startswith("x_") and r.tau in TW:
            s, b = r["var"][2:].split("_z_")
            k = f"g{OW[r.outcome]}{SW[s]}{BW[b]}{TW[r.tau]}"
            n[k], n[k + "P"], n[k + "Se"] = num(r.est), pv(r.p), num(r.se)
    p2 = pd.read_csv(T / "P2.csv")
    for _, r in p2.iterrows():
        n[f"ptwo{SW[r.shock]}{BW[r.buffer]}Holm"] = pv(r.p_holm)
    n["ptwoNumSupported"] = str(int(p2.supports_H2.sum()))
    p3 = pd.read_csv(T / "P3.csv")
    for _, r in p3.iterrows():
        k = f"pthree{SW[r.shock]}"
        n[k], n[k + "Se"], n[k + "P"], n[k + "Holm"] = num(r.est), num(r.se), pv(r.p), pv(r.p_holm)
    n["pthreeNumSupported"] = str(int(p3.supports_H3.sum()))
    s2 = ld("rq2_summary.json")
    n["corrBoneBfour"] = num(s2["corr_zB1_zB4"], 2)
    hr = pd.read_csv(T / "rq3_horse_race.csv")
    for _, r in hr[np.isclose(hr.tau, 0.95)].iterrows():
        if r["var"].startswith("x_"):
            s, b = r["var"][2:].split("_z_")
            n[f"hr{SW[s]}{BW[b]}"], n[f"hr{SW[s]}{BW[b]}P"] = num(r.est), pv(r.p)
    fa = pd.read_csv(T / "rq3_falsification_future_buffer.csv")
    for _, r in fa.iterrows():
        if r["var"].startswith("x_"):
            s, b = r["var"][2:].split("_zlead_")
            n[f"fal{SW[s]}{BW[b]}"], n[f"fal{SW[s]}{BW[b]}P"] = num(r.est), pv(r.p)
    oil = pd.read_csv(T / "rq3_oil_regime.csv")
    for _, r in oil.iterrows():
        if r["var"].startswith("trip_"):
            s = r["var"][5:]
            n[f"trip{SW[s]}{BW[r.buffer]}"], n[f"trip{SW[s]}{BW[r.buffer]}P"] = num(r.est), pv(r.p)
    rs = pd.read_csv(T / "rq2_pseudo_r2.csv")
    for _, r in rs[(rs.outcome == "inr") & np.isclose(rs.tau, 0.95)].iterrows():
        n[f"rsqInr{BW[r.buffer]}"] = num(r.pseudo_r2, 4)

    # RQ4
    s4 = ld("rq4_summary.json")
    n["qvarP"] = str(s4["p"])
    n["qvarK"] = str(len(s4["names"]))
    for r in s4["static"]:
        n[f"tci{TW[r['tau']]}"] = num(r["TCI"], 1)
        n[f"gitsi{TW[r['tau']]}"] = num(r["GITSI"], 1)
    n["tciOls"] = num(s4["ols_static"]["TCI"], 1)
    sc = pd.read_csv(T / "rq4_static_indices_centred.csv")
    for _, r in sc.iterrows():
        n[f"tciC{TW[r.tau]}"], n[f"gitsiC{TW[r.tau]}"] = num(r.TCI, 1), num(r.GITSI, 1)
    p4 = pd.read_csv(T / "P4.csv")
    for _, r in p4.iterrows():
        e = EW[r.episode]
        if r.n_windows > 0:
            n[f"pfour{e}Mean"], n[f"pfour{e}Diff"] = num(r.episode_mean, 1), num(r["diff"], 1)
            n[f"pfour{e}P"], n[f"pfour{e}Holm"] = pv(r.p), pv(r.p_holm)
            n["pfourBase"] = num(r.baseline_mean, 1)
    n["pfourNumSupported"] = str(int(p4.supports_H4.sum()))
    et = pd.read_csv(T / "episode_table.csv")
    e95 = et[np.isclose(et.tau, 0.95)].set_index("episode")
    for ep in e95.index:
        e = "Base" if ep == "baseline" else EW[ep]
        for g in [c[4:] for c in e95.columns if c.startswith("G2I_")]:
            n[f"src{e}{SW[g]}"] = num(e95.loc[ep, f"G2I_{g}"], 1)
        n[f"tciNinetyFive{e}"] = num(e95.loc[ep, "TCI"], 1)
        n[f"bfourMean{e}"] = num(e95.loc[ep, "B4_mean"], 0)
        n[f"boneMean{e}"] = num(e95.loc[ep, "B1_mean"], 0)
        n[f"netfwdMean{e}"] = num(e95.loc[ep, "net_fwd_mean"], 1)
        n[f"inrPNinetyFive{e}"] = num(e95.loc[ep, "inr_p95"], 2)
    for t in (0.05, 0.5):
        et_t = et[np.isclose(et.tau, t)].set_index("episode")
        for ep in et_t.index:
            e = "Base" if ep == "baseline" else EW[ep]
            n[f"gitsi{TW[t]}{e}"] = num(et_t.loc[ep, "GITSI"], 1)
    for ep in e95.index:
        e = "Base" if ep == "baseline" else EW[ep]
        n[f"gitsiNinetyFive{e}"] = num(e95.loc[ep, "GITSI"], 1)
    gb = pd.read_csv(T / "rq4_gitsi_on_buffer.csv")
    for _, r in gb.iterrows():
        n[f"gitsiOn{BW[r.buffer]}"], n[f"gitsiOn{BW[r.buffer]}P"] = num(r.slope, 2), pv(r.p)

    # Robustness
    rb = pd.read_csv(T / "robustness_long.csv")
    rb = rb[rb.stat != "not run"]
    def rk(check_prefix: str, stat: str, tag: str) -> None:
        m = rb[rb.check.str.startswith(check_prefix) & (rb.stat == stat)]
        if len(m):
            n[tag], n[tag + "P"] = num(m.est.iloc[0]), pv(m.p.iloc[0])
    for pre, tag in (("1 ", "Weekly"), ("2 ", "Sameday"), ("5 ", "Nocovid"), ("6a", "Noyear"), ("10a", "Preit"),
                     ("10b", "Postit"), ("13", "Indiavix"), ("14", "Yahoo"), ("12 Block length 10", "Blockten"),
                     ("12 Block length 20", "Blocktwenty")):
        rk(pre, "b_vix(0.95)", f"rob{tag}bVix")
        rk(pre, "b_vix(0.95)-b_vix(0.5)", f"rob{tag}dVix")
        rk(pre, "b_brent(0.95)-b_brent(0.5)", f"rob{tag}dBrent")
        rk(pre, "g_vixxB4(0.95)", f"rob{tag}gVixBfour")
        rk(pre, "g_vixxB1(0.95)", f"rob{tag}gVixBone")
        rk(pre, "g_brentxB4(0.95)", f"rob{tag}gBrentBfour")
    rk("3a", "b_vix(0.9)-b_vix(0.5)", "robNinetydVix")
    rk("3b", "b_vix(0.99)-b_vix(0.5)", "robNinetyninedVix")
    rk("7 ", "b_pc1(0.95)-b_pc1(0.5)", "robPconedPc")
    rk("7 ", "g_pc1xB4(0.95)", "robPconegBfour")
    rk("7 ", "g_pc1xB1(0.95)", "robPconegBone")
    m = rb[rb.check.str.startswith("6b") & (rb.stat == "b_vix(0.95)")]
    if len(m):
        n["robTwentySixbVix"], n["robTwentySixN"] = num(m.est.iloc[0]), f"{int(m.n.iloc[0])}"
    m = rb[rb.check.str.startswith("6b") & (rb.stat == "b_brent(0.95)")]
    if len(m):
        n["robTwentySixbBrent"] = num(m.est.iloc[0])
    rr = pd.read_csv(T / "robustness_rolling.csv")
    tags = {"main": "Main", "window 150": "Wonefifty", "window 250": "Wtwofifty", "step 2": "Steptwo",
            "centred residuals": "Centred"}
    for _, r in rr.iterrows():
        if r.n_windows > 0:
            tag = tags.get(r.spec, "Lag")
            n[f"roll{EW[r.episode]}{tag}"], n[f"roll{EW[r.episode]}{tag}P"] = num(r["diff"], 1), pv(r.p)
            if r.spec == "centred residuals":
                n["rollCentredBase"] = num(r.baseline_mean, 1)
    for t in ("Ninety", "NinetyNine"):
        pass
    for pre, tag in (("1 ", "Weekly"), ("2 ", "Sameday"), ("14", "Yahoo"), ("10a", "Preit"), ("11", "Fut"), ("13", "Indiavix")):
        rk(pre, "g_brentxB1(0.95)", f"rob{tag}gBrentBone")
        rk(pre, "g_brentxB4(0.95)", f"rob{tag}gBrentBfour")
    n.update(review_numbers(cfg, paths, irf))
    pc = json.loads((T / "descriptives_summary.json").read_text())["pc1_loadings"]
    for k, v in pc.items():
        n[f"pcLoad{SW[k]}"] = num(v, 2)
    return n


DW = {"broad": "Broad", "afe": "Afe", "exind": "Exind"}


def review_numbers(cfg: dict, paths: Paths, irf: pd.DataFrame) -> dict[str, str]:
    """Macros for the post-review checks (src/analysis/review_checks.py); empty if they have not been run."""
    T = paths.tables
    n: dict[str, str] = {}
    if not (T / "review_dollar.csv").exists():
        return n
    rd = pd.read_csv(T / "review_dollar.csv")
    for _, r in rd[rd.shock == "usd"].iterrows():
        k = f"rev{DW[r.dollar]}"
        n[k + "Tail"], n[k + "Med"], n[k + "Diff"] = num(r.b_tail), num(r.b_median), num(r["diff"])
        n[k + "DiffP"], n[k + "DiffLo"], n[k + "DiffHi"], n[k + "Ratio"] = pv(r.diff_p), num(r.diff_lo), num(r.diff_hi), num(r.ratio, 1)
    usd = rd[rd.shock == "usd"].set_index("dollar")
    for v, tag in (("afe", "revAfeShrink"), ("exind", "revExindShrink")):
        if v in usd.index:
            n[tag] = num(100 * (1 - usd.loc[v, "b_tail"] / usd.loc["broad", "b_tail"]), 0)
    for _, r in rd[(rd.dollar == "afe") & rd.shock.isin(["vix", "brent"])].iterrows():
        n[f"revAfe{SW[r.shock]}Diff"], n[f"revAfe{SW[r.shock]}DiffP"] = num(r["diff"]), pv(r.diff_p)
    js = json.loads((T / "review_summary.json").read_text(encoding="utf-8"))["dollar_info"]
    n["wIndiaMin"], n["wIndiaMax"] = num(js.get("w_india_min", np.nan), 1), num(js.get("w_india_max", np.nan), 1)
    n["corrInrBroad"], n["corrInrAfe"] = num(js["corr"]["inr"].get("broad", np.nan), 2), num(js["corr"]["inr"].get("afe", np.nan), 2)
    di = pd.read_csv(T / "review_dollar_interactions.csv")
    for _, r in di.iterrows():
        k = f"rev{DW[r.dollar]}{'G' if r.timing == 'lagged' else 'Fal'}{SW[r.shock]}{BW[r.buffer]}"
        n[k], n[k + "P"] = num(r.gamma), pv(r.p)
    nb = pd.read_csv(T / "review_nulls.csv")
    for _, r in nb.iterrows():
        k = f"null{'Ptwo' if r.test == 'P2' else 'Pthree'}{SW[r.shock]}{BW.get(r.buffer, '')}"
        n[k + "Lo"], n[k + "Hi"], n[k + "Mde"] = num(r.lo), num(r.hi), num(r.mde80)
        n[k + "Excl"], n[k + "Bp"] = num(r.max_damp_excluded), num(100 * r.max_damp_excluded, 1)
        n[k + "Rel"] = num(100 * r.max_damp_rel_tail, 0)
        n[k + "MdeRel"] = num(r.mde_rel_tail, 1)
    tc = pd.read_csv(T / "review_trend_corr.csv")
    for _, r in tc.iterrows():
        n[f"corrTime{'Dt' if r.kind.startswith('detrended') else ''}{BW[r.buffer]}"] = num(r.corr_with_time, 2)
    tr = pd.read_csv(T / "review_trend.csv")
    for _, r in tr.iterrows():
        k = f"tr{'Dt' if r.kind.startswith('detrended') else ''}{'G' if r.timing == 'lagged' else 'Fal'}{SW[r.shock]}{BW[r.buffer]}"
        n[k], n[k + "P"] = num(r.gamma), pv(r.p)
    pb = cfg.get("review_checks", {}).get("press_benchmarks", {})
    for key, tag in (("wss_peak_usd_bn", "pressWssPeak"), ("wss_prev_week_usd_bn", "pressWssPrev"),
                     ("fwd_total_net_short_usd_bn", "pressFwdTotal"), ("fwd_upto1y_usd_bn", "pressFwdShort"),
                     ("fwd_1to3y_usd_bn", "pressFwdMid"), ("fwd_3to5y_usd_bn", "pressFwdLong")):
        if key in pb:
            n[tag] = num(float(pb[key]), 1 if "wss" in key else 0)
    n["pressWssPeakWeek"] = str(pb.get("wss_peak_week", "n/a"))
    irf = irf.copy()
    irf["net"] = irf["fwd_short_usd_bn"].fillna(0) + irf["fwd_long_usd_bn"].fillna(0)
    sep = irf[irf.month_end.dt.strftime("%Y-%m") == "2026-09"]
    if len(sep):
        n["irfclNetSep"], n["irfclShortSep"] = num(-sep.net.iloc[0], 1), num(-sep.fwd_short_usd_bn.iloc[0], 1)
        n["irfclResSep"] = num(sep.reserves_usd_bn.iloc[0], 1)
    return n
