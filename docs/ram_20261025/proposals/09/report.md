# Proposal09: transfer dense assembly matrix into LU

Published baseline: `2814e623f442e142275b6ba9ccd88cc2b7c87614`.
Recommendation: **adopt for central measurement**; two small ownership changes,
with no equation, floating-point order, threshold, pivot or residual change.
No production edits, builds, timing, commits or push performed by this agent.

## Verified ownership and usage

- `src/reconciliation/undated.cpp:107` owns both `dense_system` and `solver`.
- `prepare_dense_system`, lines445–455, assembles the coefficient matrix once.
  Only its emptiness guard, two LU constructor calls and capacity accounting use
  this buffer. No iterative residual or derivative computation reads its entries.
- `solve`, line505, lazily builds `Lu(dense_system,!optimized)` by value. It does
  so only when `solver` is null. `solve`, line506, uses `solver->solve`, which
  retains all existing numerical checks.
- The nonoptimized constructor path, lines644–645, eagerly builds the same LU.
- `DenseLu::DenseLu`, `src/numerics/dense_lu.cpp:10`, keeps `original_(matrix)`
  and `a_(std::move(matrix))`. Thus baseline retains THREE dense matrices:
  assembly buffer, original coefficients, LU factors. The proposed two callsite
  moves retain TWO: original coefficients and factors.
- `DenseLu::solve`, lines37–48, continues computing each RHS residual against
  `original_` with existing tolerance. `positive_witness`, lines51–82, continues
  positive Collatz certificate verification against its original coefficients.
  `solve_many` continues per-column residual checks and unchanged tile arithmetic.
- The dense mean-progeny certificate is a separate temporary matrix moved into
  a temporary LU already (undated.cpp:569), so it has no third-copy waste and is
  unaffected. Do not drop `original_` to save additional space: it is necessary
  for the independent checks.
- The iterative residual at lines495–497 uses diagonal/left/right/recipient means,
  not `dense_system`; tree solver fallback can reconstruct the same assembly if
  LU creation fails and is retried. A throwing LU constructor destroys its moved
  input and leaves `solver` null; `prepare_dense_system` rebuilds on retry.
- `with_parameters`, lines713–714, rebuilds all rate-dependent state from shared
  immutable Context; it never reads another backend's dense_system.
- `working_memory_bytes`, lines717–726, counts the assembly vector's capacity
  and LU's own original/factor capacities independently. Moving correctly removes
  the assembly allocation from retained owned-byte accounting. Lower measured
  backend bytes may alter existing rate-cache eviction, while key/equations and
  score memo semantics remain unchanged; central whole-inference checks should
  retain traces/evaluation counts and inspect any differences.

## Scope and calculated size

Every final undated verifier uses nonoptimized dense/batched mode:
`src/reconciliation/dated.cpp:240–246`, called by analysis.cpp:347 with final=true.
Small optimized models and numerically required lazy dense fallbacks also benefit.
Large optimized structured contexts normally have no dense LU, so a default
`UndatedDtl(...optimized=true)` context-only benchmark will show no change.

For matrix dimension N=2*S−1, saved retained payload is 8*N*N bytes (one third
of the three dense matrix payloads). Selected calculated savings, not RSS:

| Species leaves | Dimension | Saved MiB |
|---:|---:|---:|
|50|99|0.0748|
|100|199|0.3021|
|500|999|7.6141|
|1000|1999|30.4871|
|2000|3999|122.0093|

This may reduce the final-verification peak; the overall process peak could
still be dominated by search message/partial storage or certificate setup.
The patch also avoids an N² copy during factorization. No runtime claim is made.

## Central validation proposal

1. Add `dense-context` workload that constructs `UndatedDtl(species,quality,map,
   rates,"uniform",true,false,false)` at fixed balanced and ladder sizes, then
   outputs ascertainment/extinction checksums and `working_memory_bytes`.
   Compare checksum separately from the intentionally changed byte count. Include
   100/256/512 species, fixed .1/.1/.2 rates and .9 detection; avoid unbounded
   cubic-cost large dense cases. Check original/candidate alternating five repeats
   with wall time, CPU and process peak RSS, no concurrent build/test workloads.
2. Test optimized paths with legacy solver policy to exercise lazy LU, n<31,
   and compare to explicit nonoptimized scalar and batched likelihoods. Include
   eta0/.3/1, rho boundaries, multicopy species counts and subcritical certificate
   boundary cases.
3. Existing reconciliation gradient, dense-LU batch, inside reuse and final-state
   CLI checks must pass; run reference and full ASan/UBSan entrypoints as required.
4. Allocation-failure retry after throwing inside DenseLu is a useful targeted
   ownership regression: a retry must rebuild/solve successfully, or fail with
   the same explicit numerical/resource error, never use a partial solver.
5. Whole-inference paired scientific outputs and the required standing five-method
   benchmark distinguish overall peak reduction from isolated dense storage gain.

Candidate patch: `/tmp/aioi-ram09/candidate.patch`. Storage estimates are in
`/tmp/aioi-ram09/storage-estimates.json`.
