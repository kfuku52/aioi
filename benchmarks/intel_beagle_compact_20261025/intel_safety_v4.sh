#!/bin/bash
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > safety-v4.exit' EXIT
test "$(cat build-v4.exit)" = 0
# ASan reserves a large virtual shadow; the scheduler's physical-memory
# request remains4GiB. Preserve the limit record rather than disabling ASan.
ulimit -a > safety-v4-limits-before.txt
ulimit -S -v unlimited
ulimit -a > safety-v4-limits-after.txt
export ASAN_OPTIONS=detect_leaks=1:halt_on_error=1
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
cmake -S source-candidate-v4 -B sanitize-candidate-v4 -G Ninja \
    -DCMAKE_BUILD_TYPE=Debug '-DCMAKE_CXX_FLAGS_DEBUG=-O1 -g' \
    -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=OFF \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON \
    -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
    -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
    > safety-v4-configure.log 2>&1
cmake --build sanitize-candidate-v4 --parallel 2 > safety-v4-build.log 2>&1
ctest --test-dir sanitize-candidate-v4 --output-on-failure --parallel 2 \
    -R 'compact|sequence_|aa_correctness|model_correctness|beagle_kernel|beagle_state|edge_exact|shared_root' \
    > safety-v4-ctest.log 2>&1
cmake -S source-candidate-v4 -B scalar-candidate-v4 -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=OFF \
    -DAIOI_ENABLE_CPU_SIMD=OFF -DAIOI_ENABLE_COMPACT_TIPS=OFF \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
    -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
    > scalar-v4-configure.log 2>&1
cmake --build scalar-candidate-v4 --parallel 2 > scalar-v4-build.log 2>&1
ctest --test-dir scalar-candidate-v4 --output-on-failure --parallel 2 \
    > scalar-v4-ctest.log 2>&1
objdump -d -C build-candidate-v4/lib/libhmsbeagle-cpu.so.41.0.0 > avx-v4-disassembly.txt
