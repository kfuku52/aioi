# Linux DTLX on 10,000 tips · X1-B finished in 42.59% less wall time

Shirokane · 26–27 December 2026 JST · Cutoff 27 December 01:16:47 JST

[Linux receipt](weekend-integrated-linux-20261227.json) · [Implementation status](../implementation_status.md) · [Installed checks](weekend-integrated-20261227.md) · [Five methods](../five_method_comparison.md)

**Both orders of the full X1-B GTR+R4 search finished normally with
J = -6647158.920293257 and raw RF 4 to truth.** From `47e77e3e`
(0.1.62-dev) to `415c5962` (0.1.65-dev), wall time fell from
3,226.54 to 1,865.15 s with the baseline first and from 2,921.71 to
1,665.78 s with the candidate first. Median paired savings were **42.59%
wall, 54.83% CPU and 0.51% peak RSS**. This measures the whole production
series on one simulated family. The comparable X1-A LG+R4 pairs were
[still in progress](#coverage-and-open-runs).

The joint SPR changes alone saved 10.82% wall on two normal X1-A pairs
before the protein correction. The [zero-rate experiment](#zero-rate-stress-test)
saved memory on both gapped starts but more than doubled CPU on the
long Skew prefix. It remains experimental.

## Comparisons and measures

A is `runtime/plain` and B is `runtime/probe` throughout. Each row shows
**A / B** regardless of launch order. Read the adjacent `records` by
`arm` and verify `order` against `first_commands` and the output indices.
In Joint and Overall the X1-A names ending in `-AB` actually start with B.
Parentheses mark the first pair of a repeated task. Only this warm-up
pair is excluded from timing. A one-pair task keeps both runs, including
when another task repeats it in reverse order. No outliers were removed.

| Trial | Receipt key | A at build time | B relative to A | CLI SHA-256 prefixes A / B |
| --- | --- | --- | --- | --- |
| Wide | `post/wide26x` | `b7f20c6e` 0.1.63-dev | [Wide LG path reuse](wide-lg-stream-reuse-20261226.md) | `78787a5fc3fd` / `bfc89f3fcc02` |
| Cold | `post/cold26b` | `b7f20c6e` 0.1.63-dev | Same standalone change on late gapped returns | `78787a5fc3fd` / `bfc89f3fcc02` |
| Gap | `tall/gap26` | `2b7fe481` 0.1.63-dev | [Gapped positive-transfer LG screening](gapped-transfer-lg-20261226.md) | `85960010629e` / `7fbce7178f6b` |
| Graft | `net/graft26` | `45cd6978` 0.1.65-dev | [Transfer graft reuse](transfer-graft-work-20261226.md) | `90f7af025916` / `313df795bfa0` |
| Joint | `net/total65` | `45cd6978` 0.1.65-dev | Graft then [layered LG panels](layered-lg-panels-20261226.md), [adopted](transfer-graft-work-adoption-20261226.md) in `87af3d32` | `90f7af025916` / `136da2f59af8` |
| Overall | `wrap/overall` | `9ca24a28` → `47e77e3e` 0.1.62-dev | All production changes through [stable protein transitions](protein-transition-speed-adoption-20261226.md) in `415c5962` 0.1.65-dev | `e0afa350f0c9` / `674f543d149e` |
| Guard | `zcheck/zero27` | `09b36360` 0.1.65-dev | [Zero-class guard](zero-class-guard-20261227.md) alone | `674f543d149e` / `b63ef2527bba` |

`base` records the measured snapshot. `dated_lineage` maps historical
labels to `current` at verification. The Linux audit verified identical
`src`, `include`, `tests`, `CMakeLists.txt` and trial patch directories
across relabeling. Joint already includes the Wide and Gap effects.
Guard A and Overall B have identical executable hashes. The earlier
[handoff](handoff-linux-20261225.md) and [endpoints](handoff-endpoints-20261226.md)
used historical 0.1.62-dev snapshots. Only the new paired runs supply
the timing comparisons here.

* Each simulation has 1,000 species and 10,000 genes. DNA uses GTR+R4
  with 1,536 sites / 1,536 patterns and AA uses LG+R4 with 768 / 768.
  X1-B DNA and X1-A AA are ungapped with starting RF 128 and 122.
  [Mosaic and Skew](complex-inputs-20261225.md) are gapped with starting
  RF 602 and 626 in either alphabet.
* **J** adds the sum of site log likelihoods, including pattern
  multiplicities, to the log of the **sum** over reconciliation histories.
  The prior contributes zero. Higher J is better within a case and model.
  **RF** is the raw unrooted Robinson–Foulds distance to simulated truth,
  the size of the symmetric difference of nontrivial splits. Lower is
  better. Signed changes are B minus A. All six inputs have truth.
  For empirical data a distance between outputs measures agreement only.
* GNU time measured wall through exit, CPU as user plus system seconds
  and process peak RSS in KiB. Each row reports arm medians. Each
  **Saved** column is 100 × (1 − median of within-pair B/A) for the
  preceding metric. Negative values mean more time or memory. Wall wins
  count strictly shorter B runs. For Gap on Mosaic DNA, for example,
  B has the lower median wall yet lost two of three pairs.
* Each allocation ran the arms sequentially on one shared host with eight
  scheduler-bound physical cores. **AMD** marks EPYC 9654. The other
  complete tasks used Intel Xeon 6966P-C. Host load varied. Keep paired
  effects separate across machines, baselines and budgets.

## Normal ML searches

All 16 processes in eight completed ML pairs stopped at
`free-rate-small-continuous-gain` (exit 0). Neither an internal wall
deadline nor a timed η handoff applied. The results also match the
earlier [endpoint trees, J, RF and work](handoff-endpoints-20261226.md#final-results).
A small final gain does not establish convergence.

| Case | Completed pairs | Rounds | Evaluations per run | Accepted moves | Final J | RF to truth | RF to start |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| X1-B DNA | Overall 2, Joint 2 | 17 | 2,415,356,086 | 13 | -6647158.920293257 | 4 | 132 |
| X1-A AA | Wide 2, Joint 2 | 22 | 2,816,357,933 | 18 | -4208431.180388484 | 16 | 138 |

| Trial and case | Order | Wall s A / B | Saved | CPU s A / B | Saved | Peak KiB A / B | Saved | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall · X1-B | AB | 3226.54 / 1865.15 | 42.19% | 11287.33 / 5073.60 | 55.05% | 12,046,352 / 11,962,392 | 0.70% | 1/1 |
| Overall · X1-B | BA | 2921.71 / 1665.78 | 42.99% | 11337.83 / 5146.36 | 54.61% | 12,047,504 / 12,009,176 | 0.32% | 1/1 |
| Joint · X1-B | AB | 1576.68 / 1564.88 | 0.75% | 5120.66 / 5121.32 | -0.01% | 11,965,416 / 11,938,560 | 0.22% | 1/1 |
| Joint · X1-B | BA | 1764.38 / 1737.55 | 1.52% | 5172.78 / 5165.95 | 0.13% | 12,001,096 / 11,926,200 | 0.62% | 1/1 |
| Joint · X1-A | AB | 4726.24 / 4230.93 | 10.48% | 17543.91 / 14722.26 | 16.08% | 7,506,736 / 7,666,644 | -2.13% | 1/1 |
| Joint · X1-A | BA | 5035.50 / 4473.99 | 11.15% | 18023.03 / 15206.83 | 15.63% | 7,512,776 / 7,670,324 | -2.10% | 1/1 |
| Wide · X1-A | AB | 5737.70 / 4800.82 | 16.33% | 18420.49 / 15534.44 | 15.67% | 7,489,800 / 7,621,920 | -1.76% | 1/1 |
| Wide · X1-A | BA | 5810.48 / 4778.74 | 17.76% | 18039.05 / 15158.95 | 15.97% | 7,473,400 / 7,690,600 | -2.91% | 1/1 |

On X1-B, Overall saved 1,361.39 and 1,255.93 wall seconds. Inclusive
`spr_midpoint_scoring` fell from 1,869.27 to 575.62 s in AB and from
1,676.78 to 495.05 s in BA. Branch optimization rose slightly in both.
Phase intervals can overlap. Joint alone saved 1.13% wall and 0.06% CPU
by paired median on this DNA case, with opposite signs for CPU.

On X1-A, Wide saved 17.04% wall and 15.82% CPU while peak RSS rose
2.34%. Joint saved 10.82% wall and 15.85% CPU while peak RSS rose
2.11%. These comparisons start from different builds and cannot be
added or used to infer the unfinished Overall result.

## Fixed X1 controls

Each run allowed one unrestricted SPR round with a fixed root and model.
The start controls fixed branches and η = 0. The final control reused
the fitted X1-A tree, D/T/L, LG categories and η = 0.5456547078172163
with branch optimization on. It accepted zero topology moves and made
264 branch updates. Every result here was a feasible partial (exit 6).

| Control | Trial | Evaluation cap → charged | Stop | J in both arms | RF |
| --- | --- | ---: | --- | ---: | ---: |
| X1-B prefix | Wide | 6,419,997 → 6,419,997 | Evaluations | -6990942.630230613 | 126 |
| X1-A prefix | Wide | 6,419,997 → 6,419,997 | Evaluations | -4368839.401830726 | 120 |
| X1-A round | Wide, Joint | 410,000,000 → 399,533,855 | Rounds | -4368839.401830726 | 120 |
| X1-A final | Wide, Joint | 500,000,000 → 400,413,889 | Rounds | -4208431.180386289 | 16 |

| Trial and case | Order | Wall s A / B | Saved | CPU s A / B | Saved | Peak KiB A / B | Saved | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide · X1-A final | AB | 601.94 / 392.98 | 34.71% | 1937.07 / 1222.68 | 36.88% | 7,137,076 / 7,307,960 | -2.39% | 1/1 |
| Wide · X1-A final | BA | 665.72 / 430.12 | 35.39% | 2033.90 / 1274.82 | 37.32% | 7,137,732 / 7,304,380 | -2.33% | 1/1 |
| Wide · X1-A round | BA | 434.21 / 408.29 | 5.97% | 1099.06 / 998.65 | 9.14% | 6,779,260 / 6,945,860 | -2.46% | 1/1 |
| Wide · X1-B prefix | (AB) BA AB BA | 14.23 / 15.41 | -5.19% | 29.85 / 30.53 | -2.03% | 11,219,928 / 11,217,848 | 0.02% | 1/3 |
| Wide · X1-A prefix | (AB) BA AB BA | 23.50 / 24.62 | -7.67% | 61.59 / 60.34 | 0.99% | 6,754,484 / 6,880,068 | -1.86% | 0/3 |
| Joint · X1-A final | AB | 557.54 / 346.56 | 37.84% | 1864.53 / 1161.73 | 37.69% | 7,138,440 / 7,309,056 | -2.39% | 1/1 |
| Joint · X1-A final | BA | 599.74 / 340.08 | 43.30% | 1861.08 / 1141.28 | 38.68% | 7,134,432 / 7,308,004 | -2.43% | 1/1 |
| Joint · X1-A round | BA | 363.28 / 349.85 | 3.70% | 1055.97 / 933.04 | 11.64% | 6,780,704 / 6,945,528 | -2.43% | 1/1 |

Wide lost 5/6 short wall comparisons. On the fitted, lossless final
round the two orders saved a median paired 35.05% wall and 37.10% CPU
for Wide and 40.57% wall and 38.18% CPU for Joint. Both raised peak
RSS by about 2.4%. These are single rounds from an existing solution.

## Positive-transfer replays

Each arm started from the corresponding [six-hour return](weekend-handoff-20261226.md#six-hour-production-searches)
of `4001ccfb` → `d3125649`, with its own tree, lengths, substitution
model and positive D/T/L. Root, branches, parameters and η = 0 stayed
fixed. The short and long caps fund 2,561,003 and 32,001,003 SPR
positions after 19,997 other charges. Each return stopped on evaluations
(exit 6) with one accepted move. These tests measure fixed prefixes
from late states. The four new six-hour searches are separate.

| Case | J at 2,581,000 | RF | J at 32,021,000 | RF | Overall B at 32,021,000 | ΔJ in Overall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | -4897232.820889206 | 146 | -4897232.820889206 | 146 | -4897232.820889206 | 0 |
| Skew DNA | -4839816.256286987 | 328 | -4839815.987149146 | 324 | -4839815.987149146 | 0 |
| Mosaic AA | -4247386.085968409 | 190 | -4247386.075561419 | 190 | -4247386.075561546 | -1.267 × 10⁻⁷ |
| Skew AA | -4184095.368713311 | 446 | -4184091.4383733217 | 446 | -4184091.438373452 | -1.304 × 10⁻⁷ |

The first two J columns apply to every measured arm at that cap before
the protein fix, including Overall A. Both arms always agree on RF
(ΔRF = 0). The [Guard controls](#zero-rate-stress-test) use corrected
transitions at the short cap. The two changes above equal the changes
in `log_sequence`. See [output checks](#output-checks) for the independent
precision evidence.

### 2,581,000 evaluations

| Trial and case | Order | Wall s A / B | Saved | CPU s A / B | Saved | Peak KiB A / B | Saved | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cold · Mosaic DNA | (AB) BA AB | 47.14 / 48.45 | -2.81% | 209.94 / 212.40 | -1.17% | 13,099,064 / 13,097,482 | 0.01% | 0/2 |
| Cold · Skew DNA | (BA) AB BA | 48.49 / 46.66 | 3.77% | 185.28 / 187.14 | -1.00% | 13,072,060 / 13,070,032 | 0.02% | 2/2 |
| Cold · Mosaic AA | (AB) BA AB | 162.09 / 157.44 | 2.87% | 498.26 / 493.88 | 0.88% | 19,950,642 / 19,947,670 | 0.01% | 2/2 |
| Cold · Skew AA | (BA) AB BA | 161.00 / 155.80 | 3.21% | 487.58 / 477.22 | 2.09% | 19,919,512 / 19,922,182 | -0.01% | 2/2 |
| Gap · Mosaic DNA | (AB) BA AB BA | 43.00 / 42.68 | -6.86% | 187.34 / 186.54 | 0.43% | 13,102,252 / 13,104,480 | -0.02% | 1/3 |
| Gap · Skew DNA | (BA) AB BA AB | 41.00 / 42.16 | -1.63% | 197.27 / 196.92 | -0.40% | 13,069,740 / 13,066,908 | 0.03% | 1/3 |
| Gap · Mosaic AA | (AB) BA AB BA | 169.39 / 99.06 | 43.60% | 540.73 / 288.89 | 46.57% | 19,948,900 / 11,794,348 | 40.88% | 3/3 |
| Gap · Skew AA | (BA) AB BA AB | 169.18 / 117.84 | 30.14% | 526.78 / 323.62 | 38.15% | 19,920,232 / 11,765,772 | 40.94% | 3/3 |
| Graft · Mosaic DNA | (AB) BA AB BA | 46.09 / 29.15 | 36.75% | 201.68 / 77.31 | 61.55% | 13,097,692 / 13,295,080 | -1.49% | 3/3 |
| Graft · Skew DNA | (BA) AB BA AB | 42.40 / 25.83 | 39.08% | 196.89 / 78.88 | 59.25% | 13,070,020 / 13,213,208 | -1.10% | 3/3 |
| Graft · Mosaic AA | (AB) BA AB BA | 154.86 / 134.24 | 12.02% | 494.49 / 368.91 | 25.40% | 19,952,084 / 20,147,436 | -0.98% | 3/3 |
| Graft · Skew AA | (BA) AB BA AB | 154.55 / 135.94 | 12.04% | 480.31 / 367.58 | 23.47% | 19,921,076 / 20,063,056 | -0.71% | 3/3 |
| Joint · Mosaic DNA **AMD** | (AB) BA AB | 92.59 / 43.84 | 52.64% | 305.82 / 94.60 | 69.07% | 13,106,848 / 13,303,494 | -1.50% | 2/2 |
| Joint · Skew DNA | (BA) AB BA | 43.64 / 26.56 | 39.13% | 192.50 / 73.11 | 62.02% | 13,067,568 / 13,212,030 | -1.11% | 2/2 |
| Joint · Mosaic AA | (AB) BA AB | 151.31 / 75.41 | 50.16% | 491.67 / 164.67 | 66.51% | 19,950,672 / 11,991,952 | 39.89% | 2/2 |
| Joint · Skew AA **AMD** | (BA) AB BA | 232.81 / 123.88 | 46.79% | 605.54 / 235.19 | 61.15% | 19,926,140 / 11,916,184 | 40.20% | 2/2 |

Cold recorded no early LG targets on either AA case. Gap enabled
2,278,757 on Mosaic and 2,306,345 on Skew and saved wall in 6/6 AA
pairs, with peak RSS down about 41%. DNA controls lost 4/6 wall pairs.
Graft saved wall and CPU in all 12 short pairs at a modest RSS cost.
Joint saved both in 8/8. The AMD rows have their own paired controls.

### 32,021,000 evaluations

| Trial and case | Order | Wall s A / B | Saved | CPU s A / B | Saved | Peak KiB A / B | Saved | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gap · Mosaic AA | AB | 1569.09 / 978.14 | 37.66% | 5798.07 / 3282.84 | 43.38% | 19,954,224 / 11,833,604 | 40.70% | 1/1 |
| Gap · Skew AA | BA | 1577.41 / 1122.04 | 28.87% | 5184.36 / 3018.00 | 41.79% | 19,928,556 / 11,793,816 | 40.82% | 1/1 |
| Graft · Mosaic DNA | AB | 406.29 / 133.93 | 67.04% | 2138.04 / 388.66 | 81.82% | 13,109,272 / 13,308,316 | -1.52% | 1/1 |
| Graft · Skew DNA | BA | 318.73 / 112.46 | 64.72% | 1717.17 / 292.46 | 82.97% | 13,073,632 / 13,217,184 | -1.10% | 1/1 |
| Graft · Mosaic AA **AMD** | AB | 2710.46 / 2075.12 | 23.44% | 7761.72 / 5184.53 | 33.20% | 19,958,896 / 20,153,540 | -0.98% | 1/1 |
| Graft · Skew AA | BA | 1500.09 / 1276.02 | 14.94% | 5148.98 / 3852.50 | 25.18% | 19,929,320 / 20,068,800 | -0.70% | 1/1 |
| Joint · Mosaic DNA | AB | 361.52 / 145.47 | 59.76% | 2138.28 / 382.94 | 82.09% | 13,108,176 / 13,305,632 | -1.51% | 1/1 |
| Joint · Skew DNA | BA | 311.20 / 104.25 | 66.50% | 1713.19 / 300.01 | 82.49% | 13,073,184 / 13,216,324 | -1.09% | 1/1 |
| Joint · Mosaic AA | AB | 1470.26 / 678.88 | 53.83% | 5608.64 / 1545.20 | 72.45% | 19,955,036 / 12,025,104 | 39.74% | 1/1 |
| Joint · Skew AA | BA | 1445.89 / 744.06 | 48.54% | 5155.33 / 1526.53 | 70.39% | 19,927,316 / 11,937,628 | 40.09% | 1/1 |
| Overall · Mosaic DNA | AB | 338.73 / 121.80 | 64.04% | 2121.62 / 364.97 | 82.80% | 13,112,364 / 13,305,348 | -1.47% | 1/1 |
| Overall · Skew DNA | BA | 340.79 / 114.73 | 66.33% | 1697.37 / 276.24 | 83.73% | 13,078,020 / 13,220,612 | -1.09% | 1/1 |
| Overall · Mosaic AA | AB | 1610.07 / 720.79 | 55.23% | 5753.71 / 1585.49 | 72.44% | 19,953,980 / 12,025,768 | 39.73% | 1/1 |
| Overall · Skew AA | BA | 2084.49 / 917.84 | 55.97% | 5601.38 / 1639.36 | 70.73% | 19,926,516 / 11,939,640 | 40.08% | 1/1 |

Graft alone reduced both time measures in all four long pairs and
increased RSS in all four. Joint saved 59.76–66.50% wall on DNA and
48.54–53.83% on AA. Peak RSS rose on DNA and fell about 40% on AA.
In Overall, all four prefixes used less wall and CPU. The two LG score
changes mean that matching evaluation counts need not imply identical
numerical work. For example, on Skew AA Joint B recorded 29,089,784
early targets and Overall B recorded 29,088,870. Neither single pairs
nor different search trajectories isolate the cost of the correction.

## Zero-rate stress test

**The standalone `zero_class_guard` was not adopted.** The two hybrid
starts deliberately share the **Mosaic** 18-evaluation LG+R4 fit,
including weight 0.2525378351479497 at rate zero. Both use their own
original start tree and their own late D/T/L. This assignment stresses
Skew with Mosaic's classes. It does not describe a fitted Skew state.
The two late controls instead use their own six-hour trees, D/T/L and
four positive rates. All six tasks fixed root, branches and η = 0.
All 32 runs stopped on evaluations (exit 6).

| LG case | Order | Wall s A / B | Saved | CPU s A / B | Saved | Peak KiB A / B | Saved | Wall wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic 7 panels | (AB) BA AB BA | 68.52 / 50.35 | 27.60% | 201.85 / 167.35 | 17.24% | 20,144,068 / 12,127,536 | 39.79% | 3/3 |
| Skew 7 panels | (BA) AB BA AB | 75.29 / 88.51 | -16.41% | 219.58 / 403.96 | -85.81% | 20,110,428 / 12,136,684 | 39.65% | 0/3 |
| Mosaic 40 panels | (AB) BA | 305.07 / 201.36 | 34.00% | 1044.62 / 778.45 | 25.48% | 20,147,848 / 12,166,516 | 39.61% | 1/1 |
| Skew 40 panels | (BA) AB | 238.59 / 299.86 | -25.68% | 802.71 / 1806.02 | -124.99% | 20,111,788 / 12,139,320 | 39.64% | 0/1 |
| Mosaic late | (AB) BA | 77.32 / 77.58 | -0.34% | 165.05 / 163.05 | 1.21% | 11,992,488 / 12,109,444 | -0.98% | 0/1 |
| Skew late | (BA) AB | 89.07 / 89.13 | -0.07% | 184.37 / 181.39 | 1.62% | 11,901,676 / 12,021,188 | -1.00% | 0/1 |

Each position counts once at readout. Subtract 19,997 charges from the
cap to get positions. The seven and 40 panels cost 1,139,997 and
6,419,997 in total. Their 3,360,001 and 19,200,001 `spr_candidates`
are cursor visits, including lookahead. The late controls used 2,581,000
charges and 7,683,010 visits. Early targets overlap dominated bounds.
Subtract dominated from positions to count those left open, without
adding early rejections a second time.

| LG case | Positions | Early A / B | Dominated A / B | Open A / B | J in both arms | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic 7 panels | 1,120,000 | 0 / 820,579 | 1,119,960 / 1,073,880 | 40 / 46,120 | -5383887.860527972 | 600 |
| Skew 7 panels | 1,120,000 | 0 / 383,966 | 1,119,960 / 582,137 | 40 / 537,863 | -5308705.637242486 | 624 |
| Mosaic 40 panels | 6,400,000 | 0 / 4,058,009 | 6,399,506 / 6,138,492 | 494 / 261,508 | -5383887.860527972 | 600 |
| Skew 40 panels | 6,400,000 | 0 / 2,455,463 | 6,399,669 / 3,334,450 | 331 / 3,065,550 | -5308705.637242486 | 624 |
| Mosaic late | 2,561,003 | 2,278,817 / 2,278,817 | 2,555,143 / 2,555,143 | 5,860 / 5,860 | -4247386.085968534 | 190 |
| Skew late | 2,561,003 | 2,306,260 / 2,306,260 | 2,551,904 / 2,551,904 | 9,099 / 9,099 | -4184095.368713436 | 446 |

Mosaic saved wall and CPU in 4/4 measured hybrid pairs. **Skew lost
both in 4/4**, despite about 40% lower peak RSS on both starts. On
Skew, B left 537,823 more positions open at seven panels and 3,065,219
more at 40. Midpoint time increased in every measured Skew hybrid
pair, including 199.11 → 258.49 s on the long prefix. CPU rose 85.81%
and 124.99% at the two caps. Early activity alone is a poor predictor
of work saved. Neither positive-rate control changed pruning counts.
Both single measured controls took slightly longer with B.

## Coverage and open runs

| Series | Complete tasks / planned | Measured pairs | Warm pairs | Normal processes | Partial on evaluations | Partial on rounds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Wide | 7/7 | 11 | 2 | 4 | 16 | 6 |
| Cold retry | 4/4 | 8 | 4 | 0 | 24 | 0 |
| Gap | 6/6 | 14 | 4 | 0 | 36 | 0 |
| Graft | 8/8 | 16 | 4 | 0 | 40 | 0 |
| Joint | 15/15 | 19 | 4 | 8 | 32 | 6 |
| Overall | 6/8 | 6 | 0 | 4 | 8 | 0 |
| Guard | 6/6 | 10 | 6 | 0 | 32 | 0 |
| **Paired plans** | **52/54** | **84** | **24** | **16** | **188** | **12** |

The paired plans cover **220 processes**. Completed tasks supply
216 verified records, including 200 feasible partials. One more process
has an exit record only, two were running and one awaited its partner.
No process was missing, failed after launch or timed out externally.
All four original `post/cold26` attempts failed before aioi started
because the replay archive was missing. The same plan ran in full as
`post/cold26b` (`supplement.extraction_failures` and `replacement`).
That gives 58 paired task attempts including retries. No failed attempt
contributed a time or score. The highest measured peak RSS was
20,147,848 KiB for A on Guard's 40-panel Mosaic case and 20,153,540 KiB
for B on Graft's long Mosaic AA case.

| Unfinished task at cutoff | Progress | Disposition |
| --- | --- | --- |
| Overall X1-A, BA | B exited 0 at 4,645.65 s wall, 15,340.88 s CPU and 7,686,368 KiB. A was in round 9 at 396,601,446 evaluations. | 1/2 exits, no verified pair |
| Overall X1-A, AB | A was in round 13 at 807,444,087 evaluations. B had yet to start. | 0/2 exits |
| `net/end65` Mosaic DNA | 574,902,092 evaluations | Running |
| `net/end65` Skew DNA | 875,509,929 evaluations | Running |
| `net/end65` Mosaic AA | 82,829,487 evaluations | Running |
| `net/end65` Skew AA | 92,582,486 evaluations | Running |

The separate `net/end65` tasks used Joint B **before** the stable
transition fix and a 21,600 s internal wall ceiling per case.
At cutoff 0/4 had returned and 4/4 were active, with no missing,
failed, partial or timed-out results. A common ceiling permits different
work and elapsed time. No progress objective or unpaired exit supplies
a final comparison. The next update needs both X1-A pairs and all four
six-hour inventories, exit reasons, work, J, RF and resource records.

## Output checks

The Linux audit checked upload hashes, task archives and members and
matched stdout to the returned records. The unchanged [compact receipt](weekend-integrated-linux-20261227.json)
has 495,590 bytes and SHA-256
`0c7371206860fc4daa6613201a9a191bdd08c0325fdcbd3da15c6097ce1afabb`.
Local recalculation from the records matched **156/156** wall, CPU and
RSS summaries including both medians, paired ratios and wins.

* `diff` checks scores, search summary, tree with lengths, ordered trace,
  model and rates across all rows including warm-ups. `differences`
  separately compares the raw scores, search, model and reconciliation
  state digests. Both lists were empty for all 46 completed tasks outside
  Overall, **102/102 pairs**. Across all 108 completed pairs, trees, both
  RF distances, search summaries, models and rates matched. The maximum
  absolute final reconciliation discrepancy was 3.42 × 10⁻¹⁰ over
  216 returns against 10⁻⁶.
* All six Overall raw traces differ. They include `software_version`.
  Removing **only** that field in `supplement.overall_version_check`
  gave identical traces for both X1-B orders (53 records per arm) and
  both late DNA pairs (two each). All four had identical raw science
  digests. The two late LG traces still differ (two records each).
  Their only differing science digest was `scores_digest`. Overall
  therefore matched J in 4/6 completed pairs. Across all trials J
  matched in 106/108 pairs.
* The small LG shifts are consistent with the transition correction.
  The 10⁻⁷ nat tolerance measures agreement with independent pruning
  at a given state. A cross-version shift answers a different question.
  [Independent late-state pruning](zero-class-guard-20261227.md#matched-late-returns)
  checked separate 1,139,997-charge prefixes after one NNI. Earlier
  [four misses in seven checks](layered-lg-panels-20261226.md#independent-numerical-limit)
  included errors of −1.59 × 10⁻⁷ and −1.48 × 10⁻⁷ nat. With corrected
  transitions all 12 late comparisons passed the original 10⁻⁷ tolerance
  with absolute errors at most 6.98 × 10⁻⁹. That check covers those
  specific states. It does not independently rescore the longer Linux
  returns.

## Reproduction

Use the [Linux harness](handoff-linux-20261225.md#builds-and-reproduction)
and its [30-file inventory](handoff-linux-20261225.json). Verify
`inputs.tar.gz` against `inputs` in this receipt before opening.
Extract into empty scratch with Python 3.12's tar data filter after
rejecting absolute names, traversal, duplicate paths, links, unlisted
files and special entries. Reserve `truth.nwk` for evaluation. Local checks
matched the archive, all 30 hashes, the LF-terminated ordered inventory
(`2120d1def46b`), the earlier hour plan (`cefd6b746b40`), all six
dimensions, pattern counts and start RFs, and the 21 preserved spec files.

1. Use separate clean trees for each listed base. Apply the indicated
   [trial patches](../../benchmarks/streamed_spr/) with `patch -p1 -F0`.
   Use `wide_lg_stream_reuse` for Wide and Cold, `gapped_transfer_lg`
   for Gap, `transfer_graft_work` for Graft, the latter followed by
   `layered_lg_panels` for Joint and `zero_class_guard` for Guard.
   For Overall use the two production snapshots. See the source check below.
2. Follow the harness include flag and default CPU dispatch. Use
   GCC 13.2, C++20, CPU BEAGLE 4.1.0 at
   `615c85312953c7febffc0d79b213d060e5302412` and eight bound physical
   slots (`-pe def_slot 8 -binding linear:8`). Set SRC, BUILD and BG
   to the arm's source, empty build directory and pinned BEAGLE source.

```sh
export CXX=g++ OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
```

3. Use the exact `first_commands` arrays. The two fixed X1 starts use
   D/T/L = 1.84687/0/1.1681 for DNA and 2.20077/0/1.564 for AA.
   Use the [endpoint](handoff-endpoints-20261226.json) for `final.nwk`
   and the corresponding [deep26 returns](weekend-handoff-20261226.json)
   for `deep.nwk`, preserving lengths. The replay trees must match the
   recorded hashes. Use `records[0].rates` from the fitted X1-A round
   in Wide for `final.json` and from the corresponding `deep26` case
   for `deep.json`. Write only duplication, transfer and loss in that
   order using Python `json.dumps` defaults and one LF. Preserve integer zeros.
   Check against `replay`. Both endpoint tree hashes, the X1-A final
   D/T/L and all four deep tree and D/T/L hashes matched. Keep the exact
   case-specific rates, weights, GTR frequencies and exchangeabilities
   from the commands. The hour plan is provenance only.
4. For example, print the commands for Overall X1-B with B first from
   the project root. Select any completed task by substituting its
   receipt key and name. Use a fresh working directory with the same
   relative inputs, binaries and an empty `result` per task. Renumber
   only the output paths on repeats. Record GNU time
   `%e %U %S %M` and the actual exit status for each launch.

```sh
python3 - <<'PY'
import json, shlex
from pathlib import Path
receipt = Path("docs/validation/weekend-integrated-linux-20261227.json")
runs = json.loads(receipt.read_bytes())["runs"]
task = runs["wrap/overall"]["finished"]["large-x1-b-dna-BA"]
for i, row in enumerate(task["records"]):
    cmd = task["first_commands"][row["arm"]].copy()
    for flag in ("--profile-timing", "--prefix", "--progress-log"):
        pos = cmd.index(flag) + 1
        cmd[pos] = f"result/{i}." + cmd[pos].split(".", 1)[1]
    print(shlex.join(cmd))
PY
```

All `infer` calls use DTLX, eight threads, seed 0, root support and
traceback off and SPR radius zero. ML uses all roots, automatic η,
adaptive radius-four staging, SPR batching, positive-start NNI batching,
sequence seeding and FreeRate scale steps off, 10¹² evaluations and
100,000 rounds. Fixed calls disable staging and both batches. The limits
below are per process in seconds, internal / external. A dash means
no internal wall limit.

| Work | Trial | Wall ceilings |
| --- | --- | ---: |
| Normal ML plan | Wide, Joint, Overall respectively | — / 19,900 · — / 15,200 · — / 28,400 |
| X1 start prefix | Wide | 2,400 / 2,640 |
| X1 start round | Wide, Joint | 10,000 / 10,500 |
| X1 fitted final | Wide, Joint | 25,200 / 25,500 |
| Short deep and all Guard | Cold, Gap, Graft, Joint, Guard | 3,600 / 4,050 |
| Long deep | Gap, Graft | 5,500 / 5,950 |
| Long deep | Joint | 3,600 / 4,050 |
| Long deep | Overall | 5,100 / 5,550 |

### Source check

Scratch reconstruction reproduced the two 133-file production inventories
(`72e04162086e` and `e498a29173e8`). Starting from Overall A, replay
[DNA, integrated LG and late LG](weekend-spr-20261226.md),
[verified handoff refinement](verified-handoff-refine-adoption-20261226.md),
[FreeRate sweep work](freerate-sweep-work-adoption-20261226.md),
[sparse conflict rescue](sparse-conflict-rescue-adoption-20261226.md),
the two Joint patches and then the protein correction. Include the
CMake version update. **All 18 changed files matched the final bytes
and SHA-256 hashes.** For reversal use the [exact hunk procedure](weekend-integrated-20261227.md#reproduction)
on the likelihood source. Reverse late LG with its recorded line offsets.

The [sorted unified diff recipe](refine-linux-20261225.md#build-and-run)
reproduced the `patch` digests for Wide, Cold, Gap, Graft, Joint and
Guard. Applying that earlier recipe to Overall produced `8e1be9d8caf8…`,
which differs from `ee11a60d9294…` in the receipt. The 18 file hashes
verify the resulting contents independently. A follow-up on the patch
bytes would need the original composite diff or its generation recipe.

## Verification and scope

M1/M4/M6 and selected M7 checks under [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md)
§§3, 6–8, 11–13 and 15–16 cover RQ-04–06, RQ-08–12, RQ-14,
RQ-16–18 and RQ-20–21. This reporting pass used existing measurements.
It made no code change or new build.

* The [final installed verification](weekend-integrated-20261227.md#what-ran)
  at `415c5962` used macOS arm64, AppleClang 21, CMake/CTest 3.31.8,
  benchmarks on and Python 3.12.16 for development references.
  Release passed 91/91 native and 116/116 with
  references, plus 1/1 workspace repeat. Focused ASan/UBSan passed
  38/38 Debug and 2/2 ordered Release. All 248 CTest executions passed
  with no CTest skips or timeouts. One Linux GNU time subtest skipped
  on macOS. Each build emitted 100 compiler warnings. Both full suites
  logged CMP0054 warnings. See the [commands and filters](weekend-integrated-20261227.md#reproduction).
* The [independent start fits](weekend-integrated-20261227.md#independent-lgr4-fit-checks)
  failed at 10⁻⁷ nat on both Mosaic and Skew with the earlier transitions.
  Final LG+R4 states at 18 and 24 evaluations passed with a maximum
  absolute error of 9.31 × 10⁻⁹. These fits reached their evaluation caps.
* The linked trials report selected native and reference CTests on Mac.
  Wide passed 41/41 and 4/4, Gap 41/41 and 4/4, Graft 42/42 and 4/4,
  layered LG 59/59 and 5/5, and Joint 65/65 and 5/5. Two earlier
  [mixed ASan runs](layered-lg-panels-20261226.md#focused-memory-checks)
  failed before scoring, including the clean control. With the entire
  core instrumented, both LG groups passed.
* [Earlier handoff checks](handoff-linux-20261225.md#local-release-checks)
  passed 86/86 and 91/91 native. Missing SciPy and jsonschema left
  93/106 and 102/116 in those reference-enabled runs (exit 8).
  The final full suites used the provisioned development environment.
  Separate [activity assertions](weekend-integrated-20261227.md#wide-lg-and-positive-transfer)
  failed on fitted Mosaic and fixed Skew. An [output collision](weekend-integrated-20261227.md#installed-x1-a-controls)
  exited 2 before a clean repeat. The [Guard fixture](zero-class-guard-20261227.md#verification)
  initially missed activity and later passed 58/59 with a shared test
  clock. With a reset per model it passed 59/59 native and 5/5 references.
  The Linux timings provide no new sanitizer or clean deployment check.
* The separate [five-method JC regression](../five_method_comparison.md)
  on 26 December ran GeneRax 2.1.3 DL and DTL and installed aioi DL,
  DTL and DTLX. Each passed 112/112 under a common 60 s external
  ceiling. All 560 were fresh with zero missing, failed, partial or
  timed-out fits. Work and consumed time differed. This small-case
  regression gives no GeneRax speed comparison for 10,000 tips.

These simulations do not establish general gains across orthogroups,
a convergence guarantee, or performance at other scales, on codons or
under explicit memory limits.
