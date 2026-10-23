# P07: reuse owned triangular DL RHS

Registered before any P07 compilation, execution audit, or timing on 2026-10-23.

The only production change is the optimized zero-transfer triangular solve in
`src/reconciliation/undated.cpp`. Save the original RHS in the existing mutable
`solve_next` vector, move the owned input vector to the result, and use the saved
RHS in the independent residual and norm calculations. Preserve the exact
recurrence, traversal, divisions, subtraction, tolerance, counters and exceptions.
This does not include P06's mixture change or any other proposal.

Baseline: frozen `benchmarks/results/performance-round2-20261023/baseline-source`.
`prepare.py` records original and candidate source hashes and produces the patch
without touching that source or the working production tree. Build Release C++20
with `-O3 -DNDEBUG`, no fast-math, the frozen baseline archive and pinned BEAGLE.
The focused harness includes exactly the selected `undated.cpp` translation unit
and opens the class's private declaration solely to invoke the hot solve. All
builds, tests, audits and measurements run under the shared `run_serial.py` lock.
Only one compiler process is needed at a time.

Correctness gate: bit-identical full fixed-work traces across variants, including
scores, gradients, public inside values/counts/scales, solver/cache counters and
errors. Species sizes 1, 2, 4, 16, 32, 128 and 1000; balanced and comb trees;
duplicated mappings; eta 0, .37 and 1; ascertainment on/off and uniform/crown
origins; zero, tiny and ordinary direct RHS values. Hold returned solve and public
Inside values across subsequent calls to detect stale state/aliasing; cover
parameter generations, cache budgets, tree edits and failure recovery. Compare
small cells against the independent dense reference within the existing 1e-9
scientific check, while baseline/candidate equivalence remains bit exact.
Exhaustively inject cold public-evaluate allocation failures on a small fixture
and confirm successful bit-exact reuse of each affected model. Independently check
cold direct-solve allocation failure recovery. Run existing reconciliation tests
and a focused ASan/UBSan overlay if the candidate is promising; the root's full
integration gates still apply.

Fixed timing cells: direct solves with 1, 32, 1000 balanced species (200000, 30000,
3000 calls), and uncached public evaluation with 4/8, 32/64, 128/128 balanced
species/gene leaves (2000, 100, 10 calls) plus a 32/64 comb cell (100 calls).
Public timed cells use duplication .02, transfer 0, loss .3, eta .37, detection .8,
uniform origin and ascertainment. Direct calls restore the same RHS, then consume
the returned vector, with all work fixed. Setup and kernel wall/CPU, process wall,
peak RSS, output hash and allocations are recorded separately. An allocation audit
also runs each timing cell with its fixed invocation count; no allocation tracing
is enabled during timing. One warmup pair and seven measured pairs alternate
variant ordering, preserving every failure/timeout and seven-pair denominator.

Adoption gate: reproducible >=5% affected-path median wall reduction or at least
one fewer allocation per hot solve, with no >3% representative measured wall
regression. A second independent seven-pair series, further relevant CLI/native/
reference/sanitizer verification and the integrated five-method suite are required
before adoption. This shared Apple M2 Max host may have unrelated user/OS activity;
small/noisy differences alone do not establish improvement. Retained RHS scratch
adds at most one n-double capacity to the model's already-accounted working memory;
this is reported separately from cache-counter equivalence and RSS.
