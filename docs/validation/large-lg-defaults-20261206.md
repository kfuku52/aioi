# Large LG search memory and DTLX diagnostic defaults

The Linux x86-64 LG+R4 NNI recheck can use the compact missing-state BEAGLE owner for 10,000 gene copies, 1,000 species and 256 patterns. This applies to fully booked fixed-branch scans of the eta-zero boundary and main stages of the ordinary auto-eta DTLX search with all roots, eight requested workers, sequence seeding and NNI batching off, and the default application memory and CPU allowances. The owner is private to one scan. True ambiguity, unavailable bundled AVX20 or its required floating-point environment, and optional storage refusal use the existing sequence scorer. [Original exact rechecks and native timing omissions](lg-dtlx-cold-nni-compact-replays-20261206.md)

The Linux radius-four LG+R4 SPR workspace can allocate its half-edge and source-outside rows on demand at 10,000 taxa, 472 patterns and eight requested workers. The existing AVX and default memory policy qualify the layout. Node addresses and arithmetic are unchanged. Half-edge pages are discarded between completed fills. Mapping or page-advice refusal preserves the existing scoring behavior. [Original mapping, deadline and exactness controls](lg-spr-address-stable-rows-20261206.md)

The CLI can use an independent reconciliation backend for two positive-eta evaluation points in the final diagnostics of a fitted eta-zero DTLX model. It uses the same four diagnostic workers, keeps the existing reporting and error order, and applies to constant-undated GTR+R4 or LG+R4 at 10,000 copies and 1,000 species with the default application memory and CPU allowances. The public C++ diagnostics retain their evaluation order and cache ownership. [Original isolated score and error-order controls](dtlx-final-eta-lanes-20261206.md)

## Fixed-work inference checks on Shirokane

Job 134557961 compared the published `edfd6177` source and the composed LG memory paths with GCC 13.2 Release, the pinned BEAGLE source and eight scheduler-bound physical cores. The SPR-only replay used the existing Kew4471 signed case and placement order, with reciprocal arm order. The NNI comparison used the registered Simulation A LG+R4 alignment, a 120,000-evaluation ceiling, one round per stage and a 900-second application wall ceiling. Both arms returned independently verified output at the configured round stop.

| Workload | Whole-process wall s | Whole-process CPU s | GNU peak RSS MiB | Competing capacity |
| --- | ---: | ---: | ---: | ---: |
| Simulation A NNI, ordinary CLI | 561.06 → 562.46 | 1300.25 → 1299.29 | 6178.55 → 4277.93 | 11.97% → 12.20% |
| Kew4471 SPR, baseline first | 32.70 → 32.92 | 124.57 → 125.29 | 669.17 → 540.21 | 17.75% → 33.28% |
| Kew4471 SPR, candidate first | 33.26 → 32.49 | 126.69 → 123.65 | 668.64 → 542.73 | 25.45% → 22.27% |

The two NNI runs completed the same 81,089 search evaluations, 39,992 NNI candidates and two accepted moves. The tree with branches, model, Q, scores, diagnostics, ordered trace and independently verified endpoint matched. Peak RSS fell by 1,900.62 MiB (30.76%). This is one whole-process pair. Elapsed differed by 1.40 seconds.

All four SPR runs reproduced 239,110 ordered placement scores and the same top-16 order. Peak RSS fell by 125.90–128.96 MiB. The execution orders showed small wall changes in opposite directions. The baseline-first pair exceeded the previous five-percentage-point load-gap limit.

Job 134557985 compared the two LG memory paths with and without the diagnostic change using separate GTR+R4 and LG+R4 Simulation A allocations. It reused the same fixed-branch command and work ceilings. The fitted parameters, trees, likelihoods, all diagnostics, ordered traces and independently verified endpoints matched. The full GTR run used 83,388 charged search evaluations and the LG run used 81,089 in each arm. The timed diagnostic interval includes setup, evaluation, joins and result assembly.

| Model | Diagnostic wall s | Whole-process wall s | Whole-process CPU s | Whole-process peak RSS MiB | Competing capacity |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 12.30 → 4.91 | 301.97 → 293.95 | 1094.18 → 1094.16 | 2737.98 → 2732.13 | 20.64% → 19.29% |
| LG+R4 | 12.19 → 5.05 | 569.02 → 547.20 | 1357.68 → 1289.24 | 4279.43 → 4279.43 | 11.10% → 12.92% |

Each diagnostic row is one matched-work observation. These wall times describe the measured processes under the listed loads. The GTR run exceeded the original isolated timing protocol's 20% ceiling in one arm. The whole-process peaks passed the planned at-most-1% growth check for both models.

## Scope and regression checks

The positive-eta NNI candidate FIFO still needs numerical equivalence beyond its fixed 127-candidate prefix. Its separate caches can populate unordered clade keys through different ordered joins. The census found 3,297 keys with alternative child orders across the full 19,996-candidate scan on the same tree. This leaves a numerical coverage question separate from timing qualification. [FIFO measurements and cache census](dtlx-cross-parent-means-20261205.md#independent-candidate-owners-at-positive-eta)

The combined macOS arm64 Release/reference build passed all 111 CTests. The additional GNU x86-64 translated check matched 676,288 state and partial values, including the 256-pattern AVX20 width. Linux x86-64 Release passed all 78 native CTests on the composed memory changes. The composed macOS source snapshot completed the fresh 560-run standing JC regression comparison. [Five-method comparison](../five_method_comparison.md)

## Reproduction

Use the signed Simulation A inputs linked in the original [LG replay protocol](lg-dtlx-cold-nni-compact-replays-20261206.md) and [GTR diagnostic protocol](dtlx-parallel-final-diagnostics-20261206.md), a GNU 13.2 Release build with the pinned BEAGLE commit, and one tuple of eight physical cores per pair. The fixed-work LG CLI invocation was equivalent to the following. Use the signed DNA alignment, `--datatype dna` and `--model GTR+R4` for the GTR diagnostic arm. Add `--profile-timing results/profile.json` for each diagnostic comparison.

```sh
/usr/bin/time -v taskset -c "$cpu_list" aioi infer \
  --alignment data/aa/alignment.fa --species-tree data/species.nwk \
  --mapping data/mapping.tsv --gene-tree data/gene.nwk \
  --model LG+R4 --datatype aa --threads 8 --reconciliation DTLX \
  --parameter-mode ml --x-rate auto --dtl-parameters data/parameters.json \
  --root-search all --root-support off --support-draws 0 --event-support off \
  --branch-optimization off --nni-batching off --topology-moves nni \
  --max-rounds 1 --max-evaluations 120000 --max-wall-seconds 900 \
  --sequence-seed off --root-eta-profile on --prefix results/fit
```

The isolated SPR replay used the original signed Kew4471 case over the full placement sequence, linked against each source's own `aioi_core`. All four ordered score inventories had SHA-256 `17e01417322eefc4a19d8aa0c83b569bdef0adc9361b0b65f0c70734168c65f0`. The first NNI check allocation stopped during binary inventory because the wrapper used the wrong BEAGLE core filename. The corrected allocation restarted both arms from fresh builds.
