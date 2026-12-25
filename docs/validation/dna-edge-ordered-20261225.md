# Ordered DNA edge scores and derivatives

25 December 2026 JST · aioi 0.1.61-dev · M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15.2–15.3 · RQ-08–12

**Edge evaluation took 20.6–21.5% less time on Mac. Branch wall time
fell in 6/8 pairs.** A is production source `08c625a9`. B adds only the
[trial patch](../../benchmarks/streamed_spr/dna_edge_ordered.patch).
[Prior Linux results](complex-linux-20261225.md) cover `fc6f4930`.
Xeon performance of B remains open.

Production packs groups of eight sites once per coordinate and reuses
endpoint scores in Brent. B checks centers once, validates probabilities
and totals per packet and divides in SIMD lanes. It buffers 64 totals,
slopes and curvatures (1,536 stack bytes) before the scalar log loop.
Length zero uses four ordered outside × inside products per category.
State, category and site order stay fixed. Apple retains fused terms and
GNU x86 uses separate operations.

The [packing gates](complex-branch-adoption-20261225.md#safety-review)
require eight requested threads, ≥4,096 tips, shared incremental roots,
512–2,048 patterns divisible by eight, four positive rates and weights,
ordered floating point and no MAD, blocking or memory budget. B applies
to four-state FreeRate profiles including GTR+R4. Allocation failure,
nonfinite centers, positive distances ≤1e−8, spectral probabilities below
1e−9 and totals ≤1e−200 retain fallbacks. Zero-length derivatives, LG,
workers, budgets, selection, [fitting](dna-fit-isolated-20261225.md)
and [verification](dna-fit-branch-20261225.md) are unchanged.

## Capped branch searches

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8 Release,
CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`. Both
[inputs](complex-inputs-20261225.md) have 10,000 genes, 1,000 species
and 1,536 distinct DNA patterns. Mosaic has 553,856 gaps and skew
554,419. The input archive SHA-256 was
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
All ten extracted files matched the [receipt](complex-linux-20261225.json).

Run the [phase driver](dna-fit-branch-20261225.md#replay-driver) with
`32768 0` on each starting tree, GTR+R4, eight threads, reconciliation off.
One AB warm-up per input preceded BA, AB, BA, AB. Each block ran mosaic
then skew in fresh processes. No builds or tests overlapped this series.
Values are arm medians in seconds. Savings are medians of paired
100 × (1 − B/A). Timers overlap. RSS is the largest process peak in MiB.

| Phase | Mosaic A / B | Saved | Skew A / B | Saved |
|---|---:|---:|---:|---:|
| Edge evaluation | 0.2032 / 0.1601 | 21.5% | 0.2060 / 0.1616 | 20.6% |
| Derivatives | 0.1624 / 0.1486 | 9.9% | 0.1586 / 0.1455 | 7.4% |
| Endpoint checks | 0.0594 / 0.0315 | 47.3% | 0.0597 / 0.0315 | 46.9% |
| Brent | 0.1454 / 0.1303 | 10.7% | 0.1478 / 0.1317 | 9.8% |
| Branch wall | 1.396 / 1.417 | 4.9% | 1.462 / 1.453 | 5.8% |
| Branch CPU | 2.690 / 2.768 | 2.0% | 2.972 / 2.980 | 2.1% |
| Process wall | 2.434 / 2.489 | 2.5% | 2.559 / 2.531 | 3.9% |
| Process CPU | 3.725 / 3.832 | 1.3% | 4.042 / 4.061 | 1.5% |
| Peak MiB | 2706 / 2706 | | 2707 / 2707 | |

Each of the first four timers improved in 8/8 pairs. Branch wall and CPU
each improved in 6/8. Paired branch wall savings were +11.3, −10.7, +5.5,
+4.2% on mosaic and +7.9, +12.4, −3.4, +3.6% on skew. In the two losses
verification grew by 189 and 93 ms. The mosaic arm medians reverse the
paired result. All ten pairs including warm-ups matched bytewise on scores,
lengths, tree and trace, with equal counters and phase calls. Both hit
32,768 evaluations. Mosaic accepted 1,537 updates at −6471952.937190
and skew 1,544 at −6403190.942187.

## Isolated scoring

A scratch wrapper around `BranchTrials` saved the first profile and
every seventh thereafter, plus each call type, length and result bits.
The fitted control used skew's start and A's frequencies, exchangeabilities,
rates and weights at 655,360. Each fresh process loaded the profiles,
then repacked every coordinate and checked every result during replay.
Six pairs per input alternated AB / BA. Each process warmed up once
and timed five passes. Values are medians of process medians in ms.
Peak MiB includes the replay corpus.

| Input | Profiles | Scores / derivatives | Wall A / B | CPU A / B | CPU saved | Peak A / B |
|---|---:|---:|---:|---:|---:|---:|
| Mosaic | 220 | 2446 / 1711 | 52.71 / 45.59 | 52.61 / 45.47 | 13.7% | 153.27 / 153.20 |
| Skew | 221 | 2473 / 1628 | 52.27 / 44.50 | 52.11 / 44.43 | 14.4% | 153.92 / 153.89 |
| Skew fitted | 229 | 2549 / 1685 | 55.17 / 47.36 | 54.69 / 47.04 | 14.3% | 159.45 / 159.45 |

All 12,492 calls matched on every pass. Wall and CPU fell in 18/18 pairs.
Separate counters confirmed 668/670 fast zero scores, 6,786/6,798 fast
positive scores and 5,024/5,024 derivatives. Two mosaic zero totals and
12 short fitted probes took the old path. Pilots comparing 64 with 128
sites and 128 with full-profile totals differed by under 1% in median
paired CPU. The smaller batch limits stack use.

## Positive-transfer CLI

Replay the [Linux CLI command](complex-linux-20261225.md#reproduction) with
`dna`, `GTR+R4`, DTLX ML, automatic η, eight threads, seed 0,
`WALL=1300`, the caps below and a fresh output directory each time.
These initial checks ran once per arm without warm-up. Order was A mosaic,
A skew, A skew longer, B skew, B mosaic, B skew longer. Builds and tests
overlapped parts of this series. Wall spans launch to exit. CPU is user
plus system and RSS is peak MiB from `wait4`.

| Case and cap | Wall s A / B | CPU s A / B | MiB A / B | Updates | Joint | Tree SHA-256 prefix |
|---|---:|---:|---:|---:|---:|---|
| Mosaic 350,000 | 68.37 / 66.78 | 73.26 / 74.92 | 3222 / 3377 | 16,958 | −5614570.203122 | `2abaf00fb61c6976` |
| Skew 350,000 | 28.18 / 82.85 | 54.57 / 75.38 | 3383 / 3369 | 16,903 | −5571680.004840 | `d40c114595c9ac55` |
| Skew 655,360 | 139.26 / 65.93 | 250.58 / 208.70 | 3472 / 3461 | 32,498 | −4926210.949369 | `65767e7430281997` |

Verification rose from 8.83 to 39.56 s on short skew and fell from
51.08 to 16.13 s on longer skew. A repeat at 350,000 without concurrent
builds or tests ran BA warm-up then AB, BA, AB. Wall seconds were
29.22 / 24.50, 30.36 / 25.47 and 34.20 / 31.08. Paired savings were
16.1% wall, 8.6% CPU (59.96 / 52.59 s medians) and 18.1% branch wall.
Peaks were 3,393 / 3,403 MiB. Edge evaluation plus derivatives saved
0.814, 0.735 and 0.430 s. Unchanged verification saved 1.72–3.63 s.
Load and worker scheduling limit attribution of the larger differences.

All 14 CLI runs returned feasible partial results at the evaluation cap
(exit 6, T = 0.1, η = 0, no root scan). The longer search accepted two SPR
moves. Trees with lengths, four- or eight-row traces and quality tables
matched bytewise. Scores, models, stage budgets, 76 counters, 82 phase
call counts, 1,005 notices and verification matched. Only the executable
path, timing and RSS varied in run and diagnostic JSON.

NumPy 2.3.5 independently rebuilt Q from frequencies and exchangeabilities,
diagonalized the reversible matrix and pruned every uncompressed site
with gaps allowing all four states. Absolute sequence score differences
in table order were 1.21 × 10⁻⁸, 2.05 × 10⁻⁸ and 4.66 × 10⁻⁹.

## Build and checks

Use fresh scratch copies and separate build directories. Apply only to B.
Set `BEAGLE` to the pinned source and `PATCH` to the absolute patch path.

```sh
(cd "$SOURCE" && patch -p1 -F0 < "$PATCH")
cmake -S "$SOURCE" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure --no-tests=error --parallel 4
"$BUILD/aioi_edge_exact_tests"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
c++ -std=c++20 -O3 -DNDEBUG -I"$SOURCE/include" phase.cpp \
  "$BUILD/libaioi_core.a" -L"$BUILD/lib" -lhmsbeagle \
  -Wl,-rpath,"$BUILD/lib" -o "$BUILD/phase"
"$BUILD/phase" "$DIR" 32768 0
```

* Patch SHA-256 `2a7a6e791893339655c24138f5732169e6ec79030a10ff2273afee809c233362`.
  A one-sided context hunk failed during drafting. The final patch has
  six hunks with exact coordinates in both directions. Application and
  reversal matched all 227 files with zero offsets or fuzz.
  Both application orders with the fit patch produced identical source and
  tests. Applying fit first shifts the scoring hunks and leaves a patch
  backup on macOS. All 21 specification hashes matched.
* Both builds passed 86/86 native CTests with 102 identical compiler
  warnings and one CMake CMP0054 developer warning each.
  Edge checks rose from 36,240 to 36,769. Tests cover repeats, gaps, ambiguity,
  511–2,056 patterns, nonuniform GTR, tiny rates, late cancellation,
  impossible totals and invalid centers. GTR scratch held 30,720 doubles
  at 1,536 patterns.
* Focused Release ASan/UBSan on the likelihood translation unit and
  drivers passed the edge suite, 5,280 randomized checks and all three
  profile replays. An unpacked Apple control and ordered `-O2` also
  passed the edge suite and randomized checks. A scratch noncontracting
  build initially mixed Apple's fused LG reference with unfused packets.
  Using `-ffp-contract=off` consistently and the scalar LG reference
  resolved the one-bit LG difference. All 36,769 checks and both initial
  profile replays matched the unpacked arithmetic.
* With the packed gate forced, AppleClang x86-64 cross-compilation emitted
  ZMM instructions, two vector divides in DNA derivatives and no fused
  multiply-add in either DNA kernel. Native GCC 13 Xeon runs, full
  reference testing, integration and the five-method comparison remain
  separate. Use default SIMD on AVX-512F with contraction off and check
  dispatch and equivalence before assessing Linux speed.
