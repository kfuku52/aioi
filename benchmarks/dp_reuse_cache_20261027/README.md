# DP recomputation and cache study (2026-10-27)

This study freezes the existing unpublished native working source and compares
complete DTL/DTLX inference, rather than extrapolating from fixed DP work.
It preserves other tasks' edits and the original specification bundle.

The pre-timing registration names seven existing DNA JC performance inputs:
six small generating-regime controls and the synthetic 50-species/100-sequence
input from the size comparison. These are known performance fixtures, not a new
biological accuracy cohort. Every input runs both DTL and DTLX ML, all roots,
SPR5/K24, seed0, one worker, 100 rounds, a nonbinding 10^9 evaluation ceiling,
and a 120-second external whole-command deadline.
`whole_suite.json` preserves their exact identifiers, dimensions, paths and hashes.
All configurations use complete observation; no quality file is passed.

Five configurations use exactly the same input bytes and stopping rules:

| Configuration | Change |
|---|---|
| baseline | Frozen source, root128/inside64 MiB |
| eta | Up to64 scalar scores within one immutable root/eta profile, keyed by exact eta bits; trial charging and deadline polling retained |
| rate | Existing ordered-topology/exact-rate score memo holds4096 entries instead of512; incumbent numerical-provenance rule retained |
| capacity | Same baseline binary, explicit root512/inside256 MiB |
| combined | Both code proposals and larger capacities |

One warmup and three measured cyclic/reversed repetitions precede any independent
five-pair confirmation. Record all planned slots, including failures, partials,
timeouts and missing outputs. Require exact likelihoods, parameters, trees,
search traces, trial counts and stopping reasons. Exclude only argv/build commit,
wall/RSS, explicitly listed solve/cache counters and cache resource limits; keep
these excluded counters separately. No numerical tolerance or stopping rule is
changed. Completion-time ratios require both successful completion and scientific
equality. Report DTL and DTLX separately. The registered benefit gate is3% per
model, with no cell wall regression above5% or peak-RSS median increase above15%.
All speed claims require independent confirmation. Resource expansions may be
useful explicit settings without qualifying as defaults.

All expensive work uses the existing shared serial lock; an unrelated long-lived
single-CPU inference remains running. Results describe this shared M2 Max host.

```sh
python3 benchmarks/dp_reuse_cache_20261027/study.py setup
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dp_reuse_cache_20261027/study.py build --variant baseline --all
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dp_reuse_cache_20261027/pipeline.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dp_reuse_cache_20261027/scale.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dp_reuse_cache_20261027/continue.py
python3 benchmarks/dp_reuse_cache_20261027/readout.py
```

Prototype executables reuse unchanged ordinary CMake objects and libraries;
the changed translation units are compiled with the baseline's flags. Saved
patches and command receipts identify each overlay. The pipeline runs all native
baseline tests, relinks seven affected native test programs with each candidate,
and tests eta memo/budget/deadline boundaries. Any adopted candidate must receive
an ordinary CMake build plus native/reference/sanitizer acceptance and the standing
112-input/20-family/all-five refresh using the actual final executable.

Raw frozen sources, inputs/hashes, engine receipts, failed attempts and output
inventories stay in `benchmarks/results/dp-reuse-cache-20261027/`. Fresh result
directories are mandatory; historical timing is never overwritten or imported.

The independent capacity and rate-score confirmations retain all14 input/model
cells. Baseline-only initial medians below0.25s get35 measured pairs; all others
get7, with a fresh warmup pair. The rate candidate is chosen for confirmation
after the initial screen, while capacity is a prespecified mechanism check.
The original gates and all initial failures remain visible. The separate large
canary keeps200/500 and1000/10000, both models and both capacities, eight slots
with a60-second whole-command deadline and no censored completion-time ratios.

`continue.py` runs the dependent confirmations sequentially and then `post.py`.
If the rate proposal passes both original adoption gates, post stops for the
required ordinary CMake/reference/sanitizer adoption checks. Otherwise it collects
a separate timing-on diagnostic, refreshes the unchanged standing all-five panel
with the actual baseline executable, and audits the raw evidence. `readout.py`
then writes the report and owned documentation sections. Historical runner
startup failures and their repairs are separate receipts, not inference timings.
