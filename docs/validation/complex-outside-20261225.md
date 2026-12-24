# LG outside updates · 2026-12-25 JST

Isolated trial for aioi 38265562, 0.1.61-dev with the adopted root change.
AIOI_SPEC v0.3.0 M1/M4/M6, RQ-08–12, §§7, 8, 12 and 13.

**Profile replay CPU fell 27–30%. The patched CLI took longer in all
six reduced comparisons.** Xeon savings remain unverified.

## Change

Xeon 6966P-C jobs 137130645.3/.4 spent 665.2/665.9 s of 1,115.2/1,102.4 s
in branch optimization on `edge_outside`. This includes assembly. The local
skew-AA run reused 52,018 messages and built 2,522 for 1,646 profiles.

The caller pins compact tips and queues cache misses in token order.
Each slice follows the path through assembly with four contiguous
categories. A 64-slot table per category and slice reuses matching tip
and internal projections for one matrix. Collisions recompute. Gaps retain
full masks. Outside factors and scales stay site-specific. Dot products
retain input order.

* Linux x86-64 GCC 13 uses five AVX vectors across 20 states and one
  dispatch per edge on the eight-thread team. Use default Release flags
  with CPU SIMD enabled. Missing AVX and builds defining `__FMA__`
  use the original path.
* AppleClang 21 arm64 keeps the original contraction order and runs the
  queue serially. On 1,536 skew-AA edges, 1/2/4/8 workers took
  0.63/0.84/1.20/1.28 s CPU and 1.13/2.74/1.31/1.48 s wall
  as medians of three warm passes per setting.
* Admission requires incremental shared-root sweeps, eight requested
  threads, ≥4,096 tips, 513–2,048 patterns, LG+R4 with positive rates,
  normal FP controls and ≤63 edges to fit the tip bank. Blocking, memory
  or CPU limits, packed cherries, other builds and worker setup failure
  retain the old path. Trials, selection, verification and rollback are unchanged.

## Measurements

Shared macOS 27 arm64, AppleClang 21.0.0, CMake 3.31.8 Release, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Input SHA-256 matched
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
All four starts have 10,000 tips, 1,000 species and gaps. Values give
baseline → patch.

A scratch C++ driver used `-fno-access-control` to enter a shared incremental
branch scope with default LG+R4 and eight requested threads. It reused one
`EdgeLikelihood` for `prepare_edge_likelihood` on the first 2,048 postorder
edges at fixed lengths. Four processes in baseline–patch–patch–baseline
order each ran one warmup and four timed passes. Medians cover eight passes
per arm. Profile wall and process CPU include mixture setup. Peak RSS
includes the resident workspace.

| Input | Built / reused | Outside s | Profile wall s | CPU s | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|
| skew-aa | 3,101 / 61,817 | 2.142 → 1.913 | 2.240 → 2.014 | 1.102 → 0.800 | 5,447 → 5,481 |
| mosaic-aa | 3,101 / 56,997 | 1.608 → 0.854 | 1.704 → 0.913 | 1.060 → 0.742 | 5,480 → 5,480 |

CPU ranges were disjoint within each input. Outside savings of 11% and
47% were noisy. Skew ranged from 1.85–2.28 to 1.44–2.48 s and mosaic
from 0.97–2.24 to 0.76–1.24 s.

### Ordinary inference

The pilot cap dropped from 655,360 to 32,768 evaluations for local tests.
First pairs overlapped other checks. Fresh AA pairs ran separately,
baseline first for skew and patch first for mosaic. All runs reached the
limit before SPR, verified the final state and exited 6 with 1,005 notices.
Work lists evaluations / profiles / verified updates. CLI CPU and peak
RSS come from child process resource usage.

