#!/bin/bash
# Build/test on a separate allocated Intel node; timing stays on node-2f398.
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > build-v4.exit' EXIT
hostname > build-v4.hostname
lscpu > build-v4.lscpu
"$CXX" --version > build-v4.compiler
sha256sum -c transport-v4.sha256 > build-v4.transport-check
test ! -e source-candidate-v4
mkdir source-candidate-v4
tar -xzf candidate-source-v4.tar.gz -C source-candidate-v4
cmake -S source-candidate-v4 -B build-candidate-v4 -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
    -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
    > candidate-v4-configure.log 2>&1
cmake --build build-candidate-v4 --parallel 2 > candidate-v4-build.log 2>&1
ctest --test-dir build-candidate-v4 --output-on-failure --parallel 2 \
    > candidate-v4-ctest.log 2>&1
for variant in baseline candidate-v4; do
    source=source-candidate-v4
    if [ "$variant" = baseline ]; then source=source-baseline; fi
    "$CXX" -std=c++20 -O3 -DNDEBUG \
        source-candidate-v4/benchmarks/intel_beagle_compact_20261025/fixed_work.cpp \
        -I"$source/include" "build-$variant/libaioi_core.a" \
        -L"build-$variant/lib" -lhmsbeagle -ldl -pthread \
        -Wl,-rpath,"$task_directory/build-$variant/lib" \
        -Wl,-rpath,/usr/local/package/gcc/13.2.0/lib64 -o "fixed-$variant-v4" \
        > "$variant-v4-fixed-build.log" 2>&1
done
sha256sum fixed-baseline-v4 fixed-candidate-v4-v4 build-candidate-v4/aioi \
    build-baseline/lib/*so* build-candidate-v4/lib/*so* > build-v4-binaries.sha256
