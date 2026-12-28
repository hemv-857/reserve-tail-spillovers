# QRD 2027 paper submission: form contents

Form: https://qrdconference.com/paper-submit.php. Deadline 20 December 2026.

**Title:** Spurious tail spillovers in quantile connectedness: a closed form, simulation evidence and global shocks to Indian markets

**Manuscript:** `paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers.pdf` (24 pages). Supporting Information: `paper_journal/Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement.pdf`
(if the form takes only one PDF, merge the two files).

**Abstract (limit 300 words; see main.tex for the current text):**

Quantile connectedness is widely used to ask whether shocks spread across markets differently on bad days. It applies a variance decomposition to a quantile vector autoregression, often fed the uncentred second-moment matrix of the quantile residuals. Away from the median these residuals do not average zero, so the matrix carries a rank-one term of residual means, which the decomposition reads as a shock common to every variable. We give its effect in closed form: six unconnected variables with Gaussian shocks show total connectedness of 72.7% at the 5% and 95% quantiles and zero at the median, exactly at every horizon when dynamics run through own lags only. Simulations show that the uncentred index barely responds to true dependence; that centring restores the response but leaves an upward bias in short windows, which a block-bootstrap correction roughly halves for the centred index; and that only an index built on quantile-hit correlations detects dependence confined to one tail. Re-estimating a published study of interest-rate swaps, centring removes its tail U-shape and changes the leading transmitter in about half the rolling windows. For global spillovers to Indian markets over 2010–2026, the residual means account on average for 94% of the uncentred tail index. After centring, tail spillovers rose during the 2026 West Asia oil shock in every specification, and less consistently during the 2013 taper tantrum and, on the hit-based index, the COVID-19 shock. Researchers should centre the residuals, or at least report the offset-only benchmark, before interpreting tail connectedness.

**Keywords (3-6):** quantile vector autoregression; spillover index; tail risk; variance decomposition; emerging markets

**Primary theme:** Financial Econometrics, Statistical Learning, and Time Series Analysis
**Secondary theme:** Risk Modelling, Financial Stability, and Emerging Market Dynamics
**Research approach:** Mixed (methodological and empirical)
**Publication status:** Unpublished
**Journal interest (ASMBI):** Yes

**Research question:** Does the usual uncentred residual covariance in quantile connectedness create spurious tail
spillovers, how large are they, and do conclusions about global-to-India tail spillovers change once they are
removed?

**Code:** https://github.com/hemv-857/reserve-tail-spillovers (archived: https://doi.org/10.5281/zenodo.25711619)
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

**Authors:** Hemang Varshney (corresponding; University of Delhi; htv0825@gmail.com; ORCID 0009-0008-1620-4055) and
Nishant Sharma (University of Delhi; nishantsharmadks@gmail.com; ORCID 0009-0007-0765-4049). Enter both on the form and
choose the presenting author. Dhruv Sachdeva (ORCID 0009-0008-8304-5285) is acknowledged as a contributor, not an author.

**Zenodo DOI (all versions):** https://doi.org/10.5281/zenodo.25711619

**Still to fill in before submitting:** the corresponding author's postal address and telephone. Enter them on the
submission form; they are deliberately not in the public PDF.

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
