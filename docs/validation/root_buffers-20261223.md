# Reusing raw join buffers in ordinary OG42 root profiles

23 December 2026 JST · experimental only · aioi 0.1.60-dev

**Keep the patch for isolated Linux review.** Reusing the single raw
row already due for eviction reduced counted allocation requests by
about 63% on both inputs. CPU time fell in all 12 plain pairs,
with median paired reductions of **14.9% DNA and 13.4% protein**.
Wall time fell in 11/12 pairs. **Peak RSS rose in 9/12 pairs** despite
the unchanged row cap. Check that tradeoff before adoption. No production
source or shared status document was changed.

## Ordinary root pass

The pass used the [earlier dispatch and fixtures](ordinary-root-dispatch-20261223.md).
Each full process considered all 1,001 root edges of
floored OG0000042 (502 tips, 24 species) with D = T = 0.1, L = 0.2,
detection one, free η, default caches, no MAD, a 2,000,000-trial budget
and no application wall, CPU or memory limit. GTR+R4 DNA had 1,503 sites
and η₀ = 0.35. LG+R4 protein had 501 sites and η₀ = 0.45.
The full-budget comparison used `RootProfileWorkers::take` with eight
requested and **four active workers**. No thresholds were lowered.

A is the supplied source and B applies the optional patch. Each cell
shows arm medians A / B. Paired Δ is the median of individual
`100 × (B/A − 1)` changes, which can differ from the change in medians.
Fresh processes ran serially, without affinity, alternating arm order
on each input after an excluded warm-up pair per mode and input.
Each round used DNA then AA with opposite arm order. Other jobs could
share the machine. Plain is the primary comparison. Timed and fits8
are separate diagnostic blocks with only two measured pairs each.

| Mode | Data | Pairs | Wall s | Paired Δ | CPU s | Paired Δ | Peak MiB | Paired Δ | B higher wall / CPU / RSS |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| plain | DNA | 6 | 9.468 / 7.972 | -16.0% | 23.303 / 19.846 | -14.9% | 441.7 / 479.7 | +3.6% | 0 / 0 / 5 |
| plain | AA | 6 | 8.193 / 7.293 | -7.9% | 21.914 / 18.840 | -13.4% | 572.9 / 600.0 | +6.0% | 1 / 0 / 4 |
| timed | DNA | 2 | 10.254 / 7.681 | -22.7% | 25.625 / 22.186 | -13.4% | 425.9 / 488.1 | +16.2% | 0 / 0 / 2 |
| timed | AA | 2 | 7.506 / 7.258 | -2.8% | 25.097 / 21.257 | -15.3% | 520.3 / 603.6 | +20.2% | 1 / 0 / 1 |
| fits8 | DNA | 2 | 5.166 / 4.504 | -12.9% | 22.292 / 19.382 | -12.8% | 497.9 / 528.6 | +6.8% | 0 / 0 / 1 |
| fits8 | AA | 2 | 5.404 / 4.657 | -13.2% | 22.012 / 19.579 | -11.0% | 646.3 / 619.0 | -4.2% | 0 / 0 / 0 |

Plain wall changes ranged from −33.2% to −0.5% on DNA and −23.6% to
+9.3% on protein. The slower protein pair still saved 10.2% CPU.
DNA pair 5 saved 16.0% CPU with just 0.5% less wall time. Effective CPU
concurrency varied substantially. These results apply to this pass and host.
Overall ML speedup and large-tree scaling remain unmeasured.

In plain runs, median wall seconds after the first row and before
teardown were 9.330 / 7.835 for DNA and 8.050 / 7.170 for protein.
DNA teardown increased from 14.36 to 20.70 ms. The phase table below
uses only the separate timing-enabled runs. The protein solve subtotal
rose on both pairs even as aggregate profile time fell. The counters
show no saving in mathematical work.

| Data | Setup ms | First ms | Remaining s | Teardown ms | Screen ms | Wait s | Profiles Σ s | Solve Σ s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DNA | 3.19 / 1.47 | 135.28 / 136.53 | 10.10 / 7.53 | 17.30 / 15.03 | 93.85 / 102.32 | 10.14 / 7.55 | 35.42 / 27.47 | 10.95 / 10.37 |
| AA | 3.15 / 1.48 | 139.27 / 119.83 | 7.35 / 7.12 | 12.67 / 14.96 | 93.99 / 87.03 | 7.39 / 7.15 | 27.85 / 25.88 | 8.74 / 9.92 |

