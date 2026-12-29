# Emitting consecutive binary SPR targets

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-08–12, RQ-14 and RQ-20

For an unrestricted binary tree with distinct tip labels, cuts with
nonadjacent targets cannot generate duplicate neighbors. The cursor
now takes whole runs in postorder and stops before a possible NNI,
the suppressed parent, sibling, pruned subtree, root or caller limit.
The existing NNI clade test still decides each adjacent case in order.
The clade-bound cursor shares the same stopping rule. A support mask
keeps its scalar checks. Repeated labels and polytomies still use
canonical subtree tokens. Only cursors that need those tokens allocate
the three arrays. Binary cursors retain the postorder ranks instead.

The unit check alternates reads, appends, skips, materialization and
a copy at a nonzero offset. It uses a mixed comb and balanced tree,
a fingerprint mask of zero and a maximum-size allowance. Both
Release suites passed (Mac 121/121 and Shirokane build 137599468
92/92). The [registered comparison](../five_method_comparison.md)
completed 560/560 fresh fits with the same trees, scores, fitted η
and accuracy as the reference.

## Complete move streams

We used the 10,000-tip deep Mosaic and Skew trees from the
[large cohort](dtl-slot-routing-20261230.md). For each tree a check
read the unrestricted cursor one move at a time and matched every
pruned node and target against the 256-element append batches. A third
cursor skipped the same batches and matched their last moves. All
cursors ended together. This covers 399,508,138 and 399,471,516 moves,
including the tail. It differs from the DTL block-only count, which
leaves 682 Mosaic moves to scalar handling.

For timing, preallocate the moves and cursor, enable the timing
session, drain with `append_deferred(256, {}, rows)` or
`skip_deferred(1024)`, and verify the exact candidate counter, end
of stream and checksums of both IDs at each batch end. Each mode
ran once in each order on each tree with a single worker. Times
sum the four runs per arm. All 32 timed streams and six untimed
equivalence checks completed. No search budget or convergence
criterion applies to this cursor-only test.

| Host | Operation | Wall A / B (s) | CPU A / B (s) | Wall change | CPU change | Faster pairs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Linux | Append 256 | 6.0913 / 2.0047 | 6.0438 / 1.9894 | -67.09% | -67.08% | 4/4 |
| Linux | Skip 1,024 | 5.2955 / 0.1267 | 5.2528 / 0.1256 | -97.61% | -97.61% | 4/4 |
| Mac | Append 256 | 5.6898 / 2.9071 | 4.0505 / 2.6730 | -48.91% | -34.01% | 4/4 |
| Mac | Skip 1,024 | 3.8770 / 0.1009 | 3.4925 / 0.0969 | -97.4% | -97.22% | 4/4 |

The Mac used shared M2 Max hardware and Apple Clang Release with the
cursor translation unit from source snapshots `4bb2360a` and
`f3c97768` against the same library. Shirokane job 137599477 used
one pinned Xeon 6966P-C core and GCC 13.2 Release, snapshots
`6ae00bf7` and `f3c97768`. The additional ARM protein projection
change cannot run in that x86 cursor driver. These costs exclude
likelihood calculations. Skipping a whole stream saves only about
one second per tree in the Linux microbenchmark.
