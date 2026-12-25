# Ordered Linux Release guard on Shirokane

25 December 2026 JST · aioi 0.1.61-dev · snapshot `08c625a9` · M1/M4/M6
[AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§2, 7–8, 12–13 · RQ-08–12, RQ-20

**The [trial patch](../../benchmarks/streamed_spr/ordered_release_include.patch) changes only CMake eligibility.**
The 132 production files match [`fc6f4930`](complex-checks-20261225.md).
All four earlier trials remain separate. The 21 specification files and manifest match.

## Diagnosis and scope

The reported Shirokane caller inherited `CXXFLAGS=-I/usr/local/include`.
The original guard required empty `CMAKE_CXX_FLAGS`, blocking
`AIOI_LG_BRANCH_PROFILE_RELEASE=1`. The [DNA trial](../../benchmarks/streamed_spr/dna_fit_isolated.patch)
needs both the DNA row and LG profile guards on x86. Its probe lacked
`combine_dna`. Unsetting `CXXFLAGS` in **both** arms gave
`CMAKE_CXX_FLAGS:STRING=`, the definition and the probe symbol.
Production alone has no `combine_dna`.

Empty flags still qualify. The only addition is literal `-I/usr/local/include`
with GCC 13 and `aioi_beagle_avx20`. [Beagle.cmake](../../cmake/Beagle.cmake)
enables this only on x86-64 with SIMD and compiler AVX support. Linux, GNU,
exact `-O3 -DNDEBUG`, sanitizers off and the Release generator expression
still gate the definition on `likelihood.cpp`. ARM filtering, FP options,
C++ checks, runtime AVX dispatch, fallbacks and models are unchanged.

CMake strips outer whitespace when initializing the cache. The guard compares
the cached string verbatim. Six Apple configures confirmed that both arms
kept the literal after unsetting the environment in existing builds.
Only fresh `env -u CXXFLAGS` builds had empty flags and ordered Apple transitions.

## Guard checks

Apply in a pristine scratch copy T. SHA-256 of the patch is
`ee23d1eddfb0245f9f3d0ef53418c68497f20a3175430c4b0739ea778acb078b`.
Two zero-fuzz applications reproduced the intended file without offsets.
`CMakeLists.txt` changed from `23173cf81224a076e05695fea5a081fe681f6ea6edf2dfc4dcdc39703e978205`
to `3f36b60eed311798e5d42e0b6900ce9f7f4a288fadab893197250e26e8752822`.

```sh
(cd "$T" && patch -p1 -F0 < "$PATCH")
{
  echo 'cmake_minimum_required(VERSION 3.20)'
  echo 'set(BUILD_TESTING ON)'
  sed -n '/^function(aioi_lg_branch_flags_allowed /,/^endif()$/p' "$T/CMakeLists.txt"
} > "$SCRATCH/guard.cmake"
test "$(grep -c '^    aioi_expect_lg_flags(' "$SCRATCH/guard.cmake")" -eq 11
cmake -P "$SCRATCH/guard.cmake"
```

All 11 configure assertions passed. They caught three scratch mutations
accepting only empty flags, any attached include or a prefix. No CTest was added.

A compiler-free CMake project included each actual guard block, reset the
source property between cases and evaluated its definitions with `file(GENERATE)`.
**712/712 matched** across 89 cases × two arms × Release, Debug, RelWithDebInfo
and MinSizeRel. A first harness reset left an empty list element and caused 84
string mismatches. Unsetting the property before each case fixed the harness.
The complete rerun had zero warnings.

* All 49 other strings stayed off, including split, repeated, quoted and
  padded includes, other paths, list separators, shell operators, substitution,
  newlines, extra options, fast math and sanitizer flags. These were data only.
* The nine original matches remained. Only three Release cases gained the
  definition, GCC 13.2 with testing on and off and GCC 13.3 with testing on.
  Changed Release flags, sanitizers, other platforms and compilers, other GCC
  majors and disabled AVX20 yielded no new matches.

## Portable control

macOS 27.0.1 arm64 · AppleClang 21.0.0 · CMake 3.31.8 · CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Run separately for pristine A
and T with the same explicit include to select the Apple scalar control.

```sh
CXXFLAGS=-I/usr/local/include cmake -S "$SOURCE" -B "$BUILD" \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_CPU_SIMD=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" -j 4 --output-on-failure
cmake --install "$BUILD" --prefix "$INSTALL"
"$INSTALL/bin/aioi" --version
"$INSTALL/bin/aioi" resources
```

Both passed **91/91 native tests** with no skips, the same 102 compiler
warnings and two CMP0054 developer warnings per arm. All 154 compile records
matched after normalizing scratch paths. The likelihood objects matched byte
for byte. The first A install lacked the license in its scratch source.
Restoring the bundled BEAGLE license to both copies gave successful fresh
installs and matching version and CPU resource reports.

## Exact 10,000-tip controls

The [archive](complex-inputs-20261225.md) matched SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Only the 20 named regular files were copied. All hashes matched the
[receipt](complex-linux-20261225.json). All 16 commands in `complex`,
`complexscan`, `complexhour` and `newhour` matched the [Linux recipe](complex-linux-20261225.md#reproduction).
Local runs used its DTLX ML command with the [Mac cap](complex-mac-20261225.md)
of 60,000 evaluations and 1,300 s. Each arm ran each input once with eight
requested threads, four reported and one fit worker.

| Input | Gaps | Boundary + main | Branch updates | Joint log likelihood | Tree SHA-256 prefix |
|---|---|---|---|---|---|
| Mosaic GTR+R4 | 553,856 | 45,000 + 15,000 | 2,890 | −6456054.956007948 | `8d07a08402555924` |
| Skew GTR+R4 | 554,419 | 44,999 + 15,001 | 2,883 | −6392274.293085606 | `1d99a6353a9e484a` |
| Mosaic LG+R4 | 275,518 | 45,000 + 14,999 | 3,007 | −5272859.52812152 | `e1c8739afc1df4da` |
| Skew LG+R4 | 274,985 | 45,000 + 15,000 | 2,973 | −5201163.908367171 | `dbb63127dd537c7c` |

All eight returned feasible `max-evaluations` stops (exit 6) with one final
verification each. All four pairs matched bytewise on trees with lengths,
four-row traces and quality tables. Run JSON, diagnostics and stdout matched
after normalizing paths, elapsed times and peak RSS, including scores,
parameters and 1,005 notices per run. All 76 counters and 82 phase call and
unwind counts matched. No convergence or timing claim follows.

Native GCC 13.2 Linux validation remains open. Compare A and T with the
original caller environment in both arms. Verify the compile definition,
runtime dispatch, work and outputs. Keep the clean pair separate.
Linux timings, integration and the five-method comparison follow independently.
