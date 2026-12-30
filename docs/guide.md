# aioi user guide

Start with the [Release build and first inference](../README.md#build-and-test).
Run the commands below from the repository root. The
[implementation status](implementation_status.md) lists which parts of the
[v0.3.0 specification](../AIOI_SPEC.md) are available in 0.1.62-dev.

## Build offline and install

The native build requires the system zlib headers and library. The build,
tests and CLI need no Python, Rust or nwkit. CMake normally
fetches the pinned BEAGLE archive and checks its SHA-256 digest. For an offline
build, add `-DAIOI_BEAGLE_SOURCE_DIR=/path/to/pinned/beagle-source` to the
configure command. The [dependency audit](dependency_audit.md) lists the
required revision, CPU components, generated overlays and licenses.
aioi downloads no code at runtime.

After building and testing, install locally and check the available resources.

```sh
cmake --install build --prefix "$PWD/install"
install/bin/aioi resources
```

## Prepare input files

Match copy IDs across the gene tree, FASTA headers and mapping. For example,
`A1` and `A2` are separate tips and FASTA records that both map to species `A`.

| Input | What to provide |
| --- | --- |
| `--species-tree` | One fixed, rooted binary [Newick tree](../examples/species.nwk). |
| `--gene-tree` | A binary [starting tree](../examples/initial_gene.nwk), rooted or unrooted. Use a trifurcating root for an unrooted tree. |
| `--alignment` | [Aligned FASTA](../examples/family.dna.fasta) with one record per gene tip. The first word of each header is the copy ID. |
| `--mapping` | A [tab-separated file](../examples/gene_to_species.tsv) with columns `gene` and `species`. Map each copy once to a species tip. |
| `--species-quality` | Optional [detection data](../examples/species_quality.tsv). Direct detection probabilities take precedence over completeness estimates. |

Without quality data or an explicit default, aioi assumes complete detection.
Partial coverage requires an explicit default. See [file formats](file_formats.md)
for quality fields, ambiguity codes, gaps and codon restrictions.

`build/aioi validate` checks files and model syntax only. Its report has
`analysis_supported=false` even if the check succeeds. The syntax catalog
is broader than the models available to `infer` and `evaluate`. Unsupported
models and options, including JTT, MAP priors and resume, return exit 3.
aioi never substitutes another model.

## Choose a model

### Match the alignment

Use `--datatype dna` with JC, HKY or GTR, `aa` with LG or WAG, and `codon`
with GY94 or MG94 under the standard genetic code. The
[substitution models](substitution_models.md) support Gamma (`+G4`), FreeRate
(`+R4`) and invariant sites (`+I`). Maximum likelihood (ML) fits the applicable
substitution and rate variation parameters. LG and WAG keep their empirical
rate matrices fixed. aioi uses double precision and independently checks the
final sequence likelihood with CPU BEAGLE.

### Choose which events to allow

Choose `--reconciliation DL` for duplication and loss, or `DTL` to allow
transfer as well. `DLX` and `DTLX` add X1, which allows nonoverlapping local
rearrangements of the copy tree. In the X1 panel, genes a and c are sisters
even though species A and B are sisters.
[Download the four histories as a PDF](../assets/readme/four-scenarios-compact.pdf).

![Four histories on the same species tree. A duplication produces a1 and a2 in A. A transfers a copy to C. B loses its copy. In X1, genes a and c are sisters while species A and B are sisters.](../assets/readme/four-scenarios-compact.png)

The same observed trees can have different minimum event counts under each
model. These fixed illustrations assume complete detection and use schematic
ancestral spacing. [Download the comparison PDF](../assets/readme/discordance-dl-dtl-dtlx-compact.pdf)
or see the [figure sources and regeneration instructions](../assets/readme/README.md).

![Species A and B are sisters, while genes a and c are sisters. DL shows one duplication and three losses (four events). DTL shows a transfer from A to C and one loss (two events). DTLX shows one X1 block (one event).](../assets/readme/discordance-dl-dtl-dtlx-compact.png)

Event counts alone cannot rank these models. The [joint likelihood](model.md)
combines sequence evidence with a sum over possible reconciliation histories.
The model describes how sampling, origin, ascertainment and copy labels
affect this sum.

X1 leaves the cause of discordance unspecified. Even when all copies map to
one species, copy-tree shape alone can yield a positive X1 estimate (η).
X1 cannot identify gene conversion or measure incomplete lineage sorting
(ILS). See [X1 diagnostics](#investigate-discordance).

### Decide how to use species branch lengths

The default undated model gives branches constant weight. Two
[experimental alternatives](dated_and_exposure_models.md) use lengths.

- For dated inference, use `--species-units time` with an ultrametric tree
  or a node-age table. A time-unit label and finite stem are optional.
  Rates refer to the original time unit.
- For undated exposure proportional to normalized substitution lengths,
  use `--species-units substitutions --undated-branch-model scaled`.

Neither approach has shown a consistent accuracy gain over the constant
undated baseline. See the [comparison and limitations](dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14).

## Fit a tree or score a supplied tree

[`infer`](../README.md#infer-a-gene-tree) optimizes branch lengths and searches
all root edges by default. Its heuristic topology search uses nearest-neighbor
interchange (NNI) and subtree pruning and regrafting (SPR). It initializes
missing lengths to 0.1 and records how many it filled.

Use `evaluate` to keep the topology, root and branch lengths fixed. Supply
every branch length. Both commands estimate model parameters by default.
In ML mode an optional DTL rates file supplies starting values.

### Evaluate with fixed rates

For fixed DTLX, supply exactly three numeric fields in the DTL JSON file
and set η separately. This example writes `rates.json` and uses `fixed`
as the output prefix.

```sh
printf '%s\n' '{"duplication":0.08,"transfer":0.04,"loss":0.15}' > rates.json
build/aioi evaluate --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment examples/family.dna.fasta \
  --mapping examples/gene_to_species.tsv --datatype dna --model 'GTR+G4' \
  --species-quality examples/species_quality.tsv --reconciliation DTLX \
  --parameter-mode fixed --dtl-parameters rates.json --x-rate fixed:0.1 \
  --prefix fixed
```

See `build/aioi --help` for fixed substitution defaults and overrides.
To estimate rates, omit `--parameter-mode fixed` and `--x-rate fixed:0.1`.
Use `--x-rate fixed:0` to exclude X1 from the primary fit.

### Read and write gzip files

Use a `.gz` filename for any compressed input. You can mix plain and
compressed inputs. Add `--gzip` with `--prefix` to compress all data files
from `infer`, `evaluate` or `reconcile`. For example, using the rates above
and a compressed copy of the alignment, run

```sh
build/aioi evaluate --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment family.dna.fasta.gz \
  --mapping examples/gene_to_species.tsv --datatype dna --model JC \
  --reconciliation DTL --parameter-mode fixed --dtl-parameters rates.json \
  --prefix fit --gzip
build/aioi reconcile --run fit.run.json.gz --prefix history --gzip
```

The history marker `history.completed.json`, locks, stdout and stderr stay
plain. For `--write-model`, `--profile-timing` and `--progress-log`, the
filename alone selects compression. For example, `--progress-log live.jsonl.gz`
works without `--gzip`. Each flushed record is a complete gzip member.
Use a reader that handles concatenated members.

Use a fresh prefix when switching compression. Even with `--force`, aioi
refuses conflicting [output names](file_formats.md#publication-and-safe-retries).

### Adjust the starting values

- For GTR or LG with Gamma or FreeRate, import a
  [GeneGalleon starting model](substitution_models.md#starting-models-from-genegalleon)
  with `--initial-model-file` and export a fitted start with `--write-model`.
- For automatic η, DTLX ML keeps an η = 0 candidate, tries a
  [sequence-based start](file_formats.md#model-and-starting-tree-optimization)
  and profiles η across roots within the shared budget. An optional positive-η
  restart uses the input tree by default. [`--positive-start-tree fitted`](file_formats.md#numerical-search-controls-partial-implementation)
  uses the best tree and lengths so far. Both choices reset D/T/L rates and
  can lead to different local optima.
- For constant undated DTLX ML with `GTR+R4` or `LG+R4`, the experimental
  [`--freerate-scale-step on`](file_formats.md#experimental-freerate-scale-step)
  jointly adjusts the fastest rate, its weight and branch lengths. It is off
  by default. Higher likelihood need not improve tree accuracy.

## Read the results

For the [example run](../README.md#infer-a-gene-tree), start with
`family.run.json`. Check `search.stop_reason` before comparing `scores`.
Current analysis outputs are limited to the gene tree, run record,
diagnostics, quality data and search trace. aioi writes the run record
last. Replacing existing outputs requires `--force`.

Exit 6 signals a search limit. If a feasible fit exists, aioi verifies the
best available fit and returns a partial result. A deadline before the first
score produces a `no-scored-state` receipt and diagnostics without a tree or
scores. See [inference budgets](file_formats.md#inference-budgets) for the
difference between completed rounds and partial scans.

## Interpret roots and events

### Identify the best-supported root

In the default `--root-support conditional` report, find the largest
`root_support.roots[].weight`. Support is conditional on the fitted tree
and parameters. For constant-rate DNA with constant undated DTLX, the
report combines reconciliation with a stationary nonreversible sequence
model, averaging family likelihoods over [three four-base cycles](three_cycle_default_20261120.md).
Use `--root-cycles 1` for the earlier ranking, `--root-evidence reconciliation`
for reconciliation alone or `--root-support off` to skip the report.

- `--mad-rooting` weights roots using gene branch lengths. On supported
  undated trees it uses a safeguarded Newton search by default. See the
  [model and flags](model.md) and [independent benchmark](mad_newton_independent_20261110.md).
- [Directional root profiles](substitution_models.md#directional-root-profiles)
  include DNA circulation, protein NQ.PFAM and a synonymous codon cycle
  with [rate mixtures](rate_mixture_roots_20261121.md). For constant-rate DNA,
  UNREST fits rates separately at each root.

### Check whether the final tree changed

With free rooting, constant-rate DNA and constant undated DTLX,
`--terminal-nni auto` runs up to two final NNI rounds unless MAD rooting
or a memory limit is active. At fixed D/T/L and η it compares midpoint
roots and both alternatives at each internal edge using the A–C–G–T–A
cycle. With branch optimization off, subtrees retain their lengths.

Event calls and traceback use the selected tree. In the run record,
`terminal_nni` gives the likelihood used to select it and `scores` gives
the verified likelihood under the ordinary model. Use `--terminal-nni off`
to keep the ordinary search tree or `--terminal-nni on` to require a
[supported configuration](terminal_nni_default_20261120.md).

### Read event calls and recover a history

For undated DTLX with constant species branch weights, an ordinary run
defaults to `dx`, 256 shared draws, seed 0 and a call threshold of 0.35.
With `--memory-limit`, ask for sampling explicitly, for example with
`--event-support dx` or `--event-support dtx`. Explicit draw, root and seed
options also request sampling, even at the default values. Without a
sampling option, a memory-limited fit records support as unavailable.

- `outputs.observable_event_support.calls` lists
  [supported duplications and local discordances](native_event_support_20261120.md).
  `--event-support dtx` adds directed transfers with observed descendants
  on both sides.
- `outputs.observable_loss_support.calls` lists [loss boundaries](loss_roots_20261120.md).
  With incomplete detection, these can include undetected genes.
- `outputs.observable_event_support.sample_mean_counts` gives averages.
  The [X1 counts](validation/x1-species-20261223.md) distinguish blocks
  within one species, across two and across three or more, including
  overlapping and disjoint boundary sets.

By default, sampling pools roots using fitted reconciliation likelihoods
and the MAD prior if enabled. `--root-evidence joint` adds sequence evidence
to event sampling. Use `--support-roots fixed` for the supplied or returned
root, `--event-support off` to keep only losses or `--support-draws 0` to turn
off both reports. With zero draws omit event and root requests and any
sampling seed unless the X posterior uses that seed. The older
`--loss-support-roots`, `--loss-support-draws` and
`--loss-support-seed` names remain aliases.

### Sample a saved fit

```sh
build/aioi support --run family.run.json --prefix calls \
  --event-support dtx --support-roots mixed --support-seed 7 \
  --support-draws 512 --memory-limit 2GiB --gzip
```

Keep the original files at their recorded paths. The new file
`calls.support.json.gz` records the source checksum, fitted state, root
allocation and denominators. The same JSON goes to stdout. Use a fresh
prefix each time. `support` accepts plain or gzip input independently of
`--gzip`. It checks the original bytes and both likelihoods. No optimization
or topology search runs. Omitted controls inherit the saved event set,
sampling root mode, seed and positive draw count. A fit with zero draws
starts with 256 in this command. Keep the original arguments and reports
together. Replay checks them for consistency before applying overrides,
including for a fit that had sampling disabled. For an `evaluate` fit the
original tree must also reproduce the saved ordering and branch lengths.
When a single search stage records no accepted move or terminal
selection, replay checks the original rooted topology. A branch update
allows lengths to change. A charged derivative alone leaves them fixed.
Keep the ML parameter diagnostics with the run. A search can spend its
whole allowance on branch work before trying any substitution parameters
or reconciliation rates. Replay checks the original settings in that case.
For a 0.1.75-dev budgeted run with `--event-support off`, the source
loss report remains unavailable. Use `support --event-support dtx` to
draw fresh histories for both projections from that fit.
An earlier unbudgeted fit can also report an unavailable event projection
after an explicit request hit a resource limit. Use `--event-support off`
for a loss-only replay. Use trusted runs. The reader verifies the saved
fit and checks completion evidence without repeating the search.
Directional replay checks the saved root evidence against
the original alignment. Keep the per-edge rate reports for UNREST,
especially on earlier runs without the additional fit checksum.
Choose a prefix that also leaves any interrupted fit files separate.
If the writer reports a committed bundle and a cleanup error, inspect
the [published files and lock](file_formats.md#publication-and-safe-retries)
before retrying. A staged name may refer to the same file as the result.

A partial fit requires `--allow-partial`. Check `source.status` before
pooling results. See [DTLX support](dtlx_support.md) for compatibility,
root evidence and the difference between a zero count and missing support.

### Recover one event history

For undated DL, DLX, DTL and DTLX with constant branch weights, add
`--traceback-mode viterbi_derivation` to `infer` or `evaluate` to include
a representative history in `outputs.reconciliation_document`.
Traceback is off by default. To recover a history later, use a saved
feasible run and a new output prefix. This leaves the fitted tree, rates
and species branch units unchanged.

```sh
build/aioi reconcile --run family.run.json --prefix family-history
```

Read `family-history.history.json` for the original fit status and
`representative_counts`. A successful restoration can come from a
budget-limited fit. The `.events.tsv` file lists reconciliation events
on the latent tree in `.latent_tree.nwk`. X moves appear separately in
`transformations[].blocks` in `.reconciliation.json`. Empty boundaries
integrate over unobserved lineages and do not identify individual losses.
These counts describe one independently rescored Viterbi history.
Use the support reports above for uncertainty.

Both forms include `annotations.branch_correspondence` in the reconciliation
document. Join on the stable tree, event and X1 block IDs. One H branch
can have multiple rows. [The table contract](file_formats.md#representative-branch-correspondence)
explains unmatched clades and transfer direction.

Check `.completed.json` for the four file digests. Aioi writes this
marker last. See [recovering interrupted output](file_formats.md#publication-and-safe-retries)
before removing a writer lock. The [10,000-tip tests](validation/history-10k-20261229.md)
used 1,000 species. The resource checks depend on both tree sizes and
the X rate.

## Manage long runs

### Set limits and monitor progress

By default `infer` budgets work using gene tip count and observed round
cost. Set `--max-evaluations` or `--max-rounds` to fix either limit.
`--max-cpu-seconds 60` allows 60 seconds of process CPU time across
initialization and search. `--max-wall-seconds` limits elapsed time.
The first detected limit governs. Work in progress can overrun a deadline,
and final verification, reports and output take additional time.

```sh
build/aioi infer --species-tree examples/species.nwk \
  --gene-tree examples/initial_gene.nwk --alignment examples/family.dna.fasta \
  --mapping examples/gene_to_species.tsv --datatype dna --model JC \
  --reconciliation DTLX --parameter-mode ml --x-rate auto \
  --max-wall-seconds 3600 --progress-log run.progress.jsonl \
  --progress-interval 30 --prefix timed
```

The [progress log](inference_progress.md) records the stage, round,
evaluations, best likelihood, gains and resident memory every 30 seconds.
During long evaluations check the age of the last safe snapshot.

### Recover an interrupted search

During ordinary `infer` with `--prefix` and constant undated DTLX,
SIGINT or SIGTERM requests a stop at a safe search boundary. Leave time for
independent final scoring and output. For a feasible, verified incumbent,
look for `timed.interrupted.run.json` and `timed.interrupted.gene_tree.nwk`
(with `.gz` if requested). The process exits 130 or 143 on successful
interruption handling. Recovery uses the prefix `timed.interrupted` and
never replaces an existing fit. Keep that prefix free of ordinary results,
logs and recovery files. Choose a fresh prefix for a retry.

With automatic η, a signal can stop the initial search while η is fixed
at zero. In this case `x1_diagnostics.eta_estimated` is false. A fitted
estimate of zero can also occur, so check this flag before interpreting η.

```sh
build/aioi support --run timed.interrupted.run.json --allow-partial \
  --prefix partial-calls --event-support dtx --support-roots fixed
```

For more search, use the interrupted Newick as `--gene-tree` in a new
`infer` with the other inputs, explicit model choices and a fresh prefix.
The new search starts from those lengths and topology. Reapply any desired
parameter controls. Budgets, queues, fitted parameters and random state
do not carry across runs. The progress log contains observations only.
`resume` remains unsupported. See [recovery limits](dtlx_support.md#interruption-and-retries).

### Reserve time for estimating η

In the one-hour example, DTLX ML aims to end the η = 0 search after 97.5%
of the wall allowance, 3,510 seconds from the start of analysis. That leaves
roughly 90 seconds to profile η and continue joint search. This default
requires an explicit wall limit, automatic η (`auto` or `auto-copy`), root
η profiling, no conversion search and at least 200 search evaluations left
after guide work.

Use `--dtlx-boundary-wall-fraction F` with `0 < F < 1` to change the fraction
or `off` to remove the local deadline. The switch waits for a safe stop.
All stages share the original limits, so profiling may run out of time.
An earlier switch can lower likelihood or tree accuracy. Check
[`dtlx_boundary_wall`](file_formats.md#experimental-dtlx-boundary-handoff),
`search.stop_reason` and the exit code. See the
[one-hour comparison](validation/refine-linux-20261225.md),
[fraction tests](validation/dtlx-boundary-share-adoption-20261225.md) and
[default checks](validation/default-boundary-20261225.md).

On eligible large GTR+R4 or LG+R4 runs, aioi can refine duplication,
transfer, loss and η on the same tree after accepting a positive η.
This needs positive transfer, eight workers, at least 30 seconds and
200 evaluations left. It uses up to 19 evaluations, including a fresh
check before accepting a gain. No new flag is needed. Runs without a
wall limit are unchanged.

Look for `dtlx_handoff_rates` in progress and `search_budget.stages`.
The `dtlx-handoff-rates` trace entry records the retained score. Check
`dtlx_boundary_wall.rate_refinement.accepted` to see whether the update passed.
See the [exact conditions and output fields](file_formats.md#experimental-dtlx-boundary-handoff).

### Control memory and measure runtime

- For `infer` and `evaluate`, [`--memory-limit 64GiB`](memory_budget.md)
  sets a process memory budget for cache sizing and site-pattern streaming.
  The [input estimate](file_formats.md#input-and-validation-contract) counts
  decoded bytes across plain and gzip files, including optional inputs.
  Check `decoded input` in the memory plan on stderr. Compression reduces
  storage requirements while the RAM budget still covers the full text.
- The default is one worker. `infer --threads 4` can parallelize final
  reconciliation verification and rate diagnostics for constant-rate
  undated DTL fits with at least 1,000 sequences. A memory limit makes
  this step serial. Search parallelism depends on the
  [model and family size](file_formats.md#numerical-search-controls-partial-implementation).
  Check requested and effective worker counts in the run record.
- `--profile-timing JSON_PATH` writes a separate timing and counter report
  for `infer` or `evaluate`. Inclusive times overlap. Exclusive times partition
  the measured interval. See [profiling and scaling](dtlx_timing_scaling.md)
  for overhead and the fixed-work `aioi_timing_benchmark`.

## Investigate discordance

### Check what drives an X1 estimate

DLX and DTLX fit η on labelled copies with `--x-rate auto` or its alias
`auto-copy`. The default `--x-penalty 0` gives ML. A positive
`--x-penalty LAMBDA` adds a linear penalty on η and needs calibration.
It does not guarantee more accurate trees.

These experimental post-fit reports for constant undated DLX and DTLX can
miss true X events. They leave the primary fit unchanged.

| Question | Option |
| --- | --- |
| Do clades within a species and mixed-species clades favor different η values? | [`--x-scope-profile on`](validation/x1-scope-profile-20261223.md) compares shared and separate estimates. `nni` adds a local topology comparison. |
| How many X blocks are expected across roots? | [`--x-root-mixture on`](file_formats.md#root-averaged-x-count) averages over roots and η. |
| Could duplication tree shape explain a single-species result? | [`--x-root-mixture beta`](file_formats.md#continuous-split-profile) profiles the split distribution. |
| What are the counts, intervals and individual calls for this family? | [`--x-posterior PRIOR.json`](file_formats.md#family-level-x-posterior) uses a supplied prior. |

The [within-species X1 experiment](validation/within-selection-20261229.md)
tests whether to require fewer DTL events before retaining within-species
X1. The test lost true events even with mixed assignments protected.
It is available only in a benchmark build.

### Test for DNA conversion

For constant undated DNA DTLX, `--conversion-profile both` compares
[terminal](validation/terminal-conversion-20261223.md) and
[ancestral](validation/ancestral-conversion-20261223.md) copying on the fitted
tree. Check coverage and the whole-copy alternative before interpreting a tract.

To let conversion affect tree choice, run [`--conversion-search both`](file_formats.md#conversion-aware-rooted-nni)
with fixed parameters, root and branch lengths. Rooted NNI compares trees
under a mixture of histories with zero or one tract. The run records the
[selection objective](validation/conversion-search-20261223.md) in
`conversion_search.selection_joint`.
[Recurrent conversion](validation/recurrent-conversion-20261223.md) allows
multiple disjoint tracts. The [search controls](validation/recurrent-search-20261223.md)
cover branch fitting, NNI, SPR and masked recipients. The
[extensions](validation/conversion-extensions-20261223.md) test local rearrangements,
rate refitting and ancestral copying after duplicate loss. Conversion options
are off by default.

### Assess local coalescent evidence

Two experimental options for DNA JC DTLX use local multispecies coalescent
(MSC) calculations. Both default to off.

- [`--local-msc diagnostic` or `select`](local_msc_guidance.md) reports
  quartet diagnostics or guides candidate selection while retaining the
  global DTLX objective. The exponential prior on unknown coalescent lengths
  uses `--local-msc-mean 1` by default, with `--local-msc-windows 16`.
  Across 136 paired inputs, selection left Robinson–Foulds distance unchanged
  in 134 cases and increased it in two capped searches.
- For automatic η, [`--msc-eta proposal` or `regularized`](msc_eta_assistance.md)
  uses a residual to seed η or add a quadratic penalty controlled by
  `--msc-eta-strength`. The residual approximates one edge and cannot
  estimate an ILS rate. Across 264 inputs, regularization changed mean
  absolute error for known η from 0.252718 to 0.252994. Tree effects varied,
  errors at zero or high η could worsen and neither study showed a speed gain.

## Compare methods and check performance

See [benchmark data availability](data_provenance.md).

Start with the [five-method comparison](five_method_comparison.md) of GeneRax
DL/DTL and aioi DL/DTL/DTLX. The [SHIROKANE six-model study](../benchmarks/shirokane_six_20261206/README.md)
reports eight-core runtime, memory, event counts and simulated-tree accuracy.
For CPU limits see the [small and large R4 runs](../benchmarks/cpu_budget_r4/README.md).

To measure local performance, configure with `-DAIOI_BUILD_BENCHMARKS=ON`
and rebuild. Run `build/aioi_benchmark new-output-directory` for separate
sequence, DTL and DTLX timings on 50 species and 100 sequences.

The [`aioi_locus_msc` research example](../examples/coalescent/README.md)
scores founded-locus DL/DTL histories with conditional coalescence and fixed
demography and rates. The continuous backend reports Monte Carlo error.
The finite backend gives an exact event-stopped reference. The
[research model](coalescent_integration_spec.md) supports scoring up to eight
genes and exhaustive inference up to four. It is a development target only.

### Find supporting studies

| Topic | Evidence |
| --- | --- |
| DTLX and ILS | [X1, ILS and DTL+ILS](dtlx_evaluation.md), [failure analysis](dtlx_failure_causes.md), [tested improvements](dtlx_improvements.md) |
| MSC comparisons | [Four and eight species](msc_search_evaluation.md), [expanded comparison with GeneRax](msc_expanded_comparison.md), [unknown branches and DL/DTL with MSC](coalescent_integration_evaluation.md) |
| GeneRax accuracy | [Optimized search](accuracy_generax_optimized.md), [expanded conditions](accuracy_generax_expanded.md), [early ML results](accuracy_generax_ml.md), [held-out multistart ML](accuracy_generax_ml_multistart.md) |
| Simulated and yeast families | [120 simulations, 200 yeast families and T/X diagnostics](benchmark_evidence_publication_20261029.md), measured with 0.1.24-dev |
| Search and validation | [First timings](performance_first.md), [candidate selection and numerical checks](candidate_selection_performance_20261026.md), [accuracy review](accuracy_12_20261025/report.md), [runtime review](performance_12_20261025/report.md) |
| Memory and caching | [RAM review](ram_20261025/report.md), [large-family workspaces](native_workspace_performance_20261023.md), [compact tip partials](native_tip_compaction_20261111.md), [cache maintenance](efficiency_three_20261028.md), [verification](efficiency_publication_20261029.md) |
