# Step 0: the LM-CC paper's own outputs, re-analysed

Data: the authors' released task scores and CodeLlama-7B block trees (github.com/xchen121/lm-cc @ c38a26a). LM-CC recomputed with their code (alpha 0.8, tau 0.67). Score = pass@1 of their task model.

## program repair (xCodeEval)

- Rows 271, programs 271. Mean score 0.24; programs with score 1.0: 19%.
- **A. Authors' procedure** (searched bins, partial on lines): r = -0.66 (p=0.039), bin size 24, 11 groups; zero-order -0.93 (p<.001).
- **B. One fixed binning** (10 equal bins, partial on lines): r = -0.37 (p=0.331).
- **E. Shuffled LM-CC** through procedure A: a 'significant' result in 8% of 500 shuffles (median reported r -0.77).
- **D. Regression per program:** score ~ log(lines) + LM-CC: LM-CC coefficient +0.038 per SD (p = 0.503); R² 0.044 → 0.048. With log(tokens) instead: +0.034 (p = 0.513).

**C/F. Per program (no bins), Spearman with the score:**

| Metric | plain | partial on lines | partial on tokens | authors' procedure |
|---|---|---|---|---|
| lmcc | -0.25 (p<.001) | -0.08 (p=0.213) | -0.09 (p=0.159) | -0.66 (p=0.039) |
| loc | -0.26 (p<.001) | – | -0.02 (p=0.688) | -0.92 (p<.001) |
| tokens | -0.27 (p<.001) | -0.09 (p=0.152) | – | -0.68 (p=0.045) |
| ent_total | -0.29 (p<.001) | -0.16 (p=0.010) | -0.14 (p=0.018) | -0.83 (p=0.005) |
| ent_mean | +0.08 (p=0.213) | -0.08 (p=0.188) | -0.13 (p=0.031) | – |
| cyclomatic | -0.17 (p=0.005) | -0.01 (p=0.919) | -0.00 (p=0.949) | -0.69 (p=0.040) |

## code translation (xCodeEval)

- Rows 535, programs 535. Mean score 0.46; programs with score 1.0: 41%.
- **A. Authors' procedure** (searched bins, partial on lines): r = – (none qualifies); zero-order -0.98 (p<.001).
- **B. One fixed binning** (10 equal bins, partial on lines): r = -0.06 (p=0.886).
- **E. Shuffled LM-CC** through procedure A: a 'significant' result in 12% of 500 shuffles (median reported r -0.78).
- **D. Regression per program:** score ~ log(lines) + LM-CC: LM-CC coefficient -0.096 per SD (p = 0.003); R² 0.021 → 0.035. With log(tokens) instead: -0.078 (p = 0.007).

**C/F. Per program (no bins), Spearman with the score:**

| Metric | plain | partial on lines | partial on tokens | authors' procedure |
|---|---|---|---|---|
| lmcc | -0.16 (p<.001) | -0.05 (p=0.243) | -0.02 (p=0.576) | – |
| loc | -0.15 (p<.001) | – | +0.01 (p=0.860) | -0.83 (p=0.005) |
| tokens | -0.17 (p<.001) | -0.06 (p=0.145) | – | – |
| ent_total | -0.23 (p<.001) | -0.21 (p<.001) | -0.21 (p<.001) | – |
| ent_mean | +0.01 (p=0.887) | -0.14 (p<.001) | -0.19 (p<.001) | – |
| cyclomatic | -0.09 (p=0.032) | +0.06 (p=0.154) | +0.08 (p=0.072) | -0.74 (p=0.035) |

## execution reasoning (HumanEval)

- Rows 486, programs 162 (324 duplicate rows; copies have identical code: True). Mean score 0.94; programs with score 1.0: 77%.
- **A. Authors' procedure** (searched bins, partial on lines): r = – (none qualifies); zero-order -0.92 (p<.001).
- **B. One fixed binning** (10 equal bins, partial on lines): r = +0.23 (p=0.545).
- **E. Shuffled LM-CC** through procedure A: a 'significant' result in 9% of 500 shuffles (median reported r -0.79).
- **D. Regression per program:** score ~ log(lines) + LM-CC: LM-CC coefficient -0.006 per SD (p = 0.691); R² 0.031 → 0.031. With log(tokens) instead: +0.003 (p = 0.857).

