# P11: reserve binary canonical-Newick join capacity

## Recommendation

**Promising for measurement, limited initially to `lengths == false`.** No
performance result is claimed: this review did not build, execute, or measure
anything. Production files remain unchanged. `candidate.patch` is unapplied;
`all_lengths_variant.patch` is an optional experiment, not a recommendation.

Baseline: clean published main `2814e623f442e142275b6ba9ccd88cc2b7c87614`,
`src/sequence/likelihood.cpp:196–212`. The exact current binary join completes
both child strings, lexically orders them, then repeatedly appends into an empty
`result`. Reserving `left.size()+right.size()+3` before those appends eliminates
intermediate capacity growth for the joined `(left,right)` string. This adds no
model/cache state or member and changes no arithmetic, label comparison, locale,
quoting, child traversal or output bytes.

The existing round2 optimization replaced recursive `std::function` and the
binary child vector/sort; it **did not reserve output capacity**. See
`docs/performance_round2_20261023/08_canonical_newick/report.md` and the current
function. Thus this is a distinct allocation candidate, not a repeat claim.

## Compatibility and tradeoffs

- `lengths == false`: strings below the implementation's SSO capacity should
  remain allocation-free. Larger binary joins are candidates for one allocation
  instead of repeated growth. This is a source-level opportunity, not a measured
  allocation count.
- `lengths == true`: the later colon/number append is excluded from the +3 bound.
  Exact join reservation can leave less spare capacity than geometric growth,
  causing an additional allocation for the length suffix. Branch formatting also
  dominates many full-length workloads in the prior study. The recommended
  patch therefore preserves this path byte-for-byte. Benchmark the all-lengths
  variant only as a separate experiment, preserving any regressions.
- Quotes, doubled apostrophes, Unicode, arbitrary/duplicate/long leaf labels,
  missing or unusual branch lengths and ignored internal labels retain the same
  recursive construction and sort comparisons. Generic arities, including the
  degree-three unrooted root, use the unchanged vector/sort branch. Binary
  descendants of generic roots still benefit in no-length mode.
- Balanced and comb trees can have different allocation gains. A comb still
  builds and copies successively larger descendant strings; this change does
  not improve that quadratic byte-copy complexity or recursion depth.
- Child strings stay alive while the result is assembled, as before. Reserving
  the exact joined length may reduce excess capacity but does not establish a
  whole-process peak-RSS saving. Returned `std::string` capacity is not a
  scientific/serialization contract; the output content is unchanged.
- The recommended patch checks both additions against `max_size()` before
  reserving. If the sum cannot fit, it leaves the baseline appends to raise
  their existing length error; it introduces no unsigned-size wrap. Allocation
  failure can move earlier in assembly, but RAII still releases local strings,
  source `Tree` is const and untouched, and a fresh retry is independent.
- Extra branches and a `reserve()` call can cost time for tiny SSO strings.
  Allocation reduction alone is insufficient for adoption; small-tree
  regressions must stay within the registered gate.

## Required deeper verification

1. Compile identical Release baseline/candidate libraries with unchanged flags
   and BEAGLE. Preserve source/object/binary hashes and patch identity.
2. Reuse the round2 canonical correctness/fault harness, replacing its frozen
   reference with this actual baseline function. It already covers child
   permutations, generic arities 1/2/3/4/17, quoted/empty/long/Unicode/duplicate
   labels, custom global locale, extreme/nonfinite lengths, invalid indices,
   source immutability, NNI/root streams and allocation-failure retries.
3. Compare output **bytes** and all candidate counts/order before timing. Use
   no-length and full-length controls for balanced/comb trees at e.g.
   10/50/100/1000/10000 leaves. Include short, SSO-boundary and 300-byte quoted
   labels. Programmatic trees avoid conflating Newick's parser-depth limit.
4. Count allocations/allocated bytes in a separate untimed invocation; disable
   allocation instrumentation during timings. Use a baseline-only duration
   pilot, then freeze loop multipliers and run a warmup plus seven alternating
   pairs under the study's shared lock. Record wall, CPU and peak RSS, all
   statuses and exact content/work hashes. Do not assert inference speedup from
   the serializer kernel alone.
5. Adopt only after the parent's repeatability/regression gates, then run
   combined native/reference/sanitizer/inference/five-method checks.

## Artifacts

- `/tmp/aioi-perf12-p11/candidate.patch`: recommended guarded no-length reserve.
- `/tmp/aioi-perf12-p11/all_lengths_variant.patch`: optional broader experiment.
- No production edits, builds, tests, measurements, commits or pushes.

## Additional unexecuted verifier

`/tmp/aioi-perf12-p11/verification.cpp` is a standalone verification driver
prepared at the parent's request. It embeds the exact published baseline
`canonical_newick` body in `p11_baseline`, independently of the library being
linked, and compares it with the linked production `aioi::canonical_newick`.
Its comments record SHA-256 identities of the baseline translation unit and
preserved historical driver. The verifier uses the old exact/fault suite,
removes its timing mode, and adds explicit 0/1/20/21/22/23/24/43/300/4096-byte
quoted-label cases around SSO boundaries. It checks both length modes, custom
locale, generic arities and permutations, invalid indices and exception text,
public edits/replacement, source immutability, NNI/root candidate serialization,
and exhaustive allocation-failure retries for small no-length workloads.

The verifier was **not compiled or executed**. Compile it against each candidate
archive using the parent's actual CMake compile/link flags, including the pinned
BEAGLE runtime path. Run it outside timing windows under the shared lock, and
retain its output/exit status and binary/source hashes before claiming it passed.
A consistently instrumented whole-core/BEAGLE sanitizer build is necessary;
linking a sanitized driver to an unsanitized libc++ vector-owning core is not
valid sanitizer evidence (as shown by the prior retained round2 failure).
