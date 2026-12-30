# Reusing bounded outside messages and checking transfer adjoints

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## What changed

1. For a [rejoin below an unchanged subtree](dtl-outside-rejoin-20261230.md),
   allow at most 1e-10 relative error in **each** normalized component
   in place of 1e-12. Zeros must match. The score at the meeting
   node and the actual path scale stay in use. Only descendants may
   use the original table. In exact arithmetic, applying a common
   nonnegative linear map preserves the componentwise bounds. The
   measurements below include rounding over the entire path.
2. For the optional graft adjoint on Linux x86-64 GCC Release,
   try the reverse solve with binary64 gains and reciprocals. Evaluate
   the residual of the original transposed equations in extended
   precision. Accept only if its maximum absolute component is at most
   1e-13 times the largest right-hand side component. If this fails,
   run the full extended solve with the ordinary 1e-12 check. This
   verifies the residual. It does not bound forward error for every
   possible conditioning of the system.

Use the binary64 proposal only for 1,023–4,095 states, a finite
nonnegative right-hand side of maximum at least 1e-100, the usual x87
and SSE controls and no explicit memory plan. The factorization
keeps extended coefficients. Factor copies detach before writing to
the scratch arrays. Missing work space or a gain too large to narrow
leaves the ordinary solver available. The general transposed solve
keeps its original tolerance.

## Ordered DTL scores

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. The largest absolute
log-likelihood difference was 7.276e-12.
Total wall time fell 4.58% and CPU time fell 7.19%.
Retired instructions fell 8.30%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 7.96 / 7.60 | 23.05 / 21.79 | 881.20 / 881.70 | 130.29 / 121.02 | 7.276e-12 |
| Skew | BA | 7.13 / 6.27 | 20.65 / 18.84 | 777.89 / 775.47 | 111.03 / 100.26 | 7.276e-12 |
| Mosaic | BA | 11.08 / 11.33 | 22.96 / 21.64 | 879.20 / 882.75 | 130.32 / 121.03 | 7.276e-12 |
| Skew | AB | 11.14 / 10.40 | 20.69 / 18.80 | 777.05 / 779.84 | 110.99 / 100.26 | 7.276e-12 |

Shirokane job 137600287 compared source snapshots `51924cdb` and
`ebc5c3fc` on eight pinned EPYC 9654 cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 241.43 / 195.03 | 730.31 / 651.93 | 1092.26 / 1091.67 | 553.94 / 263.94 |
| Skew | BA | 180.49 / 147.91 | 561.16 / 484.02 | 1011.96 / 1011.73 | 219.82 / 114.68 |

Of 798,978,972 comparisons, 12,022 differed in binary64.
The maximum absolute log-likelihood difference was 8.731e-11.
Total wall time fell 18.72% and CPU time fell 12.04%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `bb57527a6eab5595692c16d19838b1005198ca941fd31bf6e816ab0c351e1759`
- Skew `e3270e4315c3135752d024956e52153f4e6ada50cfbbd9a92d1f6c2ff75c39c0`

## Additional x86 proposal

Job 137600338 ran the same full-stream comparison from `ebc5c3fc` to
`68654af7` on EPYC 9654. Both pairs finished. The Mac uses the
ordinary solver and has no timing for the x86 proposal.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 215.61 / 186.57 | 698.73 / 583.63 | 1091.45 / 1090.48 | 314.54 / 367.87 |
| Skew | BA | 176.17 / 156.41 | 515.45 / 442.93 | 1012.53 / 1013.26 | 322.45 / 349.52 |

The second change reduced elapsed time by 12.46% and CPU by 15.45%.
Of 798,978,972 comparisons, 740 Mosaic scores and 35,623 Skew scores
differed, with maximum absolute difference 7.276e-12. None differed
by more than 1e-8. These two experiments use different processes
and baselines. Their percentages cannot be added.

SHA-256 for the second Linux streams

- Mosaic `8de34323c3b9a75a9c08533701f7662add33d85e2ea2a5fc8b25ba6b0a9cbfdb`
- Skew `f89a307b3aefdb01c44d9ef3b3bd497c17ca661465c65e092f799272296f8d4c`

## Paired 10k searches

