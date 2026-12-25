# Apple LG outside dispatch · 2026-12-25 JST

**Enable the LG outside change within its AppleClang 21 arm64 Release gate.**
A includes the fit and branch patches. B adds only the outside patch.
B reduced `edge_outside` wall time by 28.4–33.8% in all six pairs.
Branch wall and estimated branch CPU also fell in every pair. The median
paired saving was 0.417 s outside and 0.393 s for the whole CLI. Results
support this path on the tested workloads. Full-search speed remains open.

Keep the serial outside queue for eligible eight-thread shared-root LG+R4
sweeps. It reuses sibling projections while retaining site-specific scales.
Keep the existing guards, including ≥4,096 tips, 513–2,048 patterns and
paths of at most 63 edges. Only B contained the `LgOutsidePath` kernel. The CLI
counts profiles but does not identify individual dispatch hits.

## Paired timings

Each block ran skew then mosaic in fresh, sequential processes. An AB warmup
per input preceded AB, BA, AB measured blocks. Only the 12 measured runs
enter the timings. Cells show A → B seconds even in BA order. Percentages
are medians of the three within-pair changes, 100 × (B/A − 1).

| Input and order | Outside wall | Branch wall | Branch CPU ≈ | CLI wall | CLI CPU |
|---|---:|---:|---:|---:|---:|
| skew-aa 1 AB | 1.425 → 1.010 | 5.815 → 5.507 | 19.142 → 18.872 | 20.270 → 20.338 | 43.246 → 43.592 |
| skew-aa 2 BA | 1.406 → 0.999 | 5.742 → 5.364 | 19.020 → 18.687 | 21.906 → 19.659 | 44.669 → 42.612 |
| skew-aa 3 AB | 1.419 → 1.000 | 5.741 → 5.350 | 19.186 → 18.627 | 19.963 → 19.641 | 42.962 → 42.532 |
| Median paired change | -29.1% | -6.6% | -1.8% | -1.6% | -1.0% |
| mosaic-aa 1 AB | 1.423 → 1.018 | 5.620 → 5.302 | 17.818 → 17.573 | 20.305 → 20.004 | 42.918 → 42.611 |
| mosaic-aa 2 BA | 1.457 → 1.008 | 5.744 → 5.255 | 17.997 → 17.396 | 20.342 → 19.877 | 42.907 → 42.289 |
| mosaic-aa 3 AB | 1.538 → 1.018 | 9.172 → 5.351 | 19.612 → 17.383 | 24.738 → 20.265 | 44.975 → 42.576 |
| Median paired change | -30.8% | -8.5% | -3.3% | -2.3% | -1.4% |

`edge_outside` includes assembly within `branch_optimization`. Both timers
measure inclusive wall time. The CLI exposes no outside CPU timer.
Branch CPU sums process CPU differences from `initial` to `branches` in
both searches. The combined wall duration of those progress intervals
matched the branch timer within 0.81 ms per run. CLI wall spans launch
through exit. CLI CPU is user plus system time from `wait4`. Median peak RSS was
5,569 → 5,567 MiB.

One-minute host load averaged 7.94 for A and 8.01 for B, ranging from
6.70 to 9.43 across both arms. Samples cover each start, exit and five-second
interval from 08:58:56 to 09:03:03 JST on the shared Mac.
CLI wall and CPU fell in 5/6 pairs, with median paired reductions of 1.95%
and 1.22%. In skew 1, time outside branch optimization rose 0.376 s,
outweighing a 0.308 s branch saving. Two larger gains included time saved
in unchanged code. Final verification fell 1.661 s in skew 2 and coordinate
verification fell 3.194 s in mosaic 3. Coordinate verification rose
0.025–0.128 s in the other five pairs. All pairs are retained.

The [earlier 32,768-evaluation trial](complex-outside-20261225.md) saw slower
CLI runs under heavy sharing despite faster outside work in both fresh AA
pairs. Its shorter searches, different baseline and replay CPU measurements
are separate from this comparison.

## Matched work and results

Each gapped alignment has 10,000 sequences, 1,000 species, 768 sites and
768 patterns. All starting branches were positive and varied. Both builds
used eight requested threads and the native shared double backend.
All 16 processes verified the final state once and exited 6 at
`max-evaluations` before SPR. No run failed or reached the 1,800 s outer
limit. The cap splits 45,000 / 15,000 between the DTLX boundary and main
searches. Trials reserve one evaluation for verification, leaving one
unused on mosaic.

| Input | Evaluations | Profiles | Verified updates | Outside built / reused | Joint log likelihood | Tree SHA-256 prefix |
|---|---:|---:|---:|---:|---:|---|
| skew-aa | 60,000 | 3,018 | 2,973 | 4,584 / 93,666 | −5,201,163.908367171 | `dbb63127dd537c7c` |
| mosaic-aa | 59,999 | 3,053 | 3,007 | 4,617 / 85,726 | −5,272,859.528121520 | `e1c8739afc1df4da` |

Across all eight runs per input, branch-labelled Newick, ordered search
traces and quality tables matched byte for byte. Stdout, run and diagnostic
JSON matched in full after replacing executable and output arguments,
elapsed times and peak RSS. This includes all 1,005 notices and eight null
conditional rate points. All 82 phase call and unwind counts and 76 work
counters matched. Periodic progress samples varied. Each score delta
matched the change from the preceding record. All 16 ordered nonperiodic
events agreed per run after accounting for sampling, clocks and memory.

## Reproduction

aioi 0.1.61-dev, snapshot `222fd625`, AIOI_SPEC v0.3.0 §§7–8, 12–13, 16.2,
RQ-08–12. Shared macOS 27.0.1 arm64, 12 logical CPUs, Clang native target
`apple-m2`. Both Release builds used AppleClang 21.0.0, CMake 3.31.8,
C++20, default SIMD and CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.

Apply each combined patch with `patch -p1 -F 0 -f` to a fresh extraction
of the pre-root archive. These SHA-256 values matched.

| Artifact | SHA-256 |
|---|---|
| `07568a43` source | `07f564cf3d93df37283dfa12c1d7a2337e75a8bf5bbd3dc507cdbc83ecf11b6a` |
| A, harder | `a3b78e987ff6e19153c12cf738c8656e8a4019980afa2055db04af062070985e` |
| B, confirm | `4912fd9bc89ead8c54c696d73b4f0a7a65ecef2f766aae14db611ac127aeada3` |
| [Inputs](complex-inputs-20261225.md) | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |

Each inventory matched all ten changes with zero patch fuzz. Of 1,693 files, only
`src/sequence/likelihood.cpp` and `tests/unit/large_native_workspace_tests.cpp`
differed. Applying `complex_fit.patch` then `complex_branch.patch` to the
supplied snapshot reproduced A. Adding `complex_outside.patch` reproduced B.
All 197 source, CMake and unit-test files matched per arm.

For each build use the ordinary plan with `DIR` set to `skew-aa` or
`mosaic-aa`, a fresh `OUT` and the reduced evaluation ceiling.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --target aioi --parallel 4
"$BUILD/aioi" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype aa --model LG+R4 --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 60000 --max-rounds 100000 --max-wall-seconds 1300 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 --freerate-scale-step off
```

Both builds succeeded with the same 102 compiler warnings each. All 21
specification hashes matched. Integrated CTests, cluster measurements and
the five-method comparison are separate.
