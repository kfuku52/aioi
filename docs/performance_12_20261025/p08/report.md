# P08: precomputed tree-transfer reciprocals

**Decision: reject at the static numerical-compatibility gate.** No production
source was edited, no candidate patch was applied, and no build, timing,
allocation probe or inference workload was run. There is no speed claim.

Baseline inspected: clean published main
`2814e623f442e142275b6ba9ccd88cc2b7c87614`, under
`/opt/benchmark/user/worktrees/snapshot/aioi`.
The benchmark-performance skill was read. This is the initial design assessment
requested by the coordinator, before implementation and measurement.

## Proposed mechanism and actual code

`src/numerics/tree_transfer_solve.cpp:114-126` divides each RHS leaf by the
immutable diagonal, and each fork's left/right source by its immutable sibling
denominator. Precomputing their reciprocals would replace repeated divisions
with multiplications. The divisions exist and recur for every solve.

However, IEEE-754 `round(b/a)` is not generally equal to
`round(b * round(1/a))`. This is a change of arithmetic, rather than reuse of an
identical previously rounded expression. It contrasts with the already adopted
rounded `(1+sibling_gain)` precomputation at lines 65-67, which stores the exact
same addition consumed by later RHS passes.

## Analytical counterexample (not an executed test)

The supported Apple arm64 target has 53-bit `long double`, as also recorded in
the existing round2 scalar-solver assessment. Take a one-node tree with diagonal
`a = 0.625`, RHS `b = 0.1875`, and zero left, right and recipient couplings.
All values are finite, coefficients are nonnegative, and the diagonal exceeds
the existing `1e-14` check. No sibling pivot or branching-process boundary is
needed.

The exact ratio is 3/10. Round-to-nearest binary64 division produces
`0x1.3333333333333p-2` (0.29999999999999999), whereas multiplication by the
binary64 reciprocal of 0.625 produces
`0x1.3333333333334p-2` (0.30000000000000004). The constructor's zero node gain
does not erase this difference when the solution is returned at line 145.

The independent returned-double residual at lines 164-177 then rounds
`0.625 * baseline_result` to exactly 0.1875, but the reciprocal version's product
is 0.18750000000000002776, a residual of `2^-55`. The public finite positive
tolerance `1e-17` yields a threshold of `1.875e-18`. The ordinary division accepts
this one-node solve and reciprocal multiplication rejects it. Thus the proposal
can change both returned result bits and success/error behavior while leaving
the residual code and every threshold untouched.

This counterexample is derived from binary64 rounding; no executed compiler or
runtime transcript is claimed. The equivalent arithmetic-only reproduction
source is retained in `rounding_example.cpp` for a later authorized diagnostic.
The same simple example with diagonal 10 and RHS 3 also changes result bits.

On x86 targets, wider `long double` can hide some final double differences.
Its extra precision does not make rounded reciprocal multiplication a general
identity, nor establish unchanged residual acceptance on all supported targets.

## Compatibility and prior evidence

The public solver permits arbitrary finite RHS values and any finite positive
tolerance. `tests/unit/tree_workspace_tests.cpp:60-80` explicitly protects
archived result bits, residual acceptance, failure restoration and exact retry
behavior, including `1e-30` residual failures. A default-tolerance-only comparison
would not cover this contract.

The interval subcritical certificate at lines 69-99 should remain unchanged.
Replacing division inside it would additionally invalidate the existing
outward-rounding argument unless a separately proved interval reciprocal
operation were introduced. Restricting the proposal to RHS passes avoids that
extra defect, but not the counterexample above. Changing factorization would
also perturb gains and pivot acceptance and is outside the smallest proposal.

The prior round2 P07 reused RHS storage while preserving divisions, yet failed
its representative wall-time gate. That does not establish performance of this
proposal. Round2 P10 separately demonstrates why ordinary tolerance agreement
is insufficient: a residual-only redesign changed acceptance for 949/11,776
boundary cases and was rejected. No earlier timing is reused as P08 evidence.

Extra diagonal reciprocal storage would also add O(species nodes) retained
memory; replacing denominator storage in place could avoid one additional
array, but would require careful separation from factorization. Neither tradeoff
repairs numerical compatibility.

## What would be required to reopen it

An explicitly authorized arithmetic/solver-contract change would need separate
cross-platform boundary analysis, independent high-precision residual checks,
nonfinite/underflow/overflow cases, subcritical certificates, fallback-path
behavior, gradient/likelihood/search-decision checks, and the standing five-method
comparison before any timing-based adoption. It is not justified by the current
runtime-optimization request. A power-of-two-only specialization might retain
arithmetic in restricted ranges, but its frequency and benefit are unknown and
it is not recommended as a follow-on implementation here.

The initial proposal has therefore stopped before benchmarking, ASan/UBSan,
reference or five-method runs. No missing performance measurements are labeled
successful, and no reduced acceptance threshold or fallback workaround is
recommended.
