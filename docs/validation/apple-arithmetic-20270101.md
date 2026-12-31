# Apple universal Release arithmetic, 2027-01-01

## Reproduction (RQ-12, T-B02)

Darwin 27.3.0 arm64, Apple Clang 21.0.0, CMake 3.31.8, Make 3.81 and
local BEAGLE `615c85312953c7febffc0d79b213d060e5302412`. Use absolute
paths and a fresh external build directory for each configuration.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_SYSTEM_NAME=Darwin \
  -DCMAKE_SYSTEM_PROCESSOR=x86_64 '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' \
  -DAIOI_ENABLE_CPU_SIMD=OFF
cmake --build "$BUILD" -j 8
ctest --test-dir "$BUILD" -j 4 --output-on-failure --no-tests=error
```

The [original run](lg-fit-20270101.md#equivalence-and-limits) passed
103/107. A replays its global flag with the extended tests. To reproduce
A in a separate copy, insert `set(aioi_x86_fp_options -ffp-contract=off)`
before `target_compile_options(aioi_beagle PUBLIC …)` in `cmake/Beagle.cmake`.
B uses the corrected policy. Native omits the last four configure options.
All suites ran on arm64.

| Release configuration | Passed |
| --- | ---: |
| A, universal SIMD off | 102/107 |
| B, universal SIMD off | 107/107 |
| B, native defaults | 107/107 |
| B, native options plus `'-DCMAKE_OSX_ARCHITECTURES=x86_64;arm64'` | 107/107 |
| B, reproduction command with `arm64;x86_64h` and default SIMD | 107/107 |

A failed `sequence_candidate_correctness`,
`spr_boundary_lg_certificates`, `edge_exact_regression` and
`large_native_workspace_correctness`. The new `sequence_branch_correctness`
assertion also failed. With default contraction the 16-tip W/X LG+R4 screen
accepts rate 0.73913043478260876 at 3.25e−15, retains 1 at
3.5e−15 and repeats the first result on a warm retry.

## Per-slice controls

Replay `compile_commands.json` entries with `-###` and inspect each cc1
triple and contraction mode. A forced `off` on both slices while likelihood,
SPR and NNI enabled ordered Apple transitions. B kept arm64 at `on` and
x86 at `off` across 136 commands for linked targets (137 with AVX20).
B’s universal x86_64 matched all 56 core and BEAGLE objects in A byte for
byte. Its arm64 matched native except for the SIMD-disabled plugin. Both
SIMD-enabled universal builds matched all 56 native arm64 objects.

For these controls replace the architecture list and omit the SIMD option.

| Architecture list | Contraction suppression | CPU plugin |
| --- | --- | --- |
| `x86_64`, `x86_64h`, `x86_64;x86_64h` | Global | AVX20 factory linked |
| `arm64;x86_64h`, `arm64;x86_64;x86_64h` | One `-Xarch_` pair per x86 slice | NEON marker on arm64 only |

The first fix missed Haswell because `-Xarch_x86_64` matches only that
exact slice. With `-S -gline-tables-only`, the centered update in
`likelihood.cpp` changed from `vfmadd213pd/sd` to separate multiply and
add on `x86_64h`. Arm64 retained `fmadd` and `fmla`. The CLI and branch
test linked for all three x86 configurations. Each slice in the combined
x86 build matched all 57 objects from its single-architecture build.
The host rejected x86 execution with “bad CPU type”.

A cached positive AVX probe did not enable x86 sources in a mixed build.
Use a fresh build directory when switching architectures. Switching from
`x86_64h` to `arm64;x86_64h` within one second under Make 3.81 reused
the stale plugin object and failed at link time. Rebuilding the plugin
with `--clean-first` passed, as did a switch across seconds and a retry.

## Paired fits and CLI

Follow the [LG fit procedure](lg-fit-20270101.md#reproduction) with
Python 3.9.6, seed 422, 128 genes, 32 species and the one-worker probe
at 256 evaluations. Run an excluded AB warmup then AB, BA, AB, BA.
Repeat in reverse order. Medians cover eight serial pairs. Native
controls compare default builds before and after the Haswell correction
with identical core and BEAGLE objects.

| Fit | CPU seconds before → after | Wall seconds before → after | Faster after, CPU / wall |
| --- | ---: | ---: | ---: |
| Universal SIMD off, LG | 3.3558 → 3.3354 | 3.3592 → 3.3400 | 5 / 4 |
| Universal SIMD off, GTR | 0.1450 → 0.1349 | 0.1452 → 0.1351 | 8 / 8 |
| Native LG | 0.5869 → 0.5873 | 0.5880 → 0.5885 | 3 / 2 |
| Native GTR | 0.1340 → 0.1327 | 0.1342 → 0.1329 | 5 / 5 |

Universal median CPU changed by −0.61% for LG and −6.96% for GTR. The LG
and native timing ranges overlap. Every probe exited 0, charged 256 trials
and matched its independent score. All corrected outputs matched native
byte for byte except clocks, including fitted parameters. Universal LG
changed from −39612.510100629195 to −39612.51011595369 and GTR from
−68903.92564770335 to −68903.92564772836.

For the same note’s DTLX CLI, use 32 genes, eight species and
`--max-evaluations 12000`. Both models returned 6 (evaluation limit).
A used 12,000 evaluations for LG and 11,999 for GTR. B and native used
12,000 for both. Their trees, search traces, model exports and quality
tables matched byte for byte. Run JSON, diagnostics and stdout matched
except elapsed seconds and peak RSS. Each universal binary successfully
read both versions’ exports via `--initial-model-file` for both models.
All eight restarts returned 6 and left the original files unchanged.
