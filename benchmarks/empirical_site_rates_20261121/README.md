# Site-rate models on matched empirical coding sequences

The [design](design.md) fixes 11,772 ordinary gene-tree searches. The 109 families
comprise 100 yeast whole-genome-duplication pillars and nine grass alignments.
Use the whole sealed archive from the real matched-CDS study as the input.
Its SHA-256, cohort counts and figure denominators are specified in the design.
This benchmark uses the same macOS timing monitor and Python environment as the
[simulated comparison](../site_rates_matched_cds_20261121/README.md).

From the repository root:

```sh
python benchmarks/empirical_site_rates_20261121/experiment.py \
  --inputs "$EMPIRICAL_INPUTS" --aioi "$AIOI_BINARY" --generax "$GENERAX_BINARY" --output "$STUDY"
python benchmarks/empirical_site_rates_20261121/analyze.py "$EMPIRICAL_INPUTS" "$STUDY"
```

Rerunning the first command verifies the frozen protocol, every stored result
hash and execution key before resuming. Read progress with SQLite:

```sh
sqlite3 -readonly "$STUDY/fits.sqlite" 'select status,count(*) from fits group by status'
```

The completed summary contains the exact scientific and completion
denominators, paired contrasts, resource measurements, three figures and
the qualification receipt. A method with no transfer event in its model
has structurally zero transfer recall and control-positive rate.
