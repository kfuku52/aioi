# Reproduce the directional root comparison

Use the repository's reference-test Python environment (NumPy, SciPy,
matplotlib, jsonschema, msprime and AsymmeTree 2.3.2) and the macOS process
resource collector. The native executable itself has no Python dependency.
`BASE` is the 899eff0 executable, `NEW` is the tested Release executable,
`WORK` is an empty local directory and `OUT` is the intended evidence directory.

```sh
study=benchmarks/rate_mixture_roots_20261121
python "$study/panel.py" "$BASE" "$WORK"
python "$study/compare.py" "$NEW" "$WORK"
python "$study/report.py" "$WORK/root-comparison.jsonl.gz" --dest "$OUT"
python reference/verify_mixture_roots.py "$NEW"
```

The input archive contains all truth labels and observed alignments. The fit
archive records the shared ML parameters, estimated trees and process costs.
The comparison archive contains each arm's selected root, called directed
events, process wall/CPU/peak RSS and run status. Each setup or scoring process
has a 180-second wall limit. Temporary native files are local to that process.
The separate five-method suite uses its own 60-second limit and the actual new
executable. Run `kernel.py ORIGINAL_SERIES NEW INPUTS OUTPUT` to repeat the
warmed matrix-power timing comparison using the initial implementation and
the optimized binary. The binary digests are recorded in the saved result. See the [frozen design](design.md) for the eligibility criterion
for terminal NNI.
