# Development-only GeneRax accuracy comparison

## Shirokane file-count policy for new work

Keep per-command outputs and live SQLite journals in verified node-local
`TMPDIR`. Publish checked per-family compressed archives or a single-writer
SQLite evidence database to shared storage; do not expand tens of thousands
of new small files under HOME. Preserve required scientific outputs, failed
attempts and per-member hashes inside the archive/database. Check integrity and
copy hashes before publishing. Record `qsub -wd`, the actual scratch filesystem,
and the final shared file count. A filesystem change is a new timing condition.
Do not retrofit sealed execution keys or readers to claim cache reuse.

The post hoc `real_yeast_diagnosis_20261027.json` uses one Grid Engine job to
stream completed cold TARs through `real_yeast_archive_export.py` into one
SQLite file with zlib-compressed original bytes. It never extracts archive
members. `real_yeast_diagnose.py` separates G/H, rooting and decoder effects
and compares original training objectives with common frozen-test predictions.
[Completed diagnosis and improvement proposals](../../docs/real_yeast_diagnosis_20261027.md)
also include a separate stdout-only fixed-boundary probe:388 successful evaluate
calls, no per-evaluation files. Original native models and timing remain unchanged.

## Registered real-yeast comparison (2026-10-27)

[Prospective design](../../docs/real_yeast_benchmark_design_20261027.md) and
`real_yeast_20261027_design.json` define a separate200-family empirical suite:
the six reconciliation methods plus an IQ-TREE sequence-only ML control.
YGOB-derived POInT CDS and synteny phasing supply input and external evidence;
they are not complete event truth. Primary endpoints are five-fold held-out
sequence prediction and synteny-reference ortholog agreement. Final-G support,
reported-H events, robustness, memory, runtime and completion are separate.

`real_yeast_data.py fetch/align/seal` performs input-only selection and QC;
`real_yeast_run.py seal/pilot/family/merge` records exact commands/inventories;
`real_yeast_analyze.py` verifies frozen train/test scoring and final outputs;
`real_yeast_report.py` creates the family-paired summaries and figures.
`real_yeast_merge.py` overlaps independent inventory reads while retaining
every original key/hash check; pilot output is byte-identical to the serial merge.
`real_yeast_verify.py` independently reconstructs final-G evidence, intervals,
box statistics, frozen tree hashes and CPU allocations. `real_yeast_rounding_audit.py`
diagnoses IQ-TREE branch serialization differences without altering sealed checks.
The SGE scripts use one allocated CPU and at most24 concurrent families.
Confirmation is gated on the separate pilot's execution/format validation.
No native inference source or historical simulation run is modified.

[Completed results and six figures](../../docs/real_yeast_benchmark_20261027.md):
15400/15400 inference commands succeeded. Strict held-out branch equality passed
6991/7000 folds; nine serialization differences of at most4e-10 are preserved,
with198 common families in the primary prediction analysis and a separate
200-family precision sensitivity. Ortholog reference agreement uses all200.
Runtime is linear; boxes hide observations/fliers but retain them in statistics.

## Registered 120-family RF confirmation (2026-10-27)

[Results and figures](../../docs/rf_power_benchmark_20261027.md),
[design](../../docs/rf_power_benchmark_design_20261027.md) and
`rf_power_design_20261027.json` register all six methods before outcomes:
GeneRax DL/DTL and aioi DL/DLX/DTL/DTLX, with exactly one DTLX configuration.
The two sequence profiles share120 independent families, not240 independent
replicates. Difficulty is selected only from24 separate pilot NJ trees.
Shirokane Grid Engine runs120 family tasks with `-tc24`, one slot/core binding
per task; all six methods execute serially within family. Both GeneRax methods
are freshly measured for the new inputs. The immutable design and separate
execution amendment retain source, binary/library and scheduler provenance.

The dated workflow is `rf_power_generate.py`, `rf_power_run.py` (portable,
feasibility, seal, family, merge), followed by `rf_power_analyze.py`,
`rf_power_boxplots.py`, `rf_power_validate.py` and `rf_power_report.py`.
Build/reference checks precede confirmation; postprocessing is held on the
entire array. SGE scripts require the registered workspace/host and deliberately
reject broad CPU affinity, changed inputs and changed engines. New experiments
need new output directories and an explicit prospective design.

[Point/95% CI counterparts](../../docs/rf_power_pointplots_20261027.md) retain
the exact boxplot observations. `python3 benchmarks/generax/rf_power_points.py`
uses the registered stratified family draws and exports macro family means,
unadjusted marginal95% intervals and valid denominators. It changes presentation
only; the original paired contrasts, data and boxplots remain intact.

The current main figures replace relative removal selectivity with
[absolute mean DCS](../../docs/rf_power_mean_dcs_20261027.md), generated by
`rf_power_mean_dcs.py`. DCS is averaged within family, then over the matched
all-six-D-positive subset (64/67 families); no-D stays undefined. Final-G
species-overlap candidates, node-pooled means and all120-family D counts and
accuracy are separate sensitivity readouts. This post hoc metric update leaves
the registered RF comparisons and all inference runs unchanged. On the original
execution host, `rf_power_dcs_inputs.py --base <run-directory>` exports the final
G trees and original GeneRax XML with receipt checks. Download the resulting
`final-G-dcs-inputs-rooted-verified.json.gz` into the local run's `shirokane/`
folder before running the mean-DCS script. GeneRax final-G support uses its
reported reconciliation root; all unrooted splits are verified unchanged.

## DLX/event inference studies

[Publication validation](../../docs/event_inference_publication_20261027.md) records
the versioned integrated build. Historical event studies, failure outcomes and
figure evidence are linked from [the historical study](../../docs/dtlx_event_stability_20261027_historical.md).
They used frozen0.1.8-dev sources; never reuse their times for a new binary.
`event_protocols/` preserves registered designs, and the study/analysis scripts
are development-only. Generation requires the simulation dependencies, GeneRax
2.1.3 and separately compiled control engines recorded in those protocols.
Bulk raw outputs and builds remain ignored local artifacts. Native inference
never imports these Python modules or depends on GeneRax.

The [prior48-family boxplots](../../docs/dtlx_event_stability_20261027_n48.md) refresh
aioi DL/DLX/DTL/DTLX on the same48 families with one standard ML configuration
per model. GeneRax DL/DTL reuse exact verified historical keys and inventories;
their timing dates remain visible. The explicit scope is registered in
`fair_latest_six_20261027_suite.json`. After the release delivery entrypoint,
run `latest_six_refresh.py register --directory NEW_RUN --aioi ACTUAL_BINARY`,
then `run`, `verify` with the same directory, followed by
`latest_six_boxplots.py --directory NEW_RUN`, through the shared serial gateway.
Preserve historical output folders; the renderer accepts a layout repair only
for an identical protocol. Its dated destination is intentionally fixed.

The [historical simulation review](../../docs/simulation_comparison_review_20261024.md)
separates AA/DNA, generating regimes, fitted models and versions. Reproduce its
existing-data-only family aggregates with `simulation_history_readout.py
--data-root DATA_CHECKOUT --output READOUT.json`. It does not run inference or
select methods; all original failure rows and mixed-binary AA repair sensitivity
remain explicit. Its source inventory identifies the required frozen results.

The [full large-AA follow-up](../large_aa_full_20261023/README.md) registers40
analyses with all five methods, explicit LG+G4+I/WAG scope, GNU collection and
convergence-oriented round allowances. GeneRax input conversion is opt-in and
proves exact parsed-tree equivalence; failures/limits remain in the readout.
[Current study evidence and limits](../../docs/large_aa_full_performance_20261023.md).

## Exact AA edge-likelihood follow-up (2026-10-22)

