![aioi: Species-tree-aware gene tree inference with duplication, transfer, loss, and topological discordance](assets/readme/aioi-banner.png)

# aioi

C++20 software for single-family gene-tree reconstruction with a fixed species
tree. The contract is [AIOI_SPEC.md](AIOI_SPEC.md) v0.3.0. Software 0.1.62-dev
provides a **DNA, AA and standard-code codon scientific baseline in ordinary undated mode**, with summed DTL+X1 likelihoods
and heuristic NNI/SPR/root search with native ML parameter estimation.
Dated inference and species-branch exposure are implemented experimental features.
It is not the completed specification.

[Candidate selection and numerical validation](docs/candidate_selection_performance_20261026.md) records the current changes, measurements and limits.
RAM-budget cache maintenance and its verification are recorded in the
[efficiency study](docs/efficiency_three_20261028.md) and
[0.1.27 delivery checks](docs/efficiency_publication_20261029.md).
The [0.1.28 evidence publication](docs/benchmark_evidence_publication_20261029.md)
adds the 120-family simulations and 200-family yeast comparison, measured with
0.1.24-dev, plus the T/X diagnostic follow-up and archived verification records.

For DTL-family inference, `--mad-rooting` weights root edges using gene branch
lengths and uses safeguarded Newton by default on supported trees.
See the [model and flags](docs/model.md) and the [independent benchmark](docs/mad_newton_independent_20261110.md).

