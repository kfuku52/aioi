# Skipping inactive protein subtrees on repeated SPR panels

30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20

## What is safe to omit

An eight-worker LG+R4 transfer scan repeatedly reads path scales to
validate its bounds. Store a complete table if it fits the existing
256 MiB allowance. A partial final block occupies a full eight sites.
Allocation failure uses the original block calculation. Each repeated
run with the table reused 49,728 blocks on these two alignments.

The [source cache](lg-source-bank-20261230.md) already stores full
projections of many smaller subtrees. A postorder interval needs no
work if its root has a published projection for this block and it
contains neither cut child nor any surviving target. Both children
of every cut and all surviving targets, including protected ones,
remain marked. The last marked position suffices to test an interval
in the sparse walk. Earlier restored regions have no live edge.
Never trim a walk that still has to compute the interior scales.

Charge the postorder index against the existing 6 GiB source cache.
Admission still needs the guarded repeat pass, saved roots, completed
hints, eight requested workers and at least 120,000 requested moves.
The cache publishes rows only at a successful preparation boundary.

Tests poison skipped scratch, check exact scores and rejection bounds,
exercise cancelled preparation and retry, and deny the scales table.
The instrumented fixture recorded 376,272 full hits, 59,393 midpoint
hits and 147,676 omitted tip visits. Both stages passed 121/121 Mac
Release and 92/92 Shirokane Release tests each. Both sets of 560 fresh
[five-method controls](../five_method_comparison.md) matched the
reference scientific records. Those small DNA controls use the fallback.

## Shirokane

Use the [paired searches](lg-source-bank-20261230.md#paired-searches)
on simulated Mosaic and Skew (10,000 tips, 1,000 species, 768 amino
acids), fixed root, positive transfer, η fixed to zero, eight pinned
workers, GCC 13.2 Release, local XFS, GNU time. Each run had a ceiling
of 84,021,000 evaluations, one unrestricted round and 6,500 s.
Round time spans primary search start to end. RF is the unnormalized
unrooted split distance to the simulated tree.

A is the [direct tip writer](lg-tip-writes-20261230.md) at `a441cc84`
(build 137598954). S adds scales at `5fc6faa6` (137599050). B adds
interval trimming at `6d030e14` (137599064). The integrated source
`83089ff1` also carries the ARM tip vectorization outside this x86 path.
Of the 12 pairs, 137599051.3 and 137599424.1, .2 and .4 used EPYC 9654.
The other eight used Xeon 6966P-C.

### Scales alone, A versus S

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599051.1 | Mosaic LG+R4 | AB | 643.62 / 729.72 | 2459.26 / 2444.60 | 13.348 / 13.460 | 506.07 / 591.59 | -4247381.512406 | 186 |
| 137599051.2 | Mosaic LG+R4 | BA | 651.84 / 660.99 | 2580.83 / 2543.95 | 13.345 / 13.462 | 520.91 / 526.79 | -4247381.512406 | 186 |
| 137599051.3 | Skew LG+R4 | BA | 930.60 / 911.52 | 2472.89 / 2435.33 | 13.238 / 13.348 | 721.33 / 704.91 | -4184075.509149 | 446 |
| 137599051.4 | Skew LG+R4 | AB | 569.52 / 523.53 | 2020.99 / 1951.35 | 13.233 / 13.345 | 429.33 / 393.08 | -4184075.509149 | 446 |

CPU fell 1.66% across four improvements, elapsed time rose 1.08%
(two improvements) and midpoint time was flat. The table enables
trimming during the repeated scale check.

### Trimming, S versus B

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599130.1 | Mosaic LG+R4 | AB | 710.73 / 639.14 | 2455.78 / 2196.68 | 13.457 / 13.456 | 562.27 / 492.00 | -4247381.512406 | 186 |
| 137599130.2 | Mosaic LG+R4 | BA | 563.74 / 533.27 | 2207.40 / 1992.58 | 13.458 / 13.460 | 438.04 / 396.28 | -4247381.512406 | 186 |
| 137599130.3 | Skew LG+R4 | BA | 578.54 / 541.44 | 1982.09 / 1747.60 | 13.343 / 13.344 | 445.93 / 395.46 | -4184075.509149 | 446 |
| 137599130.4 | Skew LG+R4 | AB | 584.81 / 485.73 | 2109.09 / 1781.56 | 13.347 / 13.346 | 440.86 / 348.99 | -4184075.509149 | 446 |

All four pairs used less elapsed time (9.77% aggregate), CPU
(11.83%) and midpoint time (20.17%).

### Both changes, A versus B

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599424.1 | Mosaic LG+R4 | AB | 1531.28 / 1260.20 | 4103.73 / 3101.37 | 13.353 / 13.468 | 1245.83 / 979.03 | -4247381.512406 | 186 |
| 137599424.2 | Mosaic LG+R4 | BA | 1027.28 / 960.56 | 2785.01 / 2503.14 | 13.355 / 13.465 | 808.60 / 745.84 | -4247381.512406 | 186 |
| 137599424.3 | Skew LG+R4 | BA | 535.30 / 504.68 | 1984.67 / 1716.64 | 13.229 / 13.342 | 398.45 / 366.16 | -4184075.509149 | 446 |
| 137599424.4 | Skew LG+R4 | AB | 1429.83 / 756.41 | 2533.66 / 2153.48 | 13.236 / 13.350 | 1160.14 / 527.35 | -4184075.509149 | 446 |

Wall time fell from 4,523.69 to 3,481.85 s (23.03%), CPU from
11,407.07 to 9,474.63 s (16.94%) and midpoint time by 33.81%.
All four improved. Peak RSS rose from 13.355 to 13.468 GiB.
Shared load varied. Excluding the largest elapsed difference
(137599424.4) gives 11.91% less elapsed time and 17.49% less CPU.
These separate contrasts use different hosts and cannot be added.

All 24 runs reached the evaluation ceiling (exit 6). Missing, failed
and timed-out runs were zero. Each pair agreed on sequence,
reconciliation and joint scores, tree with lengths, RF, search trace,
fitted parameters and reconciliation digest. Mutual RF was zero.
These prefixes do not establish a time to convergence.

## Mac

Apple M2 Max, eight workers and 16,021,000 evaluations per arm,
A versus B before the separate NEON tip change. Local validation and
other work overlapped. Instructions count retired instructions from
macOS time. Midpoint uses the inclusive sequence scoring timer.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Instructions A / B (billions) | Midpoint A / B (s) | Joint log L |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 410.11 / 410.42 | 891.09 / 845.46 | 13.093 / 8.466 | 6689.97 / 6605.96 | 119.32 / 109.82 | -4247386.035551 |
| Skew | BA | 308.87 / 292.25 | 775.25 / 709.36 | 13.099 / 13.219 | 6183.58 / 6089.01 | 92.92 / 91.80 | -4184095.242109 |
| Mosaic | BA | 376.59 / 358.80 | 871.10 / 814.13 | 13.132 / 13.367 | 6684.84 / 6596.63 | 134.77 / 98.66 | -4247386.035551 |
| Skew | AB | 319.11 / 219.41 | 783.13 / 673.64 | 13.106 / 13.211 | 6183.68 / 6089.36 | 89.26 / 48.90 | -4184095.242109 |

All eight partial runs hit the cap. None failed, went missing or timed
out. Per alignment the score, tree, trace, fitted model, rate matrix,
search record and reconciliation digest agreed in both orders.
Elapsed time fell 9.46%, CPU 8.37%, instructions 1.40% and midpoint
time 19.96%. Maximum RSS rose from 13.132 to 13.367 GiB.
