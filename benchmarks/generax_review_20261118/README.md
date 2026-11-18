# GeneRax comparison and four development trials

The [registered design](design.md) and [report](../../docs/generax_review_trials_20261118.md) describe the gates, definitions, paired results and limitations. Native prototypes are built in a scratch directory from release commit `11040f3`. The study uses the existing macOS GeneRax benchmark environment, including AsymmeTree, SciPy, Biopython, NumPy and Matplotlib. The peer-scoring step additionally uses IQ-TREE 2.4.0. Inference programs run with one worker. Source hashes for the measured inference executables and the compact evidence are in the [audit](../../docs/validation/generax-review-trials-20261118/audit.json).

## Reproduction

Use the study snapshot at commit `be4be8a` for the commands below. Its native source matches the measured baseline at `11040f3`, and its trial builders instrument that source before the seed-reuse change.

From the repository root set `BASE` to the original release CMake build with its adjacent verified historical `five-standing` and cache, `SAN` to its ASan/UBSan build, `GR` and `IQ` to the GeneRax and IQ-TREE binaries, `PY` to the benchmark Python, `WORK` to an empty scratch directory, and `OUT` to a new evidence directory. The historical input/cache paths in the standing protocol must resolve and match the recorded hashes. The trial builders use the Apple release archive and its matching main object. Set the existing benchmark Python import paths for AsymmeTree and the environment's single-thread BLAS settings.

```sh
D=benchmarks/generax_review_20261118
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p "$WORK" "$OUT"
c++ -std=c++20 -O3 -DNDEBUG -Iinclude "$D/profile_score.cpp" \
  "$BASE/libaioi_core.a" "$BASE/lib/libhmsbeagle.1.dylib" \
  "-Wl,-rpath,$BASE/lib" -o "$WORK/profile_score"
"$PY" "$D/cohort.py" --aioi "$BASE/aioi" --generax "$GR" --work "$WORK/cohort"
"$PY" "$D/transfer_profile.py" --aioi "$BASE/aioi" --server "$WORK/profile_score" \
  --work "$WORK/transfer" --inputs "$WORK/archive"
"$PY" "$D/roots.py" --aioi "$BASE/aioi" --generax "$GR" --iq "$IQ" \
  --server "$WORK/profile_score" --standing "$BASE/../five-standing" \
  --archive "$WORK/archive" --work "$WORK/roots"
"$PY" "$D/search_trace.py" "$BASE" "$WORK"
"$PY" "$D/build_trials.py" "$BASE" "$WORK"
"$PY" "$D/speed.py" "$BASE" "$WORK" probe
"$PY" "$D/stall_identity.py" "$BASE" "$WORK"
"$PY" "$D/speed.py" "$BASE" "$WORK" guards
"$PY" "$D/speed.py" "$BASE" "$WORK" parity
"$PY" "$D/speed.py" "$BASE" "$WORK" timing
"$PY" "$D/specific_checks.py" "$BASE" "$SAN" "$WORK"
"$PY" benchmarks/generax/fair_compare.py --aioi "$BASE/aioi" --generax "$GR" \
  --cache "$WORK/standing-cache" --directory "$WORK/standing" \
  --timing-epoch review-20261118 --no-import
"$PY" "$D/cohort.py" --aioi "$BASE/aioi" --generax "$GR" --work "$WORK/cohort-replay"
"$PY" "$D/replay_audit.py" "$WORK" "$OUT"
"$PY" "$D/readout.py" "$WORK" "$OUT"
"$PY" "$D/audit.py" "$BASE" "$WORK" "$OUT"
```

Keep the timing phase serial and free of other benchmark workloads. The published secondary timing series overlapped another diagnostic and is retained separately as `timing-overlapping-load.jsonl.gz`. The primary series is the isolated run. Parallel family execution is used only for accuracy, separate trace validation, and the independent replay. The 480-family repeat archives the returned trees, histories and strict event signatures, verifies the first run's labels and scientific metrics, and keeps the original timing.

Each compressed JSONL row stores one family, dataset or paired repeat. Read the compact files with Python's `gzip.open(..., "rt")`. The accuracy boxplots use family bootstrap distributions; the resource plots use measured families. Raw statistics include every observation.