The [measured candidates](../../docs/joint_inference_performance.md) retain all
five proposals, their original controls and a construction-matched confirmation.
Protocols and reviewable patches are in `benchmarks/edge_speed_20261022/`.
PatchB uses zero context (`git apply --unidiff-zero`) against its exact frozen parent snapshot.
The two prespecified Fig.5 families, LG+G4+I/WAG and evaluate/full-DTL inference
use1 CPU, one warmup pair and5 alternating pairs, with600s process watchdogs.
A separate2-repeat run checks the actual0.1.3-dev CMake binary/header layout.
Scores, parameters, trees, traces and work must match exactly; warmups are excluded
from timing ratios. Whole-inference geometric wall ratio must be at most.97,
every condition's median wall ratio at most1.05 and median peak-RSS ratio at most1.1.
Short CPU values rounded to0.00s on either side yield undefined ratios, not speed gains.
`edge_speed_analyze.py` reconstructs all288/96/48 planned rows, retaining missing,
failed, partial and timeout statuses. Its tests exercise tampering and denominators.
`edge_speed_aa_verify.py` separately audits schema, Pade pruning and Gamma/I bins.

The final A3 confirmation uses full CMake builds on both sides with identical
Release/compiler/BEAGLE settings; only `src/sequence/likelihood.cpp` differs.
Its [prospective protocol](../edge_speed_20261022/invariant3-matched-protocol.json)
and [construction audit](../edge_speed_20261022/invariant3-matched-construction-audit.json)
preserve all eight conditions and the original gates. The separate96-run
evaluate-only calibration is diagnostic and excluded from adoption statistics.
Earlier manual-object/CMake comparisons and their failed gates remain recorded.
Use distinct immutable build directories; never rebuild a historical control in place:

```sh
for condition in 0 1 2 3 4 5 6 7; do
  python3 benchmarks/generax/edge_speed_followup.py \
    --base "NEW_PAIRED_RUN/invariant3-matched-pair-$condition" \
    --before BEFORE_CMAKE_BUILD/aioi --after AFTER_CMAKE_BUILD/aioi \
    --condition-index "$condition"
done
python3 benchmarks/generax/edge_speed_analyze.py --base NEW_PAIRED_RUN \
  --single-comparison-prefix invariant3-matched-pair- --output matched-readout.json
```

`edge_exact_regression` is a permanent native CTest against frozen scalar edge
arithmetic. Broader native/profile bit checks and independent pruning supplement
it; passing a legacy arithmetic comparison alone does not certify a likelihood model.

Refresh both the README default cohort and the formerly published ml-gradient
cohort explicitly; equal112-input/20-family counts do not identify equal inputs:

```sh
python3 benchmarks/generax/fair_compare.py --aioi build/aioi \
  --suite benchmarks/generax/fair_edge_speed_20261022_suite.json \
  --directory NEW_DEFAULT --cache NEW_DEFAULT_CACHE --no-import
python3 benchmarks/generax/fair_compare.py --aioi build/aioi \
  --suite benchmarks/generax/fair_edge_speed_published_20261022_suite.json \
  --directory NEW_PUBLISHED --cache NEW_PUBLISHED_CACHE --no-import
```

The latter uses an already saved byte-identical input relocation, rechecked
against the preserved560 input-role hashes. The original-path preflight failure
is retained; no missing input was replaced by a new simulation.
`edge_speed_verify.py` audits each complete560-row panel after timing ends.
Use the actual data checkout containing the frozen local cohorts; do not overlap
local timing with builds/tests/audits. Remote CPU/library inventories are checked
on their own measurement nodes; different nodes may have different system C++ libraries.


## Streaming SPR (2026-10-15)

The [SPR implementation and exactness proof](../../docs/spr_streaming.md) cover
lazy generation, interval-clade deduplication with exact collision resolution,
and compact ranked moves. The unchanged `spr_neighbors()` remains the native
materialized reference. Build with Release, `BUILD_TESTING=ON` and
`AIOI_BUILD_BENCHMARKS=ON`; run the tests before serial timing:

```sh
python3 benchmarks/generax/spr_stream_study.py --build build-spr-stream \
  --baseline-ref cb08151 --directory benchmarks/results/spr-stream-v1
python3 benchmarks/generax/fair_compare.py --aioi build-spr-stream/aioi \
  --directory benchmarks/results/fair-spr-stream \
  --timing-epoch spr-stream-20261015-v1
```

The kernel protocol freezes 12 balanced/ladder, radius0/5, full/prefix workloads
and five alternating paired repeats before timing. One common executable runs
the byte-unchanged legacy reference and stream; full ordered-node checksums,
counts, process RSS, commands, sources and statuses are saved. Its timer includes
checksumming and teardown, so it is not a likelihood/full-inference speed claim.
The second command retains all five methods on all registered112 inputs/20
families with fresh timings. Preserve old directories/epochs; do not overlap
timed commands with builds, tests or post-run audits. Independent comparison:

```sh
python3 benchmarks/generax/efficiency_verify.py \
  --before benchmarks/results/fair-efficiency \
  --after benchmarks/results/fair-spr-stream --cache benchmarks/results/fair-cache \
  --output docs/validation/spr-stream-scientific-equivalence.json
```

Use the documented development Python dependencies for the post-run RF/schema
verifier and the standing comparison; none is a native product dependency.

## Repository efficiency audit (2026-10-15)

The native input/sequence/NNI/build audit is recorded in
[repository efficiency](../../docs/repository_efficiency.md). Its fixed-work
kernels are separate from the standing inference comparison. Build the same
`benchmarks/efficiency.cpp` against the baseline and changed native libraries,
with Release and `AIOI_BUILD_BENCHMARKS=ON`, then run serially after builds/tests:

Keep the baseline source/library immutable. Rebuilding an old build directory
against the edited source would replace the baseline; use its recorded source
revision in a separate checkout when reproducing it.

```sh
python3 benchmarks/efficiency_audit.py --baseline-ref f76cc5b --before build-efficiency-baseline \
  --after build-efficiency --directory benchmarks/results/efficiency-20261015-v1
python3 benchmarks/generax/fair_compare.py --aioi build-efficiency/aioi \
  --directory benchmarks/results/fair-efficiency \
  --timing-epoch efficiency-20261015-v1
```

The first command freezes 12 workloads and five alternating paired repetitions
before timing. It retains failures/timeouts, compares exact checksums and saves
all commands, samples and source/binary hashes. Kernel speedups do not imply
equal full-inference speedups. The second command retains all five methods on
the existing 112 inputs/20 families, with a fresh timing epoch and one repeat.
Do not overlap the two commands or their audits with timed inference.
Use a new output directory/epoch for another measurement; preserve old runs.

## Dated/exposure closeout (2026-10-14)

The extension investigation is closed at this checkpoint. Ordinary constant-
undated DL/DTL/DTLX remains the baseline, while dated and scaled exposure remain
implemented experimental features with all frozen sources/results retained.
The workflows below describe completed studies and replication, not scheduled
continuation. [Conclusions and restart conditions](../../docs/dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14)
require targeted numerical/optimizer/model-error evidence before another broad
registered comparison. Independent new families confirm any proposed benefit;
existing repeated conditions or budget levels do not add independent families.

The standing five-method protocol continues unchanged with GeneRax DL/DTL and
aioi DL/DTL/DTLX on every input. Refresh it with the actual changed binary for
future inference/optimizer/performance changes, including ordinary-undated
changes. Keep all statuses/denominators and verify exact keys/output inventories
for reuse; preserve historical timing conditions. This documentation closeout
does not initiate a new timing run or alter the current560/560-success readout.

## Correct-input budget ladder

`dated-budget-ladder-v1` is registered before measurement and retains **all72**
families from the expanded study, correct inputs only (32/32/8 at8/16/32 species).
Every family receives all nine dated/constant/scaled × DL/DTL/DTLX methods at
6000,20000,60000 counted-evaluation ceilings: **1944 scheduled commands**.
All three levels share300s whole-command wall and200 rounds **per search start**,
K4/NNI/all-root eligibility, ML, sequence seed/root-eta profiling/support off,
one worker and one timing repeat. Search caps reserve29 final/diagnostic trials.
Each level starts independently from the same original input tree. It is not an
optimizer continuation; DTLX's adaptive boundary/positive-start allocation can
change with the cap. A larger cap need not improve the returned RF/root accuracy
or even the cross-run terminal objective.

