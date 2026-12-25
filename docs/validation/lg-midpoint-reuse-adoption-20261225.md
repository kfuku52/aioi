# LG+R4 midpoint reuse in local SPR

25 December 2026 JST · aioi 0.1.61-dev · snapshot `02c8a9b3` · M1/M4/M6

AIOI_SPEC v0.3.0 §§7–8, 12–13, 15–16 · RQ-08–12, RQ-16–18, RQ-20

`patch -p1 -F0` applied all 18 hunks of the [measured patch](../../benchmarks/streamed_spr/lg_midpoint_reuse.patch)
at the [trial](lg-midpoint-reuse-20261225.md) coordinates. All 21 specification
bundle hashes passed.

| File | Adopted SHA-256 |
|---|---|
| `src/sequence/spr_likelihood.cpp` | `c6362f098930afebd8e1d50fd69d5c9d6185b08a482c08c123fa47f8b561aa09` |
| `tests/unit/sequence_candidate_tests.cpp` | `030778ba96d2b5804cfc2cf823a6fc654e314b0359a5c5af5ec88742b276137f` |

At 2.4 million evaluations, all six supplied Linux LG pairs matched exactly
on joint log likelihood, tree with lengths, models, ledger and trace.
Median paired reductions were 10.6% and 7.6%
overall and 53.7% and 55.6% in `spr_midpoint_scoring`, respectively.
The separate Linux report covers controls.

## Review

* Sharing requires a dense binary source, at least 4,096 tips, LG exchangeabilities,
  four FreeRate categories, radius four, eight workers and the ordered Arm
  or AVX path with default floating-point controls. CPU or memory limits
  disable sharing on a new fill. Wall deadline polls are unchanged.
* Distances start at the suppressed parent. Only a step from distance three
  to four is terminal. The inward step from five to four needs its outside
  row for descendants. Its changed inside half projection is sufficient
  because the anchor's other child is beyond reach. Shallower paths keep
  their full projections. The queue allows 46 nodes plus the anchor.
* A traversal of all 19,996 cuts per start needed at most 16 of 47 scratch
  rows. Each start retained 19,936 inward edges at distance four. Mosaic
  and skew omitted 59,588 and 61,084 outward internal rows respectively.
  Every changed ancestor had a row. No target read the omitted full projection.
* Only the inside changes above suppression. The original outside and
  opposite midpoint include their scale exponents. The surviving sibling
  uses the sum of its length and the parent's length. Zero gives
  `P(0) = I` for both projections. A zero on just one edge leaves the other
  length intact. Only singleton masks use direct lookup. Site grouping,
  weighted sums, move order, evaluation charges and joint rechecks are unchanged.
* Workers finish before the next batch recycles half matrices. They prepare
  disjoint subtrees, synchronize, then prepare disjoint site ranges and
  synchronize again. Each worker scores its own cuts with private scratch.
  Opposite rows last one block. Saved full rows for 63–255-node subtrees
  last one immutable tree, pattern set and model. Skips preserve outside
  paths, cut pairs and targets. The 64 MiB cap covers saved roots only.
* An interrupted fill discards its scores. Only a complete pass marks
  saved rows ready. Path allocation failure disables sharing, and the
  ordinary scorer respects terminal row markers already assigned.
  Subtree allocation failure disables root caching. Other fill exceptions clear
  cuts, scratch and pooled half matrices before propagating.

## Focused checks

