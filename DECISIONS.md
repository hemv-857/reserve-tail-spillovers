# Decision log

Each entry: what was decided, why, and what it affects. Dates are 2026.

**D1 (4 Dec) - Global block from FRED, Yahoo as fallback.** Early probes of FRED CSV endpoints from the build
machine timed out, so the downloader tries FRED first and falls back to Yahoo Finance (`^VIX`, `^TNX`, `DX-Y.NYB`,
`BZ=F`). In the final run FRED answered, so the paper uses the planned series VIXCLS, DGS10, DTWEXBGS and
DCOILBRENTEU (see data/MANIFEST.csv). If a rebuild falls back to Yahoo, note that DX-Y.NYB is the ICE six-currency
index (not the Fed broad index) and BZ=F is front-month futures (not EIA spot).

**D2 (4 Dec) - INR from FRED DEXINUS (Plan fallback); Yahoo INR=X as robustness.** No FBIL/RBI reference-rate
file was available. DEXINUS is the H.10 New York noon buying rate, fixed around 17:00 UTC, i.e. after the Indian
close, so it is aligned like the US series: Indian day *t* uses the last DEXINUS value dated strictly before *t*.
INR is then (approximately) synchronous with the global shocks but about 14 hours behind the Nifty close.
Robustness: (i) Yahoo `INR=X` London-day bars with the same rule; (ii) same-day alignment; (iii) weekly data.
If `data/raw/manual/inr_reference_rate.csv` (FBIL) is added it overrides both and is treated as India-close.

**D3 (4 Dec) - India 10Y G-sec yield: manual only.** No reachable automated daily source (RBI DBIE is a
JavaScript application; CCIL/FBIL do not expose a simple file; Stooq, MarketWatch and Investing.com are
behind bot challenges, which we do not circumvent; CNBC returns no history). Following Plan R3, if
`data/raw/manual/india_10y_yield.csv` is absent, the bond outcome is dropped and the QVAR system has K = 6.
Adding the file and re-running `python run_all.py` restores it with no code change.

**D4 (4 Dec) - Buffers from official statistics via public APIs (monthly), instead of RBI WSS (weekly).**
- Reserves (B1) and the forward book (B4): IMF IRFCL data template for India (reported by the RBI under SDDS),
  item I.A official reserve assets and item II.2 aggregate short and long positions in forwards and futures in
  foreign currency vis-a-vis the rupee (Section II covers drains due within one year; see D21). Net forward position = short (reported negative) + long.
- Imports (B2): IMF IMTS, India, imports CIF from the world, monthly. Import cover = reserves / trailing
  12-month average monthly imports.
- Short-term external debt (B3): World Bank/IMF QEDS (SDDS), India, gross external debt, all sectors,
  short-term **original** maturity (residual-maturity data were not available through an API).
If `rbi_reserves_weekly.csv` is supplied it replaces monthly IRFCL reserves in B1-B3.

**D5 (4 Dec) - Publication lags.** Reference dates are converted to "known from" dates with conservative
lags: IRFCL month-end + 35 days; IMTS month-end + 60 days; QEDS quarter-end + 100 days; WSS week-end + 7 days.
Exact historical release dates were not available; lags are set to the long end of typical release timing.

**D6 (4 Dec) - Expanding z-score burn-in.** Buffers are built from 2007 so that the expanding-window z-score
(minimum 500 trading days, data up to *t-1* only) is defined from 2010. Note that z-scored *levels* of a
trending series (B1, B4 in USD) rise mechanically over time; B2 and B3 are ratios and do not trend as much.

**D7 (4 Dec) - Controls.** Baseline controls = one lag of the outcome only. Contemporaneous India VIX is an
Indian same-day stress measure (it would absorb the outcome), so it enters only as a lagged control in a
robustness check. No day-of-week dummies (no strong prior; keeps the tail regressions parsimonious).

