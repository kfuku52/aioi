# RAM proposal04: site-pattern index without duplicate columns

Base inspected: published HEAD `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
No production files modified; no build or timing was run by this agent.

## Recommendation

**Measure the supplied ordered-index candidate; reject simply reviving the historical hash implementation.**

`src/sequence/likelihood.cpp:284–300` currently stores each unique column twice: once as a vector key in `std::map<vector<uint64_t>,size_t>` and once as an output row in `Patterns::masks`. The map is destroyed before the function returns, so the gain concerns setup peak, not retained likelihood storage. It can reduce all-process peak only if setup or allocator retention contributes materially to that peak.

Historical evidence must constrain this proposal. `docs/performance_adoption_20261022/02_pattern_hash/report.md` rejected the collision-safe hash-to-index candidate: 1000-gene product wall increased4.5–7.7%; 10000-gene/unique peak RSS decreased only7.1%. All96 valid processes were partial by the registered budgets, not converged inference. The preceding kernel report shows31–33% compression-process RSS savings, but those are not product savings. No historical timing is claimed as a measurement of today's candidate.

The optional `/tmp/aioi-ram04/candidate.patch` instead uses a transparent ordered `std::set<size_t,PatternLess>`. Each key is a stable output row index; the comparator resolves indices against `p.masks`. Heterogeneous `lower_bound(pattern)` preserves the current lexicographic comparison algorithm and avoids computing a full-column hash on every site. This addresses the historical source of slowdown: random columns usually differ in their first few taxa, whereas the hash necessarily scans every taxon.

The patch remains local to `compress_patterns` plus `<set>`. It preserves public structures and does not alter probability arithmetic, model choice, output order, mask semantics or weights.

## Exact storage reduction

Let T=taxa, U=unique columns. Removed duplicate column payload is exactly `8*T*U` bytes (uint64 masks). In addition, each ordered node key/value changes from vector metadata+size_t to size_t, typically saving24 bytes per node on64-bit targets; allocator/tree-node overhead and RSS require measurement. One output row and one temporary column remain, so asymptotic storage still is O(T*U).

| T | U=1024 removed MiB | U=10000 removed MiB |
|---:|---:|---:|
|100|.78125|7.62939|
|1000|7.8125|76.29395|
|10000|78.125|762.93945|

These are calculated heap payloads, not measured peak RSS. For64 repeated columns, savings are only.0488/.4883/4.8828MiB for100/1000/10000 taxa. Pattern ordering/payload is alphabet-independent; retained BEAGLE/native arrays may dwarf it for AA+G4+I.

## Correctness and lifetime audit

- Comparator owns a pointer to the `p.masks` vector object, not an element pointer. Growing/reallocating that vector moves row-vector objects but does not invalidate the owning vector object's address.
- Stored row indices remain valid and prior rows are immutable. Comparator ordering therefore stays stable throughout set lifetime.
- New rows are appended before node insertion, so every comparator invocation can dereference its key.
- The local set is destroyed before the function returns; neither returned `Patterns` nor any cache retains this comparator.
- No collision exists because this variant has no hash. Equality remains full uint64-vector equality and all64 mask bits are preserved.
- `sequences[taxon]->at(site)` stays unchanged, retaining malformed-row exceptions.
- First-occurrence row order and weight increment order stay unchanged.
- An allocation failure while appending masks, weights or inserting a set node unwinds the entire local function. No partially constructed result or borrowed key escapes; a later independent call starts fresh.
- Empty taxa/sites and all-equal patterns follow the baseline behavior (including one empty pattern when sites>0 and taxa=0).

## Required verification before adoption

1. Direct element-by-element baseline/candidate comparison: DNA/AA, all64-bit masks, random/constant/repeat64/long-common-prefix columns, empty/one taxa, zero/one sites, malformed short rows; taxon order, all masks, weight bits and row order must match.
2. Allocation interruption across every setup allocation; retry a fresh call and compare independent baseline output.
3. Native Release, mathematical reference and full ASan/UBSan repository CMake/CTest gates; no weakening of original verification.
4. Frozen input setup benchmarks at100/1000/10000 taxa,1024 and10000 sites, random unique, repeat64 and prefix conditions; one warmup then at least five alternating process pairs, peak RSS plus wall, allocation bytes if instrumented separately from timed runs.
5. End-to-end inference pairs at small and many-taxon sizes, DNA/AA, DL/DTL/DTLX where feasible; compare final record/tree/search work/status, and keep partial/timeout/missing denominators explicit.
6. Integrate only if memory benefit survives full-process measurement without a material stable CPU regression. Update the standing five-method comparison using the actual integrated executable.

One pointer indirection per lexicographic comparison is the principal new CPU cost. Removed mask copies and allocations may outweigh it, but this is a hypothesis until measured. The change also leaves the original alignment copy untouched, so it is not a full alignment-storage redesign.
