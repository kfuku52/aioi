# Recipient-mean cache experiment (2026-10-27)

This independent experiment attaches lazy recipient means to the immutable
numeric inside owner in the optimized undated evaluator. It changes neither
the eta optimizer, candidate-tree validation nor cache lookup containers; those
belong to the concurrent "aioi DTLXの高速化は可能？" study. Frozen source copies
and separate build/result directories avoid editing that study's candidates.

All builds, tests and timing use the existing shared locks:

```sh
python3 benchmarks/recipient_means_cache_20261027/setup.py
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/recipient_means_cache_20261027/build.py baseline
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/recipient_means_cache_20261027/run.py --profile --directory NEW_BASELINE_PROFILE
python3 benchmarks/recipient_means_cache_20261027/prepare_candidate.py
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/recipient_means_cache_20261027/build.py candidate
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/recipient_means_cache_20261027/run.py --directory NEW_PAIRED_SERIES
```

Ten metadata-selected cells cover 8--1000 species, 16--1000 genes, balanced and
comb trees, roots/NNI/SPR, positive-transfer DTL, a DTLX control, a zero-transfer
DL control, and a deliberately small inside-cache budget. Each process uses one
thread; one warmup pair precedes seven alternating measured pairs. Calibrate
pass counts from the baseline alone to target 0.4 seconds, preserve the initial
profile, and freeze `workloads.json` before comparing candidates. No eta search
is timed here. Save all failures, partials, timeouts, missing and unrun slots.

The prototype preserves the original scalar/paired summation order. Means are
computed from normalized values, never by rescaling a different residual pass.
Reserve the complete possible sidecar in cache accounting before retaining an
entry, including vector/control-block overhead. Numeric owners are private to
their rate generation; raw B and channel-applied F remain distinct. Public
Inside fields, the independent dense verifier and model equations stay intact.

Require exact scores. Report join/work-count differences caused by the larger
entry charge rather than calling them identical work. The primary DTL panel
requires a paired-median wall-ratio geometric mean <=0.97, no primary cell above
1.05, and confirmation in an independent series. Whole-command comparisons,
RSS, existing native/reference tests and the unchanged standing five-method
regression remain separate evidence. No biological accuracy cohort is added.

The host has an unrelated long-running single-CPU inference. Preserve it, keep
paired order alternating, and do not describe this as an idle-host experiment.
