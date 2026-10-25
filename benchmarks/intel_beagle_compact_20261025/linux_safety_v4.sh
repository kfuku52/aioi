#!/bin/bash
# Auxiliary x86_64 Linux correctness only; not an Intel performance result.
set -euo pipefail
export LC_ALL=C
export CC=/usr/bin/gcc
export CXX=/usr/bin/g++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > linux-safety-v4.exit' EXIT
cmake="$task_directory/tools/cmake-3.31.8-linux-x86_64/bin/cmake"
ctest="$task_directory/tools/cmake-3.31.8-linux-x86_64/bin/ctest"
hostname > linux-safety-v4.hostname
lscpu > linux-safety-v4.lscpu
"$CXX" --version > linux-safety-v4.compiler
sha256sum candidate-source-v4.tar.gz beagle-source.tar.gz > linux-safety-v4.sources.sha256
mkdir source-candidate-v4 source-beagle
tar -xzf candidate-source-v4.tar.gz -C source-candidate-v4
tar -xzf beagle-source.tar.gz -C source-beagle
export ASAN_OPTIONS=detect_leaks=1:halt_on_error=1
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
"$cmake" -S source-candidate-v4 -B sanitize-candidate-v4 \
    -DCMAKE_BUILD_TYPE=Debug '-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g' \
    -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=OFF \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON \
    -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
    > linux-safety-v4-configure.log 2>&1
"$cmake" --build sanitize-candidate-v4 --parallel 2 > linux-safety-v4-build.log 2>&1
"$ctest" --test-dir sanitize-candidate-v4 --output-on-failure --parallel 1 \
    -R 'compact|sequence_|aa_correctness|model_correctness|beagle_kernel|beagle_state|edge_exact|shared_root' \
    > linux-safety-v4-ctest.log 2>&1
