# Proposal 8: exact canonical Newick, preregistered 2026-10-23

Freeze point: before building, testing or timing this proposal. Source is the
round-two frozen `baseline-source/src/sequence/likelihood.cpp`. A preparation
script extracts the exact baseline function as an independent reference and
produces a complete production translation-unit overlay with only the following
changes: replace its `std::function` recursion with a generic recursive lambda;
serialize two child strings directly, in the same lexicographic order. All other
arities retain the old vector/sort path. Do not reserve, change length formatting,
locale, label quoting, traversal order, root treatment, or public tree semantics.

Every build, check, audit and timing command runs inside the study's
`run_serial.py` lock; scripts refuse direct execution. Release C++20, `-O3
-DNDEBUG`, audited pinned BEAGLE, no fast math. Use the frozen baseline archive
and replace only its `likelihood.cpp.o` member with the complete patched object.
Link independent baseline and candidate drivers and a candidate CLI from these
archives. Record exact commands, hashes, compiler and baseline CMake flags.

Equivalence requires identical public strings and exception types/messages,
including binary/unary/multifurcating trees, a single leaf, unrooted flag,
asymmetric shape, long/empty/quoted/Unicode leaf labels, ignored internal labels,
all child permutations at arities 1 through 4 and 50 seeded permutations at
arity 17, duplicate labels, missing/zero/negative-zero/denormal/
extreme/infinite/NaN lengths, and a custom global decimal/grouping locale. Invalid
root and descendant indices must throw identically. Public object edits to
labels, length, children, root and whole-tree replacement must not leave stale
state. Compare actual NNI/root stream outputs and restored source trees to the
frozen function. Sweep injected allocation failures on representative binary and
arbitrary-arity public trees without lengths; after each failure serialization must recover and
the input must be unchanged. The number and timing of allocation failures may
change because eliminating allocations is the intended optimization.

Kernel panel: balanced and comb shapes with 10, 100, 1000 and 10000 leaves, with
and without branch lengths. Probe each shape/size in a separate process first.
The public recursive implementation has a finite stack boundary: a failed probe
is retained as failed and excluded from speed comparisons for both versions;
there is no new promise to support arbitrary depth. Fixed iterations are
max(1, 500000 / leaves) for balanced trees and max(1, 50000 / leaves) for comb
trees, capped at 5000. Candidate generation panel: complete NNI and root streams
at 10, 50 and 100 leaves with either unique or repeated labels; repeated labels
exercise actual production canonical deduplication. Iterations: 20, 3 and 1.
Allocation counting is an untimed one-invocation probe before each timed loop;
the timed loop disables counting. It retains allocation-probe iterations/counts
and allocations per invocation separately from elapsed kernel wall/CPU time.
This avoids making removed allocations artificially expensive in the comparison.
The driver also prints emitted-byte
count, visited-candidate count and deterministic FNV-1a output hash. Measure
setup separately. Wrapper records process wall/CPU, peak RSS, command, exit,
stderr and binary hash. All measured string bytes and candidate orders must
agree, rather than comparing two serialization formats.

Run one warmup then seven alternating baseline/candidate pairs per cell, keeping
all observations. Preliminary adoption requires median paired kernel wall gain
at least 5%, or at least one fewer allocation per hot invocation with no median
regression over 3% in any completed representative cell. Confirm on a second
independent series with the same panel and gate. Tiny/noisy differences do not
establish a speedup. Run ASan/UBSan equivalence coverage and production tests.
Record any unsupported/deep/failed/partial/timeout cases with denominators.

Actual CLI panel: completed 8-gene DNA GTR+G4+I and amino-acid LG+G4+I,
sequence-only NNI inference; fixed parameters/root, one thread, seed 0,
32 deterministic sites, 8 candidate refinements, maximum 100 rounds and 500000
evaluations, 60-second external watchdog. Reuse only the registered immutable
proposal-1 input generator protocol (seed 2026102301), copying generated files
into this proposal's directory. One warmup and seven alternating pairs. Require
identical scientific JSON after dropping only runtime/path/provenance fields,
final Newick and search trace. Report whole-process wall/CPU/RSS independently
of kernel results. Integrated native/reference tests, five-method comparison,
documentation and commit remain the parent agent's adoption responsibility.

Shared Apple M2 Max host, macOS, other OS/user activity possible; serialization
prevents this study's timing/build work overlapping other registered study work.

Premeasurement duration amendment: preserve the original second series, and add
an independent duration-confirmation series with the same 28 cells, one warmup,
seven alternating pairs, and unchanged 3% regression threshold. Set each cell's
fixed iteration multiplier to max(1, ceil(0.5 / initial BASELINE median kernel
wall seconds)); candidate times cannot affect this rule. Freeze all multipliers
and input/binary hashes in duration-confirmation-plan.json before this series.
The longer series resolves sub-millisecond control/candidate-cell noise without
removing the original regression or weakening the gate.

Before corrected CLI timing: preserve all 32 failed cli-initial processes (both
binaries reject --sequence-seed off with fixed parameter mode). Remove only the
invalid --sequence-seed off option, retaining fixed mode, inputs, models, limits,
threads, seed, warmups, repeats and every other argument. Fixed mode does not run
ML sequence seeding. Record this compatibility correction and run cli-corrected
as a fresh series. Failed attempts remain in their original denominator; no
performance claim may use rejected commands.
