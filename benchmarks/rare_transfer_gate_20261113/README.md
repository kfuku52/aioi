# Rare-transfer model selection

The prototype compares ordinary searches from the same initial tree in each
family. It compares DTL with DL and DTLX with DLX. The result is the entire
selected fit, including its root, topology, fitted rates and reconciliation.
Both component runs must complete. The workflow assigns no posterior
probability or direction confidence to the joint likelihood improvement.

Each workflow spends at most 90 seconds and 250,000 likelihood evaluations
on each of two serial fits. Baselines receive the full allowance. All
execution budgets, cohorts and selection criteria are in [design.json](design.json).

From the repository root, use the benchmark Python environment with NumPy,
SciPy, Biopython, Matplotlib and the existing DTLX generator dependencies:

```sh
python benchmarks/rare_transfer_gate_20261113/run.py development WORK/development \
  --aioi AIOI --generax GENERAX
python benchmarks/rare_transfer_gate_20261113/run.py confirmation WORK/confirmation \
  --aioi AIOI --generax GENERAX --lock WORK/development/threshold-lock.json
python benchmarks/rare_transfer_gate_20261113/run.py plant WORK/plant \
  --aioi AIOI --generax GENERAX --lock WORK/development/threshold-lock.json
python benchmarks/rare_transfer_gate_20261113/audit.py WORK
python benchmarks/rare_transfer_gate_20261113/plot.py WORK FIGURES
```

The runner checks the registered binary hashes. The independent simulations use
new seeds and input hashes. The plant panel uses the five previously registered
HGT-positive blocks and 134 vertical controls. Only simulation families provide
complete transfer and duplication truth. The workflow lives in the benchmark
scripts and requires no change to the aioi CLI.