**D8 (4 Dec) - Primary interaction tests use VIX and Brent.** The plan states P2/P3 for "the interaction
coefficient"; with four shocks this is a vector. To match P1, the pre-registered scalar tests use the VIX and
Brent interactions; US 10Y and dollar interactions are exploratory.

**D9 (4 Dec) - No R cross-check.** R is not installed on the build machine, so the comparison with the
`ConnectednessApproach` package could not be run. Validation instead uses (a) a closed-form check of the
GFEVD at horizon 1, (b) the tau = 0.5 QVAR versus OLS Diebold-Yilmaz comparison on simulated Gaussian VAR
data, and (c) row-normalisation and index identities. Listed as an open item in LIMITATIONS.md.

**D10 (4 Dec) - Equity is price return.** Yahoo provides the Nifty 50 price index only; robustness check 9
(total return) is not run unless `nifty50.csv` with `tri_close` is supplied.

**D11 (4 Dec) - Inflation-targeting break date.** 5 Aug 2016 (Gazette notification of the CPI target under
the amended RBI Act). The sub-sample split is exploratory, so the exact day within 2016 is not critical.

**D12 (4 Dec) - Peer-EM panel (stretch) not run.** Cut first under Plan R10 given the time budget.

**D13 (4 Dec) - Forward short positions before first report.** IRFCL short positions for India start in Aug 2008;
earlier months are blank while long positions are reported. Blanks before the first report are treated as nil
(zero), so B4 = B1 + long positions in 2007-08. This affects only the z-score burn-in period (pre-2010).

**D14 (4 Dec) - Forward book scope.** B4 uses IRFCL item II.2 (forwards and futures vis-a-vis the rupee,
maturities up to one year as reported in the template). Press reports in 2026 put the RBI forward book above
USD 100 bn; in IRFCL the gross short position peaks at USD 88.8 bn (Feb 2025) and is USD 58.3 bn in Sep 2026
(net of long positions: USD 40.2 bn short). The difference may reflect
maturity coverage, timing or offshore NDF positions; we use only the official template figure and say so.

**D15 (4 Dec) - Oil-regime flag.** OilShock = 1 when the Brent change exceeds its full-sample 90th percentile.
This uses the full sample to set the threshold; acceptable only because the oil-regime model is exploratory.

