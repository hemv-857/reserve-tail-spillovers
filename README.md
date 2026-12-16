# Do Bigger Reserves Shield India in the Tails?

Code, data provenance and paper for a study of how global shocks (VIX, US 10-year yield, dollar, Brent) reach
the Indian rupee and equities in the tails (2010-2026), whether a larger reserve buffer is associated with
weaker tail transmission, and whether a buffer net of the RBI's forward book does better than headline reserves.

- Pre-registered primary tests: [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) (committed before any estimation; see `git log`)
- Decisions and deviations from the plan: [DECISIONS.md](DECISIONS.md)
- Limitations: [LIMITATIONS.md](LIMITATIONS.md)
- Journal manuscript (ASMBI, QRD 2027): [paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers.pdf](paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers.pdf), Supporting Information [paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement.pdf](paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement.pdf)
- Conference paper: [paper/Varshney_Sharma_2026_Reserves_Tail_Spillovers_India.pdf](paper/Varshney_Sharma_2026_Reserves_Tail_Spillovers_India.pdf); extended abstract: [paper/extended_abstract.md](paper/extended_abstract.md)
- Literature check: [notes/literature_verification.md](notes/literature_verification.md), [notes/contributions_note.md](notes/contributions_note.md)

## Replicate

```bash
pip install -r requirements.txt          # Python 3.11+ (built with 3.12)
python run_all.py                        # tests -> data -> build -> analysis -> robustness -> review -> figures -> tables -> paper
python run_all.py --offline              # same, using the cached raw files in data/raw/auto
python run_all.py tests data build analysis robustness figures tables --synthetic --fast   # no internet needed
make all                                 # equivalent, where GNU make is available
```

- Full run: about 75 minutes on 12 cores (1,000 block-bootstrap replications per primary model).
- Unit tests (`pytest -q`) run first; the pipeline stops if any fails.
- Seed: `seed` in [config/config.yaml](config/config.yaml). Package versions are pinned in `requirements.txt` and
  written to `results/logs/pipeline.log` at each run.
- Every number in the paper text is a LaTeX macro written by `src/paper_numbers.py` to `paper/tables/macros.tex`;
  tables and figures are written by `src/viz/`. Nothing is typed by hand.
- `python -m src.verify_refs` rebuilds `paper/refs.bib` from Crossref and re-checks every reference.

## Data provenance

| Series | Used as | Source (retrieved automatically) | Frequency | Timing on Indian day t |
|---|---|---|---|---|
| VIX | global shock | FRED `VIXCLS` (fallback Yahoo `^VIX`) | daily | last value dated before t |
| US 10Y yield | global shock | FRED `DGS10` (fallback Yahoo `^TNX`) | daily | last value dated before t |
| Broad dollar index | global shock | FRED `DTWEXBGS` (fallback Yahoo `DX-Y.NYB`) | daily | last value dated before t |
| AFE dollar index (excl. India) | post-hoc check | FRED `DTWEXAFEGS` | daily | last value dated before t |
| Fed broad-index weights | post-hoc check (INR's share) | Federal Reserve H.10 weights page | annual | n/a |
| Brent | global shock | FRED `DCOILBRENTEU` (fallback Yahoo `BZ=F`) | daily | last value dated before t |
| INR per USD | outcome | FRED `DEXINUS` (NY noon); robustness Yahoo `INR=X` | daily | last value dated before t |
| Nifty 50 | outcome (-return) | Yahoo `^NSEI` (price index) | daily | same day |
| India VIX | control (robustness) | Yahoo `^INDIAVIX` | daily | same day |
| Reserves, forward book | B1, B4 | IMF IRFCL API (India), items I.A and II.2 | monthly | month-end + 35 days |
| Imports | B2 | IMF IMTS API (India, CIF, world) | monthly | month-end + 60 days |
| Short-term external debt | B3 | World Bank QEDS API (SDDS, India) | quarterly | quarter-end + 100 days |

Retrieval times and SHA-256 hashes of every raw file: [data/MANIFEST.csv](data/MANIFEST.csv). The series actually
used in a run are written to `data/processed/provenance.csv`.

### Optional manual files (`data/raw/manual/`, ISO dates)

The code uses these automatically when present (schemas are validated; malformed files fail with a clear message):

| File | Columns | Effect |
|---|---|---|
| `india_10y_yield.csv` | `date, yield_pct` | adds the G-sec outcome (K = 7 system) |
| `inr_reference_rate.csv` | `date, inr_per_usd` | FBIL reference rate replaces DEXINUS (same-day timing) |
| `nifty50.csv` | `date, close[, tri_close]` | replaces Yahoo; `tri_close` enables the total-return check |
| `india_vix.csv` | `date, close` | replaces Yahoo |
| `rbi_reserves_weekly.csv` | `week_end_date, total_reserves_usd_bn` | weekly WSS reserves for B1-B3 |
| `rbi_forward_position.csv` | `reference_month, publication_date, net_forward_usd_bn` | RBI Bulletin forward book for B4 |
| `imports_monthly.csv` | `month, imports_usd_bn` | replaces IMTS |
| `short_term_ext_debt.csv` | `quarter_end, publication_date, std_residual_maturity_usd_bn` | residual-maturity debt for B3 |

Licensing: FRED, IMF and World Bank data are public; Yahoo Finance data are for research use and the raw Yahoo
files may need to be removed before making the repository public.

## Layout

```
config/config.yaml        all dates, quantiles, windows, buffers, seeds, sources
src/data/                 downloads (FRED/Yahoo, IMF/World Bank), manual-file loaders, alignment, synthetic data
src/features/             global shocks (scaling, PC1, VIF), buffers B1-B4 (publication lags, expanding z-scores)
src/models/               quantile regression, moving-block bootstrap, quantile VAR, GFEVD connectedness
src/analysis/             RQ1 (P1), RQ2-3 (P2, P3), RQ4 (P4), episodes, robustness, post-review checks;
                          centring.py (offset term) and extensions.py (bias correction, tail-only dependence,
                          CGS 2021 re-analysis, rankings, larger and weekly systems) for the journal version
src/viz/                  figures and LaTeX tables
src/paper_numbers.py      macros for every number in the conference paper (paper_numbers_journal.py: journal)
software/centred_qconnect.py  single-file quantile connectedness with uncentred/centred/hit residual matrices
                          and the offset-only benchmark (numpy + statsmodels); tested in tests/test_software.py
tests/                    alignment/no look-ahead, buffers, schemas, QVAR validation, models
results/                  tables (CSV/JSON/TeX), figures (PDF/PNG), logs
paper/                    conference paper: main.tex, sections/, refs.bib, generated tables/ and figures/
paper_journal/            journal manuscript and Supporting Information (ASMBI, QRD 2027), cover letter,
                          figures as PDF and 600 dpi TIFF
```

## License

Code: MIT. Data remain under the terms of their providers.
