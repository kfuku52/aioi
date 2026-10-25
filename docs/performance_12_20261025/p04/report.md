# P04: Hoist frequency square roots in edge-profile basis setup

Source: clean published `2814e623f442e142275b6ba9ccd88cc2b7c87614` in `/opt/benchmark/user/worktrees/snapshot/aioi`.

## Decision

**Do not adopt on static evidence alone. Low-priority candidate, not an established performance improvement.** The transformation is small and preserves the arithmetic of each output coefficient, but the source-level repetition might already be hoisted by the Release compiler. The remaining work is constant per profile while profile assembly/pruning grows with patterns, categories and tree size. No build or measurement was performed in this initial assessment, as requested.

## Exact candidate

`src/sequence/likelihood.cpp:734` places `sqrt(s.frequencies[i])` inside the inner eigenstate loop `k`. Move that one declaration to the outer state loop `i`; preserve division/multiplication, index order, all arrays and all later reduction order. `candidate.patch` contains only this edit, and has not been applied to production.

For supported state counts, source-level square-root expressions fall from 16 to 4 per DNA edge profile and from 400 to 20 per AA profile. These counts describe C++ source evaluation, **not measured libm calls or emitted instructions**. No allocation is removed. No state survives the call, so there is no new invalidation, lifetime, thread-safety or public-field compatibility problem. Existing fixed 400-element basis arrays remain unchanged.

## Numerical and API assessment

- `make_substitution()` builds positive supported frequencies. For each state `i`, the new local `double root` is exactly the same `sqrt()` argument/result as every old inner iteration. It does not replace division by a reciprocal or reassociate arithmetic. All `left_basis` and `right_basis` assignments retain their original formulas and order.
- Gamma categories and invariant categories do not affect basis construction; rates/weights are read later. Model updates simply use the newly stored substitution on the next preparation; no stale cache is added.
- Native/reference and cached/uncached profile paths all share this preparation, so all must be checked, including frequency/model changes, zero/very-short edges and rollback/fault recovery.
- Valid finite positive frequencies do not introduce `errno` domain/range failures. The change reduces repeated `sqrt` side effects for invalid arbitrary hand-built substitutions, which are not a reason to claim faster supported behavior. Do not disable math-errno/FP protections just to make this proposal win.
- CMake Release uses ordinary `-O3 -DNDEBUG` without fast-math. Optimizers can identify the loop-invariant square root; without inspecting emitted code under the actual compiler, there is no demonstrated executable-level change. If baseline already has one square root per outer state, reject before timing.

## Representative verification and timing plan

1. Record baseline/candidate source hashes, actual Apple Clang version, compiler arguments, same BEAGLE libraries, OS/CPU, model/input hashes and binary hashes. Build separately under the study's shared execution lock; never overwrite baseline.
2. Inspect `prepare_edge_likelihood()` assembly for the two sources. If equivalent, stop and reject. If not, verify the basis arrays bit-for-bit in an isolated legacy/candidate loop for JC, unequal-frequency GTR, LG and WAG.
3. Use the same owned `EdgeLikelihood` output to retain vector capacity; repeatedly call actual `SequenceLikelihood::prepare_edge_likelihood` on warm cached trees. Cells: DNA JC and GTR+G4+I, AA LG and WAG+G4+I; 8/64 taxa and 16/256/2048 unique patterns, shallow/deep edges, cached and uncached modes. Small-pattern cells resolve constant setup overhead; larger cells prevent a micro-only adoption. Compare every coefficient, scale, inside/outside value, edge evaluation and first/second derivative at zero, denormal, 1e-12, .01, .5 and 10.
4. Existing checks useful here: `sequence_preparation_correctness`, `sequence_branch_correctness`, `edge_exact_regression`, `sequence_transaction_recovery`, plus the full repository CMake/CTest delivery entrypoint. `edge_exact_tests.cpp` compares edge evaluation arithmetic against legacy evaluators using the **same prepared profile**, so by itself it does not independently detect altered basis preparation; the explicit profile-array comparison or independent pruning comparison is necessary.
5. Perform one warmup plus at least seven alternating before/after process pairs serially, with enough calls for each sample to last approximately 1 second. Save wall time, CPU time, peak RSS, all exits and exact numeric comparisons. The existing `benchmarks/native_workspace_20261023/branch_replay.cpp` supplies fixed branch edits and root/edge checks but combines many phases and only three rounds; supplement it with a preparation-focused harness rather than attributing its total to basis setup.
6. Adoption requires a repeatable measured affected-path benefit and no material representative regression, plus exact output/equivalent inference work. Refresh the standing all-five benchmark with the actual final binary if adopted. No whole-inference speed claim follows from a basis-only win.

## Files and actions

- Read the benchmark-performance skill and relevant implementation/tests.
- No production file edited, no build/test/timing performed, no speedup claimed.
- Proposed unapplied patch: `/tmp/aioi-perf12-p04/candidate.patch`.
