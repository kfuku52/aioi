# Proposal12: search candidate/tree retention

Baseline inspected: published `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
Recommendation: **defer** further production changes pending a focused retained
tree measurement. No production source, builds, timing, commits or pushes changed.

## What is already implemented

`src/search/nni.cpp:314–330` uses `NniCandidates` and `SprCandidates` by default.
The `ranked` entries store exact move descriptors with an empty `Tree`, then
`materialize` creates trees only for candidates chosen for refinement. Changing
the independent `nni_neighbors`/`spr_neighbors` vector-returning API would not
reduce ordinary CLI memory and would remove the full-recompute comparison path.

`src/search/nni_candidates.cpp:20–43` owns one in-place candidate and restores NNI
with the inverse move. `src/search/root_candidates.cpp:8–39` owns one reusable
candidate plus O(G) adjacency; unique labelled CLI tips avoid quadratic canonical
string sets. `src/search/spr_candidates.cpp:31–47,90–138` owns immutable original
and mutable candidate trees, a bounded undo set, topology intern metadata and a
visited set. Its two tree snapshots cannot be replaced with a borrowed constructor
argument without changing lifetime/copy/move contracts for the public iterator.

## Materialized candidates are still live for a reason

Primary refinement (`nni.cpp:337–375`) selects a deterministic union of joint,
sequence, reconciliation, and exploratory/guide ranks. With default K24 this is
at most36 entries. Rescue (`nni.cpp:397–412`) selects at most48 entries, overlapping
the first set in practice. At most84 distinct trees can therefore be materialized
under these defaults, versus one descriptor per unrefined candidate.

Those trees contain optimized branch lengths and possibly changed roots. The
fallback at `nni.cpp:385–394` rescans all ranked candidates after parameter updates;
rescue can revisit a primary-refined candidate. Replacing a refined tree with its
initial move descriptor would lose updated lengths/root, alter scores and later
search behavior. Dropping non-winning candidates also changes the bounded search.
Neither is a valid equivalent-output RAM optimization.

The immutable `current=result.tree` snapshot (`nni.cpp:268`) also cannot simply
become a reference: later `fit`/`all_branches` mutates `result.tree` before lazy
ranked candidates are materialized/rescored. It preserves the correct round input.

## A safe small candidate

`Candidate best{current,...}` (`nni.cpp:269`) copies a whole tree before any strict
improvement exists; the later reset `best={result.tree,...}` (`nni.cpp:385`) repeats
this. Both can initialize an empty tree: `commit` only consumes `best.tree` when
the score strictly improves, and all three improvement paths fill that tree
(`retain` copies/materializes; `retain_root` copies its tree).

This removes one initial O(G) snapshot, but a first improving proposal immediately
replaces the saved space. It therefore may not change peak RSS at all. It is lower
priority than eliminating O(G*patterns*categories*states) numeric message arrays.
An optional two-line patch is supplied separately, **unmeasured and not adopted**.

For binary G-tip trees, one snapshot's owned payload is approximately
`(2G-1)*sizeof(Node) + 2*(G-1)*sizeof(NodeId)`, plus vector spare capacity and any
non-SSO label storage. On a typical libc++ layout with80-byte Node/8-byte NodeId,
this is about0.168MiB at1000tips or1.678MiB at10000tips; these are ABI-dependent
calculations, not allocated-byte or RSS measurements. Eighty-four fully distinct
snapshots would be about14.1/141MiB respectively, but releasing them changes
behavior unless their full updated state can be recovered exactly.

## Validation if pursued

Use immutable published and candidate libraries, identical fixed/evaluation-capped
NNI/SPR/root searches, no-refinement and K24 controls, ladder/balanced trees,
both streamed and legacy candidate paths, parameter rescoring and rescue triggers,
no-improvement and budget-interrupted early returns. Compare final tree bytes,
every trace event/action/objective, counted evaluations, candidate/root/rescue
counts and fixed-state scores. Include the iterator copy/move and duplicate-label
contracts. Measure alternating serial paired RSS/time after warmup; pass full
native/reference/sanitizer gates and the unchanged all-five standing suite before
any push. The history trace is one small string per accepted/search event and is
not the dominant RAM requirement on ordinary default-round searches.
