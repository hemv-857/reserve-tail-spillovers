# Do Bigger Reserves Shield India in the Tails? Quantile Evidence on Global-Shock Spillovers to the Rupee and Equities (2010–2026)

*Extended abstract. Hemang Varshney and Nishant Sharma (University of Delhi). December 2026.*

**Question.** India held close to record foreign-exchange reserves in 2026 (official reserve assets reached a month-end peak of USD 751.8 bn in August 2026 in the IMF template; the RBI's weekly series peaked at about USD 785.7 bn in early September), yet the rupee fell to a record 96.82 per dollar on 20 May 2026. Over the same months, the RBI's net forward position due within one year (IMF reserves template) averaged USD −38.8 bn, against +4.5 bn on non-episode days; press reports put the whole book, including long-dated swaps, at about USD 239 bn in September 2026. We ask two questions. Do larger reserve buffers weaken the transmission of global shocks to Indian markets on the worst days, not just on average? And is the buffer net of the forward book a better measure than the headline figure?

**Data and design.**
- **Sample:** 4,159 Indian trading days from 4 January 2010 to 9 December 2026.
- **Outcomes:** daily rupee depreciation (FRED DEXINUS) and Nifty 50 losses.
- **Global shocks:** VIX, US 10-year yield, broad dollar index and Brent. Each is dated to the last observation strictly before the Indian trading day.
- **Buffers:** four measures built from IMF IRFCL, IMF IMTS and World Bank QEDS data:
  - headline reserves;
  - import cover;
  - reserves over short-term debt;
  - reserves net of the forward book due within one year (the long-dated swap book is not in the template).

  Each buffer enters only after a conservative publication lag (35–100 days). It is z-scored on an expanding window that uses data up to t−1.
- **Estimation:**
  - Quantile regressions at τ = 0.05–0.95, with 95% moving-block-bootstrap intervals (block 15, 1,000 draws).
  - Shock × buffer interactions.
  - Rolling 200-day quantile-VAR connectedness (Ando–Greenwood-Nimmo–Shin; generalised FEVD, H = 10).
- **Pre-registered tests:** four primary tests (P1–P4) and Holm corrections were committed to the repository before any estimation.

**Pre-registered results.**
- **P1 (tail amplification) — not supported.**
  - VIX: the rupee's slope is 0.026 at τ = 0.95 and 0.014 at the median (Holm p = 0.994).
  - Brent: the two slopes are the same (0.008 and 0.009; Holm p = 0.994).
- **P2 (buffer dampening) — not supported, but not a tight zero.** None of the four VIX/Brent × buffer interactions at τ = 0.95 is significant after Holm correction (adjusted p = 0.298–0.781). For VIX × net reserves the 95% interval is [−0.022, 0.042]: the data exclude dampening larger than about 83% of the VIX tail slope (0.026). For Brent × net reserves it is [−0.078, 0.004], several times the Brent tail slope (0.008), so the oil test is uninformative.
- **P3 (net beats gross) — the data cannot distinguish them.** The net-minus-headline difference is −0.006 for the VIX (Holm p = 1.000) and 0.001 for Brent (Holm p = 1.000). The two buffers' z-scores correlate 0.95, so P3 has little power (80%-power detectable difference 0.025 for the VIX, about the size of its tail slope).
- **P4 (episodes) — weak and fragile.** The index is about 58% at both tails against 9% at the median, mostly a mechanical effect of uncentred residuals. Mean rolling global-to-India tail spillover (GITSI, τ = 0.95) against a non-episode mean of 59.6%:
  - 2013 taper tantrum: +1.8 points (Holm p < 0.001).
  - 2018 EM sell-off: +1.0 points (Holm p < 0.001).
  - 2026 West Asia/oil episode: +0.9 points (Holm p = 0.011).
  - 2022: no difference (+0.3 points, p = 0.439).
  - COVID window: lower (−1.0 points).

  These differences are about one point and several flip sign under other specifications; only 2013 is positive and significant in all six. On the centred-residual index (post hoc), 2013 (+6.8) and 2026 (+7.7) stand out and 2018 is zero (0.0).

**Exploratory results.**
- The rupee co-moves most with the dollar. With the broad index the slope is 0.205 at τ = 0.95 against 0.138 at the median (difference 0.067, 95% CI [0.038, 0.092]). The broad index contains the rupee (Fed weight 2–3.4%) and both are New York noon rates, so this is same-time co-movement, not transmission. With the advanced-economies index, which excludes India, the tail slope is 0.147 against 0.100 (difference 0.047, p = 0.009): about 28% smaller, but still tail-amplified (post hoc).
- The dollar × buffer interaction is negative at every quantile. However, it is just as negative when the buffer is replaced by its value 63 trading days in the future (−0.063 with headline reserves, p = 0.002). A future buffer cannot protect today's rupee, so we read the pattern as slow-moving change, not protection. Buffer z-scores correlate 0.44–0.74 with time, including the ratio buffers, and with real-time detrended buffers the dollar interaction disappears (post hoc).
- In 2026, Brent's share of tail spillovers to India rose to 15.4% (13.2% on non-episode days).
- The 95th percentile of daily rupee depreciation in 2026 (0.61%) was no higher than on non-episode days (0.65%). Pressure showed up in the level of the rupee and in reserves, not in extreme daily moves.

**What this does not show.** We make no causal claim. Reserves respond to shocks, and the observed rupee move is what remains after intervention. A null result in the tail does not show that reserves are useless; it shows that, with published buffer measures and daily data, we cannot detect a tail-dampening association. The forward book is observed only monthly and with a lag. Two further data gaps: there is no daily Indian government bond yield, and the rupee rate is the New York noon rate rather than the FBIL reference rate.

**Reproducibility.** One command (`python run_all.py`) downloads the data, re-estimates every model and rebuilds every table, figure and in-text number. Seeds are fixed and package versions are pinned.
