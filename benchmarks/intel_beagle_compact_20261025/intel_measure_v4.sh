#!/bin/bash
set -euo pipefail
export LC_ALL=C
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > measure-v4.exit' EXIT
test "$(cat build-v4.exit)" = 0
test "$(cat measure-v3.exit)" = 0
/usr/local/package/python/3.12.0/bin/python3 measure.py \
    --baseline "$task_directory/fixed-baseline-v4" \
    --candidate "$task_directory/fixed-candidate-v4-v4" \
    --protocol source-candidate-v4/benchmarks/intel_beagle_compact_20261025/protocol.json \
    --directory "$task_directory/measure-v4"
test ! -e cli-inputs
tar -xzf cli-inputs.tar.gz
/usr/local/package/python/3.12.0/bin/python3 whole_pairs.py \
    --baseline "$task_directory/build-baseline/aioi" \
    --candidate "$task_directory/build-candidate-v4/aioi" \
    --protocol cli_protocol.json --directory "$task_directory/whole-v4"
