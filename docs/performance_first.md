# First CPU performance evaluation — 2026-10-11

The first DNA/undated implementation is measured and its numerical checks pass.
This is a computational baseline, not completion of the full specification or
an accuracy/GeneRax comparison. The measured workload is **50 species, 100
sequences, 1000 DNA sites and 188 unique state-mask patterns**.

Host: Apple M2 Max, 64 GiB RAM,
Darwin 27.0.0, arm64. AppleClang 21.0.0 Release build.
BEAGLE 4.1.0 PRE-RELEASE generic CPU double, **1 effective thread**. No concurrent
Codex build/test/benchmark ran during the final timing; background OS load was
not controlled. No CPU pinning or confidence interval is claimed.

## Full-recomputation timings

| Component | Median per evaluation (ms) | Observed sample range (ms) |
|---|---:|---:|
| Sequence only | 0.702 | 0.647–0.738 |
| Undated DTL only | 3.267 | 3.112–3.406 |
| Undated DTLX only (eta=0.1) | 10.430 | 10.317–11.036 |
| Joint sequence + DTLX | 11.340 | 10.966–11.964 |

Each component has 3 warmups, then 11 samples averaging 5 calls each. Setup is
excluded from these timings; CPU sequence setup was 4.167 ms and DTL
setup 0.684 ms (single observations). No subtree cache, incremental
CLV update, species-recipient aggregation or sparse solve is used.
Whole-process peak RSS was **15.09 MiB**, including
reference pruning and all phases; it is not phase-specific.

DTL/DTLX is the dominant measured component on this workload. X1 used
491 raw bilinear operations for 99 observed internal nodes.
These values identify a baseline cost; they do not predict production-scale speed.

## End-to-end rooted NNI search

The same input completed its limited stopping rule in **84.62 s**,
with 7,389 full joint evaluations, 8 accepted NNI moves,
181 coarse branch updates, 9 rounds and
**16.11 MiB** peak RSS. This is one measured run.
Initial joint log likelihood was -49320.775963; final was
-48165.240994, an improvement of 1155.534969. Trace scores are monotone.
The final sequence and summed reconciliation scores were
-47967.484653 and -197.756341.
Ascertainment correction is already included in reconciliation and is not added twice.

Stopping rule: no improving tested rooted NNI at current branches. Root,
substitution/DTL/eta parameters remain fixed; branches use coarse coordinate
trials, including positive reopening of collapsed NNI edges. This is not global
optimization, full branch convergence, SPR/root search or ML parameter estimation.
The run status is success for that limited stopping rule, while its file contract
is explicitly baseline-partial: no representative latent reconciliation, checkpoint
or full-run completed marker is produced.

## Workload and correctness

Seed 20261011 produces a balanced 50-species tree with two gene copies per species.
JC+G4 evolves 200 site draws on a planted copy tree, each repeated five times;
identical columns collapse to 188 patterns. Eight NNI perturbations produce
the starting tree. This fixture fixes the observed copy set and assigns rho=0.65–0.95;
it is **not** a sample from the DTL observation process and cannot establish
biological recovery accuracy.

Fixed parameters: d=0.08, t=0.04, l=0.15 (undated propensities), eta=0.1,
Gamma shape=1, uniform origin including root ancestor branch, at-least-one
ascertainment. Latent trees and hidden histories are summed by inside equations.
Native sequence/reference log difference on the full workload was
**5.82e-11**, below 1e-7.
The reported extinction diagnostic is the last fixed-point update magnitude
(9.38e-15), rather than a freshly recomputed
residual of the returned iterate. Linear solves have explicit residual checks.

Release and ASan/UBSan tests pass 7/7; 13,904 native model/search checks include
small-tree all-latent-H agreement through six leaves and independent sequence
pruning. Minimum run-schema checks, input hashes, output-tree re-evaluation,
trace monotonicity and relocated native execution also pass. See
[implementation status](implementation_status.md) for precise scope and limits.

## Reproduction and evidence

Build with AIOI_BUILD_BENCHMARKS=ON, then run:

```sh
build/aioi_benchmark new-directory
build/aioi infer --species-tree new-directory/species.nwk \
  --gene-tree new-directory/initial_gene.nwk --alignment new-directory/alignment.fasta \
  --mapping new-directory/mapping.tsv --species-quality new-directory/quality.tsv \
  --datatype dna --model JC+G4 --parameter-mode fixed \
  --dtl-parameters new-directory/dtl.json --x-rate fixed:0.1 --root-search fixed \
  --threads 1 --seed 0 --max-evaluations 20000 --max-rounds 30 --prefix new-directory/search
```

[Microbenchmark raw samples](../benchmarks/results/first-50x100-final/microbenchmark.json),
[search run](../benchmarks/results/first-50x100-final/search.run.json),
[search trace](../benchmarks/results/first-50x100-final/search.search.jsonl),
[final gene tree](../benchmarks/results/first-50x100-final/search.gene_tree.nwk),
[environment/binary/source hashes](../benchmarks/results/first-50x100-final/provenance.json).
The preliminary directories are historical measurements; the linked final result
uses the audited CPU subset with resource-benchmark provenance code excluded.

Unmeasured: AA/codon, dated, cache-on/off comparison, parallel speedup, other
platforms and 200/500, 500/2000, 1000/10000 scales. GeneRax was not run, so no
relative speed claim is made. Next performance work should target species-matrix
solves/recipient aggregation and repeated reconciliation/branch evaluation,
validated against this full-recomputation baseline.


Historical scope: this report records the earlier coarse-NNI/fixed-root source
and binary hashes. The current implementation has continuous coordinates and
SPR/root search and must be measured separately. The follow-up report is
[accuracy_generax_first.md](accuracy_generax_first.md); old timing results are
retained unchanged, not presented as timings of the new search.