The27 cap/method combinations rotate by family index. No completed method,
failure or family is skipped based on outcomes. The6000 level is measured afresh:
the historical20s/40-round runs are not reused under the new execution identity.
Unrelated host load and temperature are not controlled; start load averages are
saved. Do not overlap this study's timed commands with its audits or native builds.

```sh
python3 benchmarks/generax/dated_budget_ladder.py setup \
  --source benchmarks/results/dated-exposure-expanded-v1 \
  --directory benchmarks/results/dated-budget-ladder-v1 --aioi build-dated/aioi
python3 benchmarks/generax/dated_budget_ladder.py run \
  --directory benchmarks/results/dated-budget-ladder-v1 --aioi build-dated/aioi
# Run the following only after all timed commands have finished.
python3 benchmarks/generax/dated_budget_analyze.py \
  --directory benchmarks/results/dated-budget-ladder-v1 \
  --tables docs/dated_budget_ladder_tables.md
PYTHONPATH="$PWD/.bench-deps/dtlx-python:$PWD/.bench-deps/python" "$BENCH_PYTHON" \
  benchmarks/generax/dated_budget_verify.py \
  --directory benchmarks/results/dated-budget-ladder-v1 --aioi build-dated/aioi
PYTHONPATH="$PWD/.bench-deps/python" "$BENCH_PYTHON" benchmarks/generax/dated_budget_figures.py \
  --directory benchmarks/results/dated-budget-ladder-v1 \
  --output docs/validation/dated-budget-figures
```

The writer resumes only verified exact keys/inventories, preserves all statuses,
and rejects an unfinished run directory until its interruption is inspected.
The original expanded input/source bundle remains unchanged. The new suite
records native executable/libraries/source checksums and copied input checksums.
Report success/partial/failed/timeout/late/missing and all denominators; operational
normal termination is not global convergence. DTLX boundary termination and
positive-start attempts/skips are separate diagnostics. `parameter_diagnostics`
counts describe the final estimator object, not necessarily all earlier DTLX
stages; completed/partial parameter-fit trace stages are also counted.
Return-pair family bootstrap intervals are exploratory; missing-output algebraic
bounds are distinct. Resource medians include failures; faster failure is not
speed improvement. The unchanged standing five-method regression remains a
separate suite with GeneRax DL/DTL and aioi DL/DTL/DTLX on every input.

## Expanded dated / species-branch exposure validation

The frozen `dated-exposure-expanded-v1` study increases the four-family pilot
to **72 independent families**: 32 at8 species,32 at16, and8 at32. The core
has8 independent families per generating DL/DTL/DTLX/MSC regime per size;
32 species is a correct-input stress panel with2 per regime. There are392
inputs and3528 scheduled runs for all nine combinations of
dated/constant-undated/scaled-undated and DL/DTL/DTLX. Six conditions share each
core family's alignment, mapping, truth and NJ start, so they are paired
observations rather than six independent families.

The setup records its protocol before generating outcomes. Species trees are
independently generated random coalescence topologies, crown1 and finite stem.5.
Nonempty DTL-family draws are admitted without copy-count or accuracy filtering;
only extinct draws are retried and their histories remain logged. MSC is an
independent Kingman model with population.35, not a DTLX generator. Sequences
are JC300 with independent molecular gene lengths. Species-time inputs are
correct or globally age-warped (power1.6/.65); species substitution lengths have
lognormal rate differences (sigma1), estimation error (sigma.65), or both with
young ages. These rate errors concern supplied species phylograms, not a joint
clock-fitting experiment on the gene alignment.

Inference uses ML, NNI/all roots,40 rounds/K4, sequence seed and root-eta profile
off,1 worker, **20s whole-command deadline and6000 total counted evaluations**
(search5971 plus29 reserved final/diagnostic trials). Default dated step.005 and
mandatory final half-step verification are retained. Uniform branch-time origin
in dated differs from uniform species-branch origin in undated; neither is the
simulator's point origin at stem top. Shared ceilings do not give equal consumed
time/work or establish ML convergence. The prior complete four-family study
and the standing five-method regression comparison remain separate evidence.

```sh
# Fresh directory only; setup refuses to overwrite historical evidence.
python3 benchmarks/generax/dated_expanded_study.py setup \
  --directory benchmarks/results/dated-exposure-expanded-reproduction \
  --aioi build-dated/aioi --seed 2026101421
python3 benchmarks/generax/dated_expanded_study.py run \
  --directory benchmarks/results/dated-exposure-expanded-reproduction \
  --aioi build-dated/aioi

# After serial timing finishes: analysis and independent audits.
python3 benchmarks/generax/dated_expanded_analyze.py \
  --directory benchmarks/results/dated-exposure-expanded-reproduction \
  --report docs/dated-expanded-reproduction.md
python3 benchmarks/generax/dated_expanded_sampler_audit.py \
  --directory benchmarks/results/dated-exposure-expanded-reproduction
PYTHONPATH="$PWD/.bench-deps/dtlx-python:$PWD/.bench-deps/python" "$BENCH_PYTHON" \
  benchmarks/generax/dated_expanded_verify.py \
  --directory benchmarks/results/dated-exposure-expanded-reproduction \
  --aioi build-dated/aioi
```

Each native execution saves the exact command, binary/non-system-library/host
fingerprints, frozen input/source hashes, output inventory, peak process RSS and
time. Restart only reuses an exact execution key with a verified inventory;
failed/timeout records remain failures. An exclusive writer lock refuses
concurrent writes. Never remove another writer's lock or replace a failing run
with a selected retry. Timed runs remain serial and do not overlap tests/audits.

`dated_chronology_suite.json` prospectively registers a separate branch-specific
age-error panel, selecting the first2 families per core size/regime by metadata
(16 existing families,144 additional runs, **0 new independent families**).
Positive internal age excesses above the older child are multiplied by
lognormal sigma.8 and crown-normalized; ancestors remain older than descendants
but incomparable nodes may reverse order. All selected inputs are retained.
Correct-input counterparts are the preserved primary measurements.

```sh
python3 benchmarks/generax/dated_expanded_chronology.py setup \
  --source benchmarks/results/dated-exposure-expanded-v1 \
  --registration benchmarks/generax/dated_chronology_suite.json \
  --directory benchmarks/results/dated-exposure-chronology-v1 --aioi build-dated/aioi
python3 benchmarks/generax/dated_expanded_chronology.py run \
  --source benchmarks/results/dated-exposure-expanded-v1 \
  --registration benchmarks/generax/dated_chronology_suite.json \
  --directory benchmarks/results/dated-exposure-chronology-v1 --aioi build-dated/aioi
python3 benchmarks/generax/dated_chronology_analyze.py \
  --source benchmarks/results/dated-exposure-expanded-v1 \
  --directory benchmarks/results/dated-exposure-chronology-v1 \
  --report docs/dated_chronology_evaluation.md
```

The independent verifier checks every emitted rooted/unrooted RF and root
partition with DendroPy, every command/key/inventory/schema/cap/trace/RSS, and
unused-input invariance. Fixed-final likelihood replay is explicitly sampled
(first2 emitted correct outputs per size/method), rather than claimed for all
outputs. Use `--replay-condition chronology_error` for the supplement. Family
bootstrap intervals are exploratory; all status denominators and algebraic
best/worst missing-RF/root bounds remain visible. Quick failures must not be
interpreted as speed gains. Raw local results remain development evidence,
with no native Python dependency and no publication.

The completed readout is [expanded findings](../../docs/dated_exposure_expanded_evaluation.md),
with [all condition tables](../../docs/dated_exposure_expanded_tables.md) and
[chronology results](../../docs/dated_chronology_evaluation.md). The main run has
3528 rows (success156/partial3211/failed149/timeout12), supplement144
(success6/partial133/failed5). Main/supplement audits pass3367/139 emitted trees;
54/36 fixed-final replay samples agree within9.1e-13. Intervals with fewer
than2 paired families are unavailable, rather than singleton zero-width claims.
Fixed balanced8-species T100 fails under the default/hazard-limited grid and
succeeds at actual smaller steps; these probes never replace primary failures.
The standing five-method readout reuses560 exact-key/inventory-verified
measurements for the unchanged frozen binary, with their original14 Oct timings.