<details>
<summary>All pairs in A/B column order, with process order and excluded pair 0</summary>

```text
mode   set # run  wall s A/B         CPU s A/B          peak MiB A/B
plain  DNA 0 BA    7.867/  8.546   23.999/ 20.718  432.750/463.297
plain  DNA 1 AB   10.171/  8.280   22.027/ 19.887  381.781/479.891
plain  DNA 2 BA    8.846/  7.665   22.055/ 20.235  461.250/474.266
plain  DNA 3 AB   11.454/  7.655   23.897/ 20.597  378.172/480.953
plain  DNA 4 BA    9.699/  9.322   23.379/ 18.968  424.391/434.562
plain  DNA 5 AB    9.237/  9.194   23.580/ 19.806  458.938/479.422
plain  DNA 6 BA    6.695/  5.249   23.227/ 18.902  522.234/502.125
plain  AA  0 AB    7.005/  9.070   22.270/ 19.569  547.969/548.953
plain  AA  1 BA    7.640/  7.331   21.587/ 18.971  611.859/559.672
plain  AA  2 AB    9.032/  7.964   19.502/ 16.468  559.656/598.141
plain  AA  3 BA    6.634/  7.254   22.106/ 19.854  624.578/584.344
plain  AA  4 AB    8.746/  7.352   21.722/ 18.709  581.281/612.797
plain  AA  5 BA    7.410/  7.237   23.497/ 18.528  563.188/649.109
plain  AA  6 AB    9.107/  6.958   22.619/ 19.714  564.484/601.891
timed  DNA 0 BA   10.921/ 11.600   26.108/ 22.097  455.891/472.047
timed  DNA 1 AB   12.608/  8.440   25.465/ 22.019  382.391/504.344
timed  DNA 2 BA    7.901/  6.921   25.786/ 22.354  469.500/471.781
timed  AA  0 AB    9.215/ 11.674   24.864/ 22.116  527.031/533.094
timed  AA  1 BA    8.302/  7.687   25.333/ 20.989  429.719/620.188
timed  AA  2 AB    6.709/  6.830   24.860/ 21.526  610.906/587.062
fits8  DNA 0 BA    4.614/  4.895   23.240/ 19.866  513.312/520.156
fits8  DNA 1 AB    4.852/  4.201   21.237/ 19.855  526.484/503.062
fits8  DNA 2 BA    5.480/  4.807   23.348/ 18.909  469.406/554.141
fits8  AA  0 AB    5.702/  4.165   21.648/ 19.041  611.609/653.281
fits8  AA  1 BA    4.165/  3.720   22.669/ 19.569  656.406/625.016
fits8  AA  2 AB    6.643/  5.594   21.356/ 19.590  636.172/613.000
```

</details>

## Allocation and memory

Join and cache-hit counts matched between arms in every timing-enabled
pass and separate trace. The table gives ordinary allocation requests
from the undated unit over one full pass per arm and datatype. Size
rows count calls with that exact request size in bytes.

| Metric | DNA A | DNA B | AA A | AA B |
|---|---:|---:|---:|---:|
| Calls | 73,797,377 | 27,271,282 | 71,660,920 | 26,496,505 |
| Requested bytes | 10,031,022,064 | 3,777,914,896 | 9,746,104,096 | 3,676,006,720 |
| 48 B | 13,821,465 | 4,516,246 | 13,418,074 | 4,385,191 |
| 56 B | 11,347,427 | 2,042,208 | 11,016,022 | 1,983,139 |
| 72 B | 2,469,171 | 2,469,171 | 2,397,193 | 2,397,193 |
| 96 B | 31,652,861 | 13,042,423 | 30,731,365 | 12,665,599 |
| 376 B | 14,440,402 | 5,135,183 | 14,032,213 | 4,999,330 |
| Joins | 11,473,625 | 11,473,625 | 11,139,712 | 11,139,712 |
| Raw hits | 3,547,968 | 3,547,968 | 3,446,410 | 3,446,410 |
| Subtree hits | 3,947,772 | 3,947,772 | 3,834,397 | 3,834,397 |

