#!/bin/bash
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-native-leaf-20261025"
cd "$task_directory"
sha256sum -c repair-source-v1.sha256 candidate-source-v2.sha256 > v2-transport.log
for variant in repair-v1 candidate-v2; do
    archive=repair-source-v1.tar.gz
    if [ "$variant" = candidate-v2 ]; then archive=candidate-source-v2.tar.gz; fi
    test ! -e "source-$variant"
    mkdir "source-$variant"
    tar -xzf "$archive" -C "source-$variant"
    cmake -S "source-$variant" -B "build-$variant" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
        -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
        -DAIOI_BEAGLE_SOURCE_DIR="$HOME/benchmark_work/aioi-intel-beagle-20261025/source-beagle" \
        > "$variant-configure.log" 2>&1
    cmake --build "build-$variant" --parallel 2 > "$variant-build.log" 2>&1
    ctest --test-dir "build-$variant" --output-on-failure --parallel 2 > "$variant-ctest.log" 2>&1
done
for variant in repair-v1 candidate-v2; do
    "$CXX" -std=c++20 -O3 -DNDEBUG -ffp-contract=off \
        source-candidate-v2/benchmarks/intel_native_leaf_20261025/fixed_work.cpp \
        -I"source-$variant/include" "build-$variant/libaioi_core.a" -L"build-$variant/lib" \
        -lhmsbeagle -ldl -pthread -Wl,-rpath,"$task_directory/build-$variant/lib" \
        -Wl,-rpath,/usr/local/package/gcc/13.2.0/lib64 -o "fixed-$variant-v2" \
        > "$variant-fixed-v2-build.log" 2>&1
done
sha256sum build-repair-v1/aioi build-candidate-v2/aioi fixed-repair-v1-v2 fixed-candidate-v2-v2 \
    build-repair-v1/lib/*so* build-candidate-v2/lib/*so* > v2-binaries.sha256
printf '0\n' > candidate-v2-complete.exit
