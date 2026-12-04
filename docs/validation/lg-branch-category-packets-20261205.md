# Ordered AVX category lanes in native LG branch trials

Regular four-category LG FreeRate trials can put each category in one AVX lane and transpose the coefficient block in registers. Each lane retains the ascending order of the 20 eigenstate products. The category and site totals remain scalar in their original order. The trial returns to the original evaluator for short distances, zero effective rates, zero weights, significant cancellation, or an invalid mixture total. The x86 build uses `-ffp-contract=off`.

Preparation sets a default-off flag for eligible large unblocked native branch scopes. The evaluator checks the live profile dimensions and runtime AVX support before entering the fixed-width function. This check also covers a public profile whose model or buffers changed after preparation. The appended flag preserves the previous aggregate member order. The x86 profile grew from 400 to 408 bytes. No coefficient buffer or other heap storage was added.

## Matched search work

Both x86 binaries report Aioi 0.1.47-dev. The full pair uses the empirical Kew 4471 alignment of 10,000 proteins with 472 distinct patterns, the same frozen starting tree, sequence-only LG+R4, adaptive radius-four SPR batching, a fixed root and eight pinned Shirokane physical cores. The 2,000,000-evaluation and 1,200-second wall ceilings were identical. Both ran one topology round and returned verified `max-rounds` results at 1,181,013 evaluations. Fitted model and scores, output files, counters and trace matched, including 590,657 likelihood trials and 217,490 derivative trials. The final independent check differed from the cached objective by −1.16e−10 in both arms.

| Measurement, job 134405820 | Baseline | Candidate |
| --- | ---: | ---: |
| Process wall s | 387.87 | 366.09 |
| Process CPU s | 855.88 | 848.79 |
| GNU peak RSS MiB | 3,314.98 | 3,316.61 |
| Estimated other selected-core activity | 25.06% | 14.80% |
| Edge likelihood trials s | 18.301 | 8.795 |
| Edge derivative trials s | 14.848 | 9.793 |
| Both trial phases s | 33.149 | 18.587 |
| Edge outside preparation s | 46.118 | 45.735 |

The phase reduction was 14.56 seconds (43.93%). Whole wall fell 5.62% alongside lower other activity on the selected cores. Process CPU fell 0.83% and peak RSS rose 1.63 MiB. Phase timers overlap where one measured region encloses another. A separate branch-disabled 100-evaluation LG control had identical scientific results and zero edge trial calls. Model fitting in that control was 102.920 → 103.359 seconds with similar measured co-load.

The clean 165,000-evaluation crossover preceding the full pair reproduced the existing trajectory and 99,438 likelihood and 47,095 derivative calls. Both orders cut combined trial time by 2.65–2.68 seconds and process CPU by 2.30–2.71 seconds. Whole wall was 28.94 → 25.50 and 24.09 → 21.92 seconds. Estimated other selected-core activity was 31.87% → 26.19% and 5.16% → 16.35%. GTR and LG on Sim A returned the same results with their respective frozen search boundaries.

## Guard rebound and exactness

The full pair above timed the original lane implementation. The integrated source adds the live dimension and runtime check. A second opposite-order 165,000-evaluation panel on Shirokane compared the original lane implementation with the guarded one. Model, scores, counters and trees and traces matched. Guarding changed combined trial time by +0.129 and −0.004 seconds. Process CPU changed by +0.22 and −0.01 seconds. Other selected-core activity increased by 6.19 and 5.60 percentage points in the guarded windows. The baseline without category lanes and the guarded implementation preserved the 99,438 and 47,095 trial counts. Across their separately timed short pairs, median likelihood trial time was 2.986 → 1.491 seconds and median derivative time 1.965 → 0.854 seconds.

The guarded x86 Release build passed 78/78 native CTests. All 160 trial checks and 96 public-profile checks matched bitwise, including a stale opt-in flag on a GTR profile that takes the ordinary scalar route, plus LG rebuild and reused profiles. SIMD-off passed all 160 trial cases and 24 scalar public controls. The earlier sampled replay matched 573 recorded real Kew likelihood and derivative calls and 16 direct exceptional cases.

The integrated macOS Release/reference binary passed all 111 CTests. The standing panel used the recorded new binary and compared all 560 fresh fits with the previous verified panel. Native x86 tests exercised the AVX path.

## Reproduction

The receipt identifies the original benchmark source and the integrated guarded source, all binaries, input hashes and arguments, placement, raw phase and process measurements, and independent verification. [Machine-readable receipt](lg-branch-category-packets-20261205.json.gz)
