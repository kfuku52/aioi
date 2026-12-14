# Single-family R4 CPU-budget benchmark

Each fit starts a single process and defaults to one inference thread. The registered
tiers cover both GTR+R4 (768 DNA columns) and LG+R4 (256 protein columns).

| Tier | Species / gene tips in one family | CPU seconds per fit |
|---|---|---:|
| quick | 8 / 32 and 32 / 128 | 15 |
| medium | 64 / 256 and 250 / 1,000 | 120 |
| target | 1,000 / 10,000 | 300 |

The generator (seed 422) mutates characters along a balanced tree at 8% per
branch. The starting tree exchanges two tip labels. Both arms receive the same
files, their SHA-256 hashes, one mapping, undated DTL with fitted rates, and
all-edge root search. The fixture is a synthetic performance workload. Its
mutation and copy-assignment rules do not simulate a fitted GTR, LG or DTL
process. Root support is disabled to isolate search and final verification.
Evaluation and round limits are explicit and generous for the timed arms.

From the repository root, with Python 3.9+ on macOS or Linux:

```sh
python3 benchmarks/cpu_budget_r4/run.py --tier quick --aioi /path/to/aioi --directory /tmp/r4-quick
python3 benchmarks/cpu_budget_r4/run.py --tier medium --aioi /path/to/aioi --directory /tmp/r4-medium
python3 benchmarks/cpu_budget_r4/run.py --tier target --aioi /path/to/aioi --directory /tmp/r4-target
```

Supply a second budget-aware executable with `--baseline /path/to/aioi`.
The quick tier with two arms has at most 120 allocated search CPU seconds,
plus finalization and cooperative overshoot. Use `--leaves 1000 --tier medium`
or `--datatype aa` to narrow a run. `--sequence-only` runs the fixed-root
control on the same alignments. Use `--fixed-work 40000` to compare a
fixed evaluation count, including with an executable predating CPU budgets.
Each execution needs a fresh output directory. `--wall-limit` bounds each
whole process independently (default 600 s).

Each arm writes a measurement.json, full run record, progress log and wall
profile. Compare the verified final joint objective for equal CPU allowances.
For fixed work also compare evaluation count, stop reason, score components
and returned tree hash. Progress checkpoints summarize committed primary-search
objectives observed by the specified CPU time. They can lag uncommitted branch
or parameter trials. The 15, 30, 60 and 120 second checkpoints of a medium
case come from a single fit. The status, exit code and wall timeout distinguish
a verified partial fit, an unscored receipt, or a missing result. Child CPU and
peak RSS come from wait4. Child CPU includes final verification and output.

For a short candidate search against a longer historical fit, supply both
limits explicitly. This example runs the registered 10,000-tip GTR+R4 family.

```sh
python3 benchmarks/cpu_budget_r4/run.py --tier target --datatype dna \
  --aioi /path/to/new/aioi --baseline /path/to/old/aioi \
  --cpu-seconds 15 --baseline-cpu-seconds 120 --directory /tmp/r4-short-long
```

`--cpu-seconds` sets the allowance for both arms unless
`--baseline-cpu-seconds` overrides the reference. The candidate's
`terminal_comparison` reports its final objective minus the baseline's and
whether it met the target within 10⁻⁷. When it did, the two ratios divide the
baseline's whole-process CPU and wall time by the candidate's corresponding
times. Both fits must have a scored output tree and a recorded final
verification. Otherwise the comparison fields are null. The same fields
are available for equal CPU ceilings and fixed work.

`first_topology_move` records the first accepted NNI or SPR update in the
primary search. With `--baseline`, the candidate's `baseline_target` records
the first primary-search snapshot within 10⁻⁷ log units of, or above, the
baseline's verified terminal objective. A baseline stopped at its budget can
supply this target. The snapshot includes its search CPU timestamp, elapsed
wall time at logging, score components and evaluation counts. Periodic
checkpoints can capture a crossing between named updates. A null target
means the baseline supplied no verified score. A finite target with a null
crossing means no recorded primary-search snapshot reached it.

The [within-family threading study](../../docs/validation/thread-scaling-r4-20261122/README.md)
contains the experimental patch and commands for fixed-work, fixed-CPU and
fixed-tree comparisons on these inputs.

For a whole-inference scaling comparison, pass the same release as both
executables and specify each worker count. For example:

```sh
python3 benchmarks/cpu_budget_r4/run.py --tier target --datatype aa \
  --aioi /path/to/aioi --baseline /path/to/aioi --threads 4 --baseline-threads 1 \
  --fixed-work 600000 --wall-limit 1800 --directory /tmp/r4-wall-aa
```

Compare `wall_seconds` at matched tree, scores and evaluation count. Each
measurement records the requested and reported worker counts. Both arms use
`--threads` unless `--baseline-threads` overrides the reference. The
`wall_checkpoints` use elapsed seconds and contain the most recent committed
primary-search state at 15, 30, 60, 90, 120, 180, 300 and 600 seconds. A
verified result supplies subsequent checkpoints from process return onward.
A missing observation or a checkpoint after an unsuccessful return is null.
The candidate's `baseline_target.first_wall_reach` gives its earliest observed
attainment of the reference's verified final objective, including a verified
process return when needed. These elapsed fields also cover fixed-work runs
with no CPU timestamps. CPU time and peak RSS describe the resources consumed.

The [branch-rescoring experiment](../../docs/validation/branch-site-rescore-20261122/README.md)
compares four workers before and after splitting branch rescoring by site
pattern and checks the binary likelihood trace against one worker.

The [R4 parallel efficiency study](../../docs/validation/parallel-r4-efficiency-20261122/README.md)
compares the preceding and revised binaries at one and four workers and
checks scaling to eight. Its cumulative patch applies to the base commit.

The [large-family pruning comparison](../../docs/validation/r4-pruning-kernels-20261122/README.md) includes standard single-worker LG+R4 builds and matched four-worker GTR+R4 and LG+R4 trials.

## Empirical 10,000-species sequence-only control

Kew Tree of Life release 4.0 provides an aligned nuclear coding locus and its gene tree. The registered control uses locus 4471 (D2HGDH), the first numeric locus in that release. Among 16,594 deposited sequences, 11,526 met the coverage, codon and tree-label criteria. A fixed hash order selects 10,000 species. GTR+R4 and LG+R4 use the same specimens, 1,416 nucleotide columns and their 472 translated amino acid columns, and the same induced tree and starting branch lengths. RF measures movement from the published tree. [Kew release](https://sftp.kew.org/pub/treeoflife/releases/4.0/) · [Suite, selection and checksums](kew_4471_suite.json)

The held-out TL17 locus (4691) provides a shorter regression benchmark with 552 nucleotide or 184 amino acid columns and the same 10,000-tip sample size. The next locus in release order, PUR2 (4527), had 628 eligible species. TL17 had 15,344. Selection used deposited order and input eligibility. Its protocol pairs GTR+R4 and LG+R4 at 15 and 120 search CPU seconds. To prepare TL17, add `--locus 4691` to the preparation command below and use a fresh directory for the inputs. [Held-out protocol, source hashes and exclusions](kew_4691_suite.json)

Locus 4757 (LOC_Os05g06330) tests site-pattern selection on a third empirical alignment. It has 585 nucleotide or 195 amino acid columns. The sample includes 10,000 of 17,399 eligible species. Add `--locus 4757` to the preparation command. The manifest records the two preceding ineligible loci, source checksums, site variation, and the preselected comparison arms. [Confirmation suite](kew_4757_suite.json)

Run the following from the repository root with DendroPy 5.1.3. The preparation checks the two deposited files, the selected label map and every generated inference input against the recorded SHA-256. Each directory must be new except the download cache.

```sh
python3 benchmarks/cpu_budget_r4/kew_control.py --source-cache /tmp/kew4-source --directory /tmp/kew4-4471
d=/tmp/kew4-4471/dna
aioi infer --alignment "$d/alignment.fa" --gene-tree "$d/gene.nwk" \
    --species-tree "$d/species.nwk" --mapping "$d/mapping.tsv" --datatype dna \
    --model GTR+R4 --reconciliation none --root-search fixed --root-support off \
    --threads 1 --max-rounds 10000 --max-evaluations 1000000000 \
    --max-cpu-seconds 120 --prefix /tmp/kew4-dna
```

For protein use the `aa` directory, `--datatype aa --model LG+R4`, and a distinct prefix. The standard sequence-only radius is four. The separately registered unlimited-radius comparison supplies `--spr-radius 0` and 300 search CPU seconds. The required species-tree input and identity mapping serve the sequence-only CLI. The 1,000-species reconciliation target remains the synthetic, multicopy gene family described above.

## Asymmetric multicopy topology-recovery control

This panel tests recovery of known splits on an uneven species tree. Each of 1,000 species contributes 4–16 copies to one 10,000-tip gene family. The starting tree displaces three clades of 4, 20 and 41 tips, giving unrooted Robinson–Foulds distance 106 from the generating tree. AliSim simulates 768 DNA or 256 protein columns with four unequal rate-class weights. Each row has a short missing block. The generator constructs the gene tree by replacing each species tip with a prescribed copy subtree. RF tests gene-tree recovery under this sampling scheme. [Registered inputs, models and hashes](asymmetric_suite.json)

Use IQ-TREE 3.1.4 with AliSim and DendroPy 5.1.3. The generator checks the starting RF distance and the ten registered input hashes. For inference, supply the perturbed tree and the model name only. Reserve the generating tree and parameters for evaluation. The 120- and 300-CPU-second fits use this command with the corresponding cap, directory, model and output prefix.

```sh
python3 benchmarks/cpu_budget_r4/asymmetric_control.py --iqtree /path/to/iqtree3 --directory /tmp/r4-asymmetric
d=/tmp/r4-asymmetric/dna
aioi infer --alignment "$d/alignment.fa" --gene-tree "$d/gene.nwk" \
    --species-tree "$d/species.nwk" --mapping "$d/mapping.tsv" --datatype dna \
    --model GTR+R4 --reconciliation DTL --root-search all --root-support off \
    --threads 1 --spr-radius 0 --max-rounds 10000 --max-evaluations 1000000000 \
    --max-cpu-seconds 120 --prefix /tmp/r4-asymmetric-dna-120
```

For the protein panel use the `aa` directory, `--datatype aa --model LG+R4` and a new prefix. Report RF against `truth.nwk` alongside Aioi's sequence and DTL components, the joint objective, realized work and stopping reason.

The independent confirmation uses a second species tree, copy distribution, gene
tree, three clade displacements and two alignments. Its starting unrooted RF
distance is 120. The original and confirmation inputs each passed all ten
SHA-256 checks with IQ-TREE 3.1.4 and DendroPy 5.1.3. To reproduce the
confirmation, add `--suite benchmarks/cpu_budget_r4/asymmetric_confirmation_suite.json`
to the generation command and choose a new output directory. The registered
comparison includes 15- and 120-second search CPU ceilings and a reversed-order
repeat at 15 seconds for each alphabet. The manifest records the seed derivation
and all six arms. [Confirmation suite](asymmetric_confirmation_suite.json)

For multiple starting-tree difficulties on the same simulated family C, prepare its
two alignments once. The start-panel generator checks their registered hashes and
creates self-contained inputs at 0, 1, 6 and 12 displaced clades (unrooted RF 0,
44, 226 and 408). Each directory contains both alphabets, with relative links to
one shared copy of the alignments, truth, species tree and mapping.

```sh
python3 benchmarks/cpu_budget_r4/asymmetric_control.py --iqtree /path/to/iqtree3 \
    --suite benchmarks/cpu_budget_r4/asymmetric_tail_confirmation_suite.json --directory /tmp/r4-family-c
python3 benchmarks/cpu_budget_r4/asymmetric_starts.py --inputs /tmp/r4-family-c --directory /tmp/r4-start-panel
```

For example, run the inference command above with `d=/tmp/r4-start-panel/6/dna`
to start at RF 226. Score and timing comparisons should use the same start and
alignment within each pair.

## Fast fixed-tree model fit

The opt-in probe runs the sequence parameter optimizer used by inference. Use it
to compare the cost of fitting GTR+R4 or LG+R4 on a 10,000-tip tree without
repeating the initial branch sweeps. It accepts a FASTA alignment, rooted binary
gene tree with branch lengths, datatype and maximum number of model evaluations.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BUILD_BENCHMARKS=ON
cmake --build build --config Release --target aioi_r4_model_fit_probe
build/aioi_r4_model_fit_probe /tmp/kew4-4471/dna/alignment.fa /tmp/kew4-4471/dna/gene.nwk dna 12 4
```

The optional worker count defaults to one. Append `classes` after the worker
count to allow compact pattern classes on eligible inputs, including smaller
trees. For example, use `aa 4096 8 classes` for a longer LG+R4 fit.
The JSON reports the number of workers used, whether the fit actually used
pattern classes (`model_fit_pattern_classes_used`), wall time inside the
optimizer and aggregate CPU time. Check this field when comparing kernels.
The inference command selects its own path for each workload.

Use the same alignment, tree
and evaluation cap for each binary. A cap of 12 exercises the start and early
parameter trials. Use 60 for a longer fit. The JSON records input hashes,
evaluation count, completion status, initial and fitted log likelihoods, the
fitted Q matrix, frequencies, exchangeabilities, rates and weights. Compare
these fields before comparing times. The reported CPU and wall seconds cover
the full parameter-fit call, including any per-fit setup. Initial scoring and
the independent final BEAGLE check run outside this interval. Whole-search
timing and topology recovery use the inference benchmarks above.

The [fixed-state IQ-TREE comparison](../../docs/validation/fixed-r4-iqtree-20261123/README.md)
replays ten sequence log likelihoods from 10,000-tip fits, including crossed
GTR models and branch lengths. The panel includes the fitted states and commands.

### Exact changes in quartet accuracy

For three binary trees on the same tips, count exactly how many quartets a candidate corrected, lost, or changed between two incorrect resolutions. Supply a simulated truth tree as the reference to measure accuracy. A deposited empirical tree measures agreement with that tree. The script uses DendroPy and ignores branch lengths and Newick rooting.

```sh
python3 benchmarks/cpu_budget_r4/compare_quartets.py \
  --reference truth.nwk --control control.nwk --candidate candidate.nwk
```

The script collapses pendant subtrees that have identical topology in all three inputs. For each pair of representatives, it groups the other representatives by their difference in distance to that pair. Weighted bit counts then compare all choices of the fourth tip together. Counts are exact integers. Runtime depends on how many distinct groups remain after collapsing shared subtrees.

## Scheduling independent families

`benchmarks/family_batch.py` runs a manifest of independent `aioi infer`
commands in a bounded local pool. Each job supplies a name, a positive
work estimate in any common unit, and its native inference arguments.
Family names must be distinct regardless of case.
The runner assigns unique prefixes and a fixed number of threads per family.
Input paths resolve from the current working directory.

```json
{
  "jobs": [
    {
      "family": "OG42",
      "estimated_cost": 39090024,
      "args": [
        "--alignment", "OG42.fa", "--gene-tree", "OG42.nwk",
        "--species-tree", "species.nwk", "--mapping", "OG42.tsv",
        "--datatype", "dna", "--model", "GTR+R4",
        "--reconciliation", "DTL", "--max-evaluations", "24000"
      ]
    }
  ]
}
```

```sh
python3 benchmarks/family_batch.py --aioi /path/to/aioi \
  --manifest families.json --output /tmp/aioi-families --jobs 4 --threads 1
```

The output directory must be new. The default order starts families with
higher estimated cost first. Use `--order fifo` for manifest order.
The batch record reports total elapsed time and the native exit code of
each family. Each family's directory has its native outputs, stdout,
stderr and a job record. The runner exits 0 if all jobs succeed, 6 if at
least one reaches its inference budget and the others succeed or reach their
budgets, or 1 if any native run fails or a run record cannot be read.
