# Screening unrestricted SPR placements on December 16, 2026

For each cut and rate category, the sequence contribution is at most
the likelihood of the remaining tree times the largest conditional
likelihood along the cut stem. Summing over categories, then taking logs
and adding over the unvisited site patterns, bounds the remaining work.
The implementation allows for discrepancies in the stored matrices
when reversing a path or splitting the target edge. It pads the sum
and the ranking thresholds, keeps near ties, and declines to screen
when the bound is unusable or rounding is outside round-to-nearest.
This is a numerical guard with empirical validation. It provides no
general proof for underflow or subnormal arithmetic.

A panel uses the previous joint, sequence and reconciliation shortlists.
It protects the four exploratory positions and any potential batching
improvement. The algorithm counts skipped placements in the same order
as the original scan. A nonfinite sequence score has a separate
representation from an eliminated placement and retains the ordinary
full-score recheck. Accepted moves still require all sites.

## Eight physical cores on Shirokane

Build 136041310 paired A, commit `6e349434`, with B, the same source
plus medium-tree screening. GCC 13.2.0 Release ran on AMD EPYC 9654
and Intel Xeon 6966P-C nodes. Each pair ran sequentially in one
allocation with identical inputs. Binary SHA-256 digests in A, B order

- `27ec45a6d02a7e6465a02fd982313c7aa4bdcea05369dc718749dd2cfce08a44`
- `a09026a5101a551156f111ab0d1a1ed3d6eb3673759545243eceaad4fc2fbc13`

Both arms used `infer --parameter-mode ml --reconciliation DTLX --x-rate auto
--root-search all --root-support off --traceback-mode off --topology-moves spr
--spr-radius 0 --spr-staging radius4-adaptive --spr-stop-gain 1 --spr-batching on
--nni-batching positive-start --sequence-seed screened --threads 8 --seed 0`.
GTR+R4 was used for DNA and LG+R4 for protein. Each arm allowed 21,600 s,
10¹² evaluations and 100,000 rounds. All 30 runs stopped normally. None
failed, timed out, returned partial results or were missing.

Arrows always show A → B. Load measures other CPU seconds on the pinned
cores per elapsed second. These were shared hosts. The three empirical
OGs have no known truth tree. Truth RF is unrooted and identical within
each simulation pair. The first four empirical cases repeat in reverse
order. Medians below give each measured pair one vote.

| Job | Input and tips | Order | Wall s | CPU s | Peak MiB | Load | Skipped | Truth RF |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136041311.1 | OG0000042 502 DNA | AB | 1225.82 → 1202.58 | 4330.5 → 3954.7 | 632.6 → 903.1 | 1.89 → 2.09 | 10,401,433 | — |
| 136041311.2 | OG0000042 502 AA | BA | 1199.99 → 1044.48 | 4301.1 → 3278.7 | 851.8 → 1304.6 | 2.18 → 2.05 | 6,602,243 | — |
| 136041311.3 | OG0000038 524 DNA | AB | 3059.60 → 3044.53 | 8541.0 → 7176.8 | 904.5 → 1252.4 | 1.92 → 2.45 | 24,311,182 | — |
| 136041311.4 | OG0000038 524 AA | BA | 2714.04 → 2568.16 | 11474.6 → 9330.7 | 1213.3 → 1912.4 | 1.49 → 2.00 | 25,347,373 | — |
| 136041311.5 | OG0000035 600 DNA | AB | 4578.52 → 4484.56 | 12011.1 → 11889.3 | 641.1 → 764.4 | 2.44 → 2.23 | 7,997,398 | — |
| 136041311.6 | OG0000035 600 AA | BA | 4325.28 → 3891.33 | 20282.9 → 19872.2 | 1043.9 → 1637.1 | 1.10 → 0.68 | 2,929,030 | — |
| 136041312.1 | OG0000042 502 DNA | BA | 1319.59 → 1320.16 | 4373.5 → 4031.0 | 630.9 → 900.8 | 1.97 → 2.22 | 10,401,433 | — |
| 136041312.2 | OG0000042 502 AA | AB | 891.04 → 819.87 | 3239.3 → 2471.3 | 852.0 → 1304.2 | 2.16 → 2.44 | 6,602,243 | — |
| 136041312.3 | OG0000038 524 DNA | BA | 2109.12 → 2014.56 | 6176.0 → 5303.1 | 903.3 → 1246.6 | 2.11 → 2.22 | 24,311,182 | — |
| 136041312.4 | OG0000038 524 AA | AB | 4855.53 → 4621.86 | 18581.6 → 13834.7 | 1215.4 → 1922.6 | 1.88 → 2.46 | 25,347,373 | — |
| 136041313.1 | DTL 541 DNA | AB | 1118.18 → 1108.08 | 2985.8 → 2896.2 | 769.9 → 710.4 | 1.95 → 2.60 | 5,571,535 | 40 |
| 136041313.2 | DTL 541 AA | BA | 1113.45 → 1021.00 | 3134.1 → 2503.2 | 962.8 → 1041.8 | 2.75 → 2.66 | 7,809,549 | 64 |
| 136041313.3 | DTL 610 DNA | AB | 1129.82 → 1067.41 | 2916.9 → 2575.8 | 663.0 → 660.1 | 2.03 → 2.06 | 10,022,195 | 34 |
| 136041313.4 | DTL 610 AA | BA | 1135.33 → 1001.20 | 3990.1 → 3066.6 | 799.4 → 882.9 | 1.47 → 1.05 | 14,314,399 | 32 |
| 136041313.5 | DTL+ILS 562 AA | AB | 1307.40 → 1235.06 | 3990.4 → 3420.2 | 897.9 → 899.9 | 2.46 → 2.18 | 7,249,212 | 140 |

The candidate finished sooner in 14/15 pairs. Median wall savings were
5.38% overall, 1.90% across seven DNA pairs and 8.15% across eight protein
pairs. CPU time fell in all pairs with median savings of 14.29%.
The slower 502-tip DNA repeat added 0.57 s with higher competing activity.
Peak RSS increased in 13/15 pairs. The median change was +270.5 MiB,
the largest increase was 707.3 MiB and B peaked at 1,922.6 MiB.

The final sequence, reconciliation and joint scores, fitted models,
branch-labelled trees, evaluation counts and complete ordered traces
agreed in 15/15 pairs. Pairwise RF was zero throughout. Independent
fixed-parameter DTLX evaluation of all 30 final trees over every site
agreed within 3.50 × 10⁻¹⁰ for each score component. This panel includes
neither trees outside 502–610 tips nor positive-η screening. The result
does not establish a benefit at 10,000 tips.

## Additional checks

The native sequence candidate test checks protected placements, exact
ties, attainable and unattainable floors, and zero-length branches for
DNA and protein. A separate stress run compared 128,544 placements with
full scoring. GCC passed 79/79 native tests. The reference preset on
Apple Silicon passed 113/113 tests, including the Python oracles. See
the [five-method comparison](../five_method_comparison.md) for the
separate single-worker regression.
