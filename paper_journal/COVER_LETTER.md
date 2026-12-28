# Cover letter (ASMBI submission)

28 December 2026

Dear Editors,

We submit the manuscript "Spurious tail spillovers in quantile connectedness: a closed form, simulation evidence and
global shocks to Indian markets" for consideration as a research article in *Applied Stochastic Models in Business
and Industry*.

Quantile connectedness is widely used in finance and risk management to ask whether shocks spread differently on
bad days. Its standard implementation, the quantile VAR routine of the R package ConnectednessApproach, feeds the
variance decomposition the uncentred second-moment matrix of the quantile residuals. Away from the median that
matrix contains a rank-one term built from the residual means, and the decomposition reads it as a common shock.
The manuscript:

- gives the size of the effect in closed form: six unconnected variables show a total connectedness of 72.7% at
  the 5% and 95% quantiles, and the result holds exactly at every horizon when each variable depends only on its
  own lags;
- shows by simulation that the uncentred index hardly responds to true dependence. It also proposes a
  moving-block bootstrap correction for the small-sample bias that remains after centring, and shows that only a
  hit-correlation matrix detects dependence confined to one tail;
- re-estimates a published study of interest-rate swaps (Chatziantoniou, Gabauer and Stenfors, 2021), whose tail
  U-shape disappears once the residuals are centred;
- revisits global spillovers to Indian markets over 2010–2026, where, once the residuals are centred, tail
  spillovers rose during the 2026 oil shock in every specification tried; the 2013 taper tantrum shows a rise in
  most specifications and the COVID-19 shock on a hit-based index, and the paper reports all episodes rather
  than a single one.

**Relation to recent work.** Urjasz (2026, SSRN working paper) identified the same rank-one term
and showed that centring removes the tail U-shape on the datasets distributed with the package. Our paper is
complementary: it gives closed forms and bounds, an offset-only benchmark, a bias correction and intervals for
the centred index, simulation evidence on tail-only dependence, and two applications in which the correction
changes the conclusions. We cite and discuss Urjasz (2026) and Bonaccolto, Caporin and Shahzad (2026) in the
introduction.

**Fit with the journal.** The paper concerns a stochastic model in wide applied use in finance and industry: risk
monitoring, stress testing and portfolio construction based on spillover networks. It gives practitioners a
simple correction, a diagnostic benchmark and a single-file implementation.

**Statements.**
- The manuscript is original. It has not been published and is not under consideration elsewhere.
- An earlier version is to be presented at the Quantitative Research and Data Conference (QRD 2027, IIT Bombay),
  which publishes no proceedings. The manuscript PDF is also included in the public
  replication archive cited below.
- All data are public. Code, derived results and instructions are in the replication package (GitHub; archived on
  Zenodo, https://doi.org/10.5281/zenodo.25711619). The data availability statement is in the manuscript.
- The research received no specific funding, and the authors declare no conflict of interest.
- Use of generative AI is disclosed in [the submission form / the acknowledgements], as the journal requires.

Corresponding author: Hemang Varshney, University of Delhi, Delhi, India (htv0825@gmail.com).

Yours sincerely,

Hemang Varshney and Nishant Sharma

---

## Possible reviewers (check before submitting)

These names come from the literature the paper builds on. Before listing anyone, confirm each person's current
affiliation and institutional email on their university page, and check there is no conflict of interest:
co-authorship, the same institution, or a close working relationship in the last few years. No emails are filled
in here on purpose.

| Name | Affiliation (to verify) | Why relevant |
|---|---|---|
| Matthew Greenwood-Nimmo | University of Melbourne | Co-developer of quantile connectedness (Ando, Greenwood-Nimmo and Shin, 2022) |
| Tomohiro Ando | University of Melbourne | Same; quantile VAR methodology |
| Kamil Yilmaz | Koç University | Co-developer of the connectedness framework (Diebold and Yilmaz) |
| Roberto Casarin or another time-series econometrician | [choose] | Quantile and tail-dependence econometrics |

Notes:
- David Gabauer (ConnectednessApproach; co-author of the re-analysed study) and Massimiliano Caporin (Bonaccolto
  et al., 2026) are directly involved in work the paper discusses. Listing them as suggested reviewers could look
  like a conflict either way, so leave the choice to the editor.
- Szczepan Urjasz (Urjasz, 2026) works on the same problem. Leave him off the suggested list unless the journal
  asks for closely related experts.
