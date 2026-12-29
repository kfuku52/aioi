# Reusing target coefficients for large positive-transfer SPR searches

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## From the target to the cut

For outside weights p, cut partials x and target partials y, the
ordinary score forms the DTL source S(x,y) and then evaluates
pᵀS(x,y). The equivalent xᵀoutside_source(p,y) permits reuse of
one vector per target across different cuts. We use the coefficients
before the transposed solve. Both the outside weights and the
target partials must be unchanged. Existing exact dot hits take
precedence. The cut, target, outside and ascertainment scales are
still added in the original order.

Moving the cut's transfer term across the dot can expose cancellation
in its original recipient mean. We recompute this mean with positive
disjoint sums. Differences above 1e-11 of that mean are restored as
individual donor terms pᵢ Tᵢ yᵢ Δᵢ. If the cut needs over 16 of them,
the sum of absolute corrections exceeds 0.001 of the dot, or the result
is nonfinite or at most 1e-200, we retain the ordinary evaluation.
The timing counter `spr_dtl_weighted_targets` records successful uses.

Admission requires a positive-transfer unrestricted stream with
eight workers, at least 8,191 gene nodes, 511–4,095 species states,
an allowance of 128 moves per gene node, default floating-point
controls and no explicit memory plan. The new optional table uses
up to 384 MiB. A failed allocation leaves ordinary scoring available.
Tests cover the independent reference, table allocation failure and
a memory plan installed between refills.

## Alternatives

Two preliminary implementations used the same late intervals as
the Mac comparison below on Shirokane. The two-vector calculation
(job 137599137) saved 17.84% CPU with 609 MiB higher peak RSS.
A single vector without the correction guard (137599138) saved
40.49% CPU with 305 MiB higher peak RSS. We retained one vector
with the guard and tested it over the full streams.

## Ordered DTL scores

