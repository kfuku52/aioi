# Proposal9: quasi-Newton finite-difference vector reuse

Status: **recommend the small patch for combined verification; commit still
requires root integration gates**. The isolated optimizer improvement passes both
registered affected-path series, complete observable-equivalence checks,
allocation-failure recovery and ASan/UBSan. The original very short CLI result of
+6.97% remains recorded as a failed original timing gate. An independent identical
short repeat and a longer GTR+DTLX follow-up pass their preregistered regression
gates, with exact scientific outputs/work throughout. Shared-host wall variation
prevents a reliable whole-CLI speedup claim. No production source is edited or
committed by this proposal agent.

The candidate creates `a` and `b` once inside each finite-difference gradient call,
then restores the just-tested coordinate after computing its derivative. Arithmetic
expressions, callback values/order and local scratch lifetime are unchanged.
The analytic branch returns before scratch allocation. Scratch is neither shared
between calls nor retained after early failure/throw. The patch affects three
lines in `src/search/optimize.cpp`; `candidate.patch` is ready for independent review.

## Exact behavior and memory checks

The complete frozen optimizer translation unit runs under a separate namespace.
Release and ASan/UBSan each pass **720/720 exact full optimizer traces**, including
point/score bits, callback results, evaluation count, final x/value/completion,
callback exceptions, zero/one/multiple dimensions, quadratic/curved objectives,
box boundaries, fixed axes, nonfinite scores, early budgets, invalid analytic
outputs, nested calls and a shared lower/upper object. Each also passes **26/26**
allocation-failure/independent-retry cases. Failures are injected at actual
allocation ordinals; fewer allocation ordinals are the intended change.

Independent untimed single-gradient allocation observations (including identical
fixture/setup overhead):

| Finite gradient dimensions / control | Baseline allocations | Candidate | Saved |
|---|---:|---:|---:|
|1|10|10|0|
|4|16|10|6|
|12|32|10|22|
|Analytic,4|9|9|0|

The observation matches removal of 2(n-1) allocations for a complete finite
gradient. It does not imply the likelihood part of an inference gets faster.

## Registered optimizer measurements

Two independent series each retain all **80/80 timed processes**, comprising
five cells × one warmup pair plus seven measured alternating pairs. Each also
retains all **10/10 untimed allocation probes**. All measured pairs have identical
result digests and evaluation/analytic-gradient counts; no failure is omitted.
The elapsed column measures the whole optimizer workload including fixture setup,
callback work and result folding; it is not an isolated likelihood measurement.
Ratios are candidate/baseline paired medians.

| Workload | First wall | Confirmation wall | First CPU | Confirmation CPU | Saved allocations / optimizer call |
|---|---:|---:|---:|---:|---:|
|Quadratic,1D|1.008668|0.999740|1.005714|0.999358|0|
|Quadratic,4D|0.762471|0.760149|0.766501|0.766013|60|
|Quadratic,12D|0.651615|0.647579|0.655770|0.650958|506|
|Curved,8D|0.665483|0.671297|0.681385|0.686544|826|
|Analytic,4D control|1.001490|0.993920|1.003760|0.994106|0|

The three affected multi-dimensional cells improve median wall time by about
24–35%, with all7 measured pairs faster in both series. Scalar/analytic controls
stay within3% on their paired medians. Median RSS ratios span0.991–1.009; no peak
memory reduction is established.

Before any build/timing, `methodology-amendment.json` recorded old/new driver
hashes and the correction to separate allocation probes from timing. Timing
binaries contain **no replacement operator new/delete**. Untimed probe durations
never contribute to timing ratios. Release compiler, includes, definitions,
architecture, SDK and flags are read exactly from the common baseline
`flags.make`; ASan/UBSan uses the corresponding flags with `-O1` and sanitizers.

## Actual model/CLI follow-up

Overlay only the complete Release `optimize.o` on the frozen static core and reuse
the baseline CLI main/link flags. Native **model**, **rate_reuse**, and
**reconciliation_gradient** executables all pass.

Twenty registered GTR+DTLX SearchModel/ParameterEstimator fixtures execute forty
fits per process across budgets1/7/80/250/800, sequence-only/full fitting, analytic
rate on/off, actual root edits, and estimator reuse after interruptions. One warmup
plus seven pairs all complete with bit-identical fitted substitution/rates/eta,
scores, completion/evaluations and diagnostics. Paired median process-wall ratio
is **1.001048**, CPU1.0 and RSS0.995833. This is an equivalence result; no real-model
speedup is established.

