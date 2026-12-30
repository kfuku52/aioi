# One identity edge in a pair of protein partials

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Kernel and guards

A zero-length edge or a zero-rate category can make one transition
matrix exactly the identity. When both children have partials, keep
the existing shortcut for two identity matrices. With one identity,
project only the other child. Multiply that result by the diagonal
input plus zero. The remaining dot product retains the two ordered
even and odd sums on both NEON and AVX20.

Use the shortcut only for at least eight patterns and disjoint
outputs. Check the 400 matrix coefficients bitwise, ignoring the
padding for compact tips. Require each input on the shortcut side
to be finite, nonnegative and at most two, rejecting negative zero.
The preflight covers the active category range before any write.
A single nonfinite input can contribute through zero coefficients
to every state. Ineligible projections retain the existing kernel.

The regression test includes identities on either side, a late
out-of-range value, subnormals, partial partitions, odd tails,
aliasing, dense matrices and a nearly identity matrix.

## Direct CPU plugin calls

The same host executable drove the installed plugins from source
snapshots `cc41c4c9` and `7d0cc174`. The driver verified the loaded
libraries, ran four categories, 81 and 584 site patterns, unpartitioned
and in eight partitions. CPU-Double on M2 Max and CPU-AVX20-Double
on one pinned Shirokane Xeon core (mjobs 137602133). Input patterns
were deterministic, with a separate signed-zero and subnormal pass.
The byte digests for 532,000 output doubles agreed between arms
within each pass and platform. Each timed process checked the
output of the call immediately before its repetition loop.

After a warm-up pair, each case used eight alternating AB and BA
pairs with floor(100,000 / patterns) updates per measurement.
The Mac repeat reversed the starting order. Times sum over both
widths and partition modes. CPU wins count paired sums.

| CPU | Matrices | Wall s | CPU s | CPU change | CPU wins |
| --- | --- | ---: | ---: | ---: | ---: |
| M2 Max | Two dense | 1.9747 → 1.2870 | 0.8627 → 0.8141 | -5.63% | 6/8 |
| M2 Max | Left identity | 1.9786 → 0.8780 | 0.8201 → 0.5173 | -36.92% | 8/8 |
| M2 Max | Right identity | 2.2473 → 1.1601 | 0.8401 → 0.5339 | -36.45% | 8/8 |
| M2 Max | Both identity | 0.4305 → 0.5217 | 0.1879 → 0.2052 | 9.16% | 2/8 |
| M2 Max | One left category | 2.4373 → 1.7407 | 0.8669 → 0.7668 | -11.54% | 7/8 |
| M2 Max reversed | Two dense | 1.1692 → 1.0993 | 0.8349 → 0.8497 | 1.78% | 3/8 |
| M2 Max reversed | Left identity | 1.0681 → 0.7675 | 0.8361 → 0.5342 | -36.11% | 8/8 |
| M2 Max reversed | Right identity | 1.0957 → 0.6982 | 0.8245 → 0.5346 | -35.16% | 8/8 |
| M2 Max reversed | Both identity | 0.2462 → 0.2522 | 0.1911 → 0.1927 | 0.81% | 3/8 |
| M2 Max reversed | One left category | 0.9891 → 1.2086 | 0.8463 → 0.7810 | -7.73% | 8/8 |
| Xeon 6966P-C | Two dense | 0.8686 → 0.8628 | 0.8614 → 0.8555 | -0.69% | 7/8 |
| Xeon 6966P-C | Left identity | 0.8683 → 0.5222 | 0.8617 → 0.5180 | -39.89% | 8/8 |
| Xeon 6966P-C | Right identity | 0.8688 → 0.5209 | 0.8624 → 0.5168 | -40.07% | 8/8 |
| Xeon 6966P-C | Both identity | 0.2397 → 0.2426 | 0.2381 → 0.2410 | 1.20% | 1/8 |
| Xeon 6966P-C | One left category | 0.8684 → 0.7748 | 0.8619 → 0.7693 | -10.75% | 8/8 |

Pooling left and right identity cases, CPU fell 36.69% and 35.64%
on the two Mac panels and 39.98% on the Xeon. The two-identity
control ran 9.16% slower in the first Mac panel and 0.81% slower
in the repeat. Its shortcut precedes the new branch. Whole-process
elapsed times on the shared Mac were particularly variable.

## Triphyophyllum comparisons

Each arm used the [same input and search settings](lg-identity-partials-20261230.md#three-triphyophyllum-protein-alignments)
on three LG+R4 families with DTLX ML, eight threads, all roots,
automatic η, one round and a ceiling of 10¹² evaluations. Each
Shirokane arm had a 1,800 s external limit. Snapshots as above,
GCC 13.2 builds 137601992 and 137602032, mjobs 137602069. Mac
Apple Clang 21 used the same CLI with different plugins. Both
runners verified the CPU libraries actually loaded.

The two orders per row are summed for time and instruction counts.
RSS is the high-water mark. Sequence time is exclusive. Evaluation
counts and scores are per fit. All 24 fits stopped at the round cap.
No normal stops, missing runs, failures or timeouts. In all 12
pairs the fitted scores, trees, evaluation counts and search trace
agreed. Each mutual RF was zero.

| CPU | OG | Pairs | Wall s | CPU s | Peak MiB | Sequence s | Instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shirokane | 35 | 2/2 | 128.29 → 122.85 | 258.08 → 245.06 | 805 → 804 | 65.57 → 59.78 | — | 105510 | -15795.100497 |
| Shirokane | 65 | 2/2 | 74.34 → 69.63 | 159.77 → 153.86 | 1659 → 1661 | 96.43 → 89.28 | — | 65190 | -61135.821324 |
| Shirokane | 42 | 2/2 | 71.30 → 71.05 | 138.45 → 135.75 | 630 → 632 | 20.33 → 21.23 | — | 93251 | -81424.404382 |
| M2 Max | 35 | 2/2 | 123.34 → 110.84 | 152.84 → 141.19 | 959 → 1000 | 75.50 → 68.90 | 1944 → 1909 | 105510 | -15795.100498 |
| M2 Max | 65 | 2/2 | 103.37 → 86.02 | 170.14 → 156.22 | 2069 → 1975 | 63.44 → 55.08 | 1631 → 1561 | 65109 | -61135.821330 |
| M2 Max | 42 | 2/2 | 88.96 → 92.14 | 132.81 → 132.87 | 753 → 818 | 40.79 → 41.26 | 1631 → 1607 | 93261 | -81424.404382 |

The six pairs on Shirokane totaled 273.93 → 263.53 s (−3.80%)
and 556.30 → 534.67 CPU s (−3.89%). All three families used less
CPU in aggregate, though only three individual pairs improved on
wall time. The six Mac pairs totaled 315.67 → 289.00 s (−8.45%)
and 455.79 → 430.28 CPU s (−5.60%). OG0000042 on the Mac used
slightly more time. These fixed-round timings do not measure
convergence.

Release CTest passed 121/121 on the Mac in 324.24 s and 92/92
on Shirokane in 324.60 s. Mac ASan and UBSan passed both exact
kernel tests, including stack-use-after-return detection.
The [registered comparison](../five_method_comparison.md)
finished 560/560 fresh fits with unchanged results.
