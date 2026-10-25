#!/bin/bash
# SGE-safe scalar control, no ASan shadow mapping. Submit two slots,4G each.
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > scalar-v4.exit' EXIT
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