**C/F. Per program (no bins), Spearman with the score:**

| Metric | plain | partial on lines | partial on tokens | authors' procedure |
|---|---|---|---|---|
| lmcc | -0.34 (p<.001) | -0.05 (p=0.565) | +0.00 (p=0.953) | – |
| loc | -0.34 (p<.001) | – | +0.01 (p=0.876) | -0.78 (p=0.013) |
| tokens | -0.38 (p<.001) | -0.18 (p=0.024) | – | – |
| ent_total | -0.36 (p<.001) | -0.16 (p=0.038) | -0.07 (p=0.395) | -0.70 (p=0.023) |
| ent_mean | +0.26 (p<.001) | -0.02 (p=0.829) | -0.09 (p=0.235) | – |
| cyclomatic | -0.22 (p=0.005) | +0.07 (p=0.348) | +0.17 (p=0.030) | – |

## Reading guide

- Negative r = higher metric, lower score (harder). 'partial' removes the part explained by length.
- The authors' procedure only reports a correlation when it is negative and p < 0.05, after trying many bin sizes; E shows how often that happens when LM-CC carries no information at all.
- Per-program numbers (C, D) use every program as one data point, which is the usual way to test a metric.

## Check with the authors' own script (2026-12-19)

`scripts/correlations.sh` of the repository (commit c38a26a, its newest), run unchanged on its released DeepSeek-V3 outputs in a clean venv
(numpy, scipy, pandas, pingouin, complexipy, radon, black). LM-CC, partial on lines (their Table 1 setting):

| Task | Paper, Table 2 (CodeLlama-7b entropy, DeepSeek-V3 outputs) | Their script on their outputs | This re-implementation |
|---|---|---|---|
| Program repair | −0.93 | −0.63 (p = 0.04) | −0.66 (p = 0.04) |
| Code translation | −0.97 | None (nothing qualifies) | – |
| Execution reasoning | −0.92 | None (nothing qualifies) | – |

The two implementations agree (the small difference is the sort order of ties). The released outputs do not reproduce the paper's headline numbers.
Paper numbers checked against arXiv 2602.07882v2 (27 May 2026), Table 2 and Sections 1, 2.1, 4.1, 4.2 read verbatim:
- Table 2's LM-CC row for CodeLlama-7b is PR −0.93, CT −0.97, ER −0.92 (CS −0.90), partial Spearman on code length, DeepSeek-V3
  outputs, "–" meaning p ≥ 0.05. The Introduction says "−0.92 to −0.97"; Section 4.1 says "−0.80 to −0.97" (all four
  entropy models). Appendix C (bin search over 9-11 groups, keeping the largest significant value) was seen only in summary.
- The paper's rewriting experiment (Section 4.2, Table 3) reports pass@1 13.4% → 16.2% (repair), 42.2% → 46.5% (translation),
  94.1% → 95.0% (execution reasoning): absolute gains of 2.8, 4.3 and 0.9 points, on small subsets of programs where the
  rewrite lowered LM-CC, with no test or p-value given.
- Inconsistencies in the paper itself: the text's "TotalCompLevel 14/16, TotalBranch 13/16" significant settings are the
  AvgCompLevel and AvgBranch columns of Table 2's row (the Total columns read 11/16 and 16/16).

## Summary of Step 0

1. The paper's procedure averages programs into about 10 bins and picks, among many bin sizes, the strongest negative significant correlation. With LM-CC shuffled (no information), it still reports a "significant" correlation 8–12% of the time, with a median r of about −0.78.
2. Per program (no bins), LM-CC correlates with the score only as much as code length does: −0.25 vs −0.26 (repair), −0.16 vs −0.15 (translation), −0.34 vs −0.34 (execution reasoning). After controlling for length it is −0.08, −0.05, −0.05, none significant.
3. In a regression with log(lines), LM-CC adds nothing for repair (p = 0.50) or execution reasoning (p = 0.69); for translation it adds a little (p = 0.003, R² 0.021 → 0.035).
4. Plain total token entropy of CodeLlama does as well as or better than LM-CC in every dataset, and stays significant after controlling for length (−0.16, −0.21, −0.16).
5. Execution reasoning counts each of 162 programs 3 times with identical code, and 77% of programs are solved every time (ceiling).
