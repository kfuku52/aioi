# Repeated mapped clades in X1 root profiles

25 December 2026 JST · aioi 0.1.61-dev · snapshot `261dbd0f` · M4/M6

AIOI_SPEC v0.3.0 §§3.4, 6.3, 8.4–5, 12–13 · RQ-04–07, 09–10, 12, 16–18, 20

In a private copy I reversed the [root patch](../../benchmarks/streamed_spr/complex_root.patch)
from `38265562` and applied the [repeat patch](../../benchmarks/streamed_spr/complex_repeat.patch).
The system patch utility misplaced a zero-context deletion. Exact hunk
coordinates gave byte-identical round trips for both patches. Both
headers and the search source stayed unchanged.

| Copied file | SHA-256 |
|---|---|
| `src/reconciliation/undated.cpp` | `3cce7e012bed20f70fadefef73d1a3439a0df5e377d0bee401ad853c11be1d60` |
| `tests/unit/inside_reuse_tests.cpp` | `d0e3cd3ea4d6098f60b85091c9d35f9561819d896b53a50eccc06bd8dc93988c` |

The [prior eight-worker trial](complex-repeat-20261225.md) measured
85–87% lower median profile CPU time versus the root patch on four
64-edge skew and mosaic DNA and AA prefixes. All 256 ordered rows and
4,592 trials matched. Full-scan and end-to-end gains remain open.

## Cache review

* For zero transfer and positive loss, reordered copies below the old
  turnover threshold trigger replay of children and delayed grandchildren.
  Mapped F hits can store directions. Misses at positive η must preserve
  child and rotation order. Ordered raw B joins,
  copy factors, latent denominators, normalization, origin and
  ascertainment are unchanged.
* For n gene nodes, the positive column must fit 2n entries and 64 MiB.
  Two fresh columns with at least n η-keyed rows each displace older
  keys. Zero has no raw entries. Replay charges even duplicate rows
  against 64 MiB and moves hits to the 4,096-entry LRU tail. Ambiguous
  zero scores use a separate scalar worker. Failed admission keeps
  scalar scoring. Switching to compact scalar rows clears the lane flag.
  Scratch space must fit the remaining plan allowance. The separate
  scalar worker can use additional memory.
* Each replay suffix allows at most 32 more leaves than internal requests.
  A full 8,192-entry FIFO from such a traversal holds at most 4,112 leaves.
  With fresh internal keys, 12,304 requests suffice. After j requests
  and h old leaf hits, any remaining hits are bounded by both
  4,112 − h and 8,192 − j + h while old entries remain. Averaging removes
  h. Zero counts a leaf only when its positive suffix and preceding zero
  stores guarantee eviction. It requires 8,192 stores.

**Warm-cache limit.** Fresh keys are not guaranteed across roots. Use
the new 10,000-tip fixture at boundary 2,200 with detection 0.01,
D = 0.15, T = 0, L = 0.5, linear penalty 1,000,000, no hint and initial
η = 0.000025250612343448527. On roots 1, 9 and 17, Brent ended at
the starting η. The first scalar trials stored 14,290, 4 and 21
directions. The first cherry for species 11 and 221 switched from tips
6501/6502 to 1501/1502 in reverse order. Warm F hits can skip these
subtrees. All 54 trials matched exactly. At detection 0.93 with D = 0.1
and L = 0.2 or 2, the optimum was interior. Using a hint and the pilot
fit's last η as the next start reproduced overlap with 120/120 exact trials.
The turnover argument alone cannot establish bitwise equivalence for
arbitrary warm histories. No score discrepancy was observed.

## Ordered execution

Each lane owns its backend, cursor and replay storage. The plan expires
before the next edit. Teardown waits for cancelled workers. Publication
rechecks expiry. Every trial including cached endpoints spends one
evaluation and applies the prior. CPU or memory limits, changed cache
limits and non-nearest rounding exclude the plan. Wall deadlines can
change the completed prefix.

A temporary Release check used the same fixture at detection 0.93,
D = 0.1, T = 0, L = 0.2, η = 0.35, hint 0.43, penalty 0.27, precision
0.8 and center 0.19. Eight lanes declined 255 trials and admitted 256
at 32 per root. Simulated expiry withheld the next result. With 512
available, 16 pooled roots and one scalar tail matched scalar scores,
priors, corrections, fitted η and all 306 charges. Downward rounding
and persistent scalar fallback checks passed.

## Verification

macOS 27.0.1 arm64, AppleClang 21, CMake/CTest 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Fresh Release builds used
`BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF` and `--parallel 4`.
Both emitted the same 102 compiler warnings, none on added lines.

* Release passed 8/8 in 100.99 s, covering inside reuse, root stream,
  directional root, CPU and memory budgets, reconciliation reuse, X1
  scope and DTLX cache failure. This includes 92,561 inside checks,
  10,000 rollbacks and 945 six-leaf trees at seven X1 rate pairs. The
  new test declined boundary 1,000 and matched all three log scores
  on 33/33 trials at boundary 2,200.
* ASan and UBSan passed 3/3 in 805.25 s with no diagnostics. Used
  `AIOI_ENABLE_SANITIZERS=ON` and `CMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`
  for `^(inside_reuse|root_stream|directional_root)_correctness$`.
* A separate reference build with Python 3.12.16 and NumPy 2.3.5 passed
  `x1_exact_reference` with 4,280 rational checks. All 21 bundle hashes match.
  No selected test failed or skipped.

Full CTest, cluster runs, five-method comparison and integrated status
belong to the parent run.
