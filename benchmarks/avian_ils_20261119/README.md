# Avian marker replication

[Results and figure](../../docs/avian_ils_20261119.md) · [Prospective design](design.md) · [Source fingerprints](sources.json) · [Post-hoc sequence diagnostic](sequence-diagnostic.md)

Use Python 3.11+, Biopython, scipy, matplotlib and requests. The packaged registry contains the actual 111 quartet alignments, their taxon aliases and scoring labels, projected reference trees' source files, and the eligibility ledger for all 2,118 rows. Generation starts from the Suh Table S1 data in the earlier registry (`registry.zip`). Cached UCSC chains, blocks and SQLite extracts are outside the checkout under ~/.cache/aioi/bird-ils-20261119. To rebuild from fresh source use a separate output checkout to preserve the archived execution.

From the repository root, run the following commands. The first is optional when using the distributed registry. GeneRax needs its runtime libraries available in the process environment.

```sh
B=benchmarks/avian_ils_20261119
python "$B/bird_flanks.py"
python "$B/run.py" /absolute/path/to/aioi /absolute/path/to/generax
python "$B/score.py"
python "$B/sequence_only.py" /absolute/path/to/iqtree3
```

The native and external arms reuse the ape comparison's command builders and event reader. The old row keys HG_BCO and BCG_HO denote the two possible discordant splits in the quartet adapter. Actual bird species are given in each alignment's aliases and assemblies. The internal background class denotes a marker-concordant avian locus. The tree builder receives anonymized tip names; markers enter only family selection, scoring and the explicit fixed diagnostic.

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