```sh
python3 benchmarks/generax/dated_numerical_probe.py \
  --directory benchmarks/results/dated-numerical-reproduction \
  --resource benchmarks/results/dated-expanded-resource-v1 --aioi build-dated/aioi
python3 benchmarks/generax/dated_expanded_cross_audit.py \
  --primary benchmarks/results/dated-exposure-expanded-v1 \
  --chronology benchmarks/results/dated-exposure-chronology-v1 \
  --probes benchmarks/results/dated-expanded-numerical-v1 \
  --registration docs/validation/dated-expanded-chronology-registration.json \
  --aioi build-dated/aioi
```
The separate `fair_full10k_scale_20261015_suite.json` records one fixed
1000-species/10000-gene JC100 stress input (seed2026101505), using the same
generated balanced starting tree and lengths for all five methods. It uses
complete observation/default initial rates, a shared60s wall ceiling and60000
native total trials. It is separate from the quality/rate settings and uncapped
wall of the full-convergence diagnostics, and from the112-input regression
cohort. Its single synthetic family cannot establish general biological accuracy.
Use `fair_compare.py --aioi <actual-new-binary> --suite
benchmarks/generax/fair_full10k_scale_20261015_suite.json` with a fresh output/cache;
the source inventory is in `benchmarks/results/full10k-scale-20261015-source/`.

Large-tree report metrics use bitset RF and binary-lifting distances for the
same20000 sampled quartets/seed20261023. They do not build all-pairs distance
tables. `python3 benchmarks/generax/conditions_metrics_tests.py` checks exact
equality with the old BFS/tuple calculations on small balanced/ladder trees and
10000-tip self/cross-root-swap cases. This is development-only report code.

The current compatible large-input refresh is explicitly recorded by
`fair_full10k_scale_convergence_20261015_suite.json`; it uses a separate,
losslessly unquoted safe-label source. Preserve the original quoted-source
failures and both source inventories. The current ordinary112-input executable
refresh is `fair_full10k_convergence_20261015_suite.json`. Explicit large-run
cache settings (`--inside-cache-mib 1024 --root-cache-mib 7168`) and full ML
convergence are separate from those default-budget suites. Fixed-SPR and root
capacity experiments, exact score checks, ASan/UBSan, raw source/commands and RSS
limits are recorded in [the full10k investigation](../../docs/full10k_ml_20261015.md).

## Reusable five-method report

### Search settings for new manuscript comparisons

Use the tested release's default topology search and internal stopping rules
for the primary manuscript comparison. Set the model, one-thread allocation,
input and external wall limit explicitly. Record engine versions, full
commands, model settings, starting-tree preparation, and seed where the engine
accepts one. Supply a sequence-derived NJ tree when the engine requires a
starting tree. Let engines with their own initialization use it in the
default-search comparison.

Report completion, partial, timeout, failure and missing results for every
planned run. Report both final outcomes and available matched-time progress.
The shared wall ceiling sets the maximum runtime per process. Store the
results under a new registered suite with its own execution keys. A study
that controls the starting tree or changes the search schedule uses a
separate diagnostic suite.

The standing comparison lives in `fair_compare.py` and `fair_suite.json`.
It always has **GeneRax DL, GeneRax DTL, aioi DL, aioi DTL, aioi DTLX** rows.
Use an explicitly named, freshly built aioi executable; the runner never guesses
which historical build represents the current source:

```sh
python3 benchmarks/generax/fair_compare.py --aioi build-tree-transfer/aioi
```

Replace that binary path with the actual new build when changing inference.
`benchmarks/results/fair-current/comparison.md`, `summary.json`, `results.json`
and `results.csv` are refreshed together. Each invocation also saves a separate
immutable session with its protocol/source snapshot. The tracked readout is
[docs/five_method_comparison.md](../../docs/five_method_comparison.md).

The default frozen regression suite uses 112 inputs/20 independent families:
all 104 inside-reuse inputs (pure-X1/DTLX/MSC), plus the first four DL families
and both sequence prefixes from the archived ML cohort. Selection uses metadata,
not accuracy. All five methods run on **every** input; no regime-based method
selection. Existing cohort paths are relocated without editing their originals.
The old raw datasets are necessary to reproduce this particular suite; they are
local, ignored benchmark evidence, not bundled native product dependencies.

Shared conditions: same species tree, JC DNA alignment, gene mapping, NJ start
including its branch lengths, seed0, initial D=.1/L=.2/T=.1 (DL T=0), nominal
SPR radius5, single worker, **60-second end-to-end deadline**. aioi has 500000
total counted trials (search cap499971 plus at most28 diagnostic trials and one
dense verification), 100 rounds/K24. GeneRax has its own convergence criteria
and no comparable trial counter. Early convergence can use less time. This is
a comparison under shared wall/resource ceilings, not an equal-consumed-time
or equal-likelihood-evaluation experiment. GeneRax `--do-not-reconcile` removes
post-search history traceback; **DTL likelihood/rate optimization remain on**.
aioi root support is off. Both retain mandatory output/diagnostic costs.

`--aioi-total-cap 60000` reproduces the smaller-cap panel. Its exactly matching
104 archived DTLX measurements can be imported, with all archived output hashes,
binary/library hashes, exact commands, collector AST, recorded OS/CPU and thread
settings checked. No import is allowed for the 500000-cap default. Changing this
native-only cap reuses GeneRax measurements, whose execution is unaffected.

The shared cache is `benchmarks/results/fair-cache/runs/<SHA256>`. Keys include
all inference input bytes, normalized full arguments/generated GeneRax family
configuration, method, seed, wall limit,
executable/non-system linked libraries and BEAGLE plugins, OS/CPU, one-worker
environment/loader overrides, collector, repetition and timing epoch. Copies
of output/configuration files are inventoried and all hashes must match before
reuse. Corrupted or interrupted entries produce `cache-error`; they are preserved
and never silently overwritten. Concurrent writers are refused. An abandoned
`writer.lock` requires inspection before manual removal. Failures/timeouts are
also cached as failures under the same conditions; a new timing epoch reruns
them. Accuracy truth and analysis code are outside inference keys so accuracy
can be recomputed without charging another inference. Inputs still must match
their frozen source manifest.

```sh
# Rebuild tables from valid cached results; missing methods remain explicit rows.
python3 benchmarks/generax/fair_compare.py --aioi build-recipient-nni/aioi --report-only

# A new timing group ignores historical timings and measures all methods again.
# Five repetitions rotate every method through every position for each input.
python3 benchmarks/generax/fair_compare.py --aioi build-new/aioi \
  --timing-epoch new-measurement-name --repetitions 5

# The 60000-trial panel retains the exact reusable historical protocol.
python3 benchmarks/generax/fair_compare.py --aioi build-inside-reuse/aioi \
  --aioi-total-cap 60000 --directory benchmarks/results/fair-60000

# Development-only cache/denominator regression tests (standard library only).
python3 benchmarks/generax/fair_compare_tests.py

# After serial measurement finishes, independent RF/schema/cache audit.
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/fair_compare_verify.py --directory benchmarks/results/fair-current \
  --cache benchmarks/results/fair-cache --output docs/validation/fair-verification.json
```

The report uses all-five common output pairs with **family** weighting and also
reports the all-five-success subset, all statuses and denominators. Partial exit6
outputs remain labeled partial. Timeout/late/incomplete work is never assigned
RF0 or a successful incumbent. Eta error is defined only for DTLX where generating
eta is known; MSC has no eta truth. Cross-tool raw likelihoods and DTL rate units
are not comparable. Cached timings are historical observations; matching recorded
conditions cannot guarantee equal load/temperature on another date. The default
has one timing repetition and is regression evidence, not a new held-out superiority
claim or a 1000-tip acceptance test. For stricter timing use a fresh epoch/five
serial repetitions; do not overlap builds/tests/audits with timed runs. Currently
the shared runner supports the validated macOS monitor and JC input protocol;
other OS/model classes are rejected explicitly.

