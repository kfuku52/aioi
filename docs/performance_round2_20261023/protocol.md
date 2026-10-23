# Ten further CPU performance proposals, 2026-10-23

User scope: ten separate subagents assess one proposal each, investigate promising
candidates further, then commit verified improvements locally. No push/release.
The initial dirty tree is frozen with its source manifest, Git diff and environment
in `benchmarks/results/performance-round2-20261023/`. Preserve all preceding work,
historical evidence and the original specification bundle. Agents edit only their
numbered experiment/report directories and isolated source copies.

## Registered proposals

1. Bounded stack scratch for edge-likelihood trials, with dynamic storage for
   larger supported public models.
2. Hoist category/eigenvalue products out of the per-pattern derivative loop.
3. Remove native-pruning clears of values fully overwritten before use.
4. Fill transition matrices directly into owned destination storage.
5. Remove redundant initialization in the independent positive-recipient operator.
6. Avoid unnecessary vector copies/allocations in DTL raw joins and mixtures.
7. Reuse the owned RHS in the exact triangular DL solve.
8. Reduce canonical-Newick recursion and binary-node temporary allocations.
9. Reuse quasi-Newton finite-difference trial vectors without changing trial order.
10. Improve scalar dense-LU substitution/residual data access with unchanged sums.

## Measurement and adoption

Read `.agents/skills/benchmark-performance/SKILL.md`. Freeze each proposal's exact
scope, workloads, seed, equivalence rules and criteria before timing. All study
builds, tests, audits and timing series must use
`python3 benchmarks/performance_round2_20261023/run_serial.py COMMAND ...`.
It also acquires the active preceding study's lock. Never reacquire from a child.
At most two compile jobs. Research and small file edits may proceed concurrently.
Other user jobs/OS activity remain on this shared Apple M2 Max host; disclose this.

Use Release/C++20 and audited pinned BEAGLE without fast-math. Include realistic
sizes and boundary/adverse inputs for the affected path. One warmup plus at least
seven alternating paired repeats where practical; save every sample, exit status,
command, source/binary hash, wall/CPU time and peak RSS where relevant. Report
setup, kernel and whole-inference effects separately. Tiny/noisy differences do
not establish a speedup. Do not change a registered gate after observing results.

Candidates must preserve every arithmetic expression's operation order, input
contracts, normalization, residual/certificate checks, output and trial ordering.
Default equivalence gate is bit identity for fixed-work scores/derivatives and
identical exceptions/exit codes; any necessary weaker tolerance requires a recorded
amendment before measurement and independent numerical verification. Public mutable
objects, model updates, branch/topology/root edits, rollback and allocation-failure
recovery must be covered when affected. No change to model or search defaults.

A kernel candidate needs a reproducible >=5% affected-path median wall reduction
or a demonstrated reduction of at least one allocation per hot invocation with
no measured regression >3% on affected representative cells. Confirm with a second
independent alternating series before adoption. An initial candidate is not adopted
merely because this gate passes: inspect its implementation, test the actual CLI
on relevant completed inferences (same scientific outputs/work, wall/CPU/RSS), run
native/reference and ASan/UBSan coverage as applicable, and the common five-method
suite on the actual integrated binary. Failed/partial/timeout/missing/unrun cases
stay in denominators. Shared ceilings do not equal consumed time/evaluations.

Use a fresh registered suite for any additional cohort/model scope. Verify exact
execution keys and output inventories for all reused results, with timing dates
and conditions. Update `docs/five_method_comparison.md` and implementation status
with actual evidence. Commit only this task's verified changes/evidence, preserving
unrelated dirty/staged work; inspect the final commit diff. Do not force adoption
if all candidates fail.