Darwin 27 arm64, AppleClang 21, CMake 3.31.8, local CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Both [builds](lg-midpoint-reuse-20261225.md#reproduction)
used Release, four build jobs, native testing on and reference tests off.
The sanitizer build added `-DAIOI_ENABLE_SANITIZERS=ON` and
`-DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`. Both used
`ctest --test-dir "$BUILD" -V --output-on-failure --no-tests=error -R "$SELECTION"`.

Release passed **18/18** focused CTests in 81.23 s. ASan/UBSan passed
**10/10** in 555.47 s with no skips or runtime warnings in either suite.
Both covered CPU and memory budgets, streaming and sequence
allocation recovery, sequence transactions, candidates and workspace
recovery, SPR boundary, streaming and public compatibility. Release also
covered the memory contract, leaf projection, compact sites, sequence
preparation, branches, specialization, parallel SPR reconciliation and
DTL neighborhoods.

The standard sanitizer build disables the ordered Arm kernel. A separate
ASan/UBSan run compiled the scorer and candidate test with
`-O3 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer`,
`-DAIOI_ORDERED_APPLE_TRANSITION=1 -DAIOI_NATIVE_AVX20_ENABLED=0`
and linked those objects before the fully instrumented core archive.
That run and Release each passed 1,920,381 candidate checks.
The baseline core and sanitizer builds each emitted 102 warnings.
The Release rebuild repeated one existing `-Wshadow` warning in
`allocate_site_cache`.

* The added 4,099-tip, 19-pattern regression compares eight and 16 workers
  bitwise with skipped reads, rollbacks, zero lengths, ambiguity, a short
  final block, cancellation, retry, a one-cut tail and a CPU limit. It
  samples full pruning every 8,191 moves at absolute tolerance `1e-8`.
* A temporary Release probe injected one allocation failure at a time
  into the path index, opposite rows, region index, saved roots and a
  required matrix chunk. The first four recovered internally. The fifth
  raised `bad_alloc` and recovered on retry. All five and a warm
  memory-limited run matched all 114,532 reference scores bitwise.
* A simulated wall clock interrupted each of four single-cut and six
  two-cut polls across two blocks. Every interruption returned no score,
  retries matched, and later deadlines allowed completion. Fresh fills
  under CPU and memory limits avoided opposite-row allocation.

## Local replays

Python 3.12.16 and NumPy 2.3.5 regenerated the [inputs](complex-inputs-20261225.md).
All four metadata hashes and 20 file hashes matched. The [replay driver](lg-midpoint-reuse-20261225.md#reproduction)
scored every radius-four move on each 10,000-tip start with default LG+R4,
768 patterns and eight workers. A used the snapshot core and B the rebuilt
core. Each replay ran in a fresh process. After one warm-up pair per tree,
order was BA, AB, BA on mosaic and AB, BA, AB on skew.

All eight pairs including warm-ups matched bytewise on cut, target and
score. The SHA-256 prefixes match the trial. At 19 patterns, Arm audit
mode (`AIOI_TEST_ARM_PROTEIN_SPR=audit`) reproduced both B scans exactly.
Savings are medians of `100 × (1 − B/A)` over three measured pairs.
RSS is the largest peak per arm.

| Tree | Moves per run | SHA-256 prefix | Wall pairs A/B in seconds | Wall saved | Median CPU seconds A/B | CPU saved | RSS GiB A/B |
|---|---|---|---|---|---|---|---|
| Mosaic | 243,060 | `9ddf7c5274f5` | 22.67/19.15, 33.98/21.26, 30.40/20.20 | 33.54% | 124.24/98.00 | 21.12% | 1.190/1.302 |
| Skew | 245,052 | `66a80eedfeb3` | 33.55/36.47, 33.39/28.36, 28.76/19.03 | 15.04% | 123.40/98.06 | 20.63% | 1.191/1.297 |

CPU fell in 6/6 pairs and wall time in 5/6. Sanitizer tests overlapped
the replays. In the first skew pair, CPU fell from 129.74 to 98.53 seconds
while average CPU use fell from 3.87 to 2.70 cores. Scheduling effects
remain unresolved. These local measurements exclude reconciliation.

No concrete defect emerged from this review. Race checks covered ownership,
synchronization and repeated parallel runs. ThreadSanitizer and Linux runs
were outside the local checks. Full CTest, the five-method comparison and
the integrated report remain separate follow-up work.
