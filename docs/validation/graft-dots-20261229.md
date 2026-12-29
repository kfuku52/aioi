# Reusing raw DTL graft dot products

29 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

For two simulated gene trees with 10,000 tips from 1,000 species,
the new stream saved 34.43% of instructions and 36.87% of process
CPU on an Apple M2 Max. All **798,978,972** streamed scores matched
the control bit for bit. The cost was an extra 338 MiB at peak for
the standalone scorer. The program enables this cache automatically for eligible workloads
without an explicit memory plan.

## When two dots are equal

Two cuts can have the same ordered inside-row ID but different
attachments, outside scales and final likelihoods. On the Mosaic
input, 17,766 representative cuts have only 6,115 different IDs and
2,113 IDs occur more than once. On Skew the corresponding counts are
15,605, 5,170 and 2,144. The key is the exact inside-row ID of the cut
and the **node ID** of the target. The table is private to one tree
and parameter generation. A hit requires both

- The target still points at its original inside row.
- A replayed step supplies the original normalized outside vector,
  as in [outside replay](transfer-graft-work-20261226.md).

Both operands of the raw dot are then identical. The traversal still
accumulates the normalization increments on the new path. It adds the
cut and target scales, applies the finite and small-dot checks and
forms the score in the original order. It can skip decoding an outside
delta on a hit unless a child needs a new solve.

## Limits and publication

The unrestricted stream requires an outside table, at least 511 gene
nodes and 63 species states, duplicate cut IDs after symmetry checks,
and an initial budget of at least 32 gene-tree lengths. No dot storage
is used with explicit memory planning, for radius-limited work or for
direct NNI and neighborhood calls. A single additional 384 MiB ceiling
covers the dot data, row index and block scratch, separate from the
existing workspace limit. The index counts eligible cuts once. Each
row is allocated only when a usable dot is ready for publication.

During a block, lanes read stable rows and write to disjoint slots in
a temporary vector. After successful completion, the caller commits
positive finite entries and reports hits under `spr_dtl_dot_hits` in
the timing profile. Failed optional allocations leave ordinary scoring
available. An interrupted refill can retry the same cursor. No moves,
ranking rules, evaluation charges or tie breaks changed.

## Mac audit

Use the [eight-worker whole-stream driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
and the same two late positive-transfer trees. A is the buffer reuse
version. B adds the dot cache. A separate draft for DNA branch checks
was also present when B was built. The driver calls no sequence code.
The two SHA-256 values agree with the previous record, including order.
Mosaic's residual 682 scalar placements are outside these checksums.

| Input | Count | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 399,507,456 | 1279.99 / 1028.01 | 4344.02 / 3046.26 | 489.23 / 827.36 | 25676.48 / 18256.82 |
| Skew | 399,471,516 | 817.19 / 604.24 | 2608.47 / 1342.61 | 419.23 / 745.62 | 15867.86 / 8983.30 |

Total elapsed time fell 22.17% from 2,097.18 to 1,632.25 s.
Verification and builds shared this machine, and one short sampling
pass examined the Skew candidate. Raw wall times describe these
runs only. A further 4,194,304 placements starting at offset
301,989,888 on each tree gave identical hashes in worker order
1, 4, 8, 8, 4, 1. This short slice starts from a cold cache.

## Independent checks

Tree `4545ac41` on `79a6694d` contains only the new cache, hit
counter and tests. It passed 121/121 Release CTests on Apple Clang 21,
92/92 with GCC 13.2 on Shirokane (137592112) and the
[five-method control](../five_method_comparison.md) with 560/560 fresh
fits. All tree hashes, objective values, fitted η and accuracy metrics
matched the recorded control. The combined draft `0ec0e21e` also
passed 121/121 and 92/92 (137591571) and a second fresh five-method
check on the same 560 fits. Both the DTL neighborhood test and the
sequence branch test passed with Ubuntu arm64 ASan/UBSan, GCC 13.3.

The neighborhood regression checks actual hits and compares serial
and eight-worker results bitwise to the uncached solver, with different
path scales, sibling symmetry, two parameterizations, a changed tree,
short and restricted scans, memory planning, interrupted refills and
allocation failure. End-to-end Linux speed and peak RSS require
separate whole-round comparisons. Arrays 137591689 and 137591691
and raw stream job 137591696 were still running at this checkpoint.