Sequence likelihoods cover DNA JC/HKY/GTR, protein LG/WAG and codon GY94/MG94, with Gamma, FreeRate and invariant sites;
dated and undated DL/DTL/DTLX, sampling, origin, ascertainment and copy-label scaling.
Default ML estimates applicable substitution/ASRV and shared DTL/X1 parameters; explicit fixed
mode preserves supplied values. Numerical evaluation uses double precision with an
independent CPU BEAGLE final check. LG/WAG AA likelihoods use fixed empirical Q
with Gamma, FreeRate and +I fitting. The shared native root workspace stores one partial
per tip and site for large multi-rate alignments under the default memory policy.
[Paired memory and runtime measurements](docs/native_tip_compaction_20261111.md).
Final-tree directional root profiles support DNA circulation, protein NQ.PFAM
and a synonymous codon cycle with FreeRate, Gamma or invariant sites. Native DNA
UNREST fits rates separately at each root for constant-rate alignments.
[Models and options](docs/substitution_models.md#directional-root-profiles) ·
[Paired rate-mixture validation](docs/rate_mixture_roots_20261121.md).
JTT, MAP priors and resume remain unsupported (exit 3). Undated representative
traceback is opt-in and independently re-scored.
Experimental time inputs use `--species-units time` and optionally an age table, time-unit
label and finite stem. Rates are per original time unit. The independent
experimental `--species-units substitutions --undated-branch-model scaled`
uses normalized species substitution lengths as event exposure, with the existing
constant undated model preserved by default. See the [model and numerical
contract](docs/dated_and_exposure_models.md) for validation and limits.

The dated/exposure investigation is closed at this checkpoint (2026-10-14).
Ordinary constant-undated DL/DTL/DTLX and the [standing five-method comparison](docs/five_method_comparison.md)
remain the baseline. The experimental implementations, tests and historical
results are retained. Their stable additional accuracy benefit has not been
established; [conclusions and restart conditions](docs/dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14)
record the decision and the work required before another broad comparison.

The [SHIROKANE six-model benchmark](benchmarks/shirokane_six_20261206/README.md)
reports eight-core runtime, memory, event counts, and simulated-tree accuracy.

The figures below use fixed illustrative histories. X1 leaves the biological
cause unspecified; its embedded G preserves the gene-tree topology, with
schematic ancestral spacing. [Sources and regeneration](assets/readme/README.md).

Duplication, transfer, loss and topological discordance
([PDF](assets/readme/four-scenarios-compact.pdf)):

![Four histories on the same species tree. A duplication produces a1 and a2 in A. A transfers a copy to C. B loses its copy. In X1, genes a and c are sisters while species A and B are sisters.](assets/readme/four-scenarios-compact.png)

Minimum event counts for the same observed species and gene trees under DL, DTL and DTLX
([PDF](assets/readme/discordance-dl-dtl-dtlx-compact.pdf)):

![Species A and B are sisters, while genes a and c are sisters. DL shows one duplication and three losses (four events). DTL shows a transfer from A to C and one loss (two events). DTLX shows one X1 block (one event).](assets/readme/discordance-dl-dtl-dtlx-compact.png)

Build with a C++20 compiler and CMake >=3.20:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --parallel
ctest --test-dir build --output-on-failure
cmake --install build --prefix "$PWD/install"
install/bin/aioi resources
```

Configure fetches immutable, SHA-256-verified BEAGLE source if absent. For offline
builds pass `-DAIOI_BEAGLE_SOURCE_DIR=/path/to/pinned/beagle-source`.
[Dependency audit](docs/dependency_audit.md) explains the generic CPU subset,
license boundary and generated source overlays. Runtime never downloads code.
Normal configure/build/install/CLI never calls Python, pip, Rust or nwkit.

The workstation's CMake is
`.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake`, with sibling
`ctest`. This bootstrap is optional if CMake is already installed.

The rates file takes exactly three numeric JSON fields. For example, save
`{"duplication":0.08,"transfer":0.04,"loss":0.15}` as `rates.json`, then run

```sh
build/aioi evaluate --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment examples/family.dna.fasta \
  --mapping examples/gene_to_species.tsv --datatype dna --model 'GTR+G4' \
  --species-quality examples/species_quality.tsv --parameter-mode fixed \
  --dtl-parameters rates.json --x-rate fixed:0.1 --prefix result/family
```

Use `infer` for bounded branch optimization and NNI/SPR/all-edge root search.
For ML inference, omit `--parameter-mode fixed` and `--x-rate fixed:0.1` above;
the DTL file is optional and supplies starting values if present.
All gene branches need explicit lengths for `evaluate`; `infer` initializes
missing lengths to 0.1 and records the count. Fixed substitution defaults and
explicit overrides are documented by `aioi --help`. No model fallback occurs.
For GTR or LG with gamma or FreeRate, use [GeneGalleon starting models](docs/substitution_models.md#starting-models-from-genegalleon)
with `--initial-model-file` and export fitted starts with `--write-model`.

For constant undated DTLX ML with `GTR+R4` or `LG+R4`, add
`--freerate-scale-step on` to `infer` to try an experimental joint adjustment
of the fastest rate, its weight and branch lengths. The default is `off`.
A better likelihood can still give a less accurate tree. See
[eligibility and evaluation costs](docs/file_formats.md#experimental-freerate-scale-step).

The default `infer` budget uses gene tip count and observed round cost. Set
`--max-evaluations` or `--max-rounds` to fix either limit. Reaching a limit
returns exit 6 if a feasible fit is available. `--max-cpu-seconds 60` shares
60 process CPU seconds across initialization and search. Final verification
and output take additional time. A deadline before the first score returns
an unscored receipt. Existing outputs require `--force`.
[Inference budgets and stop diagnostics](docs/file_formats.md#inference-budgets) ·
[Quick and large-family R4 benchmarks](benchmarks/cpu_budget_r4/README.md).

With an explicit wall limit, DTLX ML inference now targets a handoff from
the η = 0 search at **97.5% of the wall allowance**. This default requires automatic η
(`auto` or `auto-copy`), root η profiling, no conversion search and at least
200 search evaluations after guide work. Other runs keep their usual budgets.

```sh
build/aioi infer --species-tree examples/species.nwk --gene-tree examples/initial_gene.nwk \
  --alignment examples/family.dna.fasta --mapping examples/gene_to_species.tsv \
  --datatype dna --model JC --reconciliation DTLX --parameter-mode ml --x-rate auto \
  --max-wall-seconds 3600 --progress-log run.progress.jsonl
```

The target here is 3,510 s from analysis entry, leaving a nominal 90 s
to profile η on the current tree and continue joint search. The handoff
waits for a safe stop. All stages share the original limits. Use
`--dtlx-boundary-wall-fraction F` with `0 < F < 1` to change the share
or `--dtlx-boundary-wall-fraction off` to restore the former schedule.

Time can run out during profiling. Earlier handoff can lower likelihood
or worsen tree accuracy. Check `dtlx_boundary_wall`, `search.stop_reason`
and the exit code. See [progress and output fields](docs/file_formats.md#experimental-dtlx-boundary-handoff),
the [one-hour comparison](docs/validation/refine-linux-20261225.md),
[handoff checks](docs/validation/dtlx-boundary-share-adoption-20261225.md)
and [default checks](docs/validation/default-boundary-20261225.md).

DLX and DTLX estimate eta on the copy tree even if all copies map to
one species. `--x-rate auto-copy` is an alias of `auto`. Use
`--x-rate fixed:0` to exclude X from the primary fit. A positive eta
can reflect copy-tree shape alone. For constant undated DLX and DTLX,
`--x-scope-profile on` compares shared and separate eta estimates for
single-species and mixed-species clades on the returned tree.
See the [X1 controls and worked examples](docs/validation/x1-scope-profile-20261223.md).

Optional post-fit reports include `--x-scope-profile nni` and
[`--x-root-mixture on`](docs/file_formats.md#root-averaged-x-count).
Use [`--x-root-mixture beta`](docs/file_formats.md#continuous-split-profile)
for single-species duplication shape and [`--x-posterior PRIOR.json`](docs/file_formats.md#family-level-x-posterior)
for family-specific X counts, intervals and individual calls. These are
experimental reports. The examples can miss true X events.
In constant undated DNA DTLX, `--conversion-profile both` compares
[terminal](docs/validation/terminal-conversion-20261223.md) and
[ancestral](docs/validation/ancestral-conversion-20261223.md) copying
on the fitted tree. Check coverage and the whole-copy alternative before
interpreting a tract. X blocks have no assigned biological cause.

For a separate fixed-parameter inference run, [`--conversion-search both`](docs/file_formats.md#conversion-aware-rooted-nni)
selects the returned tree with a zero/one-tract mixture during rooted NNI.
Use `conversion_search.selection_joint` for this objective.
[Validation and limits](docs/validation/conversion-search-20261223.md).
Use [recurrent conversion](docs/validation/recurrent-conversion-20261223.md)
to allow multiple disjoint ancestral and terminal tracts in one alignment.
[Search controls](docs/validation/recurrent-search-20261223.md) compare
branch fitting, NNI, SPR and a second shortlist based on masked recipients.
[Additional controls](docs/validation/conversion-extensions-20261223.md)
test local NNIs around donor and recipient branches, D/T/L and eta
refitting, and ancestral copying after loss of a duplicate.
All three options are off by default.

When estimating eta, DTLX profiles current-tree root candidates and retains an eta=0
incumbent obtained with a sequence start inside the shared cap.
For the optional positive-eta restart, DTLX ML uses the input tree by default.
`--positive-start-tree fitted` starts from the best tree and branch lengths
found so far and resets the D/T/L rates. Either tree can lead to a better
local optimum. See [restart choices](docs/file_formats.md#numerical-search-controls-partial-implementation)
and [sequence seed rules](docs/file_formats.md#model-and-starting-tree-optimization).
Optional `--x-penalty LAMBDA` adds an explicitly labelled linear eta penalty; default 0
keeps ML. Positive values require calibration for the intended data and do not
guarantee better tree accuracy. With `--root-support conditional` (default),
constant-rate DNA and constant undated DTLX use reconciliation and a stationary
non-reversible sequence model to report support for each root edge. The report
averages family likelihoods over all three four-base cycles on the fitted tree.
The edge with the largest `root_support.roots[].weight` is the best-supported
root in this report. Use `--root-cycles 1` to reproduce the earlier ranking.

By default, eligible DTLX inference finishes the ordinary search with up to
two rounds of non-reversible nearest-neighbor interchange (NNI). At fixed fitted
D/T/L rates and η, this stage compares all midpoint roots and both alternative
resolutions of every internal edge using the A–C–G–T–A cycle. Its selected tree is used for event calls
and traceback. Default event calls use reconciliation root weights.
`--root-evidence joint` also applies sequence evidence to event calls.
Use `--root-evidence reconciliation` for the previous weights or `--root-support off`
to skip the root report. For the ordinary search tree, use `--terminal-nni off`.
`--terminal-nni on` explicitly requires a supported configuration. The default
`auto` applies to free-root, constant-rate DNA with constant undated DTLX,
without MAD rooting or a memory limit. Fixed branch lengths stay fixed when
branch optimization is off (subtrees carry their lengths through each NNI).
The run JSON records the circulation selection likelihood in `terminal_nni`;
`scores` retains the ordinary model's verified likelihood on the returned tree.
[Terminal NNI benchmark and validation](docs/terminal_nni_default_20261120.md) ·
[Three-cycle root support and benchmarks](docs/three_cycle_default_20261120.md)

Optional `--local-msc diagnostic|select` adds local quartet MSC diagnostics or
candidate selection for **DNA JC DTLX**; default `off` preserves the baseline.
Unknown coalescent lengths use an explicit exponential prior, controlled by
`--local-msc-mean` (default 1) and `--local-msc-windows` (default 16).
The global DTLX objective and eta semantics stay unchanged. On 136 fresh paired
inputs, selection yields 0 RF improvements, 134 ties and 2 capped-search losses;
no accuracy or speed gain is established. See
[implementation, limitations and comparison](docs/local_msc_guidance.md).

`--msc-eta proposal|regularized` uses a local-MSC residual as an eta search seed
or as an explicit data-dependent quadratic penalty. DNA JC auto-DTLX inference
only; default off. `--msc-eta-strength` controls the penalty, with its actual
contribution reported separately. The residual is a single-edge approximation,
not an exact projection of the family-rooted X1 channel or an ILS rate. See
[eta assistance, calibration and equal-budget comparison](docs/msc_eta_assistance.md).
In 264 fresh inputs, regularization leaves combined known-eta MAE nearly equal
(.252718 -> .252994), has mixed tree effects, and no speed gain. It remains
experimental; large-eta underestimation and zero-eta errors can worsen.

Undated, constant-rate DTLX reports individually supported duplications and
local discordances in `outputs.observable_event_support.calls`, and loss
boundaries in `outputs.observable_loss_support.calls`. The two reports share
256 sampled histories. An event is called at support ≥0.35 after pooling over
gene-tree root edges weighted by their reconciliation likelihood at the fitted
rates. `--mad-rooting` also applies the MAD edge prior.
`--event-support dtx` includes directed transfers with observed descendants
on both sides. `--event-support off` retains just the loss report.
Use `--support-roots fixed` for calls on the supplied or returned root, or
`--support-draws 0` to disable both reports. The older `--loss-support-roots`,
`--loss-support-draws` and `--loss-support-seed` spellings are aliases for
the shared controls. With incomplete detection a loss boundary may contain
undetected genes. Use
`outputs.observable_event_support.sample_mean_counts` for averages over
the sampled histories. For one representative history use
`--traceback-mode viterbi_derivation`. Both separate X1 blocks within one species,
across two species, and among three or more species with overlapping or
disjoint boundary sets. See [event definitions and validation](docs/validation/x1-species-20261223.md).
[Event support and independent verification](docs/native_event_support_20261120.md) ·
[Loss boundary accuracy and scope](docs/loss_roots_20261120.md)

Analysis JSON meets the minimum run schema, but its **file contract is
baseline-partial**: gene tree, run/diagnostics, quality and search trace only.
The analysis publishes its run record last. For undated DL, DLX, DTL and DTLX runs with constant branch weights,
`aioi reconcile` restores a representative history with its saved species
branch units and writes a completion marker. [Recovering interrupted output](docs/output_recovery.md).
`validate` remains a separate input/model-syntax report (analysis_supported=false).

Build the development-only benchmark with `-DAIOI_BUILD_BENCHMARKS=ON`, then run
`build/aioi_benchmark new-output-directory`. It generates a deterministic
50-species/100-sequence workload and separates sequence/DTL/DTLX timings.

`infer --threads 4` can parallelize final reconciliation verification and
rate diagnostics for constant-rate undated DTL fits with at least 1,000
sequences. The search uses one worker. The default is one worker, the upper
limit is four, and explicit memory limits use the serial path. The run JSON
records requested and effective worker counts.

Optional `--profile-timing JSON_PATH` on `infer`/`evaluate` records all-generation
process wall times and counters in a separate sidecar; it is disabled by default.
For future inference runs, `infer --progress-log run.progress.jsonl
--progress-interval 30` writes flushed periodic JSONL with search stage/round,
local and cumulative evaluations, incumbent likelihood/gains and process RSS.
Long evaluations report the age of the last safe numerical snapshot.
See [progress fields and limits](docs/inference_progress.md).
`infer` / `evaluate --memory-limit 64GiB` plans a whole-process RAM budget,
automatically sizes reconciliation caches and streams site patterns when needed.
See [memory budgeting, supported modes and RSS limits](docs/memory_budget.md).
Inclusive phase times overlap, while exclusive times partition the measured
window. See [profiling and scaling](docs/dtlx_timing_scaling.md) for interpretation,
overhead controls and the separate fixed-work `aioi_timing_benchmark`.
See [huge-family workspace performance](docs/native_workspace_performance_20261023.md)
for native kernels, exact site repeats and shared root/edge partials.
See the [twelve-proposal RAM review](docs/ram_20261025/report.md) for measured
storage reductions, rejected tradeoffs and validation scope.
See the [inference-accuracy review](docs/accuracy_12_20261025/report.md) and
[runtime review](docs/performance_12_20261025/report.md) for the other twelve-proposal studies.
See [DTLX implementation and independent X1/ILS/DTL+ILS comparison](docs/dtlx_evaluation.md),
[resumed four/eight-species MSC search study](docs/msc_search_evaluation.md),
[expanded fresh MSC/DTL/DTLX/GeneRax comparison](docs/msc_expanded_comparison.md),
[unknown-branch MSC and initial DL+MSC/DTL+MSC implementation](docs/coalescent_integration_evaluation.md),
[DTLX failure causes and diagnostic evidence](docs/dtlx_failure_causes.md),
[implemented DTLX improvements and fresh evaluation](docs/dtlx_improvements.md),
[optimized implementation and fresh comparison](docs/accuracy_generax_optimized.md),
[expanded condition comparison and improvement priorities](docs/accuracy_generax_expanded.md),
[final held-out ML comparison](docs/accuracy_generax_ml_multistart.md),
[earlier ML comparison](docs/accuracy_generax_ml.md),
[first performance evaluation](docs/performance_first.md),
[implementation status](docs/implementation_status.md),
[numeric models](docs/substitution_models.md), [model](docs/model.md), and
[file formats](docs/file_formats.md).

The optional `aioi_locus_msc` research target scores founded-locus DL/DTL histories
with conditional coalescence. Its continuous backend reports Monte Carlo error;
the finite backend is an exact event-stopped reference. Demography and D/T/L
rates are fixed. Scoring is limited to eight genes, exhaustive inference to
four; these models are not installed production commands. See the
[research example](examples/coalescent/README.md) and
[model scope](docs/coalescent_integration_spec.md).

The original ZIP, extracted bundle and 21-file SHA-256 manifest are unchanged.
MIT project. Publication follows the recorded version and delivery checks.

The active repository root is `/opt/benchmark/user/repos/aioi` with a local `main` branch.
[Development handoff](docs/development_handoff.md) records the recovered chat
checkpoint and migration checks. Bulk results and dependency/tool caches are
local ignored artifacts; sources, protocols, summaries, and evidence are versioned.
