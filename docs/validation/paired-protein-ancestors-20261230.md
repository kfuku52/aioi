# Project two adjoining amino acid sites at unscored ancestors

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Implementation

The outside traversal for a cut can visit an ancestor solely to
propagate a conditional likelihood. For this case, multiply each
of two parent rows by its sister and share the transition loads
across both projections. Vector lanes span the 20 parent states
in groups of 8, 8 and 4. Each site retains its exponent and adds
the 20 child terms in order. This uses the existing ordered protein
dispatch on Linux x86-64 GCC 13 with AVX-512F. Identity edges,
a final odd site, scored targets and other backends retain their
previous paths.

## Fixed scoring checks

The [515-pattern fixture](wide-protein-spr-20261230.md#fixed-10k-scorer)
ran on eight pinned Xeon 6966P-C cores. In 137601976 the driver
ran ABCDDCBA. The repeat 137602210 used BAAB. All 12 processes
finished. Each checked 160,000 binary64 scores and 4,800,000
keep decisions against the same hash pair as the linked reference.
Every measurement used uncontracted arithmetic, verified by
disassembling the objects. Each row totals two processes, except
peak RSS.

| Job | Width | Source | Wall s | CPU s | Peak GiB | Other busy s |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 137601976 | 1 | `dc98da29` | 40.01 | 189.96 | 13.955 | 29.14 |
| 137601976 | 2 | `3553882f` | 37.48 | 187.55 | 13.955 | 18.18 |
| 137601976 | 3 | `de435b44` | 43.81 | 187.48 | 13.955 | 57.66 |
| 137601976 | 4 | `0e6d38e2` | 41.76 | 187.44 | 13.955 | 32.55 |
| 137602210 | 2 | `3553882f` | 41.33 | 195.64 | 13.955 | 44.22 |
| 137602210 | 1 | `dc98da29` | 44.60 | 195.06 | 13.955 | 45.85 |

Two sites used less wall time in both experiments. CPU was
similar, improving in the first and rising slightly in the second.
The larger groups lost wall time and remain experimental.

## Fitted 10,000-tip LG+R4 searches

A and B used builds 137602032 and 137602264, source snapshots
`7d0cc174` and `2ff43e54`. The [paired protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
used eight pinned cores and positive-transfer DTLX at fixed root
and η zero. Shirokane mjobs 137602265 limited each arm to 6,500 s.
All eight fits reached 84,021,000 evaluations as intended.
All are partial. None failed, timed out, finished normally or are
missing. Each pair agreed on the last reported joint, sequence and
reconciliation scores, model, reconciliation state, tree, search
trace and evaluation count. Mutual RF was zero. The RF column
is raw distance to the simulated tree. Midpoint is the inclusive
scoring time. Other busy seconds estimate CPU activity of concurrent
work on the assigned cores.

| Task | History | Order | Wall s | CPU s | Peak GiB | Midpoint s | Other busy s | Joint log likelihood | RF |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 137602265.1 | Mosaic | AB | 405.21 → 370.41 | 1308.90 → 1255.48 | 26.505 → 26.501 | 217.57 → 179.29 | 1013.31 → 884.85 | -4247381.512406 | 186 |
| 137602265.2 | Mosaic | BA | 391.77 → 416.20 | 1286.44 → 1327.01 | 26.500 → 26.503 | 206.88 → 212.02 | 954.70 → 1050.62 | -4247381.512406 | 186 |
| 137602265.3 | Skew | BA | 332.01 → 352.54 | 1238.71 → 1220.45 | 26.401 → 26.404 | 156.88 → 171.71 | 278.85 → 616.97 | -4184075.509149 | 446 |
| 137602265.4 | Skew | AB | 399.08 → 349.65 | 1336.80 → 1251.67 | 26.404 → 26.402 | 205.91 → 173.17 | 681.49 → 431.01 | -4184075.509149 | 446 |

Wall time fell 1,528.07 → 1,488.80 s (−2.57%), CPU time fell
5,170.85 → 5,054.61 s (−2.25%) and midpoint scoring fell
787.24 → 736.20 s (−6.48%). Both AB trials improved on wall time.
Both BA trials took longer. The other busy times moved with wall
time, so the amount attributable to the code remains uncertain.
Aggregating both orders per input, wall and CPU decreased on both
histories. The fixed-scorer and pooled improvements support using
the two-site code in this narrow case. No estimate of time to
convergence follows from these checkpoints.

Shirokane CTest passed 92/92 in 350.75 s. Mac CTest passed
121/121 in 301.77 s with references. The [five-method control](../five_method_comparison.md)
matched all 560 fresh results. The Mac exercised the fallback.
The same scorer was integrated into `5cd640af` with the separate
DNA identity paths.