The original six-sequence/12-site GTR ML CLI completes all16 processes, with **7/7**
measured exact scientific JSON/tree/search-trace pairs. It actually performs
1609 score evaluations,48 topology candidates,3 accepted moves and6 rounds,
ending at `no-improving-tested-move`; GTR frequencies and exchangeabilities change.
Its measured processes are only about13–15ms, and CPU rounds to zero in the process
collector. Its paired wall median is **1.069652** (candidate13.830625ms median;
baseline13.097833ms median), RSS ratio1.0. The apparent +6.97% is retained as an
unresolved/failed original CLI gate; startup-scale uncertainty is not a reason to
drop it or declare adoption.

`cli-gate-followup-protocol.json` preregistered an independent repeat of that
**same short control**, plus a meaningful **GTR+DTLX ML** inference chosen only from
a fixed baseline-duration ladder targeting at least1second. The baseline-only
ladder retains all4 completed attempts; the first qualifying cell is12 species,
18 genes and1024 sites (baseline calibration about1.43s). Candidate timings and
accuracy did not determine the selection.

All **32/32** follow-up timing processes complete. Both workloads retain one warmup
pair plus7 measured exact pairs, including exact warmup outputs/work. Paired
process-wall medians are0.739893 for the unchanged short control and0.810290 for
the longer GTR+DTLX inference; the longer CPU ratio is0.961905. The short CPU
collector is quantized to zero and its ratio is **uninterpretable**, rather than a
CPU improvement. Both preregistered median regression checks (<=1.03) pass, while
the original short +6.97% result remains visible. Shared-host wall ratios vary
widely:0.474–1.131 for short measured pairs and0.648–1.409 for longer measured
pairs. This evidence does **not** establish
reliable26%/19% whole-inference gains. No extra timing is run to select a favorable
series.

Two separately compiled, **untimed** frozen-optimizer stderr probes verify actual
finite-difference work: the short control enters64 finite gradients and performs
1609 total search evaluations; the longer enters128 finite gradients and performs
7298 evaluations. Every logged gradient has dimension8. Scientific JSON, fitted
parameters/scores, final tree, search trace, work counts and completion match the
corresponding baseline timing run exactly. The longer inference completes17
rounds,544 topology candidates and13 accepted moves. Both audit processes pass;
no audit binary contributes timing samples.

The saved-artifact audit passes and is reproducible with `final_audit.py` under
the shared runner. It checks all raw samples/warmups, output inventories, exact science/work,
calibration selection/order, source/binary/registration hashes, finite-difference
logs, exception/sanitizer/native evidence and the frozen-source-only patch, then
saves `final-artifact-audit.json` and `final-artifact-manifest.json`. The latter
freezes every owned source/report/result file apart from the audit outputs
themselves. Its recorded verdict governs the artifact audit.

The change is a measured allocation/cheap-objective optimizer improvement, with
preserved completed inference outputs. It is suitable for the root's **combined
native/reference/sanitizer, paired ML and common five-method verification**. Those
combined gates and a final surgical production diff/commit review remain pending;
no final adoption or general whole-inference acceleration is claimed here.

## Reproduction and artifacts

Run all study commands through `run_serial.py`; never invoke it from a child of
that runner. At most2 compile jobs; these scripts compile sequentially.

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/09_optimizer_scratch/build.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/09_optimizer_scratch/stage.py initial
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/09_optimizer_scratch/stage.py deep
# Already completed CLI follow-up (writes a new, non-overwriting folder):
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/09_optimizer_scratch/cli_gate_followup.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/09_optimizer_scratch/final_audit.py
```

Existing first/confirmation/follow-up folders intentionally reject overwriting.
All source/binary/registration hashes, exact commands, every sample, exit status,
wall/CPU/RSS and raw allocation counts live under
`benchmarks/results/performance-round2-20261023/09_optimizer_scratch/`:
`build/manifest.json`, `sanitizer-build/manifest.json`, `verification-attempts/`,
`single-gradient-allocations.json`, `measure-first/`, `measure-confirmation/`,
`real-build-commands.json`, `real-build-manifest.json`, `followup-first/`,
`cli-gate-followup/`, `stage-attempts/`, and the final artifact audit/manifest.

The Apple M2 Max host is shared with unrelated user work, including a long-running
inference. Timing series acquire the common study/preceding-delivery lock and do
not overlap other locked builds/tests. Results describe this host and workloads;
24–35% cheap-objective optimizer gains are not a claim of faster whole inference.
