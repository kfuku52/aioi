# Proposal 11: release analytic-gradient inside values at their last consumer

Baseline inspected: published `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
Recommendation: **promising measurement candidate**, stronger than merely shrinking caches. The optional patch is nine added lines and does not change arithmetic, model semantics, trials, normalization, or public data structures. No production file, build, timing, commit or push was changed/run.

## Root cause and exact last use

`src/reconciliation/undated.cpp`, `UndatedDtl::evaluate_gradient`, lines 1140–1184 allocates `vector<Dual> f(tree.nodes.size())` and retains every node's values, species counts and derivative arrays until the function returns. Each value is constructed once and `join_dual` returns an independent owner; neither `terms` nor the backend caches borrow `f` buffers.

Every `f[v]` is read by its immediate parent's ordinary raw join. When `eta > 0 || differentiate_eta`, it is additionally read as a grandchild by its grandparent's two X1 rotations. No ancestor beyond the grandparent references it. Thus after all ordinary/rotated terms at node `id` are constructed:

- For eta=0 with `differentiate_eta=false`, release both children.
- For eta>0 **or** `differentiate_eta=true`, release all grandchildren. Also release direct children at the root, since they have no future grandparent consumer.

The patch deliberately runs before the mixture's `log_scale == -infinity` early continue; impossible subtrees also release dead storage. It leaves every term construction and summation in its original order. `Dual{}` move-assignment releases owned vector capacities immediately and does not allocate replacements. No extra solve, recomputation or join is introduced; the total eventual array deletion count remains the same, although allocator reuse/lifetime changes require measurement.

At eta=0 with an eta derivative, the rotated zero-weight terms are still essential for the one-sided derivative. The same condition as the original term-generation code selects the longer grandparent lifetime. At eta=1 the zero ordinary weight does not change the release schedule. Multi-copy species counts and factorial terms are consumed before their owners are released. The root value survives for final marginal probability and derivatives.

## Calculated storage opportunity, not measured RSS

For S species, N=2S−1 species nodes and four derivatives, one retained Dual's numeric payload is `8*N*(1+4) + 4*S` bytes, excluding vector headers, temporary RHS/means/terms, context and solvers. With G gene tips the current persistent inside payload is `(2G−1)` such rows. Under the patch, a postorder frontier plus one extra child generation remains: O(depth) rows for binary trees. Ladder trees therefore need only a few numeric rows, despite their large depth.

A deterministic liveness simulation of balanced/ladder postorder layouts (not a timing benchmark) gives:

| S=G | Shape | Current stored inside MiB | Patched maximum stored inside MiB, X1/eta derivative |
|---:|---|---:|---:|
|100|balanced|1.587|0.167 (21 rows)|
|100|ladder|1.587|0.032 (4 rows)|
|1000|balanced|160.061|2.402 (30 rows)|
|1000|ladder|160.061|0.320 (4 rows)|

Plain eta=0/rate-only rows have three active derivative dimensions at tips; the above all-four-dimensional formula is an upper bound in that case. The ordinary no-X frontier is 8/2 rows for balanced/ladder G=100 and 11/2 for G=1000. Detailed theoretical rows are in `storage-estimates.json`. These figures exclude join temporaries, so they are not a total-RAM or RSS guarantee.

## Scope and risks

Only analytic gradient evaluations benefit. Fixed non-gradient likelihoods and the final independent dense verifier use different storage. A full inference may peak elsewhere, including sequence partials; report kernel and full-inference results separately. The optimization has no public API or wire-format change. Keep `f` local and do not combine this patch with a new shared-owner representation without rechecking the last-consumer proof.

The proof assumes a valid rooted tree, as the existing routine already does. It uses existing `children` rather than NodeId ordering or parent metadata and so survives arbitrary NodeId permutations. A newly added model channel with references deeper than two levels must extend this lifetime calculation; document that removal/extension condition near the code.

## Verification before adoption

1. Compare frozen baseline and candidate gradient score and all requested derivative bit patterns on identical binary balanced/ladder trees; eta=0/.3/1, `differentiate_eta` false/true, transfer=0/nonzero, detection=0/near0/1, origin uniform/crown, multi-copy species mapping and impossible subtrees.
2. Include random NodeId permutations, NNI/root candidates and 100/1000 species-size probes. Frozen finite differences and the independent dense-score oracle remain required.
3. Run existing `reconciliation_gradient_tests`, native CTest, mathematical references, full ASan/UBSan including allocation-failure paths, and optimizer budget/monotonicity tests. Do not relax tolerances.
4. Measure serial alternating pairs with warmup and at least five repetitions, reporting process peak RSS, wall and CPU. Use analytic gradient fixed-work probes plus fully completed analytic inference; retain failures/partials/timeouts. Freeze any new cohort before outcomes. Refresh all five standing methods with the actual proposed binary.

## Artifacts

- `/tmp/aioi-ram11/candidate.patch`: optional patch against published HEAD.
- `/tmp/aioi-ram11/storage-estimates.json`: deterministic numeric-storage accounting, not RSS.
