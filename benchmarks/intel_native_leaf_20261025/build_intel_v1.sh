#!/bin/bash
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-native-leaf-20261025"
cd "$task_directory"
sha256sum -c candidate-source-v1.sha256 > candidate-v1-transport.log
test ! -e source-candidate-v1
mkdir source-candidate-v1
tar -xzf candidate-source-v1.tar.gz -C source-candidate-v1
cmake -S source-candidate-v1 -B build-candidate-v1 -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
    -DAIOI_BEAGLE_SOURCE_DIR="$HOME/benchmark_work/aioi-intel-beagle-20261025/source-beagle" \
    > candidate-v1-configure.log 2>&1
cmake --build build-candidate-v1 --parallel 2 > candidate-v1-build.log 2>&1
ctest --test-dir build-candidate-v1 --output-on-failure --parallel 2 > candidate-v1-ctest.log 2>&1
for variant in baseline candidate-v1; do
    "$CXX" -std=c++20 -O3 -DNDEBUG source-candidate-v1/benchmarks/intel_native_leaf_20261025/fixed_work.cpp \
        -I"source-$variant/include" "build-$variant/libaioi_core.a" -L"build-$variant/lib" \
        -lhmsbeagle -ldl -pthread -Wl,-rpath,"$task_directory/build-$variant/lib" \
        -Wl,-rpath,/usr/local/package/gcc/13.2.0/lib64 -o "fixed-$variant-v1" \
        > "$variant-fixed-v1-build.log" 2>&1
done
sha256sum build-baseline/aioi build-candidate-v1/aioi fixed-baseline-v1 fixed-candidate-v1-v1 \
    build-baseline/lib/*so* build-candidate-v1/lib/*so* > candidate-v1-binaries.sha256
printf '0\n' > candidate-v1-complete.exit
