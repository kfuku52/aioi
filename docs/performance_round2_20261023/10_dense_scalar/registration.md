# Proposal 10: scalar DenseLu data access

Registered before compiling/timing, 2026-10-23. Frozen baseline is
`benchmarks/results/performance-round2-20261023/baseline-source`.

Scope: `DenseLu::substitute` holds each scalar in a local variable and a row pointer,
publishing once per row; `solve` computes four independent residual rows together,
with each row's j order and final row/check ordering unchanged. Factorization,
batched algorithm, positive-witness certificate, policies, tolerances, pivot order,
allocations and public API remain unchanged. The witness uses the same substitute;
its observed results and exceptions must also remain bit identical.

Build: Apple clang C++20 `-O3 -DNDEBUG`, no fast-math. Complete real DenseLu and
real timing translation units compiled directly to avoid the queued full-build
dependency. Setup/factorization occurs outside measured scalar solve loop. Calls
use lvalue RHS (normal public copy contract), consume every output in a bit digest,
and count allocations. Benchmarks run with opt-in timing disabled. Both reference
flags; n=1,7,15,31,63,127,255,511; repetitions max(512, floor(20000000/(n*n+20))) fixed in advance. Matrix A=I-M
has diagonal .8 and dense nonpositive off-diagonals with row mass <=.12, realistic
subcritical branching linear systems. RHS cycles through signed, positive, tiny
and zero values. Seed 2026102310. All builds/audits/timing under run_serial.py.

Equivalence: exact audit transcript equality (bitwise returned doubles including
signed zeros; exception code/message; repeated calls; both policies) on random
pivoting, ill-conditioned matrices, near-singular pivot threshold, zero/tiny/huge
and signed RHS. Independent long-double residual checks for every successful
finite solve and independent long-double pivoted solve for modest well-conditioned
cases. Cover positive witnesses and singleton/empty/mismatched/singular inputs.
Audit before timing and ASan/UBSan audit before adoption. Record native long-double
mantissa width (Apple arm64 may provide no precision advantage); require a separate
80-decimal Python Decimal oracle for selected modest cases when it equals double.

Timing: one full warmup baseline/candidate then seven alternating paired process
repeats. Second independent seven-pair series only if first promising. Preserve
per-cell steady-clock wall, process CPU, process peak RSS, allocation counts,
checksum, setup wall, command, exit status, binary/source SHA256. Shared Apple M2
Max has unrelated OS/user activity. No whole-inference claim from this kernel.

Adoption gate (unchanged common protocol): reproducible >=5% affected-path median
wall reduction or >=1 allocation removed per invocation with no representative
cell >3% regression. This candidate removes no allocations, so needs measured
speed. Assess all representative sizes and both policies, keep noise/regressions
visible; independent confirmation, product tests/CLI/scientific-output checks and
common five-method suite still required by coordinator before commit.
