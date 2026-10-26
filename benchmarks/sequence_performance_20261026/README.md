# Sequence likelihood regression fixtures

The six-cell input/controls are registered in `cli/suite.json`. Run `cli/run.py`
against independently compiled control/candidate binaries with identical version
metadata and dependencies, using a new output directory under the repository's
shared execution lock. It retains warmups, all planned rows, failures, timeouts,
complete scientific output/work equality and process wall/CPU/RSS receipts.

```sh
mkdir -p benchmarks/results/performance-adoption-20261022 benchmarks/results/performance-round2-20261023
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/sequence_performance_20261026/cli/run.py --baseline CONTROL --candidate AIOI --directory NEW_PILOT --epoch pilot
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/sequence_performance_20261026/cli/run.py --baseline CONTROL --candidate AIOI --directory NEW_CONFIRMATION --epoch confirmation --pilot-directory NEW_PILOT
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/generax/fair_compare.py --suite benchmarks/sequence_performance_20261026/five_suite.json --aioi AIOI --directory NEW_FIVE --cache NEW_CACHE --no-import
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/sequence_performance_20261026/verify_five.py --panel NEW_FIVE --output NEW_AUDIT.json
```

Prepare the standing input sources using [the common protocol](../generax/README.md)
before the five-method run; the six-cell inputs are bundled here.
The five-method suite retains all112 inputs/20 families and all methods. Equal
wall ceilings do not match consumed time, CPU or evaluation counts. Its one
repeat supports regression reporting, not a comparative speed superiority claim.
Bulk outputs and builds remain ignored; summaries, protocols and audit receipts
are committed. Development Python/oracles remain outside native build/runtime.