We used the [same two-cohort protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with Linux source snapshots `51924cdb` and `68654af7`. Each job ran both
arms in succession on eight pinned cores. These are positive-transfer
DTLX fits at fixed root and η zero. All 16 runs reached their
intended caps, with eight GTR+R4 first-round limits and eight LG+R4
prefixes of 84,021,000 evaluations. All were partial by design.
Normal stops, failures, timeouts and missing results were zero.
The external ceilings were 19,000 and 6,500 seconds respectively.
Reported likelihoods, trees, model, reconciliation state and
search traces agreed within every pair. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137600607.1 | Mosaic GTR+R4 | BA | 540.17 / 517.00 | 1412.73 / 1324.36 | 11.908 / 11.909 | 390.26 / 359.80 | -4897168.248389 | 142 |
| 137600607.2 | Mosaic GTR+R4 | AB | 859.95 / 820.16 | 2099.03 / 1929.76 | 11.911 / 11.911 | 608.28 / 562.42 | -4897168.248389 | 142 |
| 137600607.3 | Skew GTR+R4 | AB | 517.89 / 465.27 | 1321.30 / 1239.09 | 11.824 / 11.828 | 367.41 / 317.30 | -4839774.681974 | 324 |
| 137600607.4 | Skew GTR+R4 | BA | 829.11 / 874.95 | 2058.96 / 2059.60 | 11.830 / 11.833 | 597.54 / 585.96 | -4839774.681974 | 324 |
| 137600608.1 | Mosaic LG+R4 | AB | 1710.42 / 1719.87 | 4731.95 / 4979.05 | 7.865 / 7.864 | 1471.29 / 1490.08 | -4247381.512406 | 186 |
| 137600608.2 | Mosaic LG+R4 | BA | 1045.81 / 1047.79 | 3885.41 / 3801.03 | 7.857 / 7.854 | 897.05 / 889.80 | -4247381.512406 | 186 |
| 137600608.3 | Skew LG+R4 | BA | 1316.53 / 1737.33 | 3741.41 / 4128.81 | 7.763 / 7.761 | 1083.38 / 1424.77 | -4184075.509149 | 446 |
| 137600608.4 | Skew LG+R4 | AB | 979.30 / 880.63 | 3159.58 / 3025.40 | 7.756 / 7.759 | 802.46 / 731.85 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −2.54% | 3/4 | −4.92% | −7.03% | −20.56% | 11.911 / 11.911 |
| LG+R4 | +6.60% | 1/4 | +2.68% | +6.64% | −10.56% | 7.865 / 7.864 |

These snapshots isolate the two DTL changes on an earlier sequence
scorer. Build 137600033 provided A and 137600336 provided B. DNA
tasks 2 and 4 and protein tasks 1 and 3 ran on EPYC 9654, the rest
on Xeon 6966P-C. The new counters recorded 1,452,473 accepted
proposals out of 1,452,473 checks for DNA and 315,319 out of
315,319 for protein.

The exclusive search interval includes reconciliation and unclassified
search work. It fell in all eight comparisons. The protein run as a
whole was slower in three pairs and by 6.60% in aggregate. Its unchanged
sequence midpoint phase took 3,972.40 versus 4,268.64 s across the
four pairs. Task 137600608.3 alone added 420.80 s elapsed. Other work
on that task's cores averaged 3.47 versus 4.64 busy cores. These
measurements include shared-load effects. The evidence for adoption
is the improvement in both direct score-stream tests and the DTL
portion of the searches. A whole-fit protein speedup remains unproven.

## Checks

The direct solver test covers known solutions, factor copies and an
explicit memory plan. A child with diagonal 49 and incoming weight
49 × 2²⁰ needs a fresh extended solve after the reciprocal proposal
misses the residual check. The test verifies the exact result and
the rejected proposal on eligible builds.

Mac Release CTest passed 121/121 for each change. Shirokane builds
137600288 and 137600336 passed 92/92 each. The Mac ASan and UBSan
build passed `tree_transfer_correctness` and `spr_dtl_neighborhood`
on the fallback path. Separate [five-method controls](../five_method_comparison.md)
passed 560/560 fresh fits per change, with prior scientific results
preserved. These controls use small inputs.