On this libc++ build, the net change is exactly five calls and
672 requested bytes per inferred reuse. A 376-byte value vector
(47 doubles), two 96-byte requests (24 counts and the shared owner),
a 56-byte raw hash node and a 48-byte age node account for the full
difference. Size alone does not identify a site, but the deltas match
those lifetimes in the patch. This implies 9,305,219 DNA and 9,032,883
protein reuses. Requests fell 63.05% / 63.03% and bytes 62.34% / 62.28%.
The trace itself recorded peaks of 340.4 / 524.0 MiB on DNA and
502.5 / 643.4 MiB on protein. Tracing was excluded from all paired medians.

Plain paired peak RSS changes spanned −3.9% to +27.2% on DNA and
−8.5% to +15.3% on protein. Arm-median peaks rose 8.6% and 4.7%.
Maxima were 522.2 / 502.1 MiB and 624.6 / 649.1 MiB respectively.
Allocation volume measures churn. It does not bound process RSS.

A separate macOS allocator check found **the same reported live bytes
on DNA** and a 96-byte decrease on AA before teardown. Peak RSS through
the first row was similar within each pair. By row 1,001 the allocator
held more total space in B, especially on AA. The data are consistent
with different allocator retention or fragmentation. They do not
establish the cause or rule out a transient increase in live storage.
These are single extra pairs with exact row matches, excluded from the
timing blocks.

| Data | Peak through row 1 MiB | Live bytes at 1,001 | Zone allocated MiB at 1,001 | Peak through 1,001 MiB |
|---|---:|---:|---:|---:|
| DNA | 248.2 / 247.9 | 254,081,328 / 254,081,328 | 568 / 592 | 543.3 / 562.1 |
| AA | 374.6 / 371.4 | 383,360,032 / 383,359,936 | 544 / 716 | 499.5 / 670.8 |

## Exact output and budgets

Every ordinary measured pair matched on all ten columns of every row
(16,016 row pairs including the timed block). This includes the
completion flag, charges, η and full score breakdown. The driver
recomputed finite objectives and replayed the strict improvement test.
No root or tie order changed. The fixed input and same ordinal imply
the same rooted tree. No truth or recovery claim is involved.

| Input | Finite | Skipped ordinals | Grid + fit trials | Winning edge | η | Joint score |
|---|---:|---|---|---:|---:|---:|
| DNA | 999 | 360, 361 | 9,009 + 14,678 = 23,687 | 424 | 0.30174950721713978 | −168839.40995186684 |
| AA | 1,001 | none | 9,009 + 14,490 = 23,499 | 424 | 0.30175019858529772 | −83201.259336604082 |

Ordered TSV SHA-256 on this host was
`39cc291f01f17755dbbb9b234a7e1e40229c05a69a3bfcc8b55e89fc03c94fa0`
for DNA and
`23892c4e495ed2b31ac5ae23cfad71404e4adafbb28068d70d4dae4c479b9f7b`
for protein. Compare arms on the same CPU and toolchain. These hashes
are not a cross-architecture acceptance condition.

All four measured eight-worker pairs (4,004 row pairs) also matched
between arms. For each input the unscreened table matched a fresh
single-worker A replay. Across the 2,000 retained ordinary fits,
every scalar score field and η matched and each ordinary row charged
exactly nine extra trials. The two DNA skips kept the initial fields
and reported −∞ with charge nine each. Both scalar fits took 15 trials,
with η = 0.44094869837219874 and joint score −168865.07761841474,
24.433 below the incumbent on arrival. All comparisons used original
ordinals, including skips.

| Budget | Rows per input | Via pool | DNA / AA charges | Outcome in both arms |
|---:|---:|---:|---:|---|
| 1 | 1 | 0 | 1 / 1 | Partial first edge |
| 421 | 29 | 20 | 421 / 421 | Nine scalar tail rows, final row partial |
| 41,040 | 1,001 | 1,001 | 14,708 / 14,490 | Complete, identical to unscreened replay |
| 41,041 | 1,001 | 1,001 | 23,687 / 23,499 | Complete, identical to 2,000,000 |

Each A/B cap pair matched byte for byte. The existing eligibility
threshold funds 32 profile trials plus nine grid trials per root
(41 × 1,001). Crossing it changes consumed work in both arms.

With a scratch-only allocation failure immediately after refill, the
pool published zero rows and the ordinary fallback matched all 29
scalar rows at budget 421 on each input. Injecting a numerical failure
at the same point propagated the error with nonzero exit and no TSV.
The driver also rejected an underfunded eight-lane replay and an
intentionally mismatched table. Both injections exercised a single site.

