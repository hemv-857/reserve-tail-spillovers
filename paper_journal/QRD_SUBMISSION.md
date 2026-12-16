# QRD 2027 paper submission: form contents

Form: https://qrdconference.com/paper-submit.php. Deadline 20 December 2026.

**Title:** Spurious tail spillovers in quantile connectedness: a closed form, simulation evidence and global shocks to Indian markets

**Manuscript:** `paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers.pdf` (16 pages). Supporting Information: `paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement.pdf`
(if the form takes only one PDF, merge the two files).

**Abstract (245 words; limit 300):**

Quantile connectedness is now a standard tool for asking whether shocks spread across markets differently on bad days than on ordinary ones. It applies a variance decomposition to a quantile vector autoregression, and the decomposition needs a covariance matrix for the quantile residuals. Many applications use the uncentred second-moment matrix. This choice manufactures spillovers. Away from the median, quantile residuals do not average zero, so the uncentred matrix carries an extra rank-one term made of the residual means, and that term behaves like a factor common to every variable. We work out its effect in closed form. In a six-variable system of unconnected variables with Gaussian shocks, total connectedness at the 5% or 95% quantile comes out at 72.7%, identical in both tails and zero at the median. When variables are equicorrelated, the index is squeezed into a narrow band whatever their true dependence. Simulations show the uncentred index hardly moves as true dependence rises, whereas an index built from centred residuals follows it, although with an upward bias in short rolling windows. We then revisit global spillovers to the Indian rupee and equity market over 2010–2026. The residual means alone account for about 94% of the uncentred tail index. After centring, the 2026 West Asia oil shock is the only stress episode in which tail spillovers from global markets rise under every specification we try. Researchers using quantile connectedness should centre the residuals, or at least report the offset-only benchmark, before interpreting tail levels.

**Keywords (3-6):** quantile vector autoregression; spillover index; tail risk; variance decomposition; emerging markets

**Primary theme:** Financial Econometrics, Statistical Learning, and Time Series Analysis
**Secondary theme:** Risk Modelling, Financial Stability, and Emerging Market Dynamics
**Research approach:** Mixed (methodological and empirical)
**Publication status:** Unpublished
**Journal interest (ASMBI):** Yes

**Research question:** Does the usual uncentred residual covariance in quantile connectedness create spurious tail
spillovers, how large are they, and do conclusions about global-to-India tail spillovers change once they are
removed?

**Code:** https://github.com/hemv-857/reserve-tail-spillovers (make public before submitting)
**Data availability:** Public sources: FRED (VIXCLS, DGS10, DTWEXBGS, DCOILBRENTEU, DEXINUS), Yahoo Finance
(^NSEI, ^INDIAVIX), IMF IRFCL and IMTS APIs, World Bank QEDS. Retrieval dates and SHA-256 hashes in
`data/MANIFEST.csv`. Licences: public-domain or free-to-use statistical data; Yahoo Finance data subject to
Yahoo's terms (not redistributed; the code downloads it).
**Replication:** `pip install -r requirements.txt`; `python run_all.py` (full pipeline), then `make journal`
(or the three commands in DECISIONS.md D26). Fixed seed in `config/config.yaml`.

**Generative-AI disclosure:**

We used Claude (Anthropic), a generative AI assistant, throughout this project. It helped us search for and
check the related literature, pull the relevant findings and details out of those papers, and identify and
locate the public data sources the study needed (FRED, IMF IRFCL and IMTS, World Bank QEDS, NSE index data).
It also wrote and ran most of the analysis code under our direction, derived and checked the closed-form
results with unit tests, and drafted and edited the manuscript text. We chose the research question and the
methods, reviewed every result, checked each reference against its source, and take full responsibility for
the content. All numbers in the paper are produced by the code in the repository, so every result can be
reproduced.

**Funding:** None (no specific grant).

**Authors:** Hemang Varshney and Nishant Sharma (enter both on the form; choose the presenting author).

**Still to fill in before submitting:** both authors' affiliations, emails and ORCIDs, the corresponding author, and the Zenodo DOI
(title page, data availability statement and reference 16 of `main.tex`).

## Data release plan (for the data availability statement)

1. Public GitHub repository with the code, `config/`, `tests/`, `data/MANIFEST.csv`, `results/` (derived
   indices and tables), `paper_journal/` sources and a licence (code MIT; derived results CC BY 4.0).
2. Do not commit third-party files whose terms restrict redistribution: `data/raw/auto/vix.csv` (Cboe via FRED),
   `nifty.csv`, `india_vix.csv`, `inr_yahoo.csv` (Yahoo Finance / NSE), nor `data/processed/` and
   `data/interim/`, which contain those levels. `python run_all.py` re-downloads and rebuilds them.
   Freely reusable raw files (Fed and EIA series on FRED, IMF, World Bank) may be committed.
3. Tag a release (e.g. `v1.0-submission`) and archive it in Zenodo through its GitHub integration to get a DOI.
4. Put the GitHub URL and DOI into `main.tex` (title page, data availability statement) and `refs.bib`
   (`replication2026`), rebuild with `make journal`.
5. Check: clone the release into an empty folder, run the pipeline, and confirm the hashes in the
   MANIFEST and the numbers in `paper_journal/tables/macros.tex` (vendors can revise history, so a hash
   mismatch on a re-download is expected to be rare but possible; note it in the README).
