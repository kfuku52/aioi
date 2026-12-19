# LG+R4 in radius-four SPR on ARM

## Calculation

The optimized 20-state ARM projection can also score radius-four
neighborhoods in large FreeRate searches. An eligible scan uses the
same multiply and add order for each state. It can gather known
residues directly from the transition matrix. Ambiguous residues
retain their full mask. Only tips which can be targets in this batch
need a midpoint row.

On the eight-worker path, processing 16 patterns together lets
preparation use the whole team. A batch can cover up to 8,192 cuts,
amortizing the inside and outside passes. The widened batches require
at least 4,096 tips, eight requested threads and no explicit memory
plan. The original projection guards apply on Linux AArch64 GCC 13
and Apple arm64 Clang 21. The shorter tail retains its own width.

## Eight-core paired comparison

Shirokane, December 19, 2026. Both builds of aioi 0.1.57-dev used
GCC 13.2 Release on Neoverse-N1. Arms ran serially on the same eight
physical cores in the order shown. The speed ratio divides A wall
time by B wall time. Other cores estimates additional work on those
cores. The [registered inputs and options](../../benchmarks/streamed_spr/large_freerate_20261219.json)
cover 10,000 tips from 1,000 species with LG+R4.

* `local-fixed19` uses 256 residues for B and 768 for X1 A.
  The DTLX rates are D = T = 0.1, L = 0.2 and η = 0. The radius is
  four. Each arm has one round, 120,000 evaluations and 3,000 s.
* `large-local19` fits the substitution model, branches and DTLX
  including automatic η on B with adaptive radius-four staging.
  Each arm has 100,000 rounds, 1,180,000 evaluations and 6,000 s.
  The fixed-root setting is shared by both profiles.

### Initial implementation

Build 136517552 (`91491bc6ad54cdeb` to `79f17c329daedf74`) enabled local protein projections
with the original batch size. B had one fixed-parameter slowdown
and one small gain. The two ML pairs were 3.45–3.59× faster.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B cursor visits |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517554.1 | B AA | Fixed | AB | 112.81 → 140.40 | 433.25 → 377.00 | 3991.25 → 4397.75 | 0.19 → 0.54 | 0.803× | 200007 |
| 136517554.2 | B AA | Fixed | BA | 145.06 → 141.95 | 439.59 → 378.41 | 3991.31 → 4397.69 | 0.70 → 0.88 | 1.022× | 200007 |
| 136517555.3 | X1 A AA | Fixed | BA | 843.27 → 327.22 | 962.59 → 823.33 | 5700.69 → 6100.06 | 2.31 → 1.62 | 2.577× | 200007 |
| 136517555.4 | X1 A AA | Fixed | AB | 832.03 → 311.72 | 959.16 → 822.16 | 5700.69 → 6100.31 | 1.28 → 1.29 | 2.669× | 200007 |
| 136517557.5 | B AA | ML | BA | 2847.54 → 794.05 | 5646.05 → 3739.57 | 2531.69 → 2971.12 | 0.83 → 0.24 | 3.586× | 517992 |
| 136517558.6 | B AA | ML | AB | 2912.38 → 843.91 | 5637.62 → 3726.32 | 2533.44 → 2974.00 | 0.59 → 0.10 | 3.451× | 517992 |

### Adopted implementation

Build 136518533 (`91491bc6ad54cdeb` to `c0b29f27a81bb336`) combined local projections,
the wider batches and selective midpoint rows. All six pairs
improved, including both short fixed B runs. The two ML pairs
used about 854 MiB more peak RSS on the candidate.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B cursor visits |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136518534.1 | B AA | Fixed | AB | 117.08 → 97.38 | 429.33 → 323.48 | 3991.25 → 4653.62 | 0.34 → 0.52 | 1.202× | 200007 |
| 136518534.2 | B AA | Fixed | BA | 135.46 → 97.14 | 440.28 → 324.16 | 3991.25 → 4653.69 | 0.58 → 0.80 | 1.394× | 200007 |
| 136518536.3 | X1 A AA | Fixed | BA | 1491.20 → 318.11 | 959.01 → 671.21 | 5700.69 → 6356.31 | 3.55 → 3.57 | 4.688× | 200007 |
| 136518536.4 | X1 A AA | Fixed | AB | 842.57 → 179.13 | 970.28 → 670.24 | 5700.69 → 6356.31 | 1.77 → 0.95 | 4.704× | 200007 |
| 136518537.5 | B AA | ML | BA | 2919.52 → 908.87 | 5581.69 → 3653.95 | 2533.44 → 3387.81 | 1.30 → 0.54 | 3.212× | 517992 |
| 136518538.6 | B AA | ML | AB | 3168.80 → 941.54 | 5732.60 → 3666.84 | 2533.50 → 3387.81 | 1.81 → 0.81 | 3.366× | 517992 |

### Results shared by both experiments

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B AA | Fixed | -1,306,648.922256 | -36,424.579149 | -1,343,073.501405 | 8 | 112 |
| X1 A AA | Fixed | -4,343,776.212014 | -38,120.547321 | -4,381,896.759336 | 2 | 120 |
| B AA | ML | -1,281,478.925662 | -36,416.453601 | -1,317,895.379263 | 84 | 72 |

Both experiments agreed on the tree including branch lengths (pair
RF 0), scores, models and traces. All 24 arms stopped at the evaluation
ceiling. None failed or timed out. Full independent replays agreed
within 6 × 10⁻⁹. All 79 native tests passed on both Shirokane
builds. The comparison covers capped searches. Timings on ARM do
not establish a change on x86.

On Apple arm64 the Release build passed the existing 4,096-tip
sequence candidate test as part of the 113-test suite. The same test
passed again with `AIOI_TEST_ARM_PROTEIN_SPR=audit` and `off`. It checks
37 patterns with ambiguous tips, partial blocks and targets sampled
across the traversal for both eight and sixteen workers on protein.