The recipient/NNI increment uses an explicitly recorded new cohort, generated
after the product/source freeze: seed2026122101, DL4/pure-X1 4/DTLX8/MSC4,
20 independent families/112 inputs. All five methods run on every input, with
three cyclic repetitions and no historical timing import:

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/fair_compare.py --aioi build-recipient-nni/aioi \
  --suite benchmarks/results/recipient-nni-heldout/five-suite.json \
  --directory benchmarks/results/fair-recipient-nni-fresh --no-import
```

The source descriptor may specify `manifest: "five-datasets.json"`; absent that
field, the established `datasets.json` loader remains the default. The explicitly
tracked descriptor is `fair_recipient_nni_fresh_suite.json`, and the generated
`five-suite.json` adds seed/admission provenance. Site prefixes, eta draws and
repetitions remain within-family observations, not new independent families.
Three repetitions do not balance every method through all five positions.
The default regression suite is preserved; select the fresh suite explicitly.

The primary source/protocol/input/output freeze remains in
`recipient-nni-heldout/`. A supplementary benchmark correction (RootCandidates
to NniCandidates in NNI isolation) and suite-specific report labels have their
own freeze/amendment in `recipient-nni-followup/`; product/core/library hashes
are unchanged. Never mix supplementary 180s baseline diagnostic replays into
the primary60s timeout denominators. See
[recipient/NNI evidence](../../docs/dtlx_recipient_nni.md) for same-count/same2s,
modulo7 all1997-root returns, peak memory, native checks and limits.

The previous native performance increment retains directed-edge inside values
across a root scan, with exact eta/rate-generation boundaries, lazy admission,
and a scoped FIFO128MiB/8192entry ceiling. The previous independent final LU8
batch verifier remains enabled and independent. The fresh native-only cohort
(seed 2026122001), equal-work/equal-time/scale evidence and all statuses are in
[directional root evidence](../../docs/dtlx_directional_root.md), separate from
the standing five-method regression suite. Fixed32 prefixes, all1997 fixed-rate
roots, fixed-tree evaluation and capped ML have separate1000/1000 return
denominators. Completing a fixed-rate root scan with exit6 does not establish
eta/branch/topology ML convergence. Prior
[LU batch evidence](../../docs/dtlx_lu_batch.md) is preserved.

The final implementation adds a native internal sequence start. Its independent
final study is `benchmarks/results/generax-ml-multistart-heldout/` (seed 20261017,
64 families/128 paired-length inputs, three methods per true regime, three timing
repetitions, 1152 successful runs). The first frozen ML study below used the earlier
implementation and was subsequently used for development diagnostics; its results
remain historical, rather than evidence for the changed default.

Reproduce the **final** study from its frozen source snapshot/native install in a
fresh output directory:

```sh
mkdir new-final-study
cp benchmarks/results/generax-ml-multistart-heldout/evaluation-protocol.json new-final-study/
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/generate.py \
  --output new-final-study --families 32 --seed 20261017
python3 benchmarks/generax/run.py --directory new-final-study \
  --aioi install-ml-multistart/bin/aioi \
  --generax .bench-deps/GeneRax-2.1.3/build-assert/bin/generax \
  --ml-protocol --matched-only --repetitions 3 \
  --methods aioi_DL_ml aioi_DTL_ml aioi_DTLX_ml GeneRax_DL_ml GeneRax_DTL_ml
PYTHONPATH=.bench-deps/python:.tools/reference-python "$BENCH_PYTHON" \
  benchmarks/generax/verify_ml.py --directory new-final-study \
  --aioi install-ml-multistart/bin/aioi
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/analyze_ml.py --directory new-final-study --matched-only \
  --report docs/new-final-study.md
```

`--matched-only` is a fixed evaluation policy: DL/DL and DTL/DTL for both tools,
plus DTLX in each regime. It never selects a model by the observed accuracy of a
family. Cyclic order over three repetitions puts each method in each position once
per input. The extra native start retains the original joint result and its model;
all likelihood work shares the 500000 trial cap, with 100 joint rounds per start.
The short sequence search is capped at three rounds and 10000 trials. Fresh source
and binary checksums, the exact protocol and every command are archived; preserve
the old snapshots when reproducing historical implementations. Do not overwrite
the measured evidence with a new binary.

The newer frozen ML study is `benchmarks/results/generax-ml-heldout/`. It uses
64 fresh independent families, paired lengths, five ML methods, three sequential
timing repetitions and cyclic balanced method order. Both tools start with the
same inputs, D=.1/L=.2/T=.1 (DL T=0), seed 0, one worker and nominal SPR radius 5.
See its `evaluation-protocol.json` for the prespecified comparisons and limits.
The immutable original first-pilot data and outputs remain in `generax-first/`.

Reproduce the ML study in a **fresh** directory (do not overwrite the evidence):

```sh
mkdir new-ml-study
cp benchmarks/results/generax-ml-heldout/evaluation-protocol.json new-ml-study/
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/generate.py \
  --output new-ml-study --families 32 --seed 20261015
python3 benchmarks/generax/run.py --directory new-ml-study \
  --aioi install-ml/bin/aioi \
  --generax .bench-deps/GeneRax-2.1.3/build-assert/bin/generax \
  --ml-protocol --repetitions 3 \
  --methods aioi_DL_ml aioi_DTL_ml aioi_DTLX_ml GeneRax_DL_ml GeneRax_DTL_ml
