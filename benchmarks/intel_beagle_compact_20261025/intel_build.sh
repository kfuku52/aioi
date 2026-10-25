#!/bin/bash
# Submit through SGE with two build slots, cpu_arch=xeon and a bounded wall limit.
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > build-v2.exit' EXIT
hostname > build-v2.hostname
lscpu > build-v2.lscpu
"$CXX" --version > build-v2.compiler
cmake --version > build-v2.cmake
sha256sum -c transport-v2.sha256 > build-v2.transport-check
for source in baseline candidate-v2 beagle; do
    test ! -e "source-$source"
    mkdir "source-$source"
done
tar -xzf baseline-source-v1.tar.gz -C source-baseline
tar -xzf candidate-source-v2.tar.gz -C source-candidate-v2
tar -xzf beagle-source.tar.gz -C source-beagle
for variant in baseline candidate-v2; do
    cmake -S "source-$variant" -B "build-$variant" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
        > "$variant-configure.log" 2>&1
    cmake --build "build-$variant" --parallel 2 > "$variant-build.log" 2>&1
    ctest --test-dir "build-$variant" --output-on-failure --parallel 2 \
        > "$variant-ctest.log" 2>&1
    "$CXX" -std=c++20 -O3 -DNDEBUG \
        source-candidate-v2/benchmarks/intel_beagle_compact_20261025/fixed_work.cpp \
        -I"source-$variant/include" "build-$variant/libaioi_core.a" \
        -L"build-$variant/lib" -lhmsbeagle -ldl -pthread \
        -Wl,-rpath,"$task_directory/build-$variant/lib" -o "fixed-$variant" \
        > "$variant-fixed-build.log" 2>&1
done
sha256sum fixed-baseline fixed-candidate-v2 build-baseline/aioi build-candidate-v2/aioi \
    build-baseline/lib/*so* build-candidate-v2/lib/*so* > build-v2-binaries.sha256
