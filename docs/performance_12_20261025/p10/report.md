# P10: fixed-size old-root snapshot

Assessment: **promising allocation candidate; benchmark before adoption**.

Baseline: published `2814e623f442e142275b6ba9ccd88cc2b7c87614`, clean source at
`/opt/benchmark/user/worktrees/snapshot/aioi`.
Static review only: no production changes, builds, tests or timings were run.
`git apply --check /tmp/aioi-perf12-p10/candidate.patch` passes against the clean
source. The adjacent patch is unapplied.

## Verified premise

`src/search/root_candidates.cpp:54` copies the root's `std::vector<NodeId>` into
a local owning `old` for every raw edge examined after initialization. All later
uses read only `old[0]` and `old[1]` (lines 62, 72). A two-element `std::array`
stores those same values and has no dynamic storage. The original local vector
is a real owning vector, unlike the span-copy premise rejected in P01.

Expected source-level reduction: one 2-NodeId vector allocation/free per
noninitial raw candidate. For unique labels and a full n-tip scan, the stream
emits `2*n-3` roots and the expectation is `2*n-4` fewer allocation/free pairs.
For a 32-root prefix, the expectation is 31. Compiler-level allocation counts
still need measurement; these are expectations, not measured numbers.

## Shape and behavior argument

* Rooted binary input: constructor suppresses the old root in adjacency, and
  the first candidate sets `candidate_.nodes[root_].children={a_,b}` (line 43).
* Unrooted degree-three input: constructor creates a synthetic root (lines
  24-25); the first candidate also sets exactly `{a_,b}`. The degree-three
  original root is no longer `root_`.
* Every later raw candidate ends by setting the same two-element list (line
  80). Deduplication may continue internally but never changes this invariant.
* Singleton input returns separately at line 36 and never enters this branch.
* The snapshot remains owning values. It does not alias children modified by
  `orient` or later root-child assignment. There is no new persistent member,
  so producer copy/move and snapshot ownership are unchanged.
* No candidate iteration, comparison, arithmetic, floating-point operation,
  adjacency order, child order, NodeId, branch length, deduplication key,
  traversal revision or view lifetime operation changes.
* The removed allocation eliminates a possible bad_alloc point. It does not
  remove validation or numerical checks; resource-error injection ordinals
  naturally change when allocations are removed.

## Required measurement and checks

Use the frozen Release baseline and a candidate differing only by this patch,
same compiler flags/dependency, one worker and shared execution lock. Register
balanced/ladder trees of 8, 32, 128 and 1000 tips, all roots and a 32-root prefix
where applicable; include rooted and degree-three unrooted representations.
Use at least seven alternating process pairs after warmup, sufficient repeated
scans for stable process time, and retain every outcome. Measure wall/CPU/RSS;
count C++ allocations separately from timed work to avoid instrumentation cost.

The current `benchmarks/root_stream.cpp:58-60` hashes every node of every
candidate inside its timed loop. That adds quadratic full-tree work and can
obscure this small per-candidate allocation. Keep its exact-output benchmark as
a useful end-to-end generation+checksum control, but add a generation-only
kernel with this structure:

1. Outside timing, scan once and hash every ordered node, optional length's
   exact double bits, labels, parent/children, root and unrooted flag. Compare
   full checksums and emitted counts across binaries.
2. Outside timing, count allocations for a complete scan and check the exact
   expected reduction, including constructors/destructors symmetrically.
3. Warm up. Inside timing, repeatedly construct the producer and consume all
   requested `next()` calls, accumulating only emitted count and a tiny sink
   such as root child IDs. Keep the same setup/teardown scope in both binaries.
4. Report generation-only and generation+full-checksum timings separately;
   neither is an inference speed result.

Existing `root_stream_correctness` compares exact legacy ordered nodes,
lengths, deduplication, source ownership, 2000 root/NNI/SPR/reparse sequences,
100/128-tip cases and a 1000-tip early prefix. Keep that test, affected
candidate/view tests (`candidate_dp_tests.cpp:45-62` already covers rooted and
unrooted producers, advance expiry, copy/move and destruction), ASan/UBSan,
combined inference traces and five-method
refresh in the coordinator's gates. Include copied/moved/expired views and
duplicate labels in exact-output coverage. Do not add a broad performance claim
without stable timings and an actual full-inference result.

Adoption remains conditional on the registered performance/regression gates.
