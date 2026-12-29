# Reusing a DTL inside plan across nonconsecutive SPR candidates

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

Two candidates from one SPR cursor are edits of the same fixed tree.
Sequence screening can advance that cursor multiple times between
reconciliation calls. A comparison against the immediately preceding
cursor position would then miss the effects of an older edit.

The DTL plan saves the IDs in the last evaluated candidate's undo set
(up to six nodes). The union with the current undo set bounds every
potential child-list change. The implementation visits these nodes
and their current ancestors in postorder. The ordinary dependency
checks and shape transaction still decide which partials to rebuild.
It copies no tree and keeps no view into the cursor.

This requires a live common producer, increasing revisions and the
lazy SPR plan. An intervening public tree evaluation, a change of
producer, a root traversal, an explicit memory plan or an exception
invalidates reuse. Invalid links or a failed scratch allocation can
use the full plan. Working-memory accounting includes all three
scratch vectors. The counter `dtl_spr_gap_hits` counts successful
bridges. Tests exercise skipped revisions, API and producer changes,
copied and moved cursors, rollback, memory limits and inconsistent
parent links. Mac Release passed 121/121 CTests, Shirokane 92/92 and
the Mac sanitizer build passed `candidate_dp_correctness`. All
[560 fresh comparative fits](../five_method_comparison.md) matched
their scientific controls.

## Shirokane

Use the [real OG protocol](normal-search-timing-20261229.md) with
seven rounds per start, 3,200 s per run and both orders. The four
Triphyophyllum families have 600, 524, 493 and 407 tips respectively.
The DNA alignments contain 1,752, 2,241, 1,569 and 1,803 nucleotides.
The corresponding protein alignments have 584, 747, 523 and 601 sites.
A uses `c47f2742`, build 137598463. B uses `b98e25d8`, build
137598733. These isolated trees predate the separate neutral DNA
change. GCC 13.2 Release, eight pinned Xeon 6966P-C cores, local XFS
and GNU time were common to each pair. Preparation is inclusive
`dtl_inside_prepare` time.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Preparation A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137598744.1 | 35-dna | 1106 | AB | 747.53 / 601.71 | 1572.25 / 1490.89 | 0.482 / 0.481 | 74.51 / 48.88 | -20901.347950 |
| 137598744.2 | 35-dna | 1106 | BA | 607.20 / 576.79 | 1488.15 / 1496.24 | 0.482 / 0.482 | 60.74 / 53.31 | -20901.347950 |
| 137598744.3 | 38-dna | 2239 | BA | 279.94 / 283.45 | 719.22 / 728.00 | 0.831 / 0.833 | 11.37 / 10.99 | -165698.659162 |
| 137598744.4 | 38-dna | 2239 | AB | 271.92 / 277.20 | 687.59 / 686.69 | 0.836 / 0.836 | 11.05 / 9.41 | -165698.659162 |
| 137598744.5 | 43-dna | 1565 | BA | 241.88 / 238.83 | 566.67 / 567.11 | 1.001 / 1.000 | 12.61 / 12.47 | -111799.234953 |
| 137598744.6 | 43-dna | 1565 | AB | 265.36 / 259.37 | 608.16 / 588.73 | 0.996 / 1.000 | 15.65 / 13.38 | -111799.234953 |
| 137598744.7 | 65-dna | 1281 | BA | 103.10 / 104.31 | 267.17 / 268.29 | 0.725 / 0.747 | 5.45 / 5.38 | -84193.701381 |
| 137598744.8 | 65-dna | 1281 | AB | 102.90 / 111.18 | 267.20 / 269.86 | 0.723 / 0.727 | 5.61 / 6.46 | -84193.701381 |
| 137598744.9 | 35-aa | 552 | BA | 712.29 / 766.93 | 2269.61 / 2269.66 | 1.604 / 1.602 | 32.25 / 26.21 | -14780.954995 |
| 137598744.10 | 35-aa | 552 | AB | 699.37 / 677.94 | 2203.74 / 2217.27 | 1.602 / 1.596 | 30.76 / 23.20 | -14780.954995 |
| 137598744.11 | 38-aa | 747 | AB | 230.69 / 227.06 | 768.64 / 795.81 | 1.879 / 1.882 | 1.14 / 0.99 | -121786.416224 |
| 137598744.12 | 38-aa | 747 | BA | 247.31 / 259.69 | 810.75 / 803.29 | 1.882 / 1.883 | 1.26 / 1.10 | -121786.416224 |
| 137598744.13 | 43-aa | 523 | AB | 223.26 / 236.21 | 588.67 / 583.51 | 2.435 / 2.434 | 1.26 / 1.14 | -62801.920445 |
| 137598744.14 | 43-aa | 523 | BA | 245.26 / 240.50 | 612.28 / 611.78 | 2.435 / 2.438 | 1.43 / 1.24 | -62801.920445 |
| 137598744.15 | 65-aa | 481 | AB | 116.50 / 112.59 | 321.12 / 318.02 | 1.868 / 1.645 | 0.60 / 0.57 | -60054.063903 |
| 137598744.16 | 65-aa | 481 | BA | 109.88 / 109.93 | 318.55 / 317.43 | 1.650 / 1.658 | 0.54 / 0.53 | -60054.063903 |

All 32 fits stopped at the specified round limits (exit 6, 14 total
rounds per run). None failed, timed out or were missing. Within each
pair the likelihood components, joint score, model, reconciliation,
tree with lengths, trace and search record matched. Mutual RF was zero.
Truth RF is unavailable for these real inputs.

Preparation fell in 15/16 pairs, from 266.21 to 215.26 s (19.14%).
The phase fell 18.63% on GTR+R4 and 20.58% on LG+R4. In OG35
there were 187,821 successful bridges on DNA and 115,989 on protein.
In OG65 the counts were 3,689 and 451. Total wall time fell 6.37%
on DNA and rose 1.79% on protein. Across both models the reduction
was 2.32% for elapsed time and 0.41% for CPU time. Eight pairs ran
faster overall. Background load changed between arms and the phase
is a small part of the full run.

## Mac control

An Apple M2 Max with eight workers ran OG35 DNA in ABBA order.
Both arms included the separate neutral DNA and LG source trials.
Both orders took the same 3,456,302 evaluations, with identical
paired likelihoods, tree and trace. All four fits stopped after the
two seven-round searches, without failures or timeouts. Each B run
reused 187,821 frontiers. The different platform and build explain
why only within-platform pairs are compared.

| Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Preparation A / B (s) | Joint log L |
| --- | ---: | ---: | ---: | ---: | ---: |
| AB | 648.22 / 591.97 | 657.69 / 641.63 | 633.91 / 630.08 | 28.00 / 19.61 | -20901.347884 |
| BA | 831.45 / 685.90 | 678.65 / 653.70 | 617.80 / 588.38 | 39.41 / 22.87 | -20901.347884 |

Elapsed time fell 13.6% and CPU time fell 3.1% on a shared machine.
The targeted benefit concerns plan preparation. Timings at this
round limit do not establish an improvement on every family or at
convergence.