## Recommendation and remaining checks

Retain the ordinary four-worker gate for this shape. Repeat the plain
pairs in isolation on Linux, then check the eight-lane control separately.
Investigate repeated RSS increases under the target allocator and verify
the unmodified large-case dispatch on a sufficiently provisioned host.
This experiment did not run the 10,000-tip inputs, full CTest,
mathematical Python oracles, end-to-end inference or the standing five
methods. Integrated validation and the five-method comparison belong to
the parent run. The previously measured 10,000-tip protein peak exceeded this
experiment's 6 GiB per-process ceiling.

## Scope and safety

This is an optional [one-file patch](../../benchmarks/streamed_spr/root_buffers.patch)
and [standalone driver](../../benchmarks/streamed_spr/root_buffers.cpp) against the
supplied main snapshot, identified in the task as `9faf7367`, 0.1.60-dev.
The copy has no Git metadata. The base inventory matches the earlier
dispatch snapshot (SHA-256 prefix `c0204476d1acdb3b`, computed using
that report’s procedure). The SHA-256 of `src/reconciliation/undated.cpp`
was `8329428275379adc78ed37118937002d5920f5a53e928cddf09e573b5490fb91`
before and `382b1156e4a4714c635a310a5a625e2f1cdc1a12bf0446d93b9a2e067e33780c`
after applying the patch. Only this object differed among the 49 core
objects. The experiment concerns M4/M6, RQ-06, RQ-09, RQ-11, RQ-17 and
RQ-20, in particular the raw B versus channel-applied F distinction,
memory planning and deterministic ordering in AIOI_SPEC §§12–13.

The [earlier follow-up](small-root-followup-20261223.md) found about
73 million ordinary allocations **after** screening. This trace counts
calls from one translation unit over the **whole root pass**, including
setup and screening.

* A fresh root-profile backend owns each worker's raw cache and LRU.
  The prototype uses the next eviction as scratch, with **zero extra
  retained rows**. It extracts one hash node, refills its dense count
  and value vectors, replaces scale, token, support and key, reinserts it
  and moves its existing age record to the back. This recycles the two
  vectors, shared owner, hash node and list node across η trials and roots.
* Admission requires the small root-profile clone (31–62 species nodes,
  positive transfer and existing optimized scalar tree-solver checks),
  a certified root view in active free-η reuse, at most 1,997 gene nodes,
  positive η with the small projection cache and default inside and
  root limits, without an active memory plan. On OG42, 256 projection
  slots leave 3,840 of 4,096 entries, with their existing deduction
  from 64 MiB. The directional limit stays at 8,192 entries and 128 MiB.
* At a raw miss only the full LRU's oldest slot qualifies. It must be
  raw, solely owned, dimension-compatible and within the byte cap. An
  operand held by a rotation has another owner. Each lane is single-threaded
  with no shared mutable values. Equal dense dimensions preserve the count
  capacity and byte charge. The existing join overwrites every count and
  every right-hand side entry before solving. The solver, normalization,
  projection tokens, F cache and admission order keep their existing rules.
* Every failed eligibility check uses the ordinary allocation path. On a
  thrown solve or insert the extracted node dies, its age and charge are
  removed, and the error propagates to the existing worker handling.
  A clone for a new rate generation starts fresh. The patch adds no
  allocator replacement, instrumentation, persistent pool, API or option.
  The 10,000-tip path cannot enter recycling. The shared join code was
  factored into a template, so code layout elsewhere may still change.

## Reproduction

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8 Unix Makefiles,
BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`, Python 3.12.16
with `-B` for local analysis only. The measurements used Release
`-O3 -DNDEBUG -std=c++20`. Both drivers inherited the NNI source
definition `AIOI_ORDERED_APPLE_TRANSITION=1` on this host.

Run these blocks in one POSIX shell from the supplied copy. Define `CMAKE_BIN`, `beagle`
and `data` as the CMake bin directory, pinned source directory and
fixture parent. No downloads or Python dependencies are needed by the
driver. These shell commands also build the uninstrumented Linux pair.

```sh
set -eu
export PATH="$CMAKE_BIN:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=$(mktemp -d)
src="$s/src"
b="$s/build"
cp -R . "$src"
cd "$src"
cp src/reconciliation/undated.cpp "$s/base.cpp"
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/root_buffers.cpp)
target_link_libraries(probe PRIVATE aioi_core)
set_target_properties(probe PROPERTIES CXX_EXTENSIONS OFF)
get_source_file_property(nni_flags src/search/nni.cpp COMPILE_DEFINITIONS)
if(nni_flags)
  set_property(SOURCE benchmarks/streamed_spr/root_buffers.cpp
               PROPERTY COMPILE_DEFINITIONS "${nni_flags}")
