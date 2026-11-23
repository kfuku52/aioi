# One CDS per family

The inputs are the 120 codon FASTA alignments in
`docs/validation/rate-mixture-roots-20261121/inputs.jsonl.gz`. The study uses
the two binaries identified in the manifest and their previously verified
standing-suite engine inventories. Use the preceding study’s Python environment
and macOS process resource collector. In an independent checkout, recreate the
study at the same relative output path in an empty directory.

```sh
study=benchmarks/matched_cds_20261121
out=docs/validation/matched-cds-20261121
python "$study/run.py" "$SETUP_AIOI" "$PROFILE_AIOI" "$SETUP_PROTOCOL" "$PROFILE_PROTOCOL" "$out"
python "$study/verify_inputs.py"
python "$study/analyze.py" "$out"
python "$study/write_report.py"
```

The manifest pins input and runner digests, binaries and libraries. Its plan maps
each family, representation and starting-tree condition to an execution key.
The compressed results contain each distinct setup and both root profiles,
event calls and resource costs. The receipt hashes both manifest and results.
The source study and profile engine identifiers are given in the
[design](design.md) and the [manifest](../../docs/validation/matched-cds-20261121/manifest.json).

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
