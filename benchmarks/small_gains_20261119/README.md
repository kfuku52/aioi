# Exact speedups in combination

The [registered design](design.md) defines the three changes, factorial workloads, paired timing and confirmation cohort. The [report](../../docs/small_gains_20261119.md) records the decision and links the measured evidence.

Commit `9bf8399` contains the measured source before the 0.1.35-dev version bump. Use that snapshot to reproduce comparisons against the archived 0.1.34-dev trace and history fields.

Use the original Apple arm64 release from commit `11040f3` as `BASE` (CMake build directory). Set `NEW` to the freshly built release executable, `OLD_STANDING` to the verified previous 560-run standing directory, `GR` to GeneRax 2.1.3, `PY` to the same benchmark Python environment, and `WORK` and `OUT` to new directories. The standing input references must resolve. The independent panel uses the November 18 study's archived input hashes, predictions and simulator dependencies. The factorial builder needs the original release archive, library and main object. Exact arm patches start from the recorded baseline. The final confirmation uses the regular CMake executable.

```sh
D=benchmarks/small_gains_20261119
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p "$WORK" "$OUT"
"$PY" "$D/variants.py" "$BASE" "$WORK"
for mode in factorial controls
do
    "$PY" "$D/measure.py" --baseline "$BASE/aioi" --binary "$NEW" \
        --standing "$OLD_STANDING" --work "$WORK" "$mode" || exit 1
done
"$PY" "$D/readout.py" "$WORK" "$OUT" --phase development
"$PY" "$D/independent.py" --work "$WORK" --baseline "$BASE/aioi" --binary "$NEW"
"$PY" "$D/protein_guard.py" --work "$WORK" --baseline "$BASE/aioi" --binary "$NEW"
"$PY" benchmarks/generax/fair_compare.py --aioi "$NEW" --generax "$GR" \
    --cache "$WORK/standing-cache" --directory "$WORK/standing" \
    --timing-epoch small-gains-20261119 --no-import
"$PY" "$D/measure.py" --work "$WORK" --baseline "$BASE/aioi" --binary "$NEW" \
    --standing "$OLD_STANDING" parity
"$PY" "$D/guards.py" --work "$WORK" --baseline "$BASE/aioi" --binary "$NEW" \
    --standing "$OLD_STANDING"
"$PY" "$D/readout.py" "$WORK" "$OUT"
"$PY" "$D/audit_study.py" "$WORK" "$OLD_STANDING" "$OUT"
```

The audit also reads four CTest logs under `WORK`. Save the complete release/reference and sanitizer suite outputs as `reference.log` and `san-tests.log`, and the two focused CTest outputs as `retest.log` and `san-retest.log` (inside reuse, reconciliation reuse and analysis contract). Use independent output directories for each invocation. Timed CLI processes are serial. Only the supplemental standing traceback parity stage uses parallel families. Process peak RSS includes allocator and runtime overhead.
