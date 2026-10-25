#!/bin/bash
# Shared pthread linkage prerequisite; preserve the failed original baseline.
set -euo pipefail
export LC_ALL=C
export CC=/usr/local/package/gcc/13.2.0/bin/gcc
export CXX=/usr/local/package/gcc/13.2.0/bin/c++
task_directory="$HOME/benchmark_work/aioi-intel-beagle-20261025"
cd "$task_directory"
trap 'result=$?; printf "%s\n" "$result" > build-v3.exit' EXIT
sha256sum -c transport-v3.sha256 > build-v3.transport-check
test ! -e source-candidate-v3
mkdir source-candidate-v3
tar -xzf candidate-source-v3.tar.gz -C source-candidate-v3
test ! -e baseline-CMakeLists.original.txt
cp source-baseline/CMakeLists.txt baseline-CMakeLists.original.txt
printf '\n# Intel RHEL prerequisite: the plugin owns its pthread dependency.\ntarget_link_libraries(aioi_beagle_cpu PRIVATE Threads::Threads)\n' >> source-baseline/CMakeLists.txt
sha256sum baseline-CMakeLists.original.txt source-baseline/CMakeLists.txt > baseline-thread-prerequisite.sha256
for variant in baseline candidate-v3; do
    cmake -S "source-$variant" -B "build-$variant" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
        -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DCMAKE_BUILD_RPATH=/usr/local/package/gcc/13.2.0/lib64 \
        -DAIOI_BEAGLE_SOURCE_DIR="$task_directory/source-beagle" \
        > "$variant-v3-configure.log" 2>&1
    cmake --build "build-$variant" --parallel 2 > "$variant-v3-build.log" 2>&1
    ctest --test-dir "build-$variant" --output-on-failure --parallel 2 \
        > "$variant-v3-ctest.log" 2>&1
    "$CXX" -std=c++20 -O3 -DNDEBUG \
        source-candidate-v3/benchmarks/intel_beagle_compact_20261025/fixed_work.cpp \
        -I"source-$variant/include" "build-$variant/libaioi_core.a" \
        -L"build-$variant/lib" -lhmsbeagle -ldl -pthread \
        -Wl,-rpath,"$task_directory/build-$variant/lib" \
        -Wl,-rpath,/usr/local/package/gcc/13.2.0/lib64 -o "fixed-$variant" \
        > "$variant-v3-fixed-build.log" 2>&1
done
sha256sum fixed-baseline fixed-candidate-v3 build-baseline/aioi build-candidate-v3/aioi \
    build-baseline/lib/*so* build-candidate-v3/lib/*so* > build-v3-binaries.sha256
