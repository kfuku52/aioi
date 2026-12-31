# Repeated undated DTL / DTLX solves on Apple M2 Max

Only `undated.cpp` and `tree_transfer_solve.cpp` differed between the two cores.
Tests ran on Darwin 27.3.0 arm64 with Apple Clang 21.0.0, CMake 3.31.8, Release
and the local BEAGLE CPU build. Timed processes ran serially with one application
thread and no CPU pinning.

## Reproduce

Run from each source version with `b` set to its own absolute external build
directory and `BEAGLE` to the same local BEAGLE source. Keep context reuse on
for **both** builds.

```sh
cmake -S . -B "$b" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$b" -j 6
ctest --test-dir "$b" --output-on-failure -j 4
for name in dtlx_reuse recipient_nni
do
  clang++ -O3 -DNDEBUG -std=c++20 -DAIOI_REUSE_CONTEXT -Iinclude \
    "benchmarks/$name.cpp" "$b/libaioi_core.a" "$b/lib/libhmsbeagle.1.dylib" \
    "-Wl,-rpath,$b/lib" -lz -o "$b/$name"
done
"$b/dtlx_reuse"
"$b/recipient_nni" fast 128 128 128 0
```

Warm each binary once. Run 24 process pairs per command, alternating AB and BA.
Measure child user + system CPU by differencing `getrusage(RUSAGE_CHILDREN)`
around each invocation, including startup and warmup. Wall medians pool the
driver's `samples_seconds` (one warmup then five timed blocks of 128 evaluations
per size per process) or `score_seconds` (one 128-root scan per process).

| Measure (ms) | Samples per version | Before | After | Change |
|---|---:|---:|---:|---:|
| Reuse, whole-process CPU | 24 | 240.8545 | 224.4840 | −6.80% |
| Reuse, wall 8 species / 16 genes | 120 | 0.8011 | 0.7933 | −0.97% |
| Reuse, wall 32 / 32 | 120 | 3.3124 | 3.2013 | −3.35% |
| Reuse, wall 50 / 100 | 120 | 5.6188 | 5.4731 | −2.59% |
| Reuse, wall 128 / 128 | 120 | 28.2747 | 25.9141 | −8.35% |
| Positive-transfer root scan, whole-process CPU | 24 | 16.7475 | 15.5955 | −6.88% |
| Positive-transfer root scan, scoring wall | 24 | 13.2161 | 12.1594 | −8.00% |

## Which changes helped

**Zero transfer.** Reusing the owned right-hand side removed 47,652 allocations
per reuse process. Calls fell from 745,799 to 698,147 and requested bytes from
329,084,048 to 266,186,288 (−19.11%). The positive-transfer scan stayed at
19,826 calls and 10,828,516 bytes. Three runs per build gave identical counts.
For counting only, add this source file before `libaioi_core.a` in the driver
command. Counts exclude direct malloc and aligned allocation. Requested bytes
accumulate over the process lifetime and do not measure peak memory.

```cpp
#include <new>
#include <cstdio>
#include <cstdlib>
static std::size_t calls, bytes;
static struct Report {
  ~Report() { std::fprintf(stderr, "%zu %zu\n", calls, bytes); }
} report;
void* operator new(std::size_t n) {
  void* p = std::malloc(n ? n : 1);
  if (!p) throw std::bad_alloc();
  ++calls;
  bytes += n;
  return p;
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
```

**Join and solver.** Restoring only the old `join_into` loop gave a median
reuse CPU of 226.8995 ms versus 222.7385 ms with contiguous products (16
alternating pairs). Restoring only the old solver gave 235.5290 versus 229.0255
ms with scratch reuse, then 235.8855 versus 228.9675 ms in a second 16-pair
run. These effects overlap. Solver changes alone increased 50 / 100 wall time
by 1.27% and 0.78%. Their NNI CPU change varied from +1.58% to −2.64%.

**Variability.** Earlier 24- and 16-pair runs reduced reuse CPU by 4.78% and
5.70%, but some wall medians rose, including 8 / 16 (0.8088 to 0.8174 ms),
128 / 128 (39.9241 to 39.9562 ms) and the root scan (14.0317 to 14.3461 ms).
Six-root eta profiling wall time and eta-zero scan CPU rose 5.45% and 3.32%
in the earlier 24-pair run. Both fell on repeat. These results depend on
scheduling and workload. No test asserts a speed target.

## Equality and failure boundaries

Both drivers exited 0. All fields except elapsed times and RSS matched exactly.
In table size order, reuse reported 5,300 / 14,280 / 18,060 / 37,420 bilinear
operations over five repeats. Six-repeat checksums were `-51982.166749446747`,
`-159888.00048967105`, `-587379.89519361407` and `-750667.82002749469`.
The 128-root scan made 2,215 joins, with sum `-103501.74080895458` and best
`-798.05386387083297`. Separate hexadecimal comparisons matched all 3,072
ordered score triples and solver/cache counters plus 4,992 public join rows
and log scales on balanced and ladder trees with 1–257 tips. Instrumented
`rate_reuse_correctness` matched 310 score pairs and the iterative and dense
fallback counts (42 and 26 solves in the respective cases).

`dtlx_cache_failure` detects the extra row on the old core. It checks independent
ownership, repeated and omitted tips, allocation failures, numerical errors
and safe retries. `tree_workspace_correctness` compares result bits against
the legacy solver across interleaved solves, signed zeros and adjacent residual
tolerances, including 665 rollbacks.

For the additional NNI check, build `benchmarks/candidate_dp.cpp` with
`-DAIOI_CANDIDATE_VIEWS` and run `"$b/candidate_dp" "$fixture" nni 128 3 .3 256 64 0`.
Use midpoint-split trees S0–S63 and g0–g95 with lengths 0.1. Map gene i to
species 7i mod 64, with detection 0.70 + 0.03(i mod 8) for species i. Site j
of gene i is `ACGT[(i // (1 + j % 5) + j) % 4]` for j = 0…47. All 128 scores,
evaluation counts and 6,031 joins matched. Median process CPU fell from
65.8615 to 64.1970 ms (24 pairs). The other scans used `roots 6 3 profile 256 64 0`
and `roots 128 3 0 256 64 0` with the same fixture.

On that fixture, single-thread JC searches used fixed D/T/L = 0.02/0.01/0.3,
eta 0.3 for DTLX, one round, branch optimization and root support off. DTL and
DTLX matched trees, traces, saved results and budget stops (1,200 evaluations,
exit 6). Repeating DTLX with T = 0 eliminated
93,649 requests of 1,016 bytes, one per triangular solve. Fixed evaluation and
eta endpoints returned 0. Invalid eta and supercritical rates returned 2 with
identical diagnostics.
