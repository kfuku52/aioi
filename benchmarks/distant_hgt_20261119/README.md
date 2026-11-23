# Distant natural HGT panel

Use the frozen dataset with ordinary, full gene-tree search. [Study design](design.md) · [Inputs and evidence](../../docs/validation/distant-hgt-20261119/) · [Evaluation](../../docs/distant_hgt_20261119.md)

The complete 189-family panel is evaluation-set.zip (`evaluation-set.zip`). Each family's five inference files are verified byte-for-byte against its original inventory. Use `--cohort all --inputs /path/to/evaluation-set.zip` with the evaluation command to run the combined panel directly.

`inputs.zip` contains one directory per new family with its alignment, anonymized gene IDs, gene-to-species map, rooted species tree and common initial gene tree. The archive manifest maps scored recipient genes back to their published identifiers, lists admissible donor species and identifies the evidence cohort. The same archive records all 24 whitefly and 42 Orobanchaceae source groups screened and the ordered control-group screen. Calling methods receive only inference inputs.

Run the following in the repository's benchmark Python environment. `D` holds the frozen inputs and source inventory, `S` is a fresh local scratch directory, and `A` and `G` are paths to the aioi and GeneRax executables. Run each command with one BLAS/OpenMP thread. Each evaluation launches four family workers. Output files are created exclusively.

```sh
python benchmarks/distant_hgt_20261119/evaluate.py --cohort original --inputs "$D/inputs.zip" --scratch "$S" --aioi "$A" --generax "$G" --out "$D/original.jsonl.gz"
python benchmarks/distant_hgt_20261119/evaluate.py --cohort new --inputs "$D/inputs.zip" --scratch "$S" --aioi "$A" --generax "$G" --out "$D/new.jsonl.gz"
python benchmarks/distant_hgt_20261119/catalog.py "$D"
python benchmarks/distant_hgt_20261119/report.py "$D"
```

To reconstruct the inputs, download the files listed in `sources.json` to the scratch directory with the exact names in the inventory. Extract the authors' MSA RAR beneath `$S/msa` using libarchive. Run `controls.py "$S"` to retrieve and cross-check versioned OrthoDB proteins against the BUSCO release. Place the locked `sources.json` in the output directory before running `prepare.py "$S" "$D" /path/to/mafft /path/to/iqtree2`. Preparation requires Biopython, openpyxl, rdata and requests. The independent plant backbone uses the serialised R phylogeny distributed by V.PhyloMaker2. The evaluation additionally uses the reference libraries of the existing aioi real-data benchmarks. GeneRax and IQ-TREE are native executables. The original five positives and 134 historical controls come from the unchanged natural-HGT archives already in the repository.

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