PYTHONPATH=.bench-deps/python:.tools/reference-python "$BENCH_PYTHON" \
  benchmarks/generax/verify_ml.py --directory new-ml-study --aioi install-ml/bin/aioi
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/analyze_ml.py --directory new-ml-study
```

`BENCH_PYTHON` is the isolated Python 3.12 interpreter used below; it is never a
native product dependency. Verification fixes each aioi run's **final estimated**
parameters and independently re-evaluates its output, rather than estimating
again. GeneRax output trees are also scored with those same fixed aioi parameters
to expose search gaps. Timing repetitions do not increase biological sample size.
Analysis scripts write the ML report path; preserve archived reports when running
a separate study. All development experiments, including the cold-coordinate,
fixed-warmup/edge-profile and simplex variants, are retained under
`generax-ml-development*`; those timings can overlap tests and are not held-out
performance evidence.

This environment is independent of aioi's native build/install/runtime. GeneRax
and all its AGPL dependencies remain external executables under `.bench-deps`.
AsymmeTree and Python are simulation/analysis tools only. No benchmark package or
GPL/AGPL source is incorporated into `aioi_core`.

The measured output is `benchmarks/results/generax-first/`. Seeds, rejected
simulations, complete D/T/L histories, species histories, observed-leaf links,
truth trees, alignments, initial NJ trees, mappings, commands, per-run stdout/
stderr, inferred trees, metrics and checksums are retained. Failed preflight
experiments are under `generax-preflight/` and excluded from the comparison.

1. Obtain CMake and the ordinary native aioi dependency/build environment.
   Build and test the release and sanitizer presets. No Python is required here.
2. Fetch the existing upstream GeneRax tag (not a new remote repository):

   ```sh
   git clone --branch 2.1.3 --recurse-submodules https://github.com/BenoitMorel/GeneRax.git .bench-deps/GeneRax-2.1.3
   cmake -S .bench-deps/GeneRax-2.1.3 -B .bench-deps/GeneRax-2.1.3/build-assert -DCMAKE_BUILD_TYPE=Debug -DDISABLE_MPI=ON
   cmake --build .bench-deps/GeneRax-2.1.3/build-assert --target generax -j 6
   .bench-deps/GeneRax-2.1.3/build-assert/bin/generax --help
   ```

   The exact top-level commit is
   `56f3ed0fb55a6e57397d2816348b70e4c31a3890`; recursive submodule commits are in
   `docs/validation/generax/submodules.txt`. Source is unchanged. Upstream forces
   `-O3`; Debug retains assertions, matching its default `install.sh`. Release
   adds NDEBUG and eliminates side-effecting SPR apply/rollback calls inside
   asserts, causing the retained preflight crash. Do not use that broken build.
   SIMD kernels are disabled automatically on this arm64 build. MPI is disabled
   for a single-process run; no `mpirun`/`mpiexec` wrapper is used.
3. In a separate Python 3.12.14 benchmark environment, install the versions in
   `benchmarks/results/generax-first/benchmark-requirements.txt`. The measured
   environment uses Python 3.12.14 and `.bench-deps/python` with
   `asymmetree==2.3.2`. The product never calls this interpreter.
4. Generate into a fresh directory (refuses existing datasets):

   ```sh
   PYTHONPATH=.bench-deps/python python3 benchmarks/generax/generate.py --output benchmarks/results/generax-reproduction --families 12 --seed 20261012
   python3 benchmarks/generax/trees.py
   ```

5. Run sequentially on macOS, one input family per invocation:

   ```sh
   python3 benchmarks/generax/run.py --directory benchmarks/results/generax-reproduction --aioi build/aioi --generax .bench-deps/GeneRax-2.1.3/build-assert/bin/generax
   PYTHONPATH=.bench-deps/python python3 benchmarks/generax/analyze.py --directory benchmarks/results/generax-reproduction
   ```

   The runner checks dataset hashes before execution and refuses incomplete
   output directories. Existing completed results may be reused only with the
   same binaries/settings; use a fresh directory for any implementation change.
   On other operating systems, adapt and separately validate the measurement
   wrapper: the measured runner uses macOS `/usr/bin/time -l`.

`--strategy SPR` and `--dtl-rates-opt NONE` were checked against the pinned
argument parser, because help does not list all accepted flags (and labels the
strategy switch differently). Final rate files verify fixed vs ML modes. Every
invocation is captured as a JSON argument array, never generated shell text.

The accuracy report is `docs/accuracy_generax_first.md`. Raw joint LLs are
retained only as diagnostics, not used to compare accuracy between models.

For independent RF, output-schema and final-tree verification, install the
additional pinned `verification-requirements.txt` into a development-only target,
then run `benchmarks/generax/verify.py` with that target on PYTHONPATH. Its measured
default directory is `generax-first`; use `--directory` for a fresh reproduction.
The check includes DendroPy RF agreement and 576 same-aioi-model cross-evaluations.
# Expanded condition study (frozen multistart implementation)

The study in `../results/generax-expanded/` uses 122 new independent histories,
338 inputs and 1068 serial runs. `conditions_generate.py` defines the design:
50/250/2000-site prefixes at substitution scales 0.05/0.3/1.2; low loss, high
loss, high duplication, low/high transfer and high turnover; JC+G4, GTR and
GTR+G4; 16/32/50 species; random starts; and Bernoulli copy detection rho=0.6.
Both primary methods assume full detection. `aioi_rho` has extra known detection
information and is a separate sensitivity analysis. `aioi_X` and `aioi_no_seed`
are prespecified diagnostics, not outcome-selected replacements.

Use the same pinned benchmark dependencies and frozen binaries as the multistart
study. Create a fresh result directory; do not overwrite any existing cohort.
For reproduction on this host, copy the three frozen provenance/protocol files
before generation (the recorded absolute executable paths must still exist):

```sh
mkdir benchmarks/results/generax-expanded-reproduction
cp benchmarks/results/generax-expanded/evaluation-protocol.json benchmarks/results/generax-expanded-reproduction/
cp benchmarks/results/generax-expanded/provenance.json benchmarks/results/generax-expanded-reproduction/
cp benchmarks/results/generax-expanded/source-snapshot.tar.gz benchmarks/results/generax-expanded-reproduction/
PYTHONPATH=.bench-deps/python /opt/benchmark/python/bin/python3 benchmarks/generax/conditions_generate.py --output benchmarks/results/generax-expanded-reproduction --seed 20261023
PYTHONPATH=.bench-deps/python /opt/benchmark/python/bin/python3 benchmarks/generax/conditions_run.py --directory benchmarks/results/generax-expanded-reproduction --aioi install-ml-multistart/bin/aioi --generax .bench-deps/GeneRax-2.1.3/build-assert/bin/generax --timeout 60
PYTHONPATH=.bench-deps/python:.tools/reference-python /opt/benchmark/python/bin/python3 benchmarks/generax/conditions_verify.py --directory benchmarks/results/generax-expanded-reproduction --aioi install-ml-multistart/bin/aioi
PYTHONPATH=.bench-deps/python /opt/benchmark/python/bin/python3 benchmarks/generax/conditions_analyze.py --directory benchmarks/results/generax-expanded-reproduction --report docs/accuracy_generax_expanded_reproduction.md
```

Accuracy repetitions do not create additional independent families. Standard
NJ/250-site/scale0.3 inputs have four timing repeats with balanced positions;
other stress inputs have one timing measurement. Timeouts and partial outputs
are retained and reported, including their denominators. The 60-second limit
applies to the child command; post-command metric calculations are not timed.
Parent elapsed time includes process waiting; `time -l` child elapsed has 0.01-s
printed resolution and is retained as a sensitivity metric. Short-command time
ratios and all single-run timings need caution.

AsymmeTree 2.3.2's built-in GTR constructor has inconsistent call arity and
frequencies. Its unmodified CUSTOM/PAML parser is used instead, with the actual
Q/frequency/exchangeability arrays saved and asserted. Continuous sitewise
Gamma(shape0.4) simulation is approximated by G4 conditional means in both
tools; GeneRax uses explicit `G4m` and GTR `+FO` for ML frequencies. These
benchmarks never link any external inference implementation into aioi.
RF is exact and independently checked by DendroPy. Quartets are exact up to
40 genes, then sampled uniformly with replacement (20000, fixed seed); the
Monte Carlo standard error is saved. Native final scores are re-evaluated with
all estimated parameters fixed; a separate SciPy matrix-exponential pruning
oracle checks sequence scores, including independently calculated Gamma bins.
No inferred DTL rate is numerically compared with simulator time rates.


## Native optimization revision

The finalized optimization study is `../results/generax-optimized-final-heldout/`
(seed 20261047). Freeze the executable, libraries and source **before** generating
this cohort. The earlier expanded and first optimization cohorts are development
sources for this final revision. Preserve their frozen binaries and outputs.
The study uses 68 independent histories, 140 input conditions and 618 serial
commands, comparing the finalized native executable, the archived multistart
executable and GeneRax 2.1.3. Five baseline NJ methods rotate through all five
positions. All primary runs use one worker, the same input/start tree, radius 5,
a 60-second wall cap and native 500,000 trials/100 rounds per joint start/K=24.
The optional-start gate shares this cap and is recorded, not treated as an
optimality certificate. Full searches that actually exhaust the cap stay partial.

Use a new output directory for reproduction; copy the frozen provenance/protocol
and source archive from the measured study first, adjusting only absolute binary
paths and recording those adjustments. Run generation and inference serially;
do not overlap primary timings with builds, sanitizer tests or verification.

```sh
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/optimization_generate.py --output new-optimized-study --seed 20261047
python3 benchmarks/generax/optimization_run.py --directory new-optimized-study --aioi install-optimized-final/bin/aioi --before install-ml-multistart/bin/aioi --generax .bench-deps/GeneRax-2.1.3/build-assert/bin/generax --timeout 60
PYTHONPATH=.bench-deps/python:.tools/reference-python "$BENCH_PYTHON" benchmarks/generax/conditions_verify.py --directory new-optimized-study --aioi install-optimized-final/bin/aioi
PYTHONPATH=.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/optimization_analyze.py --directory new-optimized-study --report docs/accuracy_generax_optimized_reproduction.md
```

Family bootstrap intervals are exploratory; RF is not replicated by repeated
runs or paired sequence prefixes. Complete-pair and all-emitted denominators
are both retained. Cross-tree likelihood diagnostics fix the native final
parameters and do not equate GeneRax's probability model with aioi's. Archived
regression timings may overlap correctness tests and are development-only.

The DTLX study uses dtlx_generate.py / dtlx_run.py / dtlx_analyze.py /
dtlx_verify.py and the separate install-dtlx prefix. Both primary models have
free D/T/L, identical starts, origin, rho, bounds and trial/wall limits. DL is
not the comparator. Independent forward undated DTL histories are transformed
by the stated nonoverlapping X1 channel, then JC sequences are generated on G.
G is accuracy truth; H is retained separately. No visible-X selection is used.
Repeated site prefixes and NJ/random starts share families. Known eta has extra
information and is a separate diagnostic, not a primary competitor.

Development dependencies are isolated in .bench-deps/dtlx-python: msprime 1.4.4,
tskit 1.0.3, scikit-bio 0.7.4, numpy 2.5.4, scipy 1.18.1, plus the previously
pinned AsymmeTree development environment. They are never called from native
builds or aioi. MLMSC is a separate GPL-3.0 checkout pinned at
6efa679add6a429ae5fbe98c56f56366b0922449. mlmsc_compat.py only replaces the removed
TreeNode.deepcopy API with copy(deep=True). The current upstream transfer path
fails on missing unlinked_d_number arguments; an affected joint DTL+ILS cohort
is excluded in its entirety, with logs retained, rather than selected on which
transfer simulations avoid the error. MSC alone does not validate joint DTL+ILS.

```sh
BENCH_PYTHON=/opt/benchmark/python/bin/python3
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_generate.py --output new-dtlx-study --seed 20261057
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_run.py --directory new-dtlx-study --aioi install-dtlx/bin/aioi --before install-optimized-final/bin/aioi --timeout 60 --cap 500000
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_analyze.py --directory new-dtlx-study
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_verify.py --directory new-dtlx-study --aioi install-dtlx/bin/aioi
```

The measured heldout archive includes the source snapshot, binary/library hashes,
frozen evaluation protocol, full inputs, simulator failures and all run statuses.
Do not edit its inputs or overwrite frozen executable prefixes. Profile fitting
and independent verification run only after serial primary timing is complete.


After the original MLMSC failure, a separate MLMSC-II supplement was frozen
before generation with the same native engine: external commit
`d4b364521f1a3a67d02edda68a6209912afe6c9e`, seed 20261061, 8 independent
families, 32 inputs and 64 successful runs. `dtlx_mlmsc2_generate.py` supplies
one-character species names to match upstream output conventions, uniquely
labels paralogs, verifies ultrametricity and generates JC sequences on the
actual observed genealogy. The TreeNode API shim is unchanged. Run it against
a new output directory, then use the same `dtlx_run.py` / `dtlx_verify.py`.
`dtlx_mlmsc2_audit.py` checks the zero-DTL MSC quartet limit (10,000 draws).
No full joint-simulator normalization or event posterior is claimed.
Post-timing figure/tables and warm-seed/grid replays are reproducible with
`docs/validation/dtlx_report_data.py`, `dtlx_full_DTL_seed_diagnostic.py` and
`dtlx_profile_replay.py`; they do not replace the main frozen comparison.

### Posthoc DTLX cause investigation

The investigation in [dtlx_failure_causes.md](../../docs/dtlx_failure_causes.md)
does not change native inference or overwrite the timed results. Development
tools `benchmarks/dtlx_causes.cpp` and `benchmarks/dtlx_counts_sample.cpp` compile
against the previously built core archive. Manual diagnostic compilation used:

```sh
mkdir -p /tmp/aioi-causes-native-snapshot
tar -xzf benchmarks/results/dtlx-heldout/source-snapshot.tar.gz \
  -C /tmp/aioi-causes-native-snapshot
