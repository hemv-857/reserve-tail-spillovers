# Pre-registered analysis plan

Written and committed on 2026-12-04, **before any regression was run** on real data. Data retrieval
(levels only) had been attempted to check source availability; no coefficient, test statistic or
connectedness index had been computed. Anything not listed under "Primary tests" is exploratory and is
labelled as such in the paper.

## Conventions fixed in advance
- Unit of observation: Indian trading day *t* (days on which the Nifty 50 is quoted), 2010-01-01 to 2026-11-30 (amended 16 Dec 2026 to 2026-12-09 after a data refresh; see DECISIONS D23).
- Stress is always the upper tail: INR depreciation = 100 x log change of INR per USD (positive = weaker rupee);
  G-sec stress = change in 10Y yield in bp; equity stress = -100 x log change of the Nifty 50.
- Adverse global shocks: VIX change (points), US 10Y change (bp), dollar index log change (%), Brent log change (%),
  each divided by its full-sample standard deviation, so coefficients are "per 1 sd shock".
- Timing: every variable enters day *t* with its last value known at the Indian close on *t*. US-close and
  London-close series (global block; Yahoo INR=X) use the last observation dated strictly before *t*;
  India-close series use day *t*. Changes cumulate over holidays and weekends.
- Buffers B1-B4 (Section 4.5 of Plan.md) are lagged by publication dates and z-scored on an expanding window
  that uses data up to *t-1* only.
- tau_tail = 0.95, tau_median = 0.50. Baseline control: one lag of the outcome.
- Inference: moving-block bootstrap of (Y, X) rows, block length 15 trading days, 1,000 replications,
  seed 20261203. p-values are two-sided, from the bootstrap standard error of the statistic (normal reference).

## Primary tests

**P1 (tail amplification, INR).** In the baseline quantile regression of INR depreciation on the four global
shocks and lagged INR depreciation, test H0: b_j(0.95) = b_j(0.50) for j = VIX and j = Brent.
Family P1 = {VIX, Brent} (2 tests). H1 is supported for shock j if b_j(0.95) > b_j(0.50) and the
Holm-adjusted p-value < 0.05.

**P2 (buffer dampening, INR).** In the interaction model
Q_tau(Y_t) = a + b'G_t + g'(G_t x B_{t-1}) + d B_{t-1} + c lagY,
estimated at tau = 0.95 for INR depreciation, test H0: g_j(0.95) = 0 for j in {VIX, Brent} and
B in {B4 net-of-forward reserves, B1 headline reserves}. Family P2 = 4 tests. H2 is supported if g_j(0.95) < 0 with
Holm-adjusted p < 0.05 (dampening).

**P3 (net versus headline).** For j in {VIX, Brent}, test H0: g_j^{B4}(0.95) - g_j^{B1}(0.95) = 0, using the
same bootstrap draws for both models. Family P3 = 2 tests. H3 (net beats gross) is supported if the
difference is negative (net dampens more) with Holm-adjusted p < 0.05. The horse-race model with both
interactions is reported alongside as descriptive evidence (not a primary test).

**P4 (episodes).** Rolling Global-to-India Tail Spillover Index GITSI(0.95) (quantile VAR, window 200 days,
step 5, H = 10, lag order chosen once by BIC at the median from {1, 2}). Regress the rolling series on five episode
dummies (window end date inside the episode) with Newey-West HAC errors (40 lags = window/step).
H0 for each episode: mean GITSI(0.95) in the episode = mean in non-episode windows. Family P4 = 5 tests.
H4 is supported for an episode if the difference is positive with Holm-adjusted p < 0.05.

Holm correction is applied within each family. Raw and adjusted p-values are both reported.

## Decision rules fixed in advance
- If the daily India 10Y yield is unavailable, the bond outcome is dropped from all models and the QVAR
  system is K = 6; primary tests are unaffected (they concern INR and the GITSI over available Indian variables).
- If a primary test cannot be run, it is reported as "not run" with the reason; it is not replaced.
- Results are reported whatever their sign. A null on P2/P3 is written up as "no reliable dampening".

## Exploratory (not primary)
All other quantiles, Nifty and G-sec outcomes, US 10Y and dollar shocks, B2 and B3, horse-race model,
oil-regime triple interaction, future-buffer falsification, GITSI-buffer regression, TCI and TO/FROM/NET,
all robustness checks in Plan.md Section 5.8.
