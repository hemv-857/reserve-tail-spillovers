# Limitations

1. **Reserves are endogenous.** The RBI accumulates reserves in calm periods and spends them in stress, partly in
   response to the shocks studied here. Lagged, publication-dated buffers and a future-buffer falsification test
   reduce but do not remove this problem. All buffer results are associations, not causal effects.
2. **We measure transmission after intervention.** Observed rupee moves already include the RBI's spot and forward
   intervention. A buffer that works by financing intervention shows up only through the outcome, and intervention
   that is itself a response to tail shocks can mask a protective effect. We do not model intervention directly.
3. **Forward-book data are coarse and short-dated.** B4 uses the monthly IMF IRFCL template (item II.2), lagged 35
   days, which covers only forwards due within one year. In September 2026 that was about USD 40 bn of a total net
   short book of about USD 239 bn (press reports), so the long-dated swap book is not netted. The intra-month path
   and offshore NDF positions are not observed either.
4. **Publication lags are assumed, not observed.** Lags (35/60/100 days) are conservative rules, not actual release
   dates. Weekly RBI WSS reserves and RBI Bulletin forward data would sharpen timing; the loaders accept them.
5. **No bond outcome.** A daily 10-year G-sec yield could not be obtained automatically; the bond channel is missing
   from all models and the connectedness system has six variables, not seven.
6. **Rupee timing.** The rupee is the New York noon rate (DEXINUS), not the FBIL reference rate. It is aligned with the
   global shocks but about 14 hours behind the Nifty close. Same-day, London-close and weekly checks are reported.
7. **Equity is price return.** No total-return index was available (robustness check 9 not run).
8. **Trending z-scores.** Expanding-window z-scores of all four buffers correlate 0.44-0.74 with calendar time,
   so their interactions partly capture time trends in transmission; the ratio buffers do not avoid this. Real-time
   detrended buffers remove the dollar interaction but answer a different question (high relative to the recent
   path). A peer-country panel would be the real identification upgrade and was not run.
8b. **Rupee-dollar co-movement is not transmission.** The rupee (DEXINUS) and the dollar indexes are fixed at the
   same New York noon, and the broad index includes the rupee. The AFE index removes the second problem but not the
   first.
9. **Quantile connectedness choices.** Sigma(tau) uses uncentred quantile residuals (as in the standard R
   implementation); Urjasz (2026) argues this can overstate tail spillover. The planned cross-check against the R
   package `ConnectednessApproach` was not run (R unavailable); validation relies on closed-form and simulation tests.
   Rolling windows of 200 days give few tail observations per window, so tail indices are noisy.
10. **The 2026 episode is short and ongoing.** It runs from 28 Feb 2026 to the end of the sample (9 Dec 2026; end date fixed in config on 18 Dec 2026), and the
    latest buffer data available on any day are one to two months old.
10b. **The nulls are wide.** The P2 intervals exclude only dampening about as large as the tail slope (VIX) or
    several times larger (Brent); P3 has little power because the two buffers' z-scores correlate 0.95.
11. **Multiple comparisons outside the primary families.** Exploratory results (other quantiles, outcomes, buffers,
    robustness) are many; only the pre-registered families P1-P4 carry Holm-adjusted inference.
12. **External validity.** One country, one policy regime (managed float with heavy intervention); results need not
    carry over to other emerging markets or to India after 2026. The planned peer-country panel was not run.
13. **Zero residuals in the hit-based index.** In 200-day windows the hit-based index depends on whether observations
    fitted exactly count as hits. With an exact solver, two robustness cells (2026 under the VAR(2); COVID-19 with
    150-day windows) lose significance if they do (`verification/independent_check.py`).
