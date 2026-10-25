# Independent second-stage review: selected sequence RAM candidates

Reviewed the current worktree diff at `/opt/benchmark/user/worktrees/snapshot/aioi` against published main `2814e623f442e142275b6ba9ccd88cc2b7c87614`, focusing on `src/sequence/likelihood.cpp` proposal02 outgoing scratch and proposal04 index-set compression. Read-only static inspection; no production edits, build or timing.

## Findings

**No actionable correctness defect found in these two changes.** This is a static-review conclusion, not a test or RAM-performance claim.

## Outgoing scratch reasoning

- The saved outgoing per-edge key includes parent incoming token, exact sibling subtree token and exact sibling branch-length bits. Each incoming propagation key includes the saved outgoing token and exact child branch length. `reuse_propagated` therefore skips reconstruction only when both the outgoing dependency and already-propagated incoming row are valid. It does not require the numeric scratch row to remain present.
- On a scratch hit, sibling_message checks edge owner and exact saved token as well as dependency key. On a scratch miss with unchanged key it rebuilds the identical row and preserves that key's identity token; an existing propagated child remains valid. Changed inputs receive a fresh monotonic token. `fresh_token` never resets on release or model update and explicitly rejects exhaustion, so recycled NodeIds cannot accidentally collide with old scratch tokens.
- Model updates clear node/incoming/outgoing keys. Tree-size changes rebuild incoming/outgoing entries. Old scratch can retain capacity after these events but cannot pass the new saved-token check. Full release drops scratch storage and resets owner/token.
- Numeric scratch is consumed immediately by propagation or final profile assembly. Neither writes the scratch while reading it. Incoming source, native partials and scratch have separate owners. Returned EdgeLikelihood objects copy coefficients, inside/outside values, scales and substitution metadata; they do not borrow scratch memory.
- Public prepare_edge_likelihood is covered by Impl::FailureGuard. An allocation or token-exhaustion failure clears all numeric/key workspace on unwind. Partial scratch writes cannot be certified on retry. The newly changed code publishes saved key/token only after numeric reconstruction completes; existing-key reconstruction failures also trigger complete recovery.
- Existing native preparation/branch frontier keys still drive all sibling tokens; the patch does not weaken topology/model/branch invalidation. Existing sequence_preparation_tests covers root/NNI/renumbered trees, parameter changes and saved profiles. sequence_transaction_tests covers allocation interruption and retry/rollback. Relevant tests must still be executed on the integrated binary.

## Index-set reasoning

- PatternLess points to the `p.masks` vector object, not to its reallocatable data or row storage. Growing p.masks leaves that object address valid and preserves logical row indices.
- Already-indexed rows remain immutable, preserving the ordered-container comparator invariant. Only a new row is appended before insertion of its new index. Heterogeneous lower_bound compares the new full pattern against indexed rows using the same lexicographic vector ordering as the original map.
- First-occurrence ordering and exact duplicate weight accumulation remain unchanged. No hash or collision assumption was introduced.
- On allocation failure in p.masks, p.weights or set insertion, the local function unwinds and returns no partially built Patterns. The set is destroyed before p. Returning p can move its storage before the set destructor, but ordered-container node destruction does not invoke the comparator, so it does not dereference the moved-from rows.

## Boundaries

Review does not prove wall time or process peak RSS improvement. Per-edge scratch reconstruction can increase arithmetic when a formerly cached outgoing row has been overwritten, so the parent's comparable timing gate remains necessary. No recommendation to weaken numerical comparisons, independent verification, allocation-failure coverage, or standing-five-method requirements.
