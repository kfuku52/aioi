#!/bin/bash
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-native-leaf-20261025"
cd "$task_directory"
sha256sum -c candidate-source-v3.sha256 > candidate-v3-transport.log
test ! -e source-candidate-v3
mkdir source-candidate-v3
tar -xzf candidate-source-v3.tar.gz -C source-candidate-v3
cmake -S source-candidate-v3 -B build-candidate-v3 -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
    -DAIOI_BEAGLE_SOURCE_DIR="$HOME/benchmark_work/aioi-intel-beagle-20261025/source-beagle" \
    > candidate-v3-configure.log 2>&1
cmake --build build-candidate-v3 --parallel 2 > candidate-v3-build.log 2>&1
ctest --test-dir build-candidate-v3 --output-on-failure --parallel 2 > candidate-v3-ctest.log 2>&1
/usr/local/package/gcc/13.2.0/bin/c++ -std=c++20 -O3 -DNDEBUG -ffp-contract=off \
    source-candidate-v3/benchmarks/intel_native_leaf_20261025/fixed_work.cpp \
    -Isource-candidate-v3/include build-candidate-v3/libaioi_core.a -Lbuild-candidate-v3/lib \
    -lhmsbeagle -ldl -pthread -Wl,-rpath,"$task_directory/build-candidate-v3/lib" \
    -Wl,-rpath,/usr/local/package/gcc/13.2.0/lib64 -o fixed-candidate-v3-v3 \
    > candidate-fixed-v3-build.log 2>&1
sha256sum build-repair-v1/aioi build-candidate-v3/aioi fixed-repair-v1-v2 fixed-candidate-v3-v3 \
    build-repair-v1/lib/*so* build-candidate-v3/lib/*so* > candidate-v3-binaries.sha256
printf '0\n' > candidate-v3-complete.exit