We used the [positive-transfer driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
on Mosaic and Skew. Each has 10,000 gene tips, 1,000 species and
known mapping. Use the saved positive D, T and L rates and eight
workers. Capture every binary64 log likelihood in order. Compare
corresponding values directly and hash each stream. The driver
checks the 682 remaining Mosaic moves at scalar handoff, outside
the block comparison.
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. The largest absolute
log-likelihood difference was 1.091e-11.
Total wall time fell 19.16% and CPU time fell 39.28%.
Retired instructions fell 40.07%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 67.47 / 65.13 | 166.35 / 103.98 | 548.64 / 834.91 | 940.46 / 567.50 | 7.276e-12 |
| Skew | BA | 30.87 / 23.55 | 72.30 / 42.02 | 457.28 / 763.94 | 413.50 / 243.93 | 1.091e-11 |
| Mosaic | BA | 63.38 / 46.72 | 164.52 / 98.95 | 548.44 / 835.98 | 940.35 / 567.32 | 7.276e-12 |
| Skew | AB | 35.52 / 24.05 | 74.70 / 45.22 | 439.95 / 743.47 | 413.71 / 244.18 | 1.091e-11 |

Shirokane job 137599185 compared source snapshots `b98e25d8` and
`2785d625` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 656.97 / 581.34 | 2042.64 / 1527.98 | 759.91 / 1070.38 | 1198.33 / 1499.22 |
| Skew | BA | 398.74 / 355.21 | 1104.40 / 794.99 | 688.05 / 993.38 | 1156.55 / 1393.09 |

Of 798,978,972 comparisons, 573,241 differed in binary64.
The maximum absolute log-likelihood difference was 7.276e-12.
Total wall time fell 11.29% and CPU time fell 26.19%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `c313fa46d8f007909b9e8da32fc25d832248401c462ccd7365a20fae99ad60f6`
- Skew `8464d501d5ecf03c71d0c1c3099ab7ff93bce52d5bf873fe7a413bce80a1cce4`

## Paired 10k searches

Shirokane used the two simulated gapped families Mosaic and Skew.
Each contains 10,000 gene tips from 1,000 species, 1,536 nucleotides
or 768 amino acids. Each task ran both arms successively on the same
eight pinned cores with GCC 13.2 Release, local XFS, GNU time and
seed zero. AB and BA reverse the execution order. Wall and process
CPU include initialization, branch and model fitting, the tree scan
and final reporting. Peak RSS is the largest recorded process value.
Round time spans `round_start` through `search_end` of the primary
search. RF to truth counts unrooted
split differences. In each comparison A is the input snapshot and B
is the change under test.

Use the [fitted inputs](lg-cut-balance-20261229.md#paired-cluster-runs)
with DTLX, ML fitting, positive transfer, fixed root, η fixed
at zero, traceback off and unrestricted SPR. Disable batching,
staging, the extra FreeRate scale step and sequence seeding. GTR+R4 has a one-round cap with
420 million evaluations and a 19,000 s external ceiling. LG+R4 uses
a prefix of 84,021,000 evaluations and a 6,500 s ceiling.
All 16 runs reached their intended cap with partial status (exit 6),
zero timeouts, failures or missing results and zero normal stops.
The DNA jobs completed one scan. The protein jobs stopped inside it.
These timings cannot establish convergence speed or the cost of
searching over roots and η.

The readout verifies each input and output inventory and compares
trees, substitution matrices, reconciliation state, objective
components, search records and trace hashes. All eight pairs agree
exactly with mutual RF zero. The CPU and wall changes below use the
sums over four pairs per model. They are incremental and subject to
other work on the nodes.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599186.1 | Mosaic GTR+R4 | BA | 1054.98 / 905.27 | 3016.58 / 2457.25 | 11.586 / 11.889 | 905.65 / 761.21 | -4897168.248389 | 142 |
| 137599186.2 | Mosaic GTR+R4 | AB | 1574.89 / 1522.14 | 4366.93 / 3728.69 | 11.596 / 11.892 | 1356.99 / 1286.34 | -4897168.248389 | 142 |
| 137599186.3 | Skew GTR+R4 | AB | 736.35 / 666.62 | 2113.87 / 1743.34 | 11.508 / 11.805 | 591.01 / 522.73 | -4839774.681974 | 324 |
| 137599186.4 | Skew GTR+R4 | BA | 716.48 / 652.06 | 2021.37 / 1718.61 | 11.508 / 11.810 | 575.45 / 510.71 | -4839774.681974 | 324 |
| 137599187.1 | Mosaic LG+R4 | AB | 1399.77 / 1412.82 | 4552.64 / 4283.80 | 7.549 / 7.849 | 1209.62 / 1201.88 | -4247381.512406 | 186 |
| 137599187.2 | Mosaic LG+R4 | BA | 1074.88 / 1068.71 | 3772.25 / 3925.55 | 7.541 / 7.837 | 927.60 / 934.21 | -4247381.512406 | 186 |
| 137599187.3 | Skew LG+R4 | BA | 1292.68 / 1255.49 | 3970.76 / 3786.57 | 7.444 / 7.745 | 1078.23 / 1053.71 | -4184075.509149 | 446 |
| 137599187.4 | Skew LG+R4 | AB | 1472.65 / 1333.11 | 4159.57 / 3859.86 | 7.445 / 7.743 | 1263.70 / 1118.49 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −8.24% | 4/4 | −16.24% | −10.15% | −14.73% | 11.596 / 11.892 |
| LG+R4 | −3.24% | 3/4 | −3.64% | −3.81% | −31.37% | 7.549 / 7.849 |

Builds 137598733 and 137599184 produced A and B. DNA task 2 and
protein tasks 1, 3 and 4 ran on EPYC 9654. The rest ran on Xeon
6966P-C. The new counter recorded 111,091,424 and 92,130,528 weighted
scores on Mosaic and Skew for DNA. It recorded 47,712,786 and
39,192,182 in the corresponding protein prefixes. Counts repeated in
both orders. On the protein inputs, one Mosaic pair ran 0.93% slower.
Exclusive search time fell in all eight pairs. It includes time in
the DTL scorer. It also includes other work outside named child phases.

## Verification

The Mac Release build passed 121/121 CTests with the independent
references enabled. Shirokane build 137599184 passed 92/92.
The Mac AddressSanitizer and UndefinedBehaviorSanitizer build passed
`spr_dtl_neighborhood`, `candidate_dp_correctness` and `spr_stream_correctness`.
The Mac sanitizer check also included the larger refill change.
The [registered control](../five_method_comparison.md) completed
560/560 fresh fits and matched all scientific records. These small
controls do not enter the large coefficient-table path.
