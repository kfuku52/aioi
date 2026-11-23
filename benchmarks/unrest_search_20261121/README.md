# From-NJ UNREST topology-search benchmark

The benchmark driver links the same native core as the aioi CLI. It starts
from a sequence-derived NJ tree. The three matched arms use the same unrooted
NNI proposals, root scanning, central-branch trials and family-local DTLX
rate fitter. The ordinary arm separately runs the public CLI. Use the pinned
binary and shared GTR vectors recorded in the design for comparisons to the
published measurements.

To reproduce on macOS arm64 with a Release build of 899eff0 and its bundled
BEAGLE library, run the following from the repository root. Set BUILD to the
CMake build directory and WORK to an empty scratch directory. Use the study
environment with NumPy, SciPy, msprime, DendroPy and Matplotlib. The scripts
write compressed result archives under docs/validation/unrest-search-20261121.
Use a clean study output directory for a fresh run.

```sh
c++ -std=c++20 -O3 -DNDEBUG -Iinclude benchmarks/unrest_search_20261121/search.cpp \
  "$BUILD/libaioi_core.a" "-Wl,-rpath,$BUILD/lib" "$BUILD/lib/libhmsbeagle.1.dylib" \
  -o "$WORK/search"
python benchmarks/unrest_search_20261121/study.py "$BUILD/aioi" "$WORK/search"
python benchmarks/unrest_search_20261121/general.py "$BUILD/aioi" "$WORK/search"
python benchmarks/unrest_search_20261121/setup_cost.py /path/to/iqtree3
python benchmarks/unrest_search_20261121/report.py
```

For the quartet control, build a second copy of the driver with
`-g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer`, linking the
sanitizer build of aioi_core and its corresponding BEAGLE library. Run
`quartet.py "$WORK/search" "$WORK/search-sanitized"`.
IQ-TREE 3.1.4 is used only to time and verify the existing fixed-NJ GTR
starting coefficients. All topology and root searches and event calls use
aioi. [Paired design](design.md) · [General UNREST extension](general-design.md).

Detailed benchmark records are listed in the [manuscript archive index](../../docs/manuscript_benchmark_archives_20261123.md).
