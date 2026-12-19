# Summing conditional bounds across 16 SPR targets on ARM

In the existing conditional site bound each nonnegative reduction
lowers an upper estimate for a proposal. On eligible ARM builds we
round that reduction down to multiples of 1/128 after subtracting
the numerical margin, then cap it at 255/128. Both operations can
only loosen the bound. A surviving placement uses double precision
and the original order of addition.

Each site stores hints in groups of 16 consecutive node IDs. Zero
denotes no certificate. Subtracting one maps it to 255, outside all
NEON lookup tables, including the tables with offsets 64 and 128.
The final group is padded. A 16-bit lane holds at most 192 × 255
before widening to 32 bits. The existing cap of 8,192 patterns fits
in 32 bits. The 128 MiB hint limit now includes padding. The scalar
path keeps 16-bit reductions and its original scale.

## Shirokane, December 20, 2026

All four comparisons used
[simulation B](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with 10,000 tips in 1,000 species, 768 nt under GTR+R4 and 256
residues under LG+R4. DTLX rates, substitution parameters and
root were fixed. Branch optimization was on. Each arm used eight
Neoverse-N1 cores and aioi 0.1.57-dev built in GCC 13.2 Release
mode. Each run had one round of NNI and unrestricted SPR and a
10¹² evaluation ceiling. All arms reached the round limit.

Arrows compare control A and candidate B. Order denotes serial
execution on the same allocation. Hashes are SHA-256 prefixes.
Peak memory is RSS. Other cores estimates simultaneous work on the
allocated cores. Speed divides A wall time by B wall time. B removals
are rejections by the sequence bound. Each pair agreed exactly on
scores, model, tree including lengths, trace and evaluation count.
Paired RF was zero. Replay agreed within 10⁻⁸. Only identical inputs,
options and verifier binaries shared replay scores. All inference
timings were measured anew.

The first three builds had also been scheduled for a 64 million
evaluation prefix. That budget bypassed ranking and the conditional
bound. All 12 queued tasks were withdrawn before execution and
the builds reused for the full one-round measurements. Their job
IDs were 136537947, 136537948, 136537950, 136537952, 136537978, 136537979, 136537980, 136537982, 136538257, 136538258, 136538259, 136538260. The last comparison starts from the
[sparse column implementation](sparse-ranked-sums-20261220.md).
Speed ratios from different experiments do not multiply.

### Byte reductions only

Build 136537945, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `f97922f8378bbbb4`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136538578.1 | B DNA | Fixed | AB | 246.76 → 238.32 | 475.98 → 442.76 | 5962.62 → 5962.19 | 0.92 → 1.43 | 1.035× | 398991835 |
| 136538579.2 | B DNA | Fixed | AB | 396.34 → 370.06 | 479.50 → 445.46 | 5961.44 → 5961.38 | 3.46 → 3.19 | 1.071× | 398991835 |
| 136538580.3 | B AA | Fixed | BA | 402.13 → 402.07 | 935.22 → 928.75 | 9659.88 → 9656.38 | 1.23 → 1.44 | 1.000× | 398991985 |
| 136538581.4 | B AA | Fixed | BA | 1076.25 → 1080.02 | 960.91 → 951.19 | 9658.19 → 9655.12 | 5.30 → 5.33 | 0.997× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 3/4 pairs. Median ratios were 1.018× for wall
time and 1.043× for CPU time.

### Alternative logarithm table

Build 136537977, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `ad2a1f5983eadb1e`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136538590.1 | B DNA | Fixed | AB | 239.78 → 241.30 | 465.45 → 463.87 | 5962.38 → 5962.50 | 0.47 → 0.74 | 0.994× | 398991835 |
| 136538591.2 | B DNA | Fixed | AB | 235.96 → 230.44 | 480.09 → 468.18 | 5962.94 → 5963.69 | 1.10 → 1.28 | 1.024× | 398991835 |
| 136538593.3 | B AA | Fixed | BA | 653.85 → 653.75 | 951.57 → 936.11 | 9657.50 → 9658.19 | 3.64 → 3.66 | 1.000× | 398991985 |
| 136538594.4 | B AA | Fixed | BA | 665.41 → 665.39 | 956.61 → 941.37 | 9657.12 → 9656.44 | 3.69 → 3.72 | 1.000× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 3/4 pairs. Median ratios were 1.000× for wall
time and 1.016× for CPU time. The alternative table was not retained.

### 16-target lookup after byte reductions

Build 136538256, 10,800 s per arm, 4/4 pairs verified. Binaries `f97922f8378bbbb4` → `c2283c7d44ace39d`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136538682.1 | B DNA | Fixed | AB | 210.06 → 203.70 | 444.15 → 353.87 | 5958.12 → 5960.81 | 0.73 → 1.90 | 1.031× | 398991835 |
| 136538683.2 | B DNA | Fixed | AB | 223.29 → 205.17 | 441.38 → 355.98 | 5961.81 → 5962.25 | 0.83 → 0.86 | 1.088× | 398991835 |
| 136538685.3 | B AA | Fixed | BA | 375.56 → 363.26 | 934.02 → 864.99 | 9655.69 → 9656.44 | 0.88 → 1.02 | 1.034× | 398991985 |
| 136538686.4 | B AA | Fixed | BA | 412.89 → 410.35 | 959.63 → 914.94 | 9657.56 → 9658.31 | 0.93 → 1.18 | 1.006× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 4/4 pairs. Median ratios were 1.033× for wall
time and 1.160× for CPU time.

### Both changes after sparse column allocation

Build 136543588, 10,800 s per arm, 4/4 pairs verified. Binaries `3275f918d1d7754b` → `982add8f56efe1c3`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136543591.1 | B DNA | Fixed | AB | 208.52 → 184.24 | 454.97 → 330.48 | 5782.50 → 5782.06 | 0.45 → 0.50 | 1.132× | 398991835 |
| 136543591.2 | B DNA | Fixed | BA | 381.23 → 345.71 | 458.75 → 341.19 | 5782.25 → 5783.06 | 3.88 → 3.84 | 1.103× | 398991835 |
| 136543592.3 | B AA | Fixed | BA | 404.56 → 385.82 | 901.55 → 838.04 | 9550.19 → 9549.00 | 0.63 → 0.62 | 1.049× | 398991985 |
| 136543592.4 | B AA | Fixed | AB | 399.03 → 373.70 | 908.30 → 840.37 | 9549.44 → 9549.19 | 0.85 → 1.18 | 1.068× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 4/4 pairs. Median ratios were 1.085× for wall
time and 1.213× for CPU time. The final combination reduced
wall time and CPU time in both orders for each input.

## Local diagnostic checks

Two instrumented builds compared 1,600,003 ranked placements
per alphabet with an earlier scalar implementation. All 48 ranked
records and one exploratory position matched, including scores and
ordinals. Both alignments extend beyond one lane accumulation group.
The mixed-rate unit test now has 8,193 leaves and hence 16,385 nodes.
It checks protected and pruned placements with a padded final group
against unfiltered scores.
