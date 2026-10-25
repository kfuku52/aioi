# P09: SPR BFS adjacency copies

Decision: **promising measurement candidate; not yet adopted**.
Baseline: `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
Read `.agents/skills/benchmark-performance/SKILL.md`. No production edits,
builds, benchmarks or speed claims. The patch passes `git apply --check`.

`src/search/spr_candidates.cpp:110–111` constructs a temporary vector from every
expanded BFS node's children, appends its parent, and discards the vector after
visiting those neighbors. Child copies and growth allocate repeatedly per BFS
node and prune cut. This is real vector ownership, unlike lightweight span copies.

`candidate.patch` substitutes a non-type-erased enqueue lambda, direct children
loop, and optional parent. The old adjacency sequence is exactly
`[child0, child1, ..., parent?]`; the replacement invokes the same equality test,
distance assignment and FIFO push in that same sequence. Induction on queue
dequeues therefore gives identical distance fields and radius cutoffs. No
floating-point arithmetic, target ordering, shape interning, deduplication,
rollback, traversal frontier or accounting changes.

This argument applies to radius zero/unlimited, radius one/five, degree-three
unrooted roots and duplicate labels. No members/types change, so iterator
copy/move/assignment/lifetime behavior stays the same. The parent guard before
dereference is unchanged. The lambda itself has no heap allocation. Removing an
unnecessary `bad_alloc` opportunity is ordinary optimization; other error paths
are unchanged. Leave the legacy `spr_neighbors()` reference untouched.

Existing meaningful correctness gates:

- `spr_stream_correctness`: 300 rearrangements at radii 0/1/2/5, full ordered
  nodes/lengths, duplicate labels, unrooted roots, 1000-tip prefix, exact search
  scores/traces/work counts.
- `spr_public_compatibility`: all 105 five-tip rooted topologies at six radii,
  forced hash collisions, 1000 rearrangements/node-ID permutations, quoted and
  duplicate labels, apply/rollback/copy/move/assignment, budgets/root/refinement/
  rescue/MSC coverage. This already tests more than a new implementation mirror.
- `candidate_dp_correctness`: downstream exact scores/cache provenance and
  independent dense replay. Combined native/reference/sanitizer/inference
  checks still apply.

## Unrun measurement plan

`kernel.cpp`, requested by the coordinator, is the common four-mode harness:

```text
kernel spr       64 balanced 5               100
kernel spr     1000 ladder   prefix5           1
kernel root      64 balanced all             100
kernel newick    64 ladder   long-no-lengths 1000
kernel optimizer 24 balanced finite          100
```

Arguments are mode, size, balanced|ladder, variant, loops. SPR variants are
0/1/5 (complete streams), or prefix0/prefix1/prefix5 (first32). Root supports
all/prefix (first32). Newick supports lengths/no-lengths/long-lengths/
long-no-lengths. Optimizer supports finite/analytic, with 3/8/24 dimensions
as representative cells. The smooth concave objective includes a diagonal
quadratic and adjacent-coordinate couplings, fixed bounds and starts.

Each process performs an untimed complete ordered-node/string/full optimizer
callback fingerprint pass, a separate untimed C++ allocation-count pass, one
untimed warmup, and then the requested timed loops with no hashing. It emits
the bitwise fingerprint, operations/callbacks, result/output bytes, C++ allocation
count/bytes per loop, inner wall time, timed process CPU delta and process peak
RSS. Full optimizer callback inputs/values/gradients and final fitted state
enter the fingerprint; timed loops still assert equal work and final result.

Ordinary operator new/new[] counting does not count arbitrary C malloc or
over-aligned allocation. The count flag is false during timing, but its branch
is still executed by replacement new. For speed evidence without that small
common instrumentation overhead, compile a second identical source with
`-DAIOI_DISABLE_ALLOCATION_COUNT`; its allocation fields are null. Retain the
ordinary build only for separate allocation evidence. Source/input/library/
compiler identities and raw process resources must be recorded by the runner.

Suggested SPR cells: 8/64 tips balanced and ladder at radii0/1/5, complete
streams; 512/1000 tips both shapes at radii0/1/5, first32 candidates. Choose
loops to give roughly0.3s or longer per process; then seven alternating pairs
under the shared lock. Each pair must match the full fingerprint and work.
Report prefix versus complete costs, every failure/timeout, and the registered
acceptance gates. Tree generation is a kernel result, not whole inference.
Full correctness hashing happens outside timing to avoid hiding generation
work under an O(nodes*candidates) digest. Public compatibility tests remain
the independent oracle rather than relying solely on a matching digest.

Queue/stack retained-capacity reuse is deliberately excluded: it is a separate
variant with memory and copy semantics. `driver.cpp` is an earlier SPR-only
alternative; prefer the requested common `kernel.cpp` for integrated studies.
Neither harness was compiled or executed by this agent.
