# Independent second-stage review: recipient ranges and dense ownership

Reviewed current clean study worktree diff in `src/reconciliation/undated.cpp`, new `include/aioi/detail/recipient_ranges.hpp` and `tests/unit/recipient_ranges_tests.cpp`. Static review only; no edits, builds or timing.

## Actionable finding

**P2 — Preserve checked access for empty/malformed Tree inputs.** `recipient_ranges.hpp:22` accesses `entries_[frame.id]` before the checked `tree.nodes.at(frame.id)` atline28. A default empty Tree, out-of-range root, or invalid child therefore performs undefined behavior. The old Context constructed `order(postorder(s))` before entering its DFS body; postorder checked `tree.nodes.at(id)` and raised out_of_range for those cases. The new RecipientRanges constructor now runs before postorder. Use `entries_.at(frame.id)` (or equivalent explicit validation before this access), and add default-empty, invalid-root and invalid-child regression cases. This does not affect the iterator hot path.

## Valid-tree mathematical review

DFS begin/end intervals correctly characterize self/ancestor membership independently of original node numbering. A donor subtree has `end−begin` nodes; depth is its strict ancestor count. Their disjoint union is exactly the set excluded from transfer, so `N−subtree_size−depth` is the incomparable-recipient count. Root size is0; a single-node tree is correctly size0. Iterator scans original IDs in increasing order and skips precisely comparable pairs, retaining the baseline summation order even under arbitrary NodeId permutations. The shuffled-node parent-chain oracle is independent and meaningfully checks this property.

Range views own no borrowed Tree references: entries store scalar intervals/counts only. Context is shared immutable between parameter clones, so range pointers inside Impl refer to a stable Context recipient object; constructing a clone does not copy invalid self-pointers. Range objects are temporary wrappers around that stable object. Model/rate changes do not affect recipient membership.

The positive-subtree reference still has a different membership/count construction. Counting explicit iterator members before comparing with both size and PositiveRecipients counts preserves the previous independent membership check. Its iteration source now uses intervals rather than retained lists, but no numeric aggregation or solver is shared with the positive reference.

## Dense ownership and exception review

Passing `std::move(dense_system)` to DenseLu transfers the assembly buffer into the by-value matrix parameter. DenseLu retains its original coefficients and LU factors; residual and positive-witness checks remain unchanged. If make_unique object allocation fails before constructing Lu, dense_system remains available. If original-coefficient copy, pivot allocation, or factorization throws after the move, solver remains null and the assembly buffer is gone; the next solve calls prepare_dense_system and rebuilds it from immutable model state. No stale solver pointer or partially factorized matrix becomes visible. This is a correct basic retry guarantee, though an allocation-fault regression would strengthen evidence.

No other correctness issue found in the reviewed valid-tree paths. No approval of performance magnitude is implied by this static review.

## Appendix: bounded small-context direct rows

Reviewed the refinement adding `Context::small_recipients` and `for_recipients` dispatch. No actionable issue found. For N<512, each direct row is populated from the interval iterator in ascending original NodeId order, and its size equals the same immutable range count. A nonempty outer vector correctly selects this path even for a single-node context with an empty row. N>=512 leaves the vector empty and therefore uses ranges. Parameter clones share the same immutable Context; neither path retains callable references or Tree pointers.

All four replacement numeric loops invoke their callback sequentially, exactly once per original target and in the same order; the lambdas retain the existing double/long-double accumulator and arithmetic expression types. Dispatch is outside each row. Denominators still use immutable range sizes and remain safe because empty rows perform no division inside the callback. The bounded direct-row payload is at most `8*511*510` bytes before row headers/allocator overhead (strictly less than2MiB for target IDs); larger contexts retain O(N) metadata.

The prior empty/invalid-root/invalid-child issue is fixed with `entries_.at(frame.id)` and three explicit regression cases. Static review confirms the earlier undefined access is removed. No edits, builds or measurements were performed in this review.
