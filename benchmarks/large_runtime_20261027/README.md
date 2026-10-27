# Whole-command size comparison, 2026-10-27

Compare GeneRax DL/DTL and aioi DL/DTL/DTLX on the same registered synthetic
inputs: 50 species/100 genes, 200/500 and 1000/10000. All have 100 aligned JC DNA
sites, balanced species/gene layouts, complete observation, identical generated
initial trees and branch lengths, seed0 inference and one CPU worker. The three
sequence-generation seeds are fixed before inference. This is a size-stress
study, not a biological accuracy cohort; starting trees equal the simulation trees.

The final protocol uses a common60-second whole-command deadline, SPR5/K24,
100 aioi rounds and a deliberately nonbinding1e9 native trial ceiling. GeneRax
has its own convergence rules and no matching evaluation counter. The 50/100
input has three fresh repetitions; the two larger inputs have one each. Keep
all25 planned slots and every partial/failed/timeout/missing row. Derive a
completion-time ratio only when both compared methods finish successfully.

The corrected run completed16/25 slots and timed out9/25. At50/100 all methods
finished every repetition; GeneRax DTL/aioi DTL/DTLX wall medians were
1.563/2.342/8.204 seconds. The three requested DTL/DTLX methods all exceeded
60 seconds at both larger sizes. No completion-time ratio is inferred there.

`setup.py` compiles the repository's native deterministic generator, records
source/binary/library hashes and creates immutable input manifests. The pilot
export used quoted safe labels, rejected by GeneRax. Its native large runs also
returned partials at500000 evaluations. Preserve that entire pilot as diagnostic
evidence. `amend.py` makes a separate common safe-label copy, proves the parsed
trees are identical, and registers the higher native ceiling before rerunning
all five methods. No pilot timing is imported into the corrected comparison.
The actual executable is the validated installed binary from the preceding
DTLX speed study, SHA-256 `7fa4ae40e81bb7f391bc3659d5f246b92c4536c39993e0777788fdb8efe8d199`.

Run builds, inference and audits through the existing shared serial lock:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/large_runtime_20261027/setup.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/large_runtime_20261027/amend.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/large_runtime_20261027/preflight.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/generax/fair_compare.py --suite benchmarks/large_runtime_20261027/typical_suite.json --aioi ACTUAL_AIOI --directory NEW_TYPICAL --cache NEW_CACHE --no-import
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/generax/fair_compare.py --suite benchmarks/large_runtime_20261027/scale_suite.json --aioi ACTUAL_AIOI --directory NEW_SCALE --cache NEW_CACHE --no-import
```

Use the development Python and `.bench-deps/dtlx-python:.bench-deps/python` when
running `verify.py`. It checks the exact registered matrix, every execution key,
output inventory and resource receipt, independent RF, native schema/JC/final
reconciliation and the aggregate. Partials remain partials. Raw data and every
historical attempt stay under `benchmarks/results/large-runtime-20261027/`.
After both audits, `readout.py` writes the compact receipts in
`docs/validation/large-runtime-20261027/`; the narrative is
`docs/large_runtime_comparison_20261027.md`.
