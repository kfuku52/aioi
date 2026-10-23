# P07: rejected after first timing series

The proposed RHS-storage reuse is correct on registered checks and removes one
allocation per hot triangular solve, but fails the unchanged performance gate:
the 1000-species direct solve is 7.47% slower at the paired median, with six of
seven pairs exceeding the permitted 3% regression. Do not adopt this patch.
This experiment changed no production source or Git history.

The candidate saves the original RHS in existing `solve_next` scratch and moves
the owned input into the result. Recurrence operations, divisions, traversal,
residual/norm calculations and tolerances are preserved. Each model retains an
additional n-double capacity after its first solve, included in existing working
memory accounting. Caller review found no moved scratch argument or nested solve;
the harness checks returned storage isolation across subsequent calls.

The completed `first-corrected` series used the exact frozen compiler,
arm64/SDK/C++20/Release flags, warning flags, pinned BEAGLE includes and linker
configuration. One warmup and seven alternating measured pairs per cell completed:
49/49 measured pairs had identical hashes/work; 112/112 timing processes succeeded.
Allocation tracing was disabled in every timing process (all counters zero).
Separate allocation probes produced:

| Fixed cell | Calls | Baseline median kernel ms | Candidate median kernel ms | Paired median change | Saved allocations/call |
|---|---:|---:|---:|---:|---:|
| Direct, 1 species | 200000 | 6.175 | 2.521 | -58.76% | 1 |
| Direct, 32 species | 30000 | 6.073 | 5.891 | -2.97% | 1 |
| Direct, 1000 species | 3000 | 25.781 | 28.143 | +7.47% | 1 |
| Uncached evaluate, 4 species/8 genes | 2000 | 21.993 | 20.485 | -6.86% | 39 |
| Uncached evaluate, 32/64 | 100 | 34.195 | 33.444 | -2.21% | 375 |
| Uncached evaluate, 128/128 | 10 | 24.979 | 24.972 | -0.44% | 759 |
| Uncached comb evaluate, 32/64 | 100 | 45.398 | 43.673 | -3.10% | 375 |

Medians of pair ratios need not equal ratios of separate medians. These short
cells run on the shared Apple M2 Max host with possible unrelated OS/user activity;
small differences are uncertain. The large direct regression occurs in most
pairs and median kernel CPU time (25.706 to 28.055 ms). Its owned storage increases
from 289224 to 305216 bytes; median peak RSS from 36667392 to 36683776 bytes.
Other cells retain 8 to 2040 additional owned bytes with unchanged median peak
RSS. Setup/kernel/process wall, CPU and RSS samples remain in raw JSON.

The completed run recorded 149/149 successful commands: two complete verification
traces, two fault audits, eight public-test executables (four distinct native
tests per variant), fourteen allocation probes and 112 timing processes.
Each full trace contains 1252 checks, digest 17384760948346189953 and SHA-256
`07feb3cb53d3ed745411e0fa514623f01ad2306928adccfc2f1be1842db9d903`.
Coverage includes balanced/comb trees through 1000 species, duplicate species
mappings, eta 0/.37/1, origins/ascertainment, cache budgets, small-cell gradients
and independent dense checks, zero/tiny RHS, parameter generations, branch edits
and held public/solve outputs. All 606 baseline and 511 candidate injected cold
evaluate allocation failures recovered, plus one cold direct-solve failure per
variant. Candidate-DP, directional-root, reconciliation-reuse and gradient tests
passed in both variants.

The original `first` attempt is a retained failure: baseline verification stopped
because parsed 1000-leaf comb Newick exceeds the M0 nesting ceiling of 512. It ran
no timings or allocation probes. The corrected harness verifies this parser
rejection and constructs the large comb using public `Tree`/`Node` objects for
native solver coverage. Timing cells and production patch are unchanged.

Evidence limitation: the original failed-attempt driver source/hash, commands,
partial trace and run log are preserved, but the original failed-attempt binaries
were overwritten at fixed paths by the corrected rebuild before the parent's
archive instruction arrived. They are not recoverable as original artifacts;
no reconstruction is labeled original. Corrected binaries/object were archived
with hashes in `first-corrected-build/` before any later build.

No second series, standalone candidate CLI inference, full sanitizer/reference
build or five-method suite was run because the first performance gate failed.
No speedup beyond the measured cells or adoption claim is warranted.
`production.patch` remains solely as a rejected experiment.
