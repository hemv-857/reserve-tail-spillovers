# Plan: turning the QRD 2027 paper into an ASMBI submission

**Target:** *Applied Stochastic Models in Business and Industry* (Wiley), as named in Plan.md.
**Written:** 16 December 2026. **Status:** option A1 (centring) chosen on 16 Dec 2026 and in progress; see DECISIONS D25.

## 1. What the journal requires (author guidelines, pasted by the author on 16 Dec 2026)

- **Scope:** interface between stochastic modelling, data analysis and applications in business, finance,
  insurance, management and production; "new results which solve real-life problems" and "new methods for
  solving such problems". Two independent referees.
- **Originality:** must not have been published elsewhere. **Preprints are allowed** (can be posted at any
  time). **Open question:** does QRD 2027 publish full papers in proceedings? If so, the journal version must
  be substantially different (the centring result below helps) or the conference version should be an
  extended abstract only. Ask the QRD organisers before 20 Dec.
- **Free Format first submission:** any consistent reference style; editable source; figures and tables with
  legends. LaTeX users: Wiley New Journal Design (NJD) template recommended.
- **Title page:** full title; short title <= 70 characters; all authors, affiliations, emails; corresponding
  author's full address; sponsors and grant numbers. **ORCID** required for the submitting author.
- **Statements:** data availability (with repository link), funding, conflict of interest; others
  (ethics, consent, trials) are not applicable here.
- **Abstract:** <= 250 words, no citations, readable by a multidisciplinary audience: context, background,
  main result, implications, broader perspective. **Keywords:** at most 5 (current paper has 6).
- **References (final version):** numbered in order of appearance, superscript Arabic numerals (AMA style).
  Current paper uses author-year (natbib); switch at revision, or now via the NJD template.
- **Tables:** on separate pages after the reference list (non-LaTeX rule; also safe for LaTeX).
  **Figures:** separate files, TIFF or EPS, graphs 600-800 dpi, legend/key inside the artwork, no tints
  (the grey episode shading counts as a tint: replace with hatching or outline bars for print).
- **Supporting Information:** separate file(s), numbered Appendix S1 / Fig. S1 / Table S1, self-contained
  reference list, listed before the references with the standard opening sentence.
- **Data policy:** data and scripts in a public repository (GitHub plus a DOI, e.g. Zenodo), cited in the
  reference list as data citations. Manual RBI/CCIL/FBIL files that cannot be redistributed: give
  instructions to obtain them.
- **Article types:** Research Article (ours); also Practitioner's Corner.
- No page charges; open access optional (APC).

## 2. Gap analysis: current paper vs. journal

| Area | Current paper | What ASMBI reviewers will expect | Gap |
|---|---|---|---|
| Contribution | Applied, mostly null pre-registered tests; methods are standard | "Innovative stochastic modelling" or a clear methodological result | **Large** |
| Model statement | Quantile regression and QVAR described in words and two equations | Formal model: conditional quantile process, QVAR, GFEVD, assumptions | Medium |
| Inference | Moving-block bootstrap, Holm; no evidence it works here | Simulation evidence on size/power of the tests used | Medium |
| Data | No daily G-sec yield; INR at NY noon, not FBIL; monthly forward book | Complete, well-timed data; bond channel | Medium |
| Power | Nulls are wide (Brent interval ~9x the slope) | Either more power or a result that does not depend on it | Medium |
| Format | 25-page article class, conference framing ("pre-registered for QRD") | Journal framing, Wiley style, required statements | Small |
| Reproducibility | Full pipeline, MANIFEST, seeds | Public data/code archive with DOI | Small |

## 3. Proposed changes, in priority order

### A. Give the paper a methodological core (needed for this journal)
Pick **one** main angle; A1 is the best fit with work already done.

- **A1. Tail connectedness with and without centring.** The paper already finds that uncentred quantile
  residuals inflate tail connectedness to ~58% at both tails vs ~11% when centred. Turn this into a
  section: derive why the uncentred covariance adds a common offset at tau != 0.5, show it in a
  simulation (known DGP with and without tail dependence), and show which episode conclusions survive
  only the corrected index. Cite and position against Urjasz (2026) and Ando et al. (2022).
- **A2. Size and power of quantile interaction tests under dependence.** Monte Carlo: simulate a DGP
  calibrated to the INR data, with a known buffer x shock interaction at tau = 0.95, and report size and
  power of the moving-block bootstrap test across block lengths and sample sizes. This turns the
  "what the nulls rule out" section into a general result.
- **A3. Real-time, publication-lagged buffers.** Formalise the information set (buffer known only after
  its release lag) and show by simulation how look-ahead buffers bias the interaction coefficient.

### B. Strengthen the empirical side
1. **Daily 10Y G-sec yield** (CCIL/FBIL/RBI DBIE, manual download): restores the bond outcome and the
   7-variable system from the original design.
2. **FBIL reference rate** for INR (manual download): removes the New York noon timing problem and the
   rupee-in-the-dollar-index issue for the main results.
3. **Peer-EM panel** (Plan 5.6, Canay two-step): more power for the buffer question and a comparison of
   India with other reserve holders. Currently cut (DECISIONS D12).
4. **Weekly RBI reserves and the monthly forward book from the RBI Bulletin** (manual): a sharper B4,
   instead of the IMF template's within-one-year part only.

### C. Reframe and rewrite
- Retitle and rewrite the introduction around the methodological result, with the India 2026 episode as
  the application. Keep the honest-null reporting; drop the conference-specific "pre-registered for
  QRD" framing but keep the pre-registration as a credibility point.
- Add a formal "Model and assumptions" section (quantile process, QVAR, GFEVD, identification of
  the interaction as an association only).
- Move post-hoc review checks (Tables 8-10, 12) to an online supplement; target ~25-30 pages in the main
  text unless the guidelines say otherwise.
- Update the literature search to December 2026 and verify every reference (Plan 8.4).

### D. Compliance and packaging
- Data and code archive with a DOI (for example Zenodo); data availability statement pointing to it,
  noting which inputs are manual downloads that cannot be redistributed.
- Statements: data availability, funding, conflict of interest; ORCID for the submitting author.
- Abstract rewritten to <= 250 words without citations; at most 5 keywords; short title <= 70 characters.
- Figures exported as separate TIFF/EPS at 600-800 dpi without grey tints; tables after the references;
  supplement as Appendix S1 / Table S1 / Fig. S1.
- Real author name and affiliation (still a placeholder).
- Cover letter: the problem, the methodological result, why it fits ASMBI's scope.
- Check the conference/proceedings overlap rule before QRD 2027 publishes anything.

## 4. Suggested sequence

| Step | Work | Depends on |
|---|---|---|
| 1 | Submit current version to QRD 2027 by 19-20 Dec (already done in substance) | - |
| 2 | Read ASMBI guidelines and the prior-publication rule; choose A1, A2 or A3 | User |
| 3 | Manual data: G-sec yield, FBIL rate, RBI weekly reserves, forward book | User downloads |
| 4 | Methodology section + simulation study | Step 2 |
| 5 | Re-estimate with new data; peer panel | Step 3 |
| 6 | Rewrite paper, supplement, statements, archive | Steps 4-5 |
| 7 | Internal review, then submit | Step 6 |

## 5. Risks
- A mostly null applied paper is unlikely to pass a "very selective" stochastic-modelling journal
  without section A. If A is not done, a finance/EM journal is a better target.
- Conference proceedings may count as prior publication; check before QRD publishes.
- Manual Indian data (CCIL/FBIL/RBI) may not be redistributable; the archive must say how to obtain it.
