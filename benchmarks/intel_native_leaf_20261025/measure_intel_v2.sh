#!/bin/bash
set -euo pipefail
export LC_ALL=C
task_directory="$HOME/benchmark_work/aioi-intel-native-leaf-20261025"
cd "$task_directory"
test "$(cat candidate-v2-complete.exit)" = 0
/usr/local/package/python/3.12.0/bin/python3 measure.py \
    --baseline "$task_directory/fixed-repair-v1-v2" \
    --candidate "$task_directory/fixed-candidate-v2-v2" \
    --protocol source-candidate-v2/benchmarks/intel_native_leaf_20261025/protocol.json \
    --directory "$task_directory/measure-v2"
/usr/local/package/python/3.12.0/bin/python3 whole_pairs.py \
    --baseline "$task_directory/build-repair-v1/aioi" \
    --candidate "$task_directory/build-candidate-v2/aioi" \
    --protocol cli_protocol.json --directory "$task_directory/whole-v2"
printf '0\n' > measure-v2-complete.exit
