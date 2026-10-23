# Proposal 1: bounded stack scratch in branch trial likelihoods

**Decision: reject the original candidate for adoption.** Exact outputs and allocation
reductions are demonstrated, but both registered timing series fail the unchanged
3% maximum representative-cell median wall-regression gate. No production change
is recommended from this experiment.

The candidate replaces per-trial decay/probability vectors and outer lazy matrix
vector arrays in `EdgeLikelihood::evaluate` and `derivatives` with bounded local
storage: 160 scalar values/eight categories, retaining dynamic storage above those
bounds and all lazy fallback matrices. No profile, model or cross-call result is
cached; floating-point expressions, fallback, iteration order and defaults remain
unchanged. This differs from the prior all-edge batching proposal. Existing profile
capacity reuse and incoming/outgoing message caching remain in the baseline.

## Correctness and provenance

The source is the common frozen round2 snapshot. The complete replacement translation
unit uses the baseline's exact AppleClang21 Release/C++20/arm64/SDK flags, without
fast-math, and links before the identical remaining `aioi_core` archive and audited
BEAGLE. The candidate CLI reuses the baseline's compiled `main.cpp.o`. Actual baseline
and candidate methods are timed in separate linked drivers; extracted exact baseline
functions are used only for bit validation, avoiding an inlining confound.

The actual candidate passes2,553 custom bit/invalid-input/allocation-failure recovery
checks,86,503 existing model checks,3,720 AA checks and169 sequence-branch checks.
The branch suite includes independent pruning, public edits/model updates/workspace
release and rollback-related coverage. Custom cases include cached/uncached mixtures,
zero/short/long/invalid lengths, ambiguity/missing/zero-probability sites, zero weights,
public state/category counts at and beyond both stack bounds, mutable reassignment,
and recovery after every injected allocation failure.

Focused ASan/UBSan passes the same2,553 custom checks with the complete replacement
translation unit and driver/reference instrumented. The remaining archive and BEAGLE
are uninstrumented in this isolated check; this does not claim a fully sanitized
integrated build. Whole-library candidate CTest, reference CTest and integrated
five-method comparison are unrun because this candidate is rejected.

## Measurements and failed gates

All504/504 measured processes succeed (252 initial+252 confirmation), with252/252
paired checksums bit-identical. Failed/partial/timeout/missing measured rows are0.
Common calls remove three allocations per evaluation and four per derivative call;
large public24-state/nine-category and LG+G16+I cells retain their allocation counts.
RSS medians are unchanged or differ by only a few pages. Bounded stack storage
replaces heap scratch; allocation counts are measured by an untimed single-call
probe, with its counter disabled during timing.

The initial series includes blocks as short as9ms and paired ratios0.282–3.874.
It fails the gate with maximum cell median1.166. Before confirmation, a new protocol
retains all18 cells and seven alternating pairs and the original gate, increasing
fixed work by `max(10, ceil(1 / initial baseline median seconds))` per cell. This
calibration uses only baseline duration, never candidate performance or accuracy.
The longer confirmation still fails: LG32 derivatives1.138, LG512 evaluation1.085,
and zero-edge GTR32 evaluation1.488. CPU medians for those cells are near-neutral
or lower, which is consistent with strong scheduling noise but does not establish
its cause and does not waive the wall gate. No stable general speedup is claimed.

The table reports median paired candidate/baseline kernel wall ratios, not the ratio
of the two separate medians. Sizes are requested alignment sites; raw records retain
the actual compressed pattern counts. All samples, process wall/CPU/RSS, commands,
exit status, outputs, load averages, source/object/binary hashes and build logs remain
in `benchmarks/results/performance-round2-20261023/01_edge_scratch/`.

|input/length|operation|allocations/call|initial ratio|long confirmation ratio|
|---|---|---:|---:|---:|
|JC:32:normal|evaluate|3→0|0.817|0.844|
|JC:32:normal|derivatives|4→0|0.802|0.780|
|GTR+G4+I:32:normal|evaluate|4→1|1.086|0.981|
|GTR+G4+I:32:normal|derivatives|7→3|0.787|0.998|
|GTR+G4+I:512:normal|evaluate|4→1|1.011|0.972|
|GTR+G4+I:512:normal|derivatives|7→3|1.063|0.989|
|LG+G4+I:32:normal|evaluate|4→1|0.820|0.977|
|LG+G4+I:32:normal|derivatives|7→3|0.888|1.138|
|LG+G4+I:512:normal|evaluate|4→1|0.947|1.085|
|LG+G4+I:512:normal|derivatives|7→3|0.871|1.018|
|LG+G16+I:32:normal|evaluate|4→4|0.714|0.975|
|LG+G16+I:32:normal|derivatives|7→7|1.045|0.979|
|public24x9:32:normal|evaluate|3→3|1.166|0.930|
|public24x9:32:normal|derivatives|4→4|1.060|0.965|
|GTR+G4+I:32:zero|evaluate|8→5|0.890|1.488|
|GTR+G4+I:32:zero|derivatives|19→15|1.017|0.930|
|LG+G4+I:32:zero|evaluate|8→5|1.059|1.029|
|LG+G4+I:32:zero|derivatives|19→15|1.054|1.020|

The shared Apple M2 Max also runs unrelated user jobs and OS activity. The common
lock serializes study work, not all host load. Kernel allocation reduction is not
a completed-inference speed result.

## Unrun follow-up and future scope

The registered DNA/AA completed-inference CLI follow-up was canceled while still
waiting for the shared lock after the long kernel gate failed. No inference or
fixture generation started. `cli-not-run.json` retains all32 planned rows
(28 measured+4 warmups) as `not-run-gate-failed`, with zero executed. These rows
remain in the planned denominator and cannot rescue a failed kernel gate.

The subagent's post-run inventory audit was initially canceled before lock
acquisition; `audit-deferred.json` preserves that boundary. The parent subsequently
ran the saved `audit.py` under the common lock: **1,111/1,111 checks pass**, verifying
frozen sources/hashes, builds, checks, all 504 measured processes, paired results,
focused sanitizer coverage and the 32-row unrun CLI ledger. This confirms the
rejection evidence; it does not turn the failed performance gate into a pass.

A distinct future candidate could restrict bounded scratch to four states and one
category (the common JC path), keeping original vector storage for AA/ASRV/arbitrary
public layouts. JC has initial evaluation/derivative ratios.817/.802 and long
confirmation.844/.780. That narrower implementation is **not written or tested**;
it would need its own preregistration, JC zero/fallback controls, unchanged adverse
AA/public controls and all original equivalence/performance/adoption gates.

## Reproduction

Sources and protocols are in
[`benchmarks/performance_round2_20261023/01_edge_scratch/`](../../../benchmarks/performance_round2_20261023/01_edge_scratch/).
The candidate patch remains isolated there. Use the common serialized entrypoint:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/01_edge_scratch/build.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/01_edge_scratch/run.py initial
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/01_edge_scratch/sanitizer.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/01_edge_scratch/run-confirmation.py confirmation
```

Existing raw series are protected against overwrite; use a separately registered
new series for a rerun. Source, Git index/branches, original bundle and preceding
historical evidence were not modified by this proposal.
