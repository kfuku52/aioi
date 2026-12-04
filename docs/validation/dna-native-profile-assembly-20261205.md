# Fixed-width DNA branch profile assembly

On the certified native x86 branch route, the four-state profile can assemble its coefficients with known four-state and four-category widths. Each spectral component adds the four input-state products in ascending order, starting at positive zero. Compact-tip and full internal rows retain the existing offsets and scale addition. This specializes the serial profile assembly after outside messages are ready. Unscoped public profiles, explicit memory and site-blocked runs use the existing generic assembly. GCC Release emits packed multiplication and addition, with floating-point contraction disabled.

## Fixed-work short screen

The empirical Kew 4471 D2HGDH alignment has 10,000 taxa, 1,416 DNA columns and 1,414 patterns. The two Release builds report 0.1.47-dev. They used the same starting tree, sequence-only GTR+R4 and eight pinned Shirokane physical cores, and reached 165,000 evaluations, 8,522 verified branch coordinates and 8,529 edge profiles in each arm. Fits, scores, trees, search traces and work counters matched an independently retained reference.

| Arm order, job 134407140 | Process wall s | Edge outside s | Process CPU s | GNU peak RSS MiB | Other busy core equivalents |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parent first | 19.18 → 18.26 | 2.985 → 1.807 | 41.96 → 41.09 | 2,480.87 → 2,480.87 | 0.432 → 0.057 |
| Candidate first | 18.65 → 18.79 | 2.918 → 1.774 | 41.74 → 41.30 | 2,480.87 → 2,480.86 | 0.049 → 0.371 |

The stage reduction was 1.14–1.18 seconds across both orders and process CPU fell 1.05–2.07%. Whole elapsed moved in both directions with other-core activity. In a separate native replay of 800 real profiles per arm, raw and spectral coefficient assembly fell 0.156 → 0.041 and 0.161 → 0.040 seconds. Message preparation remained close across both orders. These diagnostic splits isolate the assembly.

## Exactness checks

The original Release comparison passed 78/78 native tests per arm. Its x86 replay checked the full profile, likelihoods, derivatives and verified trial digest. The bounds and fallback controls covered parsed GTR+R3+I, a zero-rate GTR+R4 category, rollback, workspace replacement, one worker, an unscoped public profile, memory policy and site blocking. One focused check matched all 53,248 finite values and 7,167 negative zeros. Forced thread refusals matched the original score and profile digest.

The recompiled macOS Release/reference executable passed 111/111 tests and all 560 fresh standing fits. Its executable digest was identical to the previous build because the specialization requires the x86 native row path. The independent audit certified all 560 inventories, commands and peak-RSS values, 336 native search contracts and 1,120 RF values.

## Integrated x86 first round

The full candidate-first pair on the latest guarded LG parent `512eebf4` reached the same registered Kew first-round endpoint in both arms. Each used 1,318,709 evaluations, 60,112 edge profiles and 56,938 branch verifications. Both used 8 pinned physical Shirokane CPUs with the same fixed root, input and adaptive radius-four SPR settings. They stopped at the requested one-round limit with exit 6 and independently verified sequence log likelihood −1,523,428.9719694522. All raw tree and trace files, fitted models, scores, counters and timing call counts matched.

| Measurement, job 134408027 | Parent | Candidate |
| --- | ---: | ---: |
| Process wall s | 195.46 | 192.88 |
| Process CPU s | 547.33 | 551.11 |
| Edge outside s | 20.466 | 11.974 |
| Edge preparation s | 25.573 | 17.382 |
| GNU peak RSS MiB | 2,666.72 | 2,666.70 |
| Other busy core equivalents | 1.520 | 1.213 |

The measured edge outside component fell by 8.49 seconds (41.49%) on the same 60,112 profiles, approximately 141 µs per profile. Whole elapsed fell 1.32% with lower other selected-core activity in the candidate window. Process CPU rose 0.69%. The candidate met the two-window occupancy preview. The parent started after reaching the preview window ceiling. The latest native pair passed 78/78 CTests per arm and all eight focused profile digests. The earlier scheduler setup attempt stopped before running the executables. The corrected job used the same builds.

## Reproduction

The receipt provides the two base commits, source and executable hashes, exact Kew input and arguments, native affinity and measured activity, per-arm numerical and search results, and the local standing verification. [Machine-readable receipt](dna-native-profile-assembly-20261205.json.gz)
