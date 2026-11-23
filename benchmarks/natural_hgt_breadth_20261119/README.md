# Natural HGT across lineages

This is a sequence-linked extension of the [189-family comparison](../../docs/distant_hgt_20261119.md). [Collection and outcome report](../../docs/natural_hgt_breadth_20261119.md) · [selection and scoring rules](design.md) · [artifacts](../../docs/validation/natural-hgt-breadth-20261119/).

`inputs.zip` contains six runnable families: four case studies and two fungal survey families for separate sensitivity analysis. Each has five common inference files. Its manifest is for the scorer: never provide the manifest, original accessions or labels to an inference program. `collection.zip` adds the raw study peptides and sequence provenance, all yeast screen decisions, the linked archaeal locus with its flanks and organellar nucleotide intervals. The tunicate records are archived as a domain-resolution hold. Counts for these categories cannot be added to give a number of transfers.

Rebuild into a **new** output directory with Python ≥3.11, Biopython and openpyxl. The checked-in inputs need no download or alignment to run. Source providers can update FASTA descriptions even for identical protein sequences, so verification fails if the bytes change. `[source-cache]` can be reused after its inventory passes.

```bash
B=benchmarks/natural_hgt_breadth_20261119
D=docs/validation/natural-hgt-breadth-20261119
python "$B/fetch_sources.py" "$CACHE"
python "$B/build.py" "$CACHE" "$FRESH_OUTPUT" "$MAFFT" "$IQTREE"
python "$B/verify.py" "$D" docs/validation/distant-hgt-20261119/evaluation-set.zip
```

For normal searches use the benchmark Python environment described in [the base protocol](../distant_hgt_20261119/README.md), with one BLAS/OpenMP thread. Set `A` and `G` to the **absolute** release-executable paths; `S` is an existing local scratch directory. Use a new results path to prevent overwriting.

```bash
python benchmarks/distant_hgt_20261119/evaluate.py --cohort new --inputs "$D/inputs.zip" \
  --scratch "$S" --aioi "$A" --generax "$G" --out "$FRESH_OUTPUT/results.jsonl.gz"
```

To independently rescore all six methods and regenerate the figure:

```bash
python "$B/report.py" "$D"
```

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
