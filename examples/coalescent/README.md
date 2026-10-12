# Research example

Four genes in three species; two genes map to A. This is a short artificial
alignment for exercising the native CLI, not a validated biological dataset.
Species edges are fixed time units; the supplied population-size scale converts
elapsed time into coalescent units. Use a fresh result prefix.

```sh
build-research/aioi_locus_msc infer examples/coalescent/species.nwk \
  DLMSC_MC 0.25 0 0.2 0.5 8192 7 \
  examples/coalescent/mapping.tsv examples/coalescent/alignment.fasta \
  results/example-dl at-least-one
build-research/aioi_locus_msc infer examples/coalescent/species.nwk \
  DTLMSC_MC 0.25 0.2 0.2 0.5 8192 7 \
  examples/coalescent/mapping.tsv examples/coalescent/alignment.fasta \
  results/example-dtl at-least-one
```

Create `results/` first. See the [model and validation report](../../docs/coalescent_integration_evaluation.md)
for build commands, Monte Carlo error and scope.
