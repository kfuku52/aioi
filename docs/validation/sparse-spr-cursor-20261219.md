# Advancing past incompatible SPR placements

## What is skipped

For an unrestricted binary SPR cursor on a tree with unique labels,
the [species support test](sparse-lossless-spr-20261219.md) can
reject consecutive placements before tree construction. While probing,
the cursor stops at a possible intersection. It preserves the check
for duplicate NNI clades at adjacent edges. When consuming a panel,
a known run of impossible moves can advance by up to 1,024 positions
before the next time check. The run ends before the first survivor
or the end of the panel, which is limited by the remaining evaluation
budget. Each position still counts as one evaluation.

The unit tests interleave zero, short and long skips with ordinary
moves on an uneven tree. They check deferred tree construction, expired
views, cursor endpoints, duplicate suppression, and support overlaps.
Other cases exercise a partially consumed cut and a search with
branch fitting.

## Shirokane, December 19, 2026

Use the [Simulation B fixed endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with `--max-evaluations 64020000 --max-wall-seconds 2700`. These
10,000-tip DTLX searches have 1,000 species with 768 nt (GTR+R4)
or 256 amino acids (LG+R4), a fixed root, fixed branch lengths,
fixed parameters, positive η and zero transfer and loss. The one-round
limit allows NNI and an unrestricted SPR scan.

Build 136517592 used GCC 13.2.0 Release and aioi 0.1.57-dev. Its
candidate passed 79/79 native tests. A used the
[site projection cache](sparse-projections-20261219.md) at `4b04ebe2`
(binary SHA-256 prefix `97df1a9fb6212488`). B added the cursor change (`75513e66e8ffe1a6`).
Each pair ran serially on the same eight physical Neoverse-N1 cores.
Other cores estimates competing load on those cores. Speed ratio
divides A wall time by B wall time.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B skipped sequence scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517594.1 | B DNA | Fixed | AB | 49.99 → 21.31 | 72.08 → 39.63 | 4463.75 → 4463.81 | 1.93 → 1.72 | 2.346× | 63940204 |
| 136517594.2 | B DNA | Fixed | BA | 49.24 → 20.58 | 65.45 → 38.64 | 4464.00 → 4463.69 | 1.78 → 0.43 | 2.393× | 63940204 |
| 136517595.3 | B AA | Fixed | BA | 66.24 → 36.74 | 125.48 → 97.27 | 7788.38 → 7788.25 | 1.00 → 0.68 | 1.803× | 63940212 |
| 136517595.4 | B AA | Fixed | AB | 65.17 → 38.36 | 124.89 → 98.06 | 7788.38 → 7788.31 | 1.47 → 2.19 | 1.699× | 63940212 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,063.953909 | -23,357.103361 | -1,304,421.057271 | 2 | 76 |

Scores, trees with branch lengths, fitted states and ordered traces
matched exactly, with RF 0 within all four pairs. Eight independent
full-site replays agreed within 10⁻⁹. Each arm checked 64,000,003
SPR placements. Both cursors together visited 128,000,007 placements
including a budget probe. All eight runs ended at the evaluation cap.
There were no failures, missing runs or timeouts.

The paired speed ratios were 2.35–2.39× for DNA and 1.70–1.80× for protein. Inclusive SPR generation took 8.01–9.10 s in A
and 1.38–1.66 s in B. Less frequent budget polling and
progress accounting also contribute to the wall savings. These are
partial searches at equal work. See the separate ordinary stopping
checks below.

## Longer checks

These independent eight-core jobs use the fixed parameters above
with up to 10¹² evaluations, 100,000 rounds and 28,800 s. They run
on different hosts with different competing work. Use the pairs
above to quantify changes in speed. Within each datatype, all
runs reaching ordinary stopping agreed on the tree with branch lengths (RF 0), trace,
input hashes, fitted model and scores.

| Job | Input | Change | Stop | Wall s | CPU s | Peak MiB | Other cores | Eval | Rounds | Accepted | Joint log L | RF to truth |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136511028.1 | DNA | Original sparse cursor | normal | 19,739.67 | 127,534.07 | 4,450.1 | 0.07 | 1,598,235,911 | 4 | 3 | -2,814,520.160653 | 48 |
| 136513164.1 | DNA | Larger batches | normal | 1,618.42 | 4,164.98 | 2,475.8 | 1.36 | 1,598,235,911 | 4 | 3 | -2,814,520.160653 | 48 |
| 136515433.1 | DNA | Site cache | normal | 995.92 | 1,166.71 | 4,466.8 | 2.45 | 1,598,235,911 | 4 | 3 | -2,814,520.160653 | 48 |
| 136518179.1 | DNA | Bulk cursor | normal | 261.07 | 473.75 | 4,466.5 | 2.50 | 1,598,235,911 | 4 | 3 | -2,814,520.160653 | 48 |
| 136519054.1 | DNA | Single-state reconciliation | normal | 130.41 | 333.55 | 4,463.1 | 3.16 | 1,598,235,911 | 4 | 3 | -2,814,520.160653 | 48 |
| 136511029.2 | AA | Original sparse cursor | partial | 28,807.35 | 175,926.35 | 4,610.5 | 0.12 | 917,537,252 | 3 | 3 | -1,304,415.642446 | 80 |
| 136513166.2 | AA | Larger batches | partial | 28,807.18 | 86,585.66 | 4,628.2 | 2.01 | 17,384,477,707 | 44 | 44 | -1,304,414.133072 | 162 |
| 136515435.2 | AA | Site cache | partial | 28,825.56 | 19,047.16 | 7,792.6 | 5.45 | 13,539,900,884 | 34 | 34 | -1,304,414.133243 | 142 |
| 136518180.2 | AA | Bulk cursor | normal | 15,272.02 | 19,700.32 | 7,792.4 | 5.35 | 20,377,504,937 | 51 | 50 | -1,304,414.133051 | 174 |
| 136519056.2 | AA | Single-state reconciliation | normal | 4,461.17 | 17,982.52 | 7,792.2 | 0.62 | 20,377,504,937 | 51 | 50 | -1,304,414.133051 | 174 |

DNA stopped with `no-improving-tested-move`. Its sequence and reconciliation log likelihoods were -2,791,163.170169 and -23,356.990484. The unnormalized RF to the starting tree was 6.

AA stopped with `no-improving-tested-move`. Its sequence and reconciliation log likelihoods were -1,281,057.215162 and -23,356.917889. The unnormalized RF to the starting tree was 100.

7 of 10 runs reached ordinary stopping and passed independent replay.

The other three protein jobs ended at the 28,800 s wall limit.
Finalization took up to 26 additional seconds. The partial trees
had RF 6, 88 and 68 to the starting tree in the order shown. These
three endpoints also passed independent scoring, with absolute
errors below 3 × 10⁻⁹. Their different search depths preclude a
comparison of final accuracy or time to convergence. The near tie
between the last incomplete and complete scores illustrates why
the comparison also checks topology.
