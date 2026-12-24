# Ordered branch trials on complex families · 2026-12-25 JST

Isolated trial for aioi 0.1.61-dev, source 2db9fa93 with df48b72c fixtures.
AIOI_SPEC v0.3.0 M1/M4/M6, RQ-08–12, §§7, 8, 12 and 13.

Replaying ordered branch trials saved 24–49% CPU on this Mac. The one
full CLI pair took longer with the patch. A speedup for a complete sweep
or for the target Xeon remains unproven.

## Diagnosis and change

The supplied Xeon 6966P-C profiles 137130527.1/.2 attributed about
22.6 s of 47.62/48.55 s in branch optimization to edge scores and
derivatives. Verification cost another 13.78/15.25 s. In the first local
skew-DNA sweep, all 2,823 sampled positive trials cleared the
probability threshold. An edge served about 19 trials before the next update.
The two-site DNA kernel gathers strided values every trial. The existing
x86 LG kernel transposes each coefficient block on every trial.

The patch transposes coefficients and category scales once per coordinate.
Eight sites advance together, retaining state and category order, the
scalar site reduction and the original log and division operations.
AppleClang 21 arm64 preserves the contracted scalar terms, including the
last four LG terms. The GNU 13 x86-64 path targets AVX-512F with
`-ffp-contract=off`. Four and sixteen sites both cost more CPU in local
pilot replays on skew-DNA and a 64-profile mosaic-AA subset.

Only eight-thread incremental shared-root sweeps without MAD, blocking
or a memory budget qualify. Other gates include at least 4,096 taxa,
512–2,048 patterns divisible by eight, four positive FreeRate categories,
DNA or LG, the ordered floating-point environment and supported builds.
The sweep owns one reusable buffer, 240 KiB for DNA and 504 KiB for LG
here. Only the current edge can use the buffer. Allocation failure,
short or zero distances, cancellation, small totals and invalid centers
retain the existing path. Search order, Newton and Brent tests,
evaluation charges, verification and rollback are unchanged.

## Measurements

All 20 input files matched the archive with SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
Each start has 10,000 tips and 1,000 species, with gaps and 1,536 DNA
or 768 protein patterns. Local runs used the supplied plan on a shared
macOS 27.0.1 arm64 host, AppleClang 21.0.0.21000334, CMake 3.31.8 Release and
CPU BEAGLE `615c8531`. Matched cluster runs, integration and the
five-method comparison are separate.

Baseline instrumentation saved the first profile and every 127th
thereafter across sweeps. A scratch-only recorder in the optimizer wrote
the edge ID, original length, every actual evaluation or derivative
call, trial length and raw returned doubles. The replay loaded the
sampled profiles before timing and ran all recorded calls in order,
including endpoint probes and fallbacks. Both arms checked each returned
bit against the capture. Candidate times include rebuilding the packed
buffer at each coordinate. The recorder and replay driver were local
measurement tools. The patch contains the kernel and regression tests.

Three baseline–patch–patch–baseline cycles per input gave
six fresh processes per arm. Each process warmed up once and timed three
passes. Medians below cover 18 passes per arm. Wall and process CPU are
in ms per pass. Peak RSS in MiB includes the replay corpus. Measurements
are within rows only. The replay is single-threaded, like these calls
inside the eight-thread search.

| Input | Profiles / coordinates | Scores / derivatives replayed | Wall ms | Wall saved | CPU ms | CPU saved | RSS MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| skew-dna | 259 / 32,877 | 3,130 / 1,665 | 290.0 → 198.8 | 31.5% | 92.1 → 69.3 | 24.8% | 179.9 → 180.5 |
| mosaic-dna | 261 / 33,100 | 2,888 / 1,659 | 104.1 → 71.5 | 31.2% | 79.4 → 60.5 | 23.8% | 181.2 → 181.9 |
| skew-aa | 278 / 35,263 | 2,735 / 1,687 | 151.3 → 83.7 | 44.7% | 151.3 → 83.7 | 44.7% | 415.3 → 416.4 |
| mosaic-aa | 277 / 35,103 | 2,992 / 1,652 | 376.6 → 135.2 | 64.1% | 171.6 → 87.9 | 48.8% | 413.9 → 415.4 |

All 18,408 sampled calls matched bit for bit on every pass. An untimed
audit confirmed 17,322 packed calls and fallback on 1,075 zero and
11 short lengths. Comparing adjacent process medians, the patch used
less CPU in 24/24 pairs and less wall time in 23/24. One mosaic-AA pair
took 65% longer despite using 41% less CPU.