endif()
if(EXISTS "${CMAKE_BINARY_DIR}/trace.o")
  add_executable(trace benchmarks/streamed_spr/root_buffers.cpp ${CMAKE_BINARY_DIR}/trace.o)
  target_link_libraries(trace PRIVATE aioi_core)
  target_compile_definitions(trace PRIVATE ROOT_BUFFERS_TRACE)
  set_target_properties(trace PROPERTIES CXX_EXTENSIONS OFF)
endif()
CMAKE
configure_probe() {
    cmake -S "$src" -B "$b" -DCMAKE_BUILD_TYPE=Release \
          -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
}
for arm in A B; do
    if test "$arm" = B; then
        git apply --whitespace=error benchmarks/streamed_spr/root_buffers.patch
    fi
    configure_probe
    cmake --build "$b" --target probe -j3
    cp "$b/probe" "$s/$arm"
    "$s/$arm" --self-test
    # Insert the optional tracing commands here for a separate executable.
done
```

The real-input CLI is `probe DIR dna|aa 1|4|8 BUDGET plain|timed|fits8 [compare.tsv]`.
It reads `species.nwk`, `start.nwk`, `alignment.fa` and `mapping.tsv`.
The optional last argument requires byte equality with a previously saved
table. Headerless stdout has one-based ordinal, charge, completion, η,
sequence, reconciliation, prior, ascertainment correction, MAD weight
and joint score, tab-separated with 17 significant digits. Stderr includes
the table SHA-256, consumed trials, workers, rows, skips, initial score and
the winner by ordered improvements greater than 1e−8. A funded partial
pass can exit zero with `complete=0`. Input, consistency or comparison
errors return nonzero.

* `plain` uses the unchanged ordered pool and its scalar fallback, with
  engine timing disabled. Width 1 gives a scalar replay. Width 8 requests
  eight workers. The ordinary OG42 dispatch caps this at four.
* `timed` adds the native TimingSession. `screen` and `wait` are main-thread
  durations. `profiles_sum` and `solve_sum` sum overlapping worker intervals,
  with solves nested in profiles. They cannot be added to wall time.
* `fits8` is a separate eight-active-worker control. It requires width 8,
  an eligible small root worker, 128–1,995 edges and at least 32 trials
  funded per edge. Eight private backends fit all edges in round-robin
  order through the engine's scalar profile function. There is no screen
  or skip, no grid charge, and no ordinary pool (`pooled=0`). Results
  are stored by ordinal and checked against width 1. Use this control
  for Linux scaling tests separately from ordinary dispatch.

In all modes `wall` and `cpu` are seconds over root work through teardown,
excluding file I/O, sequence setup, initial scoring, validation and output.
CPU uses the process clock across threads. `peak_MiB` is process high water
through teardown via `getrusage`, including initial setup. For ordinary
dispatch `setup` includes cursor, caches and pool construction, `first`
includes screening and delivery of the first row, `rest` spans collection
of the remaining rows, and `teardown` covers destruction. The first
interval includes overlapping work on later rows.

```sh
cd "$s"
for mode in plain timed fits8; do
    last=2
    if test "$mode" = plain; then last=6; fi
    for i in $(seq 0 "$last"); do
        for dt in dna aa; do
            dir="$data/floored-OG0000042-$dt"
            x=0
            if test "$dt" = aa; then x=1; fi
            if test $(((i+x)%2)) = 1; then order="A B"; else order="B A"; fi
            for arm in $order; do
                id="$mode-$dt-$i-$arm"
                ref="$mode-$dt-0-A.tsv"
                set --
                if test -e "$ref"; then set -- "$ref"; fi
                "./$arm" "$dir" "$dt" 8 2000000 "$mode" "$@" > "$id.tsv" 2> "$id.stats"
            done
            cmp "$mode-$dt-$i-A.tsv" "$mode-$dt-$i-B.tsv"
        done
    done
