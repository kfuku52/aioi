# Four-rate DNA products for Arm SPR scoring

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Implementation

During two capped GTR+R4 profiles on the M2 Max, the four-state
product appeared at the top of 3,629 sample stacks on OG38 and
945 on OG35. The profiles used 4 ms sampling for 55 s within
each run. They identify a hot function without estimating its
share over an entire search.

Use the [existing protein NEON maximum reduction](arm-protein-products-20261230.md)
for the 16 DNA partials as well. Keep independent maxima for
states 0–1 and 2–3 across rate classes. Recombine them only for
the scaling decision. Preserve the order of the scalar products,
the existing exponent adjustment and the entrywise DNA rescale.
The optimized build guard is unchanged. This change does not
alter x86 dispatch.

## Fixed 10,000-tip scorer

Apple M2 Max, Release, Apple Clang 21, eight workers. A is the
source of `bc087ffd`, B is tree `aed63ddd`. The balanced tree
and randomized four-rate DNA fixture follow `many_core_panels`
in `tests/unit/spr_boundary_tests.cpp`, with seed 197, 0.075 edges,
and 48 or 515 distinct patterns. Take the first 160,000 unrestricted
SPR moves, spanning nine cuts. Score all moves, then filter them
repeatedly. At zero-based move j and pass p, use the first matching
floor below.

- Negative infinity for (j + 71p) mod 8 = 0.
- Exact reference score for (j + 139p) mod 97 = 0.
- Its next larger double for (j + 17p) mod 101 = 0.
- Zero for all remaining moves.

Every retained score must match the exhaustive value bitwise.
Every omitted reference must be strictly below its floor. Check
all reference doubles and mask bytes across arms and repetitions.
Each row sums two processes per arm, with maximum RSS taken across
them. Loop time includes only calls to the filter. Elapsed and
CPU time measure the whole driver including setup and checks.

| Patterns | Passes | Order | Wall s | CPU s | Instructions (10⁹) | Peak GiB | Loop s |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 515 | 8 | ABBA | 10.97 / 10.99 | 53.24 / 47.78 | 265.52 / 229.19 | 3.204 / 3.207 | 8.50 / 8.29 |
| 515 | 12 | BAAB | 15.77 / 15.03 | 69.21 / 64.17 | 337.90 / 291.07 | 3.219 / 3.217 | 13.13 / 12.60 |
| 48 | 24 | ABBA | 2.68 / 2.86 | 10.60 / 9.87 | 56.74 / 48.93 | 0.607 / 0.613 | 2.06 / 2.25 |
| 48 | 24 | BAAB | 2.13 / 2.02 | 9.78 / 9.13 | 56.73 / 49.00 | 0.604 / 0.606 | 1.57 / 1.47 |
| 515 | 12 | ABBA | 11.07 / 10.76 | 62.71 / 59.24 | 339.62 / 292.10 | 3.207 / 3.215 | 8.97 / 8.79 |

All 20 processes passed. All five panels used fewer instructions
and less CPU, with reductions of 13.6–14.0% and 5.5–10.3%,
respectively. Elapsed time improved in three panels. Both orders
with 515 patterns and 12 passes improved in CPU and elapsed time.
The 48-pattern results differed in direction by run order.
Other validation work ran concurrently.

## Ten real families

The [one-round settings](triphy-first-round-20261230.md#independent-apple-silicon-check)
are unchanged. Reverse the order of the ten OGs and interchange A
and B for each OG in the second panel. Each row below sums both
orders. Sequence time is exclusive, memory is maximum RSS and
counts and joint log likelihoods are per fit.

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 36.92 → 33.97 | 51.80 → 47.73 | 531 → 510 | 15.52 → 14.95 | 162568 | -21924.698171 |
| 38 | 37.90 → 37.65 | 65.16 → 63.63 | 825 → 702 | 12.10 → 12.10 | 157326 | -167035.266939 |
| 43 | 29.87 → 29.35 | 63.33 → 62.19 | 1138 → 1267 | 9.57 → 9.40 | 147911 | -113815.325347 |
| 42 | 25.57 → 25.66 | 44.34 → 43.79 | 614 → 491 | 8.31 → 8.43 | 141372 | -159099.718328 |
| 65 | 18.06 → 17.93 | 37.33 → 36.67 | 793 → 779 | 4.54 → 4.42 | 101118 | -85156.811088 |
| 50 | 41.74 → 41.09 | 92.99 → 91.19 | 1651 → 1617 | 11.21 → 10.98 | 115008 | -340720.648432 |
| 67 | 23.59 → 22.80 | 56.24 → 54.74 | 815 → 850 | 4.16 → 4.00 | 91858 | -274287.730384 |
| 56 | 31.75 → 31.30 | 65.75 → 63.94 | 1487 → 1539 | 8.19 → 8.11 | 125200 | -206330.875293 |
| 57 | 14.80 → 14.22 | 29.05 → 28.03 | 773 → 828 | 3.54 → 3.33 | 129268 | -99492.273185 |
| 68 | 14.43 → 14.61 | 29.55 → 29.14 | 799 → 844 | 3.50 → 3.69 | 103427 | -76832.447852 |

Total elapsed fell 2.90% in the first panel and 1.43% in the
reversed panel. Their combined time fell from 274.63 to 268.58 s
(−2.20%). Wall improved in 13/20 pairs. CPU fell in 20/20,
from 535.54 to 521.05 s (−2.71%). Retired instructions also
fell in 20/20 (−1.29% overall). Peak RSS was 1,651 / 1,617 MiB.
These measurements share the machine with other tests.

All 40/40 fits reached the cap with zero normal stops, failures,
timeouts or missing outputs. All four runs per OG matched on
tree and trace hashes, scores, model, substitution parameters,
reconciliation state, output documents and search summaries.
Mutual RF was zero. The installed binary and CPU plugin inventories
were checked for each arm.

## Verification

The test-only product probe now checks 16 DNA and 80 protein lanes
at ten peak values, including zero, subnormals and both sides of
the scale threshold. A separate sanitizer driver compiled the
product, rescale and probe functions directly from the source and
added 100,000 random DNA sites at seed 152087. Both the exponent
and every output bit matched the entrywise scalar calculation.
These checks passed with ASan and UBSan under Apple Clang 21
and Ubuntu arm64 GCC 13.3.

Release CTest passed 121/121 in 235.58 s on the Mac and 92/92
in 333.08 s on Shirokane x86 (137602775). The
[five-method comparison](../five_method_comparison.md) used
the installed Mac binary. All 560 fresh runs matched the
control on trees, scores, η and accuracy.
