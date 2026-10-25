#!/bin/bash
set -euo pipefail
export LC_ALL=C
task_directory="$HOME/benchmark_work/aioi-intel-native-leaf-20261025"
cd "$task_directory"
test "$(cat candidate-v1-complete.exit)" = 0
/usr/local/package/python/3.12.0/bin/python3 measure.py \
    --baseline "$task_directory/fixed-baseline-v1" \
    --candidate "$task_directory/fixed-candidate-v1-v1" \
    --protocol protocol.json --directory "$task_directory/measure-v1"
/usr/local/package/python/3.12.0/bin/python3 whole_pairs.py \
    --baseline "$task_directory/build-baseline/aioi" \
    --candidate "$task_directory/build-candidate-v1/aioi" \
    --protocol cli_protocol.json --directory "$task_directory/whole-v1"
printf '0\n' > measure-v1-complete.exit