done
```

### Separate allocation trace

In the A/B build loop on macOS, insert the following after the self-test.
Only direct references to ordinary scalar `operator new(size_t)` in the
generated `undated.cpp` assembly are redirected. A per-thread histogram
forwards to the real operator. Other units, arrays, aligned calls and
C allocations are outside this tally. Compiler inlining and weak-symbol
selection can move calls across units. Allocation sizes can represent
several sites. These counts are neither live memory nor timed observations.

```sh
cmake --build "$b" --target src/reconciliation/undated.s -j3
sed 's/__Znwm/_count_request/g' "$b/CMakeFiles/aioi_core.dir/src/reconciliation/undated.cpp.s" > "$s/trace.s"
c++ -c "$s/trace.s" -o "$b/trace.o"
configure_probe
cmake --build "$b" --target trace -j3
cp "$b/trace" "$s/trace$arm"
```

On ELF Linux with the Itanium ABI an alternative is to copy the built
object using `objcopy --redefine-sym _Znwm=count_request "$b/CMakeFiles/aioi_core.dir/src/reconciliation/undated.cpp.o" "$b/trace.o"`
in place of the assembly steps, then reconfigure and build the separate
trace target. This Linux trace recipe is untested. Ordinary probes never
include that object.

### Memory diagnostic

One extra macOS pair per input inspected allocator statistics with
the same plain driver in a disposable build. These snapshots are
sensitive to scheduling. They are excluded from timings. The following
optional block runs only in the scratch build after the main pairs.

```sh
cd "$src"
driver=benchmarks/streamed_spr/root_buffers.cpp
cp "$driver" "$s/saved.cpp"
echo '#include <malloc/malloc.h>' > "$driver"
sed '/if(p.rows.size()==1) p.first/a\
            if(p.rows.size()==1 || p.rows.size()==count) {\
                malloc_statistics_t z{};\
                malloc_zone_statistics(nullptr,&z);\
                std::cerr<<"row="<<p.rows.size()<<" live="<<z.size_in_use<<" allocated="<<z.size_allocated<<" peak="<<process_peak_bytes()<<" ";\
            }
' "$s/saved.cpp" >> "$driver"
cp "$s/base.cpp" src/reconciliation/undated.cpp
for arm in A B; do
    if test "$arm" = B; then git apply --whitespace=error benchmarks/streamed_spr/root_buffers.patch; fi
    cmake --build "$b" --target probe -j3
    cp "$b/probe" "$s/zone$arm"
done
cp "$s/saved.cpp" "$driver"
cd "$s"
for dt in dna aa; do
    order="A B"
    if test "$dt" = aa; then order="B A"; fi
    for arm in $order; do
        "./zone$arm" "$data/floored-OG0000042-$dt" "$dt" 8 2000000 plain "plain-$dt-0-A.tsv" > /dev/null
    done
done
```

### Controls and test commands

The clean verification copy appended just the two required target lines
after `git apply --whitespace=error`. Its Release self-test took 1.13 s.
All four targeted Release CTests passed in 71.41 s, including checks of large
backends in the existing suite. A separate instrumented build passed
the same driver self-test in 11.75 s. This was ASan/UBSan coverage of
the scaled test, without a leak or thread sanitizer run.

```sh
cmake --build "$b" --target probe aioi_root_stream_tests aioi_inside_reuse_tests \
      aioi_directional_root_tests aioi_model_tests -j3
"$b/probe" --self-test
ctest --test-dir "$b" -R '^(root_stream|inside_reuse|directional_root|model)_correctness$' --output-on-failure
cmake -S "$src" -B "$s/san" -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON \
      -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
