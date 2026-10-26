# Candidate selection regression and performance

`driver.cpp` compares complete ordered prefixes and their ordered union with the full stable-sort transcript. `correctness` checks ties, signed zero, infinities, empty/full/oversized prefixes, rescue, exploration, and numerical NaN rejection. The benchmark mode times fixed-work score selection plus union/checksum, excluding score generation. Arguments are `correctness` or `baseline|candidate N K LOOPS SEED MODE`; recorded score modes are 0 (ties, signed zero and infinities) and 3 (dense scores), with seed 912731.

`measure_kernel.py --binary DRIVER --directory NEW_DIRECTORY` recalibrates the same historical kernel matrix using baseline-only calibration and retains every attempt/checksum.

`verify_input_equivalence.py` checks all 114 registered inputs and 570 input-role byte/hash comparisons against the published collector, preserving complete ordered rows, inference contracts, and saved inventories without normalization. Run it before timing.

`cli_pairs.py` compares all three native models on the inherited 100-site input with maximum gene count, breaking ties by lexical ID before timing. It requires equal scientific run records, tree bytes, and full search transcripts, excluding version/timing metadata. `audit.py` independently checks complete five-method execution-key/output inventories, RF, model contracts, native budgets/schemas, sequence likelihoods, final-state replay, and original bundle checksums. These scripts are development tools, not native runtime dependencies.

The recorded baseline binary uses the published predecessor plus the same CPU-factory and strict-best sequence-parameter retention repairs as the candidate. Its source is a matched corrected control. [common_repairs.patch](common_repairs.patch) changes only `cmake/Beagle.cmake`, `src/search/parameters.cpp`, and `tests/unit/parameter_bounds_tests.cpp` from Git base `4d037f7f52777900b8e9d5dc4838647b144e23b8`; control version metadata stays at the published predecessor. The [control record](../../docs/validation/candidate-selection-20261026/control-repairs.json) identifies the base, patch SHA-256, and all before/after file hashes. An unmodified predecessor binary measures a different comparison.

Run from the repository root with the development Python dependencies described in the [common protocol](../generax/README.md). The commands first archive the exact base, apply the repair patch without fuzz or backups, and build a fresh native Release control with testing/reference checks disabled. Candidate, dependency, and tool paths below come from the measurement receipts; change them when reproducing elsewhere. Retain all five methods and unsuccessful slots.

```sh
PYTHON=/opt/benchmark/python/bin/python3
AIOI=/opt/benchmark/user/repos/aioi/benchmarks/results/candidate-selection-release-v19-20261026/release/install/bin/aioi
GENERAX=/opt/benchmark/user/repos/aioi/.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax
ASSETS=/opt/benchmark/user/repos/aioi
CMAKE=/opt/benchmark/user/repos/aioi/.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
BEAGLE=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412
BASE_COMMIT=4d037f7f52777900b8e9d5dc4838647b144e23b8
RUN=$(mktemp -d "${TMPDIR:-/tmp}/aioi-candidate-selection.XXXXXX")
export RUN
SERIAL=benchmarks/performance_round2_20261023/run_serial.py
BENCH=benchmarks/candidate_selection_20261026
CONTROL="$RUN/control-source"

mkdir "$CONTROL"
git archive --format=tar "$BASE_COMMIT" | tar -xf - -C "$CONTROL"
patch -d "$CONTROL" -t -N -p1 -F0 -V none -i "$PWD/$BENCH/common_repairs.patch"
"$PYTHON" "$SERIAL" "$CMAKE" -S "$CONTROL" -B "$RUN/control-build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$PYTHON" "$SERIAL" "$CMAKE" --build "$RUN/control-build" --target aioi --parallel 4
BASELINE="$RUN/control-build/aioi"

"$PYTHON" "$SERIAL" c++ -std=c++20 -O3 -DNDEBUG -I include "$BENCH/driver.cpp" -o "$RUN/selection-driver"
"$PYTHON" "$SERIAL" "$RUN/selection-driver" correctness
"$PYTHON" "$SERIAL" "$PYTHON" "$BENCH/verify_input_equivalence.py" --source "$PWD" --control "$CONTROL" --assets "$ASSETS" --output "$RUN/input-equivalence.json"
"$PYTHON" "$SERIAL" "$PYTHON" "$BENCH/cli_pairs.py" --baseline "$BASELINE" --aioi "$AIOI" --directory "$RUN/cli-pairs"
"$PYTHON" "$SERIAL" "$PYTHON" benchmarks/generax/fair_compare.py --suite "$BENCH/five_suite.json" --aioi "$AIOI" --generax "$GENERAX" --directory "$RUN/five" --cache "$RUN/five-cache" --no-import
"$PYTHON" "$SERIAL" "$PYTHON" "$BENCH/audit.py" --directory "$RUN/five" --source "$PWD" --output "$RUN/five-audit.json"
"$PYTHON" "$SERIAL" "$PYTHON" benchmarks/generax/fair_compare.py --suite "$BENCH/five_aa_suite.json" --aioi "$AIOI" --generax "$GENERAX" --directory "$RUN/five-aa" --cache "$RUN/five-aa-cache" --no-import
"$PYTHON" "$SERIAL" "$PYTHON" "$BENCH/audit.py" --directory "$RUN/five-aa" --source "$PWD" --output "$RUN/five-aa-audit.json"
```

Recorded historical kernel loop counts and results are in `docs/validation/candidate-selection-20261026/kernel.json`. To replay that fixed-work matrix after compilation:

```sh
"$PYTHON" "$SERIAL" "$PYTHON" - "$RUN" <<'PY'
import json, pathlib, statistics, subprocess, sys
work = pathlib.Path(sys.argv[1])
saved = json.loads(pathlib.Path('docs/validation/candidate-selection-20261026/kernel.json').read_text())
driver = work / 'selection-driver'
results = []
for cell in saved['results']:
    w = cell['workload']
    def run(variant):
        args = [str(driver), variant, str(w['N']), str(w['K']), str(cell['loops']),
                str(saved['seed']), str(w['score_mode'])]
        return json.loads(subprocess.check_output(args, text=True))
    for variant in ['baseline', 'candidate']:
        run(variant)
    pairs = []
    for repeat in range(saved['repetitions']):
        order = ['baseline', 'candidate'] if repeat % 2 == 0 else ['candidate', 'baseline']
        pair = {variant: run(variant) for variant in order}
        assert pair['baseline']['checksum'] == pair['candidate']['checksum']
        pairs.append(pair)
    ratios = [pair['candidate']['seconds'] / pair['baseline']['seconds'] for pair in pairs]
    results.append(dict(workload=w, loops=cell['loops'], pairs=pairs,
                        ratios=ratios, median_ratio=statistics.median(ratios)))
(work / 'kernel-rerun.json').write_text(json.dumps(results, indent=2) + '\n')
PY
```

This replay preserves the recorded calibrated work counts; it does not recalibrate or reproduce historical machine conditions automatically. Historical baseline-only calibration used `max(1, min(100000, int(0.2 / max(1e-6, baseline_seconds)) + 1))` loops. Choose fixed loops from the baseline before comparing variants. Each driver process performs an untimed local warmup; the harness adds one warmup pair and seven alternating measured pairs.

Historical isolated selection timings are not whole-inference improvements. The common 60-second wall ceiling does not match consumed work; one-repeat five-method panels do not establish a general speed ranking. See the [performance report](../../docs/candidate_selection_performance_20261026.md) for actual results, all statuses, denominators, and scope.
