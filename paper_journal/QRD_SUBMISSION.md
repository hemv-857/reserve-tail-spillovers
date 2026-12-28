# QRD 2027 paper submission: answers for each form field

Conference on Quant, Risk & Data (QRD 2027), IIT Bombay, 5-6 March 2027. Form: https://qrdconference.com/paper-submit.php.
**Deadline: 31 December 2026** (extended). Decisions by 20 January 2027; revised papers due 31 January 2027.
Checked against the live form on 28 December 2026.

**File to upload (one PDF, max 20 MB):** `QRD_submission/Varshney_Sharma_2026_QRD_Manuscript.pdf`, the manuscript followed by
its Supporting Information.

## Author and presenter details

| Field | Answer |
|---|---|
| Corresponding author's full name | Hemang Varshney |
| Corresponding author's email | **To decide:** the form asks for an institutional address; the manuscript shows htv0825@gmail.com. Name and email must match the author list |
| Institution | University of Delhi |
| Department / Centre / School | **To fill in** |
| City and country | Delhi, India |
| Registration category | **To choose** |
| ORCID iD | 0009-0008-1620-4055 |
| Author type | I have coauthors |
| Authors, in order | 1. Hemang Varshney, University of Delhi, India. 2. Nishant Sharma, University of Delhi, India (nishantsharmadks@gmail.com; ORCID 0009-0007-0765-4049) |
| Presenting author and email | **To choose** (institutional address requested; the talk must be given in person) |

## Paper and research details

**Paper title:** Spurious tail spillovers in quantile connectedness: a closed form, simulation evidence and global shocks to Indian markets

**Primary theme:** Financial Econometrics, Statistical Learning and Time Series Analysis

**Secondary theme:** Risk Modelling, Financial Stability and Emerging Market Dynamics

**Keywords:** quantile vector autoregression; spillover index; tail risk; variance decomposition; emerging markets

**Research approach:** Mixed / other

**Research abstract (247 words; limit 300):**

Quantile connectedness is widely used to ask whether shocks spread across markets differently on bad days. It applies a variance decomposition to a quantile vector autoregression, often fed the uncentred second-moment matrix of the quantile residuals. Away from the median these residuals do not average zero, so the matrix carries a rank-one term of residual means, which the decomposition reads as a shock common to every variable. We give its effect in closed form: six unconnected variables with Gaussian shocks show total connectedness of 72.7% at the 5% and 95% quantiles and zero at the median, exactly at every horizon when dynamics run through own lags only. Simulations show that the uncentred index barely responds to true dependence; that centring restores the response but leaves an upward bias in short windows, which a block-bootstrap correction roughly halves for the centred index; and that only an index built on quantile-hit correlations detects dependence confined to one tail. Re-estimating a published study of interest-rate swaps, centring removes its tail U-shape and changes the leading transmitter in about half the rolling windows. For global spillovers to Indian markets over 2010–2026, the residual means account on average for 94% of the uncentred tail index. After centring, tail spillovers rose during the 2026 West Asia oil shock in every specification, and less consistently during the 2013 taper tantrum and, on the hit-based index, the COVID-19 shock. Researchers should centre the residuals, or at least report the offset-only benchmark, before interpreting tail connectedness.

**Research question / objective:** Does the usual uncentred residual covariance in quantile connectedness create spurious
tail spillovers, how large are they, and do conclusions about global-to-India tail spillovers change once they are removed?

## Data and code availability

**Data availability:** Publicly available

**Dataset sources / periods / licenses:** FRED (VIXCLS, DGS10, DTWEXBGS, DCOILBRENTEU, DEXINUS) and Yahoo Finance (^NSEI,
^INDIAVIX), daily, January 2010 to 9 December 2026; IMF IRFCL, monthly, from October 2007; the cgs2021 swap-rate dataset of
the R package ConnectednessApproach 1.0.4 (CRAN), daily, 2005-2020. The Cboe VIX, Nifty 50, India VIX and swap-rate series are subject
to their providers' terms and are not redistributed; the code downloads them. The other series are public official statistics.

**Data URL / access note:** https://doi.org/10.5281/zenodo.25711619 (sources, retrieval times and SHA-256 hashes in data/MANIFEST.csv)

**Did you use or develop computational code?** Yes

**GitHub repository URL:** https://github.com/hemv-857/reserve-tail-spillovers

**Replication instructions / commit information:** Release v1.0.4. Python 3.12. `pip install -r requirements.txt`;
`python run_all.py` (full pipeline, about 75 minutes on 12 cores); then `python -m src.paper_numbers_journal` for the paper's numbers and
tables (`make journal` also builds the PDFs). The random seed is fixed in config/config.yaml.

## Research declarations

**Publication status:** Preprint / working paper (the manuscript PDF is in the public Zenodo archive)

**Related publication / preprint and overlap disclosure:** The manuscript PDF is included in the authors' public replication
archive (https://doi.org/10.5281/zenodo.25711619). The same archive contains a companion working paper by the same authors, "Do Bigger
Reserves Shield India in the Tails?", which uses the same data and reports the pre-registered episode test on the uncentred index and
the test on the centred index. Neither paper has been published in a journal or proceedings.

**Ethics and data permissions:** Approval is not required for this work

**Generative AI disclosure:** Used for both presentation assistance and research. The full statement is in the Acknowledgements:

We used Claude (Anthropic), a generative AI assistant, throughout this project. It helped us search for and
check the related literature, pull the relevant findings and details out of those papers, and identify and
locate the public data sources the study needed (FRED, IMF IRFCL and IMTS, World Bank QEDS, NSE index data).
It also wrote and ran most of the analysis code under our direction, derived and checked the closed-form
results with unit tests, and drafted and edited the manuscript text. We chose the research question and the
methods, reviewed every result, checked each reference against its source, and take full responsibility for
the content. All numbers in the paper are produced by the code in the repository, so every result can be
reproduced.

**Interest in journal publication:** Yes. **To decide:** if the paper is sent to ASMBI first, tell the organisers, because it
cannot be under consideration at two journals at once.

**Confirmations:** all coauthors approve; the work is original and accurately reported; consent to use of the information; publicity
consent; at least one author will register, pay the fee and present in person. These are for the authors to confirm.

Dhruv Sachdeva (ORCID 0009-0008-8304-5285) is acknowledged as a contributor, not an author.
