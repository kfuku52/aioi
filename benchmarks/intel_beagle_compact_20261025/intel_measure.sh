#!/bin/bash
set -euo pipefail
export LC_ALL=C
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > measure-v3.exit' EXIT
test "$(cat build-v3.exit)" = 0
/usr/local/package/python/3.12.0/bin/python3 measure.py \
    --baseline "$task_directory/fixed-baseline" \
    --candidate "$task_directory/fixed-candidate-v3" \
    --protocol source-candidate-v3/benchmarks/intel_beagle_compact_20261025/protocol.json \
    --directory "$task_directory/measure-v3"