/usr/bin/clang++ -std=c++20 -O3 -Wall -Wextra \
  -I/tmp/aioi-causes-native-snapshot/include \
  benchmarks/dtlx_causes.cpp build/libaioi_core.a \
  install-dtlx/lib/libhmsbeagle.dylib \
  -Wl,-rpath,"$PWD/install-dtlx/lib" -o /tmp/aioi-dtlx-causes-reproduction
```

Saved `benchmarks/results/dtlx-cause-diagnostics/protocol.json` describes all
105 unrooted six-tip trees, nine roots per tree, local continuous optimization
and twelve alignments. A direct reproduction can consume the saved TSVs and
write to a new output path:

```sh
/tmp/aioi-dtlx-causes-reproduction scan \
  benchmarks/results/dtlx-heldout/data/x1-06-s8/species.nwk \
  benchmarks/results/dtlx-heldout/data/x1-06-s8/mapping.tsv \
  benchmarks/results/dtlx-cause-diagnostics/six-alignments.tsv \
  benchmarks/results/dtlx-cause-diagnostics/six-trees.tsv range 22 \
  > /tmp/aioi-dtlx-causes-reproduction.jsonl
```

TSVs and CLI command JSONs contain this workstation's absolute input paths;
update those references after moving a workspace. `large`, `gain` and `joint`
TSVs instead compare three supplied candidates over all roots, using mode
`normal`. Known .12/.06/.2 profiles in the MSC/joint scans are diagnostic grid
points only, not the corresponding simulators' biological generating rates.

`dtlx_causes_inventory.py` checks paired T transitions and exact-rational X1
polynomials. `dtlx_causes_analyze.py` ranks saved profiles;
`dtlx_causes_scores.py` performs factorization, eta slices and conditional root
weights. `dtlx_causes_count_audit.py` checks the count PGF;
`dtlx_causes_selected_verify.py` independently iterates the full branching PGF;
`dtlx_causes_verify.py` replays profile winners with frozen native CLI and SciPy.
`docs/validation/dtlx_causes_report_data.py` generates saved summary and PNG/PDF.
These helpers target the named diagnostic directory; rerun them in a separate
reproduction workspace with updated paths to preserve its final SHA manifest.
Their Python dependencies are the same isolated development environment above.
No global continuous optimum, fair-budget performance gain or event posterior
is claimed by these posthoc profiles.

### Improved DTLX engine and independent evaluation

The current engine uses current-tree root/eta profiles, a 3/4-cap eta-zero
boundary with the sequence start, and a minimum pilot rather than full previous
basin cost to admit extra starts. `--x-penalty` is explicit experimental linear
eta regularization. Conditional root weights are a separate fixed-parameter
diagnostic, not integrated uncertainty. Frozen `install-dtlx` and the old core
archive remain unchanged; their development tools require their archived headers.

`dtlx_improved_calibrate.py` uses conditional parametric JC sequence bootstrap
from four earlier fitted eta-zero DTL trees, five draws each. It tests the
prespecified lambda=0/4/16/64 grid and chooses the smallest value meeting the
positive-eta criterion. Accuracy is reported but is not used for this selection.
This is not an unconditional branching-process test. Lambda is fixed before
new heldout generation or evaluation. The selected value is an experiment
setting, not a new production default or a biological eta prior estimate.

`dtlx_improved_generate.py` freezes the engine and protocol before seed 20261091
generation: 12 independent X1 histories over four propensity regimes, 8/16
species and short/ordinary internal branches; eight MSC genealogies at three
population sizes; eight separate MLMSC-II joint families at two timed DTL and
coalescent rates. True observed G supplies JC sequences and accuracy truth.
All prefixes and starts retain their family identity. An earlier whole cohort
was archived without any inference when a development budget issue was fixed;
it is excluded from performance claims. Provisional calibration archives are
also retained separately from the final engine's calibration.

```sh
BENCH_PYTHON=/opt/benchmark/python/bin/python3
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/dtlx_improved_run.py --directory benchmarks/results/dtlx-improved-heldout
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/dtlx_improved_verify.py
PYTHONPATH=benchmarks/generax:.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  docs/validation/dtlx_improved_analysis_fixed.py
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  docs/validation/dtlx_improved_budget_analysis.py
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  docs/validation/dtlx_improved_independent_rf.py
```

These commands resume or inspect the frozen named cohort; reproduce generation
in a separate workspace rather than replacing it. Primary execution is serial
with rotated method order and identical 1-thread/60-second/500,000-trial caps.
New-engine root-support diagnostics are disabled during timing to match the old
engine's output cost; their normalization is checked afterward. Dense score
replay includes the recorded penalty, and eta-zero nesting is checked separately.
Failures/partial outputs remain visible; family intervals do not establish
universal superiority. All Python/simulator dependencies remain development-only.
The frozen analysis helper encountered DTL's undefined eta=null. A reporting-only
copy in `docs/validation/dtlx_improved_analysis_fixed.py` handles it explicitly;
the frozen inference and original source snapshot were not changed. The budget
supplement preserves all exit0/6 trees and plots a common input denominator.

### DTLX computation reuse (2026-10-13)

See `docs/dtlx_computation_reuse.md`. The archived d70679f executable in
`build-msc-eta-v2` is compared with `build-dtlx-reuse-final`, both MSC options off.
Use `dtlx_reuse_final_study.py setup/run` and `dtlx_reuse_final_results.py analyze/verify`
with a fresh directory, preserving measured binaries and results. The setup
freezes source/binary/library/protocol before independent seed2026110101.
Use absolute development PYTHONPATH entries: the external MLMSC-II generator
runs from its own attempt directory. Both inference methods receive200000
counted evaluations including final/diagnostic work,60s,1thread; all partials
remain in family paired analyses. The fixed-work kernel benchmark is separate
from inference accuracy and is built only with AIOI_BUILD_BENCHMARKS.

### Process timing and scaling (2026-10-13)

See `docs/dtlx_timing_scaling.md`. `timing_study.py setup/run/analyze --directory`
uses a new directory, freezes source/binaries/libraries/inputs, and compares
the archived087d5fd executable with current timing off/on. It requires the
preserved `dtlx-reuse-heldout-final` input cohort. The helper uses only Python's
standard library and is development-only. `aioi_timing_benchmark` is native C++
and is built only with AIOI_BUILD_BENCHMARKS. Study methods run serially in rotated
order; all partials, failures and timeouts are kept. Deep ladders are constructed
directly for kernel measurements, while CLI input nesting limitations are
reported separately. Never interpret inclusive phase sums or fixed-work1000-leaf
completion as complete large-tree inference acceptance.

### Dated/species-substitution exposure pilot (2026-10-14)

`dated_exposure_study.py setup/run/report` is a separate prespecified suite:
`dated-exposure-pilot-v1`, seed2026101401, 4 independent DL/DTL/DTLX/MSC families,
20 paired inputs, nine models on every input. It does not replace or mix into the
standing GeneRax five-method suite. Source/binary/libraries/host/protocol are
frozen before generation; exact execution keys and output inventories govern
reuse. The finite-time DTL sampler retains histories and all empty-family redraws;
MSC has a separate analytic quartet-frequency audit. No inferred history accuracy
is claimed. One family per regime is descriptive only.

Conditions are metadata-defined correct dates, younger/older internal dates,
heterogeneous species substitution speeds, and species branch estimation errors.
Gene substitution lengths are independent and fixed for sequence generation.
Shared ceilings are60s and20000 counted native evaluations, including mandatory
final/diagnostic work; consumed time/evaluations differ. One worker, JC100sites,
NJ start, root all, SPR radius5/K8, ML, sequence seed off. All failures, partials,
timeouts and missing/undefined metric denominators stay in the report.

```sh
python3 benchmarks/generax/dated_exposure_study.py setup \
  --directory benchmarks/results/dated-exposure-new --aioi build-dated/aioi
