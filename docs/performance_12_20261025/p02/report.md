# P02: reuse category log weights in shared root reduction

Baseline: public HEAD `2814e623f442e142275b6ba9ccd88cc2b7c87614`.

Decision: **promising for measurement, not yet approved for adoption**. Restrict the first candidate to `SequenceLikelihood::evaluate` shared-root reduction (`src/sequence/likelihood.cpp:865–877`). It currently calls `log(weight[cat])` inside every positive-probability site/category cell although weights are constant during the call. Precompute exactly the same libm result once per positive-weight category. Retain `(log_weight + log_probability) + scale`, category order, site order and logadd exactly.

`EdgeLikelihood::prepare_mixture` (line 776) already implements the same idea. Its normal cached evaluate/derivatives path does not have repeated weight logarithms. Changing those paths duplicates prior work; leave the uncached independent path unchanged for initial validation.

## Scope and risks

- Shared root is enabled only with incremental caching, explicit root sharing and at least 1000 taxa (`Impl` constructor, line 650). This does not speed ordinary small-tree BEAGLE root evaluation or the standing 112-input suite. Report any benefit as a large-family shared-root result.
- Local per-evaluation cache adds one K-double vector allocation. Measure K=1 as well as ASRV cases. If allocation overhead dominates or compiler already hoists log, reject or separately assess an owned-scratch variant.
- Only positive weights are logged. Zero weights keep the same skip; zero probabilities keep the same logadd skip. Zero rate (+I) affects pruning, but not this reduction. Negative/NaN weights remain skipped by the existing predicate.
- A local cache avoids persistent state, invalidation, public field mutation and model-update transaction risks. Model updates are reflected naturally. `release_workspace` needs no new invalidation. Allocation failure is inside existing `FailureGuard`.
- Floating-point expression order and input values stay unchanged. Expected supported-model output is bitwise identical. Explicitly test +I boundaries, zero weights, tiny probabilities and model update/release before claiming equivalence.
- `const auto values=...` copies spans, not partial arrays: the members are `vector<span<double>>`. Root-array-copy removal is not an opportunity here.

## Required measurement and correctness gates

1. Freeze source/binary/compiler/dependencies. Identical Release flags. Serialize timings with the study lock; no overlapping builds/tests.
2. Root-reduction microbench: 4/20 states, 1/4/5/8/9 categories, 100/1000/10000 distinct patterns, zero/tiny probabilities and zero weights. Warmup plus seven alternating pairs; bitwise compare all outputs and preserve checksum to prevent elimination.
3. Actual shared-root cached evaluation and branch edits: at least 1000 taxa, balanced/comb shapes, identical input/tree. Assert `backend()==aioi-native-double-shared`. Compare exact scores/work counts, plus fresh full BEAGLE/reference where tractable. Record wall/CPU time, peak RSS and allocation increase. No whole-inference claim from a reduction-only test.
4. Affected shared_root/native_workspace/sequence_transaction tests, model update/release checks and full CMake/CTest gates before adoption.
5. Refresh all five standing methods, preserving every status/denominator. Its small trees do not exercise the kernel. Register an explicit additional large-tree suite before any new-scope claims.

No build, benchmark, production edit or speed estimate was performed in this design review. `candidate.patch` contains only the un-applied shared-root local-cache change.
