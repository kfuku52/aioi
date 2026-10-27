# AA basis and zero-transfer setup publication

This panel validates two increments over the fixed public parent recorded in
`base.json`: reuse of the fixed LG/WAG eigensystems and omission of recipient
means annihilated by exactly zero transfer. The existing public workspace,
transition, gradient, event-history and file-format behavior remains common.

Run the existing delivery entrypoint first, then `publication.py`, under
`benchmarks/performance_round2_20261023/run_serial.py`. Use a new output directory
for every attempt and explicit development Python/import paths, CMake, pinned
BEAGLE source and GeneRax executable:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 \
  benchmarks/large_aa_full_20261023/delivery.py release "$OUT/release" \
  --beagle "$BEAGLE" --version 0.1.24-dev \
  --cmake "$CMAKE" --ctest "$CTEST" --parallel 4
python3 benchmarks/performance_round2_20261023/run_serial.py python3 \
  benchmarks/interaction_fixes_20261027/publication.py \
  --output "$OUT" --base "$BASE" --beagle "$BEAGLE" \
  --generax "$GENERAX" --cmake "$CMAKE"
python3 benchmarks/performance_round2_20261023/run_serial.py python3 \
  benchmarks/interaction_fixes_20261027/installed_native.py \
  --binary "$OUT/release/install/bin/aioi" \
  --output "$OUT/installed-empty-path" --version 0.1.24-dev
```

The wrapper runs the established scalar/install contract and macOS O1
ASan/UBSan checks (leak detection unavailable on this host). It constructs a
matched control from the parent's two changed translation units, using the
candidate's headers, flags, metadata and shared libraries. A link map verifies
that the candidate's copies of those units were not linked into the control.
Native source/schema hashes are frozen across validation.
The installed check exercises version/resources and DNA/AA evaluate/infer with
empty `PATH` and no development Python or library-path overrides.

`micro.py` registers 12 cells: seven substitution models, two cold first calls,
and zero-transfer context construction for 4/64/1000 species. Each has one
warmup and seven AB/BA measured pairs, with no outlier removal. Ten additional
model/context cells compare full double-bit transcripts (20 untimed processes).
Report inner wall time, process wall/CPU and RSS separately; short-run CPU
values rounded to zero do not produce ratios.

Two complete CLI series reuse the unchanged six-cell
`sequence_performance_20261026/cli/suite.json` and its gates. The confirmation
uses 21 rather than seven pairs only when the registered pilot-baseline timing
rule selects a short cell. Scientific JSON, trees, traces, other outputs and
work counts must agree exactly; only command arguments, wall time and RSS are
excluded. This is a small timing fixture, not a new accuracy cohort.

The final actual binary refreshes the standing five-method comparison with a
fresh cache and `--no-import`: GeneRax DL/DTL and aioi DL/DTL/DTLX, 112 inputs,
20 families, 560 slots. Every status and denominator is retained. Each command
has a 60-second wall ceiling, one worker and one repeat; aioi has a total
500000-evaluation ceiling. Equal ceilings do not imply equal consumed time or
evaluation counts. The existing independent verifier audits every execution
key/inventory, all RF values and the native schema/independent JC/final DTL
checks. The original downloaded bundle is compared against its manifest and
the fixed parent.

See [the versioned readout](../../docs/interaction_optimization_20261027.md).
Raw builds, bit transcripts and process outputs stay in the ignored results
directories; compact protocols, attempts, summaries and validation logs are
preserved in `docs/validation/interaction-publication-20261027/`. The earlier
0.1.23 candidate was superseded by a concurrent public 0.1.23 publication;
its incomplete receipt and complete performance rows remain separate.