**D16 (4 Dec) - Lag order and Sigma in the QVAR.** p chosen by a quantile-regression Schwarz criterion at the
median, summed across equations. Sigma(tau) = uncentred quantile-residual covariance (as in Gabauer's R package).
Urjasz (2026) argues for centring the residuals; we note this as a limitation rather than change the
pre-registered method.

**D17 (4 Dec) - CFP format (Plan R1) not found.** A web search did not find the QRD 2027 call for papers. The
paper is written at about 20 pages in a plain article class so it can be cut or moved to a template.

## Post-review changes (5 Dec)

All checks below were added after an external review, are not in ANALYSIS_PLAN.md and are labelled post hoc in
the paper. Code: `src/analysis/review_checks.py` (pipeline stage `review`, 300 bootstrap replications). The
pre-registered results are unchanged.

**D18 (5 Dec) - Dollar index without the rupee.** DTWEXBGS includes the rupee (Fed H.10 weight 2.1% in 2010 to
3.35% in 2024-26; weights downloaded to `data/raw/auto/fed_broad_weights_india.csv`), and both it and DEXINUS
are built from New York noon rates. The dollar results are re-estimated with (a) FRED DTWEXAFEGS, the Fed
advanced-foreign-economies index (ID verified on FRED; excludes India), and (b) the broad index with the rupee's
own weighted change removed. Tail amplification survives with AFE (b(0.95) 0.147 vs 0.101 at the median,
p = 0.013) but the tail slope is about 28% smaller; removing the rupee's own weight changes it by only about 4%.
The paper now describes all rupee-dollar results as same-time co-movement, not transmission.

**D19 (5 Dec) - What the nulls rule out.** For each P2/P3 coefficient we report the normal 95% interval from the
bootstrap SE (matching the p-values), the 80%-power minimum detectable effect (2.8 x SE), and the excluded
dampening relative to the tail slope. P3 wording changed from "net does no better" to "cannot distinguish them".

**D20 (5 Dec) - Trending buffers and centred connectedness.** Buffer z-scores correlate 0.44-0.74 with calendar
time; the ratio buffers are *not* cleaner here (B3 is the most trending, and future B2/B3 also show the dollar
interaction). Added real-time detrended B1/B4 (log level minus trailing 252-day mean of published values, then
expanding z-score; columns `zdt_*`, `zdtlead_*`). The dollar interaction disappears with detrended buffers. The
centred-residual GITSI episode test (previously a robustness row) is now shown in the P4 table as a clearly
labelled post-hoc column.

**D21 (5 Dec) - Reserve figures reconciled.** IRFCL Section II covers predetermined drains due within one year, so
B4 nets only the short-dated forward book. Press reports (PTI, Nov 2026) put the total net short book at about
USD 239 bn in September 2026, of which about USD 40 bn matures within a year; the template's September net
position is USD 40.2 bn short, matching that part. The template's month-end reserve peak (USD 751.8 bn, Aug 2026)
lies between the WSS figures for the weeks ended 28 Aug (about USD 740.8 bn) and 4 Sep 2026 (USD 785.7 bn), so
that gap is timing. Press figures are stored in `config.yaml` (`review_checks.press_benchmarks`) for the text
only. RBI's WSS and Bulletin pages are JavaScript applications, so the series could not be downloaded
automatically; when `rbi_reserves_weekly.csv` and `rbi_forward_position.csv` are added to `data/raw/manual/`, the
pipeline writes a month-by-month comparison to `results/tables/review_reserves_reconcile.csv`.

**D22 (5 Dec) - Table width.** `\fittable` now caps tables at the text width (adjustbox) because the P4 table
gained a column.

## Data refresh (16 Dec)

**D23 (16 Dec) - Data refreshed; sample end moved from 30 Nov to 9 Dec 2026.** All FRED/Yahoo series re-downloaded
(raw files now run to 8-15 Dec; hashes and retrieval times in `data/MANIFEST.csv`). The IMF IRFCL (to Oct 2026),
IMTS (to Aug 2026) and World Bank QEDS (to Jun 2026) APIs had published nothing newer. FRED Brent ends on 8 Dec, so
the sample ends on the Indian trading day 9 Dec, the last day with no forward-filled global series. This departs
from the end date written in `ANALYSIS_PLAN.md` (30 Nov); the test definitions are unchanged. The whole pipeline was
rerun (n = 4,159 versus 4,152). No primary conclusion changed: P1-P3 remain unsupported; P4 West Asia Holm p moved
from 0.013 to 0.011 (39 windows instead of 38). Paper, tables and extended abstract regenerated from the new run.

**D24 (16 Dec) - Layout.** Floats use `[!htbp]` with `\usepackage[section]{placeins}` so figures and tables stay in
their sections; the appendix now precedes the reference list, so references are last. Figure 4 legends
moved into the empty band between the tail and median lines (they overlapped the median line).

## Journal version (16 Dec)

**D25 (16 Dec) - Methodological core: the offset term in uncentred quantile connectedness.** For the ASMBI
version the author chose option A1 of `JOURNAL_PLAN.md`. Quantile residuals e_i(tau) have a non-zero mean
m_i(tau) away from the median, so the uncentred covariance used by the pre-registered method is C + m m'.
With independent variables, unit-variance innovations and a common standardised offset z, the GFEVD gives
TCI = 100 (K-1) r / (1 + (K-1) r) and a source-to-target index 100 n_s r / (1 + (K-1) r), with
r = (z^2 / (1 + z^2))^2 (Gaussian: z = Phi^{-1}(tau)); symmetric in tau and zero at the median. For K = 6, four
global sources and tau = 0.95 this is TCI 72.7% and GITSI 58.2%, against full-sample estimates of 72.2% and
57.9%. Code: `src/models/connectedness.py` (offset_indices, offset_benchmark), `src/models/qvar.py`
(sigma_method: uncentred / centred / hit), `src/analysis/centring.py` (Monte Carlo and application), tests in
`tests/test_centring.py`, pipeline stage `centring`. The "hit" variant (centred variances with the correlation
of quantile-hit indicators) is exploratory. None of this changes the pre-registered results; it is
labelled post hoc in the paper.

**D26 (16 Dec) - Journal manuscript for QRD and ASMBI.** The author chose to submit the journal manuscript
(`paper_journal/`) to QRD 2027 (presentation only, no proceedings) and then to ASMBI. Verified that the
ConnectednessApproach R package computes Sigma(tau) as t(Res)%*%Res/nrow(Res) with no demeaning
(R/QVAR.R, read 16 Dec). Rolling robustness (window 150/250, step 2, VAR(2)) shows that only the 2026 centred
episode effect is robust (positive and Holm-significant in 5 of 5 specifications); 2013 holds in 4 of 5 and
vanishes with 250-day windows; the other episodes change sign with a VAR(2). The text reports this.
Build: `make journal` (or `python run_all.py centring figures --offline`, then
`python -m src.paper_numbers_journal`, then compile `paper_journal/main.tex` and `supplement.tex` with `-jobname` so the PDFs are `Varshney_Sharma_2026_Spurious_Tail_Spillovers.pdf` and `Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement.pdf`; `make journal` does this).

**D27 (16 Dec) - Journal extensions (post hoc, exploratory).** Added in `src/analysis/extensions.py`, stage
`extensions`, config block `extensions`: (1) moving-block bootstrap bias correction (2*est - mean of draws) and
basic/percentile 90% intervals for the centred and hit-based GITSI, evaluated by Monte Carlo (T = 200,
tau = 0.95, 100 reps x 49 draws, blocks of 10) and applied to every rolling window. It roughly halves the bias
with no spillover and basic intervals cover 74-83% (nominal 90%); reported as such, not as a full fix.
(2) Tail-only dependence: survival Clayton copula (Marshall-Olkin) with normal margins; only the hit-based index
separates the upper from the lower tail. (3) Re-analysis of Chatziantoniou, Gabauer and Stenfors (2021) with the
data of ConnectednessApproach 1.0.4 (`src/data/load_cgs2021.py`, needs `rdata`; CSV not redistributed) and
their reported settings (QVAR(1), H = 20, 200-day windows; step 5 here to save time): centring flattens the
full-sample tail U-shape. (4) Net-transmitter rankings, India system: centring changes the top transmitter in
44% of windows. (5) Seven-variable system (India VIX) and weekly data (104-week windows). (6) Corollary 2:
with diagonal Phi_l the closed forms are exact at every horizon (proof in the paper; test in
tests/test_centring.py). (7) `software/centred_qconnect.py`, a single-file implementation (tested against the
pipeline). (8) ASMBI artwork: journal figures exported as 600 dpi LZW TIFF, episode shading as hatching (no
tints). With the bias correction the 2013 episode is no longer significant; the text now says 2026 is the one
episode that survives every check.

**D28 (18 Dec) - Changes after the pre-submission referee report (17 Dec).** Every number in the report was
checked against the committed result files and raw data; all reproduce except the "82% / 80%" share in item M7
(the offset-only benchmark exceeds both the uncentred tail-minus-median excess and the uncentred-minus-centred
gap, so the text now says it accounts for all of the excess). Two report items were partly wrong: the README did
mention `paper_journal/` (not `make journal`), and the analysis plan and episode dates are dated 4 Dec 2026 in the
authors' private development history (commits fbdfd87 and e9b721e), not absent. Changes: (1) the claim that 2026
is "the one" robust episode is replaced by the full pattern across indices, specifications and systems (2013
taper and, on the hit-based index, COVID-19 also rise); (2) the zero floor of the bias correction is stated in
the text and the Table 2 caption, Table 2 now shows the hit-based rows, Monte Carlo standard errors are given, and
the bias-corrected episode tests report standard errors and the hit-based results (no re-run; 100 reps x 49 draws
kept); (3) the simulation design is written as equations matching `dgp_matrices`; (4) "record fall of the rupee"
-> weakest levels on record; reserve wording quantified; buffer slopes with standard errors; (5) data
availability statement rewritten from the manifest (India VIX added, IMTS/QEDS dropped); manifest hashes now
normalise line endings (`file_sha256`) and were recomputed; fallback sources are logged loudly; (6) the
re-analysis no longer attributes the five-day step to the original study; (7) only the uncentred episode test is
described as pre-registered, the rest as exploratory; the 2026 episode end is fixed at 2026-12-09 (identical
results); (8) one theorem counter (Corollary 1, Propositions 2-3, Corollary 4); bibliography fields corrected;
supplement captions completed; journal figures: legends above the axes, black reference lines, RGB TIFFs written
to paper_journal/figures by the code; (9) tests for the zero floor, IRLS vs exact LP, and the hash.

**D29 (18-19 Dec) - Second- and third-round referee reports.** Commit 18fd330 (second round): introduction
wording "shows a rise in four of five specifications"; ten uncited entries removed from the journal refs.bib
(20 remain, all cited); `run_all.py` logs the number of quantile fits and of fits that reached the iteration
limit; legends of Figures 2 and 5 moved above the panels; the centred slopes for import cover (B2) and reserves /
short-term debt (B3) added to the reserves paragraph. No result file changed. Not done: the request to report
swap-data source-to-target values at tau = 0.05/0.90 (the swap system has no source/target split, so no such
values exist), and the optional descriptive-statistics table and journal reference checker. Still open and left
to the authors: Zenodo DOI, title blocks, journal reference style, AI-use disclosure, cover-letter placeholders.

**D30 (28 Dec) - Zenodo archive.** GitHub releases are archived in Zenodo through its GitHub integration. v1.0.0 minted
the DOI; v1.0.1 is the same package with the all-versions DOI, 10.5281/zenodo.25711619, in the paper, reference list, README and
CITATION.cff. The corresponding author's postal address and telephone are left off the public title page and go on the
submission form. The cover letter, conference form contents and `JOURNAL_PLAN.md` are excluded from the archive
(`.gitattributes`). v1.0.2 adds the AI-use disclosure to the
Acknowledgements (same text as the QRD form). v1.0.3 adds the acknowledgement of Dhruv Sachdeva and the affiliation to
the conference paper and lists Dhruv Sachdeva as a contributor in the Zenodo metadata. No result changed. Still open: journal reference style.

**D31 (28 Dec) - Verification before the QRD submission.** (1) All 14 raw series were downloaded again and match the
data used, value for value, on every common date. (2) Every result was recomputed from the raw files in a clean copy with an empty
cache and compared with the committed tables. (3) The static indices, rolling episode tests, rankings, pre-registered
point estimates, buffer slopes, swap re-analysis and part of the Monte Carlo were re-derived with separately written
code and an exact linear-programming solver. (4) DOIs were checked against Crossref. One caveat was found and
added to the Limitations of the journal paper: the hit-based index depends on how zero residuals are classified; under
the paper's definition all reported conclusions hold, but if zero residuals count as hits, the 2026 effect under the
VAR(2) and the COVID-19 effect with 150-day windows are not significant (`verification/independent_check.py`,
`results/tables/verification_episodes.csv`). The AI-use disclosure was added to the conference paper.
