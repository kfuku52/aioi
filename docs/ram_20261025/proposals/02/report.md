# Proposal 02: one outgoing-message payload, exact metadata cache

Status: **promising; implement and benchmark before adoption**. Static analysis and an unapplied patch only; no builds, performance measurements, production edits, commits, or pushes were performed.

Examined immutable published source `eff831a167416dc02db9dba8c5941ce0920d78c7` using `git show HEAD:path`, not the dirty source. Read repository AGENTS and benchmark-performance skill. Candidate patch: `/tmp/aioi-ram02/candidate.patch`; complete candidate source: `/tmp/aioi-ram02/likelihood.cpp`.

## Finding and minimal candidate

`src/sequence/likelihood.cpp:380-384` retains numeric `incoming` and `outgoing` vectors per tree node. `sibling_message` (593-624) makes outgoing[child]; `propagated_message` (626-648) immediately consumes that row to make incoming[child]. The only other numeric outgoing consumer is profile assembly at lines 749-753. No public profile borrows backend arrays: lines 770-774 copy inside/outside and coefficients to the profile.

After a complete edge sweep over T leaves, outgoing can retain 2T-2 rows, even though only one outgoing numeric row is needed at a time. Keep exact outgoing keys/tokens per node and a single numeric scratch message. Keep incoming rows unchanged. Add a metadata-only ancestor fast path: an unchanged sibling key plus an unchanged propagated key certifies the cached incoming[child], so the scratch need not be reconstructed merely to discover that propagation can be reused. Stable outgoing tokens must be retained when reconstructing the same semantic message; issuing fresh tokens would spuriously invalidate incoming descendants and cause severe CPU regression. The patch implements these conditions without changing numeric loops, order, normalization, ASRV treatment, or public APIs.

Repeated preparation of the same final edge reuses the single scratch exactly, preserving the existing test's `outside_messages` expectation when only that edge's length/root length changes. A whole-tree fixed edge sweep can require one extra sibling-message reconstruction per edge compared with the old unlimited outgoing cache; that CPU tradeoff needs measurement.

## Storage reduction (predicted, not RSS measurements)

Let P = compressed patterns, C = ASRV categories including invariant category, S = sequence states. Each numeric row occupies W = 8*P*C*(S+1) bytes for values + scales (excluding allocator metadata). Old outgoing storage after full sweep: (2T-2)W; new outgoing scratch: W. Predicted saving: (2T-3)W plus approximately 48*(2T-1) bytes of per-node vector-owner metadata on this 64-bit ABI.

| T | P | C | S | predicted saved MiB |
|---:|---:|---:|---:|---:|
|100|1000|1|4|7.515|
|100|1000|5|4|37.575|
|100|1000|5|20|157.814|
|1000|1000|1|4|76.179|
|1000|1000|5|4|380.898|
|1000|1000|5|20|1599.770|

Native partial + incoming + outgoing row payload drops from about (5T-4)W to about (3T-1)W, approximately 40% of that subsystem after a full sweep. This is not a prediction of 40% total process RSS: BEAGLE, matrices, patterns, repeat representatives, profiles, reconciliation and allocator retention also contribute. shared_root is enabled only by the four-argument constructor, with cache/share true and at least 1000 taxa (line 649), so workloads below threshold may retain BEAGLE plus native arrays; the outgoing saving applies independently to both paths. No outgoing saving exists on evaluate-only workloads before an edge profile is requested.

## Correctness and ownership gates

- Keep the existing exact Key components: model/root incoming token, sibling topology/length token, sibling own length; propagated identity includes outgoing semantic token and profiled ancestor length.
- Do not recycle tokens across topology rollback/model update; the patch uses the existing monotonic `fresh_token` only when semantic key changes.
- A stale scratch owner cannot certify content merely through per-edge metadata; owner and scratch token must both match.
- The profile must remain an owned snapshot after another edge request, topology mutation, release, or destruction.
- `FailureGuard` must drop scratch payload and reset its owner/token as well as incoming/outgoing metadata. The patch extends `release_workspace` accordingly.
- Size/layout/model changes recreate per-node metadata; monotonic tokens prevent an old scratch from matching rebuilt outgoing metadata.
- Retain nonincremental independent path unchanged and BEAGLE final verification unchanged.

## Required verification and measurement

Run native CMake/CTest, mathematical reference suite, and ASan/UBSan gates. Especially `outside_dependency_tests` in `tests/unit/model_tests.cpp:402-446`, sequence branch/public mutation tests, `tests/unit/sequence_transaction_tests.cpp` allocation-fault recovery, existing AA/invariant and shared-root tests.

Add/extend focused tests for cross-edge A/B/A preparation, all-edge sweeps twice without mutation, accepted and rejected length updates, root/topology/label swaps, set_substitution, size changes, release/recreate, and snapshots held across subsequent calls. Compare full profile arrays and evaluation/derivative bits to the unmodified implementation, including zero/near-zero edges and zero-rate invariant categories. Cover DNA and AA, balanced and ladder trees.

Freeze same baseline/candidate binaries, libraries, compiler flags, source hashes and input generator seed. Measure serially using process peak RSS and elapsed wall time, alternating paired repetitions after warmups. Representative sizes: T=100 and 1000, P=100/1000, JC/GTR+G4+I/LG+G4+I; cover full edge sweeps with no changes, realistic search branches with accepted/rejected length updates, and budget-limited full inference. Keep evaluate-only as a no-benefit control. On large AA 1000-tip x1000-pattern x5-category cases baseline can consume multiple GiB; ensure sufficient available RAM and record any resource failures rather than dropping them. Existing standing five-method comparison must be refreshed with actual candidate binary; retain all methods/statuses/denominators.
