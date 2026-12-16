# Which claimed contributions survive the literature check

This note checks the four contributions claimed in Plan §2.3 against the literature we searched and verified (`notes/literature_verification.md`; every source was checked against its Crossref or OpenAlex record, and none is unverified). The search covered:

- web and Crossref searches, December 2026;
- the global financial cycle;
- reserves as self-insurance;
- foreign-exchange intervention;
- quantile regression and quantile connectedness;
- Indian applications.

**Caveat.** A literature search cannot prove that something is new. It can only fail to find prior work. Every wording below is therefore phrased as "to our knowledge".

| # | Claim in Plan §2.3 | Verdict | Why | Wording used in the paper |
|---|---|---|---|---|
| 1 | Tail-specific evidence on how global shocks reach the INR, G-secs and Nifty, 2010–2026, including 2026 | **Survives, but downgraded** | Quantile-based spillover studies of Indian markets exist, e.g. Aggarwal (2026), who apply quantile connectedness to sectoral equities, gold, crude and the rupee. Event-type evidence on 2013 exists for EM in general (Eichengreen & Gupta 2015; Aizenman et al. 2014; Ahmed et al. 2017). What is new here is narrower: global-to-India direction, explicit timing rules (no look-ahead), coverage of 2026, and pre-registered tests. **G-secs are dropped** because no daily India 10Y series was available (DECISIONS D3). | "tail-specific evidence on global-shock transmission to the rupee and Indian equities over 2010–2026, including the 2026 episode, with explicit timing rules" |
| 2 | Reserve-buffer × shock interaction at the quantile level | **Survives as a combination, not as a method** | Reserves and crisis outcomes are studied in averages and cross-country samples (Gourinchas & Obstfeld 2012; Dominguez et al. 2012; Bussière et al. 2015). The effect of intervention given foreign shocks is studied by Blanchard et al. (2015), Fratzscher et al. (2019) and Bucacos (2026). We found no study that interacts a lagged, publication-dated Indian buffer with global shocks at tail quantiles. The result is null. | "we test whether reserve buffers change tail sensitivity rather than average sensitivity … the data do not support a protective association" |
| 3 | Gross versus net-of-forward reserves | **Survives as an applied contribution only** | We found no paper that builds a buffer net of the RBI's forward book from IRFCL item II.2 and tests it against headline reserves. However, the test has **low power**: corr(zB1, zB4) is high, and P3 is null. The claim must not say the net measure "is better". | "using a buffer net of the RBI's forward book taken from the official IMF reserves template … the net measure does no better than the headline one" |
| 4 | Time-varying view via rolling quantile connectedness across episodes | **Downgraded to descriptive** | The method is standard (Ando et al. 2022; Chatziantoniou et al. 2021). Urjasz (2026) shows that uncentred residuals inflate tail spillover levels, and our levels do move with that choice (TCI(0.95) is 72% uncentred and 18% centred). Episode differences are small and change with the specification: 2026 vanishes with a VAR(2). | "we document how the level and composition of tail connectedness … differ across five pre-defined stress episodes"; specification sensitivity is reported in Table 9 |

## Claims to avoid

- "First paper to …", or any claim to a new method.
- "Reserves protect / do not protect India." The design is not causal (LIMITATIONS 1–2).
- "The forward book weakens reserves." P3 is null.
- "Oil drove the 2026 episode." Brent's share of GITSI rose from 13.2% to 15.4%, but that shift was not formally tested.
- Any statement about G-sec yields. They are not in the data.

## A contribution that survives from the null results

The paper's most defensible message is **an honest, pre-registered null**. With published buffer measures and daily data, the tail-dampening association that the 2026 debate takes for granted cannot be detected. In addition, the one interaction that does look protective (dollar × buffer) also appears with *future* buffers, so it is not evidence of protection. The plan's risk register (R8) anticipated this framing.
