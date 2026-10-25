# P05: bounded decay scratch in transition matrices

Baseline: clean published `2814e623f442e142275b6ba9ccd88cc2b7c87614` at `/opt/benchmark/user/worktrees/snapshot/aioi`.

**Decision: a small, safe candidate for measurement; no adoption or speed claim without new timings.** This is separate from the previously rejected direct-destination transition storage and edge-trial scratch proposals. No production source, build or benchmark has been changed/run in this assessment.

## Actual opportunity

`src/sequence/likelihood.cpp:271-274` uses a four-double local array and a dynamic vector for larger state counts. All nonzero-length 20-state AA transition calls allocate a 20-double decay vector before constructing the same 20x20 transition matrix. Native workspace preparation (`:491`) and BEAGLE matrix preparation (`:926`) call this routine per changed edge/category; edge positive-probability fallback also calls it (`:801`, `:843`). The result matrix vector remains allocated and this proposal does not change its destination or copy.

The standalone `candidate.patch` changes only `std::array<double,4>` to `std::array<double,20>`. For nonzero lengths and states 5..20, one temporary C++ allocation is removed per transition call; DNA (states <=4), zero lengths and states >20 retain the same allocation count. For an AA G4+I changed edge, four positive-rate transitions would avoid their decay allocations; the zero-rate identity still takes its original early return. This is an operation-count deduction, not a measured whole-process allocation or performance result.

## Compatibility and numerical reasoning

- `Substitution` is a public mutable aggregate. No cached result or new aggregate field is added, so callers that edit frequencies/eigenvalues/eigenvectors/states continue to read their current values on every call.
- States >20 retain dynamic fallback, including public 21/24-state callers and any future 61-state model. The patch does not claim codon-model implementation.
- The length validation and zero-length early return precede scratch setup and remain unchanged.
- Every decay element read by the matrix loops is assigned first; the array deliberately stays uninitialized. Existing exponential/matrix/sqrt/negative-probability expressions and all loop orders remain identical.
- The nominal fixed scratch increase is 128 bytes (32 to 160 bytes), independent of taxa, sites and category count. This routine is not recursive. Exact machine stack frame size depends on compiler register allocation.
- No mutable scratch state is shared between concurrent calls. RAII and dynamic allocation failures beyond the bound retain existing ownership behavior. AA now has fewer possible allocation-failure points, which is expected and must not be confused with preserving a specific injected allocation index.
- Numerical bit equality still needs testing: changing local storage can alter optimization/code generation even without changing C++ arithmetic.

## Why earlier rejections do not answer this proposal

`docs/performance_round2_20261023/04_transition_storage/report.md` explicitly retained the AA decay vector and changed result storage/copy. Its representative BEAGLE AA median wall ratio was 1.12052, so it was rejected. The proposed patch changes neither those destination buffers nor API.

`docs/performance_round2_20261023/01_edge_scratch/report.md` replaced much larger per-trial decay/probability/outer fallback containers in `EdgeLikelihood` and failed representative wall gates despite allocation reductions. It did not change `Substitution::transition`'s local decay. Its noisy/regressive results make a new timing gate essential; an allocation saving alone is insufficient for adoption.

## Suggested measurement gate

1. Build baseline and candidate from identical frozen production source, compiler, flags and dependencies. Keep this one-line change isolated. Use the shared serialization lock.
2. Untimed numeric bit comparisons for states 4, 6, 20, 21 and 61; valid complete eigen arrays; lengths 0, denorm/min-positive, short, ordinary and large; invalid negative/NaN/infinite lengths; negative-matrix error inputs. Preserve all results/failures. Include existing public six-state branch test and normal independent DNA/AA pruning.
3. Untimed allocation probe verifies the expected one-allocation reduction at states 5..20 and no reduction elsewhere. Disable allocation counting during timings.
4. Repeated alternating direct-transition blocks at least about a second each for DNA JC/GTR and AA LG/WAG, then native/BEAGLE changed-edge matrix preparation at short and representative alignments. Include Gamma4+I and both zero/nonzero branch lengths. Save commands, hashes, wall/CPU/RSS and per-cell denominators.
5. Require reproducible material wall benefit in affected representative cells and no unacceptable regression in DNA or AA controls; do not select workloads after observing outcomes. If only allocation count improves and speed remains flat/noisy, reject under this speed task.
6. Only after passing, run affected and complete CMake/CTest/reference/sanitizer checks, whole-inference trace/tree/work equality, and the standing five-method refresh on the actual integrated binary. Small standing DNA inputs cannot demonstrate an AA-specific improvement.

Expected priority: below removal of repeated transcendental calculations or substantial traversal overhead, but inexpensive to prototype. No measured before/after speed number exists for P05.