python3 benchmarks/generax/dated_exposure_study.py run \
  --directory benchmarks/results/dated-exposure-new --aioi build-dated/aioi
PYTHONPATH="$PWD/.bench-deps/dtlx-python:$PWD/.bench-deps/python" "$BENCH_PYTHON" \
  benchmarks/generax/dated_exposure_verify.py \
  --directory benchmarks/results/dated-exposure-new --aioi build-dated/aioi
```

Run verification only after primary measurement completes. Model definitions and
mathematical test scope are in `docs/dated_and_exposure_models.md`.
### Full ML scalability increment (2026-10-14)

`full_ml_study.py` freezes the actual `build-tree-transfer/aioi`, the SHA-verified
3939dc0 baseline and libraries before generating seed2026122301. It records20
fresh families/112 inputs and3 balanced1000/1000 modulo7 alignment replicates.
The paired fresh panel has shared60s/500000-trial ceilings and verifies actual
counts and emitted scientific states. The large panel separates60000-trial
prefixes from auto-eta/rates/branches/root-all/SPR5/K24 full ML with a5million
safety ceiling. Only exit0/no-improving-tested-move plus independent final
verification counts as convergence; partials and timeouts remain explicit.

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" \
  benchmarks/generax/fair_compare.py --aioi build-tree-transfer/aioi \
  --suite benchmarks/generax/fair_full_ml_fresh_suite.json \
  --directory benchmarks/results/fair-full-ml-fresh \
  --cache benchmarks/results/fair-full-ml-cache --no-import
```

All five methods run on every input with3 fresh cyclic repetitions. Source/input
and output inventories, statuses and family-weighted denominators are preserved.
Do not overwrite old cohort directories or reuse timings without exact verified
execution keys. This host-specific development study uses the preserved baseline
in the primary checkout while product changes are isolated in a managed worktree.
See [full ML evidence](../../docs/full_ml_scaling.md) for the exact source/binary
freeze, numerical tests, supplemental matched-root check and limitations. It does
not establish1000/1000 complete ML convergence within60seconds.

## Fixed-topology diagnosis and analytic-gradient/cache increment

The frozen default-optimizer fresh suite is
`fair_ml_gradient_fresh_suite.json` (seed2026122401,20families/112inputs,3serial
cyclic repetitions,60s ceilings, dedicated cache, no historical timing import).
Use the actual new binary:

```sh
"$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-ml-gradient/aioi \
  --suite benchmarks/generax/fair_ml_gradient_fresh_suite.json \
  --directory benchmarks/results/fair-ml-gradient-fresh \
  --cache benchmarks/results/fair-ml-gradient-cache --no-import
```

`ml_gradient_study.py` records baseline055c7a7 vs new-default and explicit
`--rate-optimizer analytic` on all fresh inputs, plus separate1000/1000 modulo7
equal-work/full-ML panels. Actual trials, trees/states and score agreement are
checked for the default pair. Analytic score+gradient trials count once; signed
solves have separate physical counters, so equal trials do not imply equal work.
The defaults stay legacy, fixed before fresh generation; the analytic experiment
is not chosen by heldout accuracy. `fixed_topology_diagnosis.py` uses the former
2026122301 cohort as development data: identical branch/root/rate/eta fitting
rules on truth and estimated trees without topology changes. See
[diagnosis/scaling](../../docs/ml_gradient_scaling.md) for actual evidence,
explicit partial/timeouts, model limitations and reproduction.

## File-only history comparison wrapper (A2–A4)

`export_history_comparison.py` takes an explicit dataset/repetition from a saved
five-method `results.json` and verifies each exact cache execution key and output
inventory. It invokes native `aioi reconcile` on fixed aioi saved states, and
writes an arbitrary-panel common comparison manifest. It keeps every method,
its inference/history status, original inference timing date/conditions and
new separate reconstruction timing/binary hash. It does not refit or search.
GeneRax `--do-not-reconcile` rows retain inferred trees with missing histories;
optional explicit common history JSONs preserve their own model/selection.

The generic renderer is `nwkit draw --comparison MANIFEST --outfile FIGURE.pdf`
or `.html`. The wrapper is development Python, with no native aioi dependency
on nwkit. See `docs/history_restoration.md` for commands, transaction semantics
and validation. The final-source inference regression uses
`fair_history_A2_A4_suite.json`; all historical benchmark artifacts stay intact.
