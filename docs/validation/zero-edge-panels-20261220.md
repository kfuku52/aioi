# Identify zero-edge placements before the SPR sequence pass

## Algorithm

On an unrestricted scan of a binary tree with a finite starting
score, the existing zero-edge checks identify two cases for which
the inherited sequence score is known.

* If the zero-length path created by a move joins incompatible
  observed states, the sequence log likelihood is negative infinity.
* A rearrangement within a connected component of zero-length edges
  preserves its sequence score.

Use these results before computing partial likelihoods for the
other placements. Compact the moves and their individual score
floors together. Scatter the remaining results into the original
panel order before reconciliation and ranking. A missing value
still means a site-block upper bound removed the placement. A
negative infinity is an explicit score. All positions retain their
original evaluation and ranking indices. Potential improvements
continue to use the ordinary recheck. The post-fit replay and
search budgets are unchanged.

This path requires the adaptive midsize screen at η = 0, 400–999
tips, an available sequence and reconciliation batch, refinements
and no explicit memory limit. Only the initial scoring pass can
use the shortcut.

## Protocol

Use the [ten real gene families](../../benchmarks/streamed_spr/zero_length_20261219.json)
from the Triphyophyllum–Ancistrocladus study on Shirokane, December
20 JST. A is the control and B resolves zero edges first. One
allocation per pair, eight bound Arm Neoverse-N1 cores, GCC 13.2
Release, aioi 0.1.57-dev. Both ran GTR+R4 or LG+R4 from the same
starting tree with positive branches. They estimated DTLX with
automatic η, all roots, adaptive SPR and a gain threshold of one.
Both panels use the same pilot binaries. Each timing is a new run.

Ratios divide A by B. Other cores estimates competing work. Peak
MiB is process RSS. The SPR timer covers midpoint scoring. Both
likelihood differences are B minus A. RF is the unrooted split
distance between results or to the supplied start. The true trees
are unknown. Results collected by 07:14 JST follow.

### Three larger families

Up to 10,800 s, 10¹² evaluations and 100,000 rounds per search.
Only the pairs reaching the search stopping rule support elapsed
time comparisons to convergence.

Build 136552776, 5/6 pairs verified. Binaries `1aa614244c00409f` → `5e8867ec12bc742c`.

| Job | Input | Tips | Model | Order | Wall s | CPU s | SPR s | Peak MiB | Other cores | Ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136552778.1 | OG0000042 | 502 | GTR+R4 | BA | 1,837.01 → 1,841.98 | 7,855.32 → 7,851.35 | 147.06 → 147.32 | 920.38 → 920.56 | 0.27 → 0.26 | 0.997× |
| 136552778.2 | OG0000042 | 502 | LG+R4 | BA | 1,895.52 → 1,889.60 | 6,321.04 → 6,281.74 | 724.08 → 719.10 | 1,318.81 → 1,319.00 | 0.92 → 0.86 | 1.003× |
| 136552779.3 | OG0000038 | 524 | GTR+R4 | AB | 3,669.32 → 3,692.93 | 9,593.25 → 9,601.03 | 786.90 → 799.12 | 1,279.38 → 1,279.75 | 0.20 → 0.49 | 0.994× |
| 136552780.5 | OG0000035 | 600 | GTR+R4 | BA | 2,395.84 → 2,237.80 | 2,787.44 → 2,151.04 | 482.05 → 327.22 | 785.81 → 786.06 | 3.92 → 3.92 | 1.071× |
| 136552780.6 | OG0000035 | 600 | LG+R4 | BA | 3,362.88 → 2,862.36 | 12,713.52 → 9,157.78 | 1,710.09 → 1,216.75 | 1,645.62 → 1,645.75 | 0.45 → 0.44 | 1.175× |

| Job | Evaluations | Joint log L | Δ sequence | Δ reconciliation | RF pair | RF start | RF truth | Trace | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 136552778.1 | 16,504,241 | -154,238.98012185 | +0.00000000 | +0.00000000 | 0 | 634 | — | Exact | two-small-unrestricted-spr-rounds |
| 136552778.2 | 10,833,897 | -80,258.70218569 | +0.00000000 | +0.00000000 | 0 | 542 | — | Exact | two-small-unrestricted-spr-rounds |
| 136552779.3 | 40,369,870 | -159,580.99325325 | +0.00000000 | +0.00000000 | 0 | 940 | — | Exact | two-small-unrestricted-spr-rounds |
| 136552780.5 | 23,305,706 | -20,389.76419756 | +0.00000000 | +0.00000000 | 0 | 1056 | — | Exact | two-small-unrestricted-spr-rounds |
| 136552780.6 | 13,862,221 | -14,711.27099411 | +0.00000000 | +0.00000000 | 0 | 968 | — | Exact | two-small-unrestricted-spr-rounds |

Awaiting a verified pair

- 136552779.4 (og). A normal (10,191.87 s, 1,982 MiB), B running.


OG0000035 had the largest benefit among the first five complete
pairs. Elapsed time fell by 6.6% for DNA and 14.9% for protein.
CPU time fell by 22.9% and 28.0% respectively. For the two
OG0000042 pairs and OG0000038 DNA, wall time changed by less
than 0.7% in either direction. The benefit depends on the
number of conflicts and equivalent zero-edge placements.
B recorded 3,618,852 conflicts and 1,219,348 neutral rechecks
on OG0000035 DNA. On OG0000038 DNA it recorded 3,714 conflicts
and 3,847 neutral rechecks. The conflict counter can increase
because the zero-edge test now runs before the upper bound.
These are counts over the full search, including repeated visits.

### Seven more families

Up to two million evaluations, 2,700 s and 100,000 rounds. These
are partial searches.

Build 136552776, 0/14 pairs verified.

Awaiting a verified pair

- 136562566.7 (og). queued or awaiting the first record.
- 136562566.8 (og). queued or awaiting the first record.
- 136562567.9 (og). queued or awaiting the first record.
- 136562567.10 (og). queued or awaiting the first record.
- 136562569.11 (og). queued or awaiting the first record.
- 136562569.12 (og). queued or awaiting the first record.
- 136562570.13 (og). queued or awaiting the first record.
- 136562570.14 (og). queued or awaiting the first record.
- 136562571.15 (og). queued or awaiting the first record.
- 136562571.16 (og). queued or awaiting the first record.
- 136562573.17 (og). queued or awaiting the first record.
- 136562573.18 (og). queued or awaiting the first record.
- 136562574.19 (og). queued or awaiting the first record.
- 136562574.20 (og). queued or awaiting the first record.


## Verification

For matched endpoints the fitted model, tree with lengths, final
likelihoods, action trace and number of evaluations agreed. The
independent BEAGLE verifier checked each distinct endpoint to
within 10⁻⁸. The Linux pilot passed all 79 native tests. The
integrated Apple Release build passed 113/113 tests including
DNA and protein mixtures of conflicts, neutral moves and unresolved
placements. A separate [five-method comparison](../five_method_comparison.md)
verified all 560 records and 336 fitted states and traces.
