# Root evidence on real coding sequences

[Paired +R4 design](design.md) · [Constant-rate DNA sensitivity design](constant-design.md)

Use the same scientific Python environment as matched_cds_20261121 and the macOS resource monitor in generax/fair_compare.py. The directories below are relative to this repository. The input bundle includes 109 matched coding families and 204 additional native-only alignments. Keep the original IDs, frame restrictions and HGT reference definitions when reproducing the results.

A new input preparation can be made with the local real-yeast-20261027-v1 study directory and the MAFFT binary recorded in the input seal. Sealing and inference write fresh results, so run in an empty output directory in a separate checkout for a new experiment. Summarization can be repeated with the archived results.

```sh
python benchmarks/real_matched_cds_20261121/seal.py "$YEAST_STUDY" "$MAFFT"
python benchmarks/real_matched_cds_20261121/verify.py --yeast-archive "$YEAST_STUDY"
python benchmarks/real_matched_cds_20261121/run.py "$AIOI_BINARY"
python benchmarks/real_matched_cds_20261121/analyze.py
python benchmarks/real_matched_cds_20261121/constant.py "$AIOI_BINARY"
python benchmarks/real_matched_cds_20261121/cli_check.py "$AIOI_BINARY"
python benchmarks/real_matched_cds_20261121/grass_fixed.py "$AIOI_BINARY"
python benchmarks/real_matched_cds_20261121/check_events.py "$AIOI_BINARY"
python benchmarks/real_matched_cds_20261121/report.py
```

The designs fix scientific settings. The input seal, execution receipt, compressed family records and verification are in [the validation directory](../../docs/validation/real-matched-cds-20261121/). The core inference implementation is shared with the simulated matched-CDS comparison.

`cli_check.py "$AIOI_BINARY"` runs the [alternating-ML deployment check](cli-design.md) on eight prospectively selected coding families using all three input views. The [grass fixed-tree sensitivity](grass-fixed-design.md) was added after observing the round limit on both coding-compatible positives. The separate event verification replays completed estimates, checks the native conditioning and sequence-evidence fields, and compares all T2 calls with the timed measurements.

The original timed export used `ev.get('root_conditioning')` for the optional `event_root_method` column, which produced null. The current exporter reads the native `ev['conditioning']` field. This one expression is the sole change from the runner SHA in the original timing receipt. The independent event-check receipt verifies actual native conditioning and all timed calls on the same fitted states.

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