The skew-DNA CLI pair matched all 582,725 trial records, 32,877 ordered
coordinates with their original lengths, sampled profiles, branch-labelled
tree and search trace byte for byte. Both performed 32,499 coordinate
verifications, accepted 32,498 branch updates and
returned objective −4926210.949368796 with identical model, scores,
search fields and warnings. Whole-process time rose from 157.04 to
394.85 s wall and 294.10 to 324.52 s CPU, with peak RSS 2,823 to
2,674 MiB. Branch time rose from 85.10 to 225.75 s. These were separate
capture runs with different competing loads. At 20 s in the first sweep,
process CPU was 32.35 versus 11.88 s. Edge scoring plus derivatives
rose from 17.52 to 27.65 s, verification from 50.34 to 161.41 s and
model fitting from 52.76 to 115.61 s. Packing happens outside the edge
timers, so use total branch time to assess the complete change.

All CLI captures stopped at 655,360 evaluations before the main SPR
search, with final verification and 1,005 notices each. These are
single budget-limited runs. Only skew-DNA has a local CLI pair.

| Baseline | Wall s | CPU s | RSS MiB | Updates |
|---|---:|---:|---:|---:|
| skew-dna | 157.04 | 294.10 | 2,823 | 32,498 |
| mosaic-dna | 209.61 | 262.07 | 3,415 | 32,705 |
| skew-aa | 444.29 | 1390.53 | 5,570 | 34,312 |
| mosaic-aa | 902.41 | 1617.51 | 5,435 | 34,231 |

## Reproduction and verification

Use an unpatched build and a separate pristine scratch copy for the patch.
Give each build a fresh `B` and each run a fresh `OUT` directory. Set
`BEAGLE` to the pinned source. On Linux set `CXX=g++-13` in the environment
and use the default SIMD flags on AVX-512F hardware. Avoid `-march=native`
as the x86 gate excludes builds defining `__FMA__`. Keep CPU placement
and limits identical. Run the first line only in the candidate copy.

```sh
patch -p1 -F 0 < benchmarks/streamed_spr/complex_branch.patch
cmake -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$B" --parallel 4
ctest --test-dir "$B" --parallel 4 --output-on-failure --no-tests=error
"$B/aioi_edge_exact_tests"
"$B/aioi" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 655360 --max-rounds 100000 --max-wall-seconds 1300 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 --freerate-scale-step off
```

The patched edge test should print 10,240 GTR and 43,008 LG scratch
doubles on eligible builds. Zero means fallback. These counts check
packing in the test fixture. They do not measure CLI dispatch.

Set `DIR` to each input folder and use `dna` with `GTR+R4` or `aa` with
`LG+R4`. Check exit status, stop reason, work counts, fitted model,
scores, branch-labelled tree and search trace before comparing timings.
Exit 6 indicates a budget-limited partial result.

The patch applied with zero fuzz and reproduced the tested source and
test files exactly. The baseline passed 86/86 native tests.
The freshly patched copy with benchmark targets passed 91/91, including
36,240 bitwise edge checks. The added checks cover buffer reuse, zero and
short distances, late cancellation, an unusable mixture, zero rates and
uncached profiles. Both builds emitted the same 102 compiler warnings.
The installed version and CPU resource checks passed with one CMake
CMP0054 developer warning. All 21 specification hashes matched.
A fresh replay linked to the tested Release library repeated all 18,408
comparisons with zero mismatches. It is excluded from the timing table.

A scratch build ran the noncontracting arithmetic on arm64 against
unpacked scores and derivatives with `-ffp-contract=off`. It matched all
four replays. ASan and UBSan on that likelihood translation unit and
the test drivers passed the edge suite and all replays. An AppleClang
x86-64 cross-compile with the platform gate selected emitted ZMM
instructions and no FMA in all four kernels. Linux GCC execution,
performance and dispatch remain to be verified.

All 116 reference-enabled Release CTests passed across runs. The first
run passed 102. Nine lacked jsonschema and five lacked SciPy. With offline
packages staged in scratch, `ctest --rerun-failed` passed 13/14 including
AA and FreeRate. Adding DendroPy resolved the last import. The MSC eta
rerun passed 36 profile checks and six score replays. One Linux GNU time
subtest skipped on macOS.

The reruns used Python 3.12.16, NumPy 2.3.5, jsonschema 4.26.0,
SciPy 1.18.1 and DendroPy 5.1.3. NumPy, jsonschema and DendroPy differ
from the CI pins. To repeat the suite, configure a separate build with
`-DAIOI_ENABLE_REFERENCE_TESTS=ON` and `-DPython3_EXECUTABLE="$PYTHON"`,
then build and run the full CTest command above.
