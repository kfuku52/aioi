# P03: Cache the zero-rate category's edge probability

Baseline: published `eff831a167416dc02db9dba8c5941ce0920d78c7`, inspected through `git show HEAD:path` in `/opt/benchmark/user/repos/aioi`. The dirty worktree was not edited. This is a static assessment: no build or timing was run and no speedup is claimed.

## Candidate and actual call path

`EdgeLikelihood::evaluate` (`src/sequence/likelihood.cpp`, line 802) and `EdgeLikelihood::derivatives` (line 838) recompute, for every trial length and every pattern in each zero-rate category, the ordered inner product `sum_i outside[offset+i] * inside[offset+i]`. Its derivative is exactly zero, and the product does not depend on the trial branch length. The existing loop initializes the accumulator to positive zero and visits ascending state indices; an identical one-time loop could preserve returned floating-point bits.

`src/search/nni.cpp` creates one reusable `EdgeLikelihood profile` per branch-optimization pass and prepares it once per branch. It can then call `derivatives` up to 12 times, evaluate both exact branch boundaries and call a bounded derivative-free optimizer. The prepared inside/outside arrays remain unchanged during these trials, so this production scope has a valid reuse lifetime. The profile is overwritten for the next edge, and models can change between fitting rounds.

Standard +I construction inserts one zero-rate category at index zero. This affects DNA and AA +I models; JC without +I does not benefit. Custom public Substitution values can contain multiple zero-rate categories, so a generic implementation must not assume exactly one.

## Why the simple field-cache change is rejected

`EdgeLikelihood` is an exposed aggregate whose substitution, inside, outside and all other arrays are public and mutable. Existing evaluate/derivatives read the current inside/outside for zero-rate categories. Caching those arrays' inner product in `prepare_mixture` and trusting the cache afterwards silently changes the result when an existing caller modifies inside or outside. The existing mixture cache only depends on category weights/log scales, so its current invalidation obligations do not include those arrays.

`tests/unit/model_tests.cpp::mixture_weight_tests` also calls prepare_mixture using only weights, rates, pattern_weights and log_scales, without inside/outside buffers or state-frequency metadata. Reading the new data unconditionally would invalidate that supported preparatory use. The reusable-profile tests additionally require that uncached backend overwrite clears caches and that returned snapshots remain independent after workspace release/model changes.

A full input snapshot or rehash/equality validation before every trial would add O(patterns * zero_categories * states) work, the order of the dot product being removed. It is unlikely to be an attractive implementation.

## Safe deeper variant

If future measurements show a material +I-specific bottleneck, introduce an internal scoped prepared evaluator in the branch optimizer which borrows a const EdgeLikelihood for a lifetime in which no array/model is mutated. It can own zero-rate products, and member evaluation helpers can use this prepared state only through that scoped evaluator. Leave the existing public evaluate/derivatives behavior unchanged. This is appreciably more code than the simple cache proposal and should follow measurements, not be introduced speculatively in this round.

## Verification and benchmark plan if that variant is pursued

- First record baseline profile-preparation and trial timings/counters for JC+I, GTR+G4+I, HKY+G8+I, LG+G4+I and WAG+G8+I, including 0 and high invariant fractions and realistic multi-pattern alignments. Retain no-I controls.
- Compare one preparation plus a production-like branch trial sequence, not only an artificially many-times-repeated prepared inner loop. Use one warmup plus at least seven alternating pairs under the shared execution lock; record wall, CPU and peak RSS.
- Exact-bit compare all returned value/gradient/Hessian components against the existing legacy edge reference at lengths 0, -0, denorm_min, 1e-12, 0.01, 0.5 and 10. Keep cached and uncached mixture paths, ambiguous masks, all-zero mass, underflow fallback and multiple/zero-weight zero-rate categories.
- Verify mutable public profiles still reflect current inside/outside/rates without any new call requirement. Include model replacement, prepare_mixture with incomplete arrays, reusable profile shrink/overwrite, workspace release and allocation interruption.
- Require identical actual inference trace/tree/likelihood/evaluation counts and no material regression in no-I inputs. Run affected native/reference/sanitizer CTests and refresh all five standing methods with the actual candidate binary. Register a separate +I suite before outcomes if that scope is measured.

## Decision

Reject the straightforward public-field invariant cache for this round. A scoped immutable evaluator is conditionally plausible but not justified by measurements yet. No implementation patch or benchmark was produced, and no performance number is claimed.

Clean worktree confirmation: `/opt/benchmark/user/worktrees/snapshot/aioi` is the same HEAD. Exact relevant locations: `include/aioi/likelihood.hpp:33-36`, `src/sequence/likelihood.cpp:776,802,838`, `src/search/nni.cpp:175,195`, `tests/unit/model_tests.cpp:474-483`.
