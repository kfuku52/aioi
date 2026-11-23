# Empirical ILS: paired ape quartets

[Design](design.md) · [Results](../../docs/empirical_ils_20261119.md) · [Data and complete histories](../../docs/validation/empirical-ils-20261119/). All instructions below run from the repository root. Python 3.11+, Biopython, openpyxl, xlrd, requests, matplotlib and scipy; one release aioi binary. No model or native code changes. The small archived data are ready to use without contacting the source APIs.

* The Hormozdiari et al. [supplementary workbook](https://www.ebi.ac.uk/biostudies/files/S-EPMC3746892/1310914110_sd01.xlsx) uses cell colors for the PCR-validation register. Parse **both** the legend and SNP-supported sheets. Distinguish two insertion patterns from two separately counted events. Treat reported bounds conservatively as coordinates inside the adjacent segment; discard at least 100 bp around the insertion. UCSC hg18 multiz44way: query the UCSC API for hg18 MAF offsets, range-read the corresponding chromosome from [the alignment server](https://hgdownload.soe.ucsc.edu/gbdb/hg18/multiz44way/maf/), check blocks against index coordinates and retain only complete, unambiguous columns from consistent single-species mappings. The resulting quartet rows are nucleotide alignments with all gap/missing columns removed, not individual genes or new patient/participant sequences.
* [Suh et al., Table S1](https://doi.org/10.1371/journal.pbio.1002224.s007) supplies a second, independent sampling frame of 2,118 bird insertion patterns (48 species, unknown entries preserved). [Source S1 Data](https://doi.org/10.1371/journal.pbio.1002224.s001) supplies only the original query species sequence per record: it is not a 48-way alignment suitable for the same masked-flank test. The two histograms must not be combined. The [Cloutier et al. study](https://doi.org/10.5061/dryad.fj02s0j) is another candidate; its Dryad manifest was readable but file downloads required authentication/returned 403 here. No runs were attributed to either avian study.
* To rebuild the collections, place the verified source workbook under `$CACHE/xlsx.file` and Suh Table S1 under `$CACHE/s007`. The upstream URLs, digests and executable fingerprints are in `execution.json`. Index and range reads must be available from UCSC. The data are cached in a single SQLite file. Prepare in a fresh checkout/output location; evaluation refuses to overwrite raw histories.

```sh
B=benchmarks/empirical_ils_20261119
python "$B/collect.py" "$CACHE"
python "$B/ape_search.py" /absolute/path/to/aioi
python "$B/external.py" /absolute/path/to/generax
python "$B/report.py"
```

In `registry.zip`, `apes.json` contains the study register and QC, `quartets.json` contains anonymized-at-inference nucleotide data and the separate labels for scoring, and `birds.json` contains published marker/coordinate records. Strip the labels for inference as the provided runner does. Complete native S/H/G documents and GeneRax XML are in separate compressed files. The comparison measures how a representative reconciliation explains observed quartets. It does not estimate the probability that ILS rather than hybridization occurred.

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
