#!/bin/sh
# Link research executables against a matching configured 0.1.38 build.
set -eu
dir=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
repo=$(CDPATH='' cd -- "$dir/../.." && pwd)
build=$1
out=$2
shift 2
mkdir -p "$out"
# Expose the actual linked library for the standing runner's dependency inventory.
if [ ! -e "$out/lib" ]; then ln -s "$build/lib" "$out/lib"; fi
cxx=${CXX:-c++}
"$cxx" -std=c++20 -O3 "$@" -I"$repo/include" -Dcirculation_roots=single_cycle_roots -c "$repo/src/sequence/nonreversible_roots.cpp" -o "$out/single_cycle.o"
"$cxx" -std=c++20 -O3 "$@" -I"$repo/include" "$dir/three_cycles.cpp" "$out/single_cycle.o" "$build/CMakeFiles/aioi.dir/src/cli/main.cpp.o" "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle -Wl,-rpath,"$build/lib" -o "$out/aioi-three"
"$cxx" -std=c++20 -O3 "$@" -I"$repo/include" "$dir/scaffolds.cpp" "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle -Wl,-rpath,"$build/lib" -o "$out/scaffolds"