cmake --build "$s/san" --target probe -j3
"$s/san/probe" --self-test
```

The self-test uses 72 tips and real sequence and reconciliation code.
It changes mapping, alphabet, species dimension and rates across
consecutive scans. For 16/24/32 species, 4/4/8 workers returned 141
edges each. The 83/21/29 retained fits matched scalar scores and η after
subtracting the nine grid trials. The 58/120/112 skips were checked
against scalar scores for improvement. The 32-species case exceeds the
recycling gate. An additional eight-lane unscreened run matched scalar.
The 1- and 421-trial controls, zero-transfer fallback and invalid η
rejection passed. A direct lane versus ordinary backend check changed
inside limits from 4,096 to 64 and back across scans of the same objects.
Each of 360 evaluations matched likelihood, join work, raw hits, LRU
evictions, bytes and entries. Cumulative evictions were 12,185, 34,976 and
47,225. Repeated fixed η values initially failed to cause enough eviction
in this check, so two of the five values now vary by edge.

```sh
cd "$s"
for dt in dna aa; do
    dir="$data/floored-OG0000042-$dt"
    for arm in A B; do
        if test -x "./trace$arm"; then
            "./trace$arm" "$dir" "$dt" 8 2000000 timed "plain-$dt-0-A.tsv" > "trace-$dt-$arm.tsv"
        fi
    done
    for cap in 1 421 41040 41041; do
        for arm in A B; do
            "./$arm" "$dir" "$dt" 8 "$cap" plain > "cap-$dt-$cap-$arm.tsv"
        done
        cmp "cap-$dt-$cap-A.tsv" "cap-$dt-$cap-B.tsv"
    done
    cmp "cap-$dt-41040-A.tsv" "fits8-$dt-0-A.tsv"
    cmp "cap-$dt-41041-A.tsv" "plain-$dt-0-A.tsv"
    ./A "$dir" "$dt" 1 2000000 plain "fits8-$dt-0-A.tsv" > "serial-$dt.tsv"
done
```

For deterministic failures, use only the throwaway patched copy after
saving both binaries. The injected throw comes just after refilling an
extracted row and before publishing its new identity. This injection is
absent from the delivered patch and both benchmark arms.

```sh
cd "$src"
cp src/reconciliation/undated.cpp "$s/good.cpp"
sed '/row.token=next_token++;/i\
            if(std::getenv("PROBE_NUMERICAL")) throw Error(ExitCode::numerical,"Injected solve failure");\
            throw std::bad_alloc();
' "$s/good.cpp" > src/reconciliation/undated.cpp
cmake --build "$b" --target probe -j3
cp "$b/probe" "$s/fault"
cp "$s/good.cpp" src/reconciliation/undated.cpp
cd "$s"
for dt in dna aa; do
    dir="$data/floored-OG0000042-$dt"
    ./A "$dir" "$dt" 1 421 plain > "fallback-$dt.tsv"
    ./fault "$dir" "$dt" 8 421 plain "fallback-$dt.tsv" > "fault-$dt.tsv"
    if PROBE_NUMERICAL=1 ./fault "$dir" "$dt" 8 421 plain > bad.tsv 2> bad.log; then exit 1; fi
    test ! -s bad.tsv
    grep 'Injected solve failure' bad.log
    if ./B "$dir" "$dt" 8 421 fits8 > /dev/null; then exit 1; fi
    if ./B "$dir" "$dt" 8 1 plain "fallback-$dt.tsv" > mismatch.tsv; then exit 1; fi
    test ! -s mismatch.tsv
done
```

### Input and binary identities

Both inputs had the same `species.nwk`, `mapping.tsv` and floored
`start.nwk`. No further branch editing was performed. SHA-256 values
below identify the exact files. Binary hashes apply only to this build.

| File | SHA-256 |
|---|---|
| species.nwk | `c0d62df18cbf2edf51611a9bfaa5ed852b9a296d0fca21dcbbc918020c38ea18` |
| mapping.tsv | `0b4e85bd05a7cc7e1ccdc6e7f91ceeaa213e92799f39ed705befd10cddc3c6cd` |
| start.nwk | `a86c1ac6070569b8e4045407694f4c59c5c5266a93984b2493b31267d81e7c1b` |
| DNA alignment.fa | `457e0c225ba41af359130a31dbbab568a627540789b71a6652ef02b6b2493a34` |
| AA alignment.fa | `98269ff1557d73b732abd1f5db3204ceeb872ed6043104632b145bc8629106d6` |
| root_buffers.cpp | `ac802f34cf4a5619cd0e6890a6939474c00a871ba036ecedd0dfe46d3a80602e` |
| root_buffers.patch | `781b4a98747d14a16c29f79b5954034c0911a0fd353ba053be1d7bebb721e60e` |
| A | `e8648a8f17bd9f9263e84e91b94c10a78ac0e4e120530dcd7ace2c78893f7ed2` |
| B | `2301e9ddf1086be215564a4ba868be506ec87f23ca8aa7eb34938a246eecf964` |