| Input and pair | Work | Outside s | Branch s | Wall s | CPU s | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| skew-aa first | 32,767 / 1,646 / 1,624 | 2.25 → 1.66 | 18.24 → 18.58 | 42.86 → 59.31 | 52.82 → 48.70 | 5,561 → 5,520 |
| mosaic-aa first | 32,768 / 1,681 / 1,656 | 1.87 → 1.92 | 15.24 → 16.60 | 35.68 → 61.21 | 48.36 → 47.19 | 5,564 → 5,564 |
| skew-dna first | 32,768 / 1,575 / 1,565 | 0.57 → 1.27 | 4.04 → 9.12 | 15.10 → 41.15 | 27.10 → 30.71 | 3,387 → 3,272 |
| mosaic-dna first | 32,768 / 1,572 / 1,563 | 0.59 → 1.11 | 3.70 → 10.02 | 26.88 → 49.04 | 30.69 → 30.40 | 3,385 → 2,788 |
| skew-aa fresh | 32,767 / 1,646 / 1,624 | 2.78 → 2.07 | 19.00 → 19.22 | 53.62 → 58.77 | 52.64 → 50.09 | 5,562 → 5,570 |
| mosaic-aa fresh | 32,768 / 1,681 / 1,656 | 1.77 → 1.38 | 14.32 → 15.06 | 35.63 → 48.31 | 43.37 → 47.95 | 5,464 → 5,563 |

In fresh skew and mosaic AA pairs, outside time fell 25.5% and 22.0%
while total wall rose 9.6% and 35.6%. Coordinate verification added
1.14 and 0.30 s.
Final verification rose 2.68 and 9.69 s. These phases use unchanged
algorithms. Even DNA, outside the gate, varied widely. Shared load
limits attribution. Recheck complete sweeps on the target before adoption.

The branch-labelled trees, traces and quality tables matched byte for
byte. Run and diagnostic JSON matched after normalizing executable and
output paths, clocks and peak RSS. All 82 phase call counts and 76 work
counters matched per input.

## Reproduction and checks

Use fresh scratch trees and output folders. Apply with
`patch -p1 -F 0 < benchmarks/streamed_spr/complex_outside.patch`.
For each extracted `DIR` use `aa` and `LG+R4` for 768 sites or
`dna` and `GTR+R4` for 1,536 sites.

```sh
cmake -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$B" --parallel 4
ctest --test-dir "$B" --parallel 4 --output-on-failure
"$B/aioi" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 32768 --max-rounds 100000 --max-wall-seconds 1300 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 --freerate-scale-step off
```

* Native Release passed 86/86 before and after. The new 4,096-tip,
  513-pattern LG case compares one and eight requested threads.
  Clean builds emitted the same 102 compiler warnings. The version test
  reported the existing CMP0054 warning.
* With `AIOI_ENABLE_REFERENCE_TESTS=ON`, 13 tests failed on imports.
  The full rerun passed 106/106 with offline packages, Python 3.12.16,
  NumPy 2.3.5, SciPy 1.18.1, jsonschema 4.26.0 and DendroPy 5.1.3.
  Some versions differ from CI pins. One Linux GNU time subtest
  self-skipped on macOS.
* For each AA start, 1,024 profiles matched byte for byte including
  partials, coefficients, scales, mixture arrays, scores and derivatives.
  A scratch build forcing eight Apple workers also matched. Both matched
  33 profiles on a ladder spanning depths 62–64 and 70, worker and length
  changes, restoration, CPU limits and zero rates.
* ASan/UBSan on the extracted kernel matched 1,468,248 doubles against
  scalar calculations across eight slices including a 125-step queue,
  signed zeros, subnormals and collisions.
* AppleClang cross-compiled the translation unit for macOS x86-64 with
  the AVX gate forced. Cross-compiling just the projector for Linux
  x86-64 emitted five packed multiplies and five packed adds per input
  without FMA. Neither ran here. GCC 13.2 dispatch and Xeon timing need
  native validation.
* Applying `complex_fit.patch`, `complex_branch.patch` and this trial
  in that order or the reverse gave identical source and tests with zero
  fuzz. All 21 specification hashes matched. The parent run covers
  integration and the five-method comparison.
