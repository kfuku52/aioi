# Ordering the site blocks of a bounded SPR scan

The ordinary ceiling on the unscored part of a placement is a sum
of per-block ceilings. A block that separates most placements from
their ceiling quickly can save work on all later blocks.

For each pattern we sample unambiguous tips, adding one effective
observation with the stationary frequencies. We use this distribution
to estimate the log gap between the maximum stem conditional and a
typical one, weighted by pattern counts. A stable sort visits blocks
with the largest estimated gap per pattern first. This estimate
affects scheduling only. Every removal still needs the
[likelihood bound](spr-bounds-20261216.md) with its padding.

The traversal keeps a parent before all surviving descendants and
drops paths once all their targets are ruled out. Separate block
sums allow the final score of each survivor to be assembled in input
order. The extra table is limited to 128 MiB. Reordering requires
at least four blocks, 8,192 tips, a parallel unrestricted scan, a
finite cutoff and no explicit memory budget.

## Checks against all-site scoring

On Apple M2 Max an instrumented build recomputed every decision
using all sites. It checked exact equality for every scored survivor
and a strict score below the cutoff for every removal. The 49
retained records per input matched the baseline byte for byte.
The visit count includes ancestors needed to reach other edges.

| Input | Decisions | Removed | Node-block visits before ordering | After | Reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | 1,600,003 | 1,438,063 | 13,113,455 | 10,114,802 | 22.9% |
| B AA | 1,600,003 | 1,438,061 | 8,866,344 | 5,902,509 | 33.4% |

These diagnostics used a forced prefix of the ranked scan and
1,620,000 evaluations. A separate unit test uses 8,192 tips and
53 patterns, including ambiguous observations, a short final block,
overlapping panels, finite cutoffs, ties and protected moves.

## Shirokane on December 19–20, 2026

Each [Simulation B endpoint](../../benchmarks/model_transfer/lossless_spr_20261219.json)
has 10,000 tips in 1,000 species, 768 nucleotides under GTR+R4 or
256 amino acids under LG+R4. The positive-η DTLX rates, root and
substitution parameters were fixed. We enabled branch optimization
and set the evaluation limit to 10¹² and the wall limits below.
Each arm did one round including NNI, branch fitting and a full
unrestricted SPR scan. These are partial searches.

In each pair, aioi 0.1.57-dev prototypes built with GCC 13.2
Release ran serially on the same eight Neoverse-N1 cores. AB and BA
reverse execution order. Arrows point from A to B. The ratio is
A wall time divided by B wall time. Other cores estimates concurrent
work on those cores. B removals count placements dropped by the
bound. Replaying every verified endpoint independently reproduced
scores within 10⁻⁸. The two arms matched exactly on scores, tree
including lengths (RF 0), model, evaluations and ordered trace.

Verification snapshot on December 20 at 01:37 JST.

### Order blocks after compacting the traversal

Build 136520257, 10,800 s per arm, 4/4 pairs verified. Binaries `59bb395bdc42aadc` → `f1ac1aa8e23aa7e1`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136520258.1 | B DNA | Fixed | AB | 1505.93 → 1272.44 | 5052.88 → 4038.32 | 5722.19 → 5790.88 | 0.96 → 0.57 | 1.183× | 398991793 |
| 136520258.2 | B DNA | Fixed | BA | 1471.07 → 1265.85 | 4969.23 → 3971.57 | 5722.25 → 5790.94 | 0.50 → 0.51 | 1.162× | 398991793 |
| 136520260.3 | B AA | Fixed | BA | 2883.96 → 2339.27 | 12194.16 → 8620.61 | 9489.25 → 9534.62 | 0.13 → 0.26 | 1.233× | 398984345 |
| 136520260.4 | B AA | Fixed | AB | 3214.23 → 2435.94 | 13269.27 → 9166.23 | 9489.44 → 9535.00 | 0.43 → 0.50 | 1.319× | 398984345 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

### Compact the traversal alone

Build 136518022, 8,100 s per arm, 4/4 pairs verified. Binaries `e3ead8cce3b8596e` → `59bb395bdc42aadc`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136518023.1 | B DNA | Fixed | AB | 2767.84 → 2795.97 | 5118.36 → 5037.26 | 5722.25 → 5722.12 | 0.94 → 1.15 | 0.990× | 398991791 |
| 136518023.2 | B DNA | Fixed | BA | 1700.08 → 1700.54 | 5085.58 → 4965.01 | 5722.19 → 5722.00 | 0.12 → 0.26 | 1.000× | 398991791 |
| 136518024.3 | B AA | Fixed | BA | 5432.47 → 5367.28 | 12992.56 → 12915.58 | 9489.25 → 9490.44 | 3.62 → 3.55 | 1.012× | 398984279 |
| 136518024.4 | B AA | Fixed | AB | 3307.68 → 3258.77 | 13025.52 → 12818.13 | 9488.94 → 9489.69 | 0.44 → 0.32 | 1.015× | 398984279 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

### Apply both changes together

Build 136531101, 10,800 s per arm, 4/4 pairs verified. Binaries `e3ead8cce3b8596e` → `f1ac1aa8e23aa7e1`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136531102.1 | B DNA | Fixed | AB | 1351.44 → 1184.88 | 5077.21 → 3978.27 | 5721.94 → 5791.00 | 0.04 → 0.02 | 1.141× | 398991793 |
| 136531102.2 | B DNA | Fixed | BA | 1473.10 → 1304.24 | 5077.91 → 4039.90 | 5722.19 → 5790.00 | 0.62 → 1.26 | 1.129× | 398991793 |
| 136531103.3 | B AA | Fixed | BA | 3457.11 → 2634.43 | 12405.80 → 8604.20 | 9489.44 → 9534.56 | 0.23 → 0.25 | 1.312× | 398984345 |
| 136531103.4 | B AA | Fixed | AB | 3608.10 → 2757.26 | 13428.91 → 9341.89 | 9489.88 → 9535.12 | 0.28 → 0.27 | 1.309× | 398984345 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |
