# Single-family R4 CPU-budget benchmark

Each fit starts a single process and uses one inference thread. The registered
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

The [within-family threading study](../../docs/validation/thread-scaling-r4-20261122/README.md)
contains the experimental patch and commands for fixed-work, fixed-CPU and
fixed-tree comparisons on these inputs.

The [branch-rescoring experiment](../../docs/validation/branch-site-rescore-20261122/README.md)
compares four workers before and after splitting branch rescoring by site
pattern and checks the binary likelihood trace against one worker.

The [R4 parallel efficiency study](../../docs/validation/parallel-r4-efficiency-20261122/README.md)
compares the preceding and revised binaries at one and four workers and
checks scaling to eight. Its cumulative patch applies to the base commit.

The [large-family pruning comparison](../../docs/validation/r4-pruning-kernels-20261122/README.md) includes standard single-worker LG+R4 builds and matched four-worker GTR+R4 and LG+R4 trials.

## Empirical 10,000-species sequence-only control

Kew Tree of Life release 4.0 provides an aligned nuclear coding locus and its gene tree. The registered control uses locus 4471 (D2HGDH), the first numeric locus in that release. Among 16,594 deposited sequences, 11,526 met the coverage, codon and tree-label criteria. A fixed hash order selects 10,000 species. GTR+R4 and LG+R4 use the same specimens, 1,416 nucleotide columns and their 472 translated amino acid columns, and the same induced tree and starting branch lengths. RF measures movement from the published tree. [Kew release](https://sftp.kew.org/pub/treeoflife/releases/4.0/) · [Suite, selection and checksums](kew_4471_suite.json)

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
