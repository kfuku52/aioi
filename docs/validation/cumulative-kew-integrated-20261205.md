# Cumulative first-round performance on empirical 10,000-species Kew

This checkpoint compares the start of the optimization cycle, `aff12cd5`, with `0864e696`. Both binaries report Aioi 0.1.47-dev. Build 134413766 used GCC 13.2 Release and one common set of BEAGLE libraries. Each build passed 78/78 native CTests. Each comparison used the same eight pinned physical cores on one Intel Xeon 6966P-C socket. The DNA pair ran the goal-start build first. The protein pair ran the checkpoint first.

Kew release 4.0 locus 4471 (D2HGDH) supplies 10,000 species. The DNA alignment has 1,416 columns and 1,414 distinct patterns. Its translated protein alignment has 472 columns and patterns. Each pair uses the original alignment and starting tree, a fixed root, sequence-only likelihood and the same adaptive radius-four SPR settings. Both arms completed the first topology round and independent final verification. The one-round ceiling returned exit 6 with the `max-rounds` stop. [Input registration and selection](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

| Model and job | Matched evaluations | Process wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, 134413830 | 1,318,709 | 307.59 → 198.91 | 526.84 → 539.44 | 2855.73 → 2668.07 | 7.81% → 12.66% |
| LG+R4, 134414045 | 1,181,013 | 497.89 → 359.94 | 958.98 → 816.62 | 4329.70 → 3315.89 | 3.96% → 11.44% |

Arrows read from the goal-start build to the checkpoint. Both pairs met the activity gates. GTR+R4 elapsed fell 35.33%, process CPU rose 2.39%, and maximum RSS fell 6.57%. LG+R4 elapsed fell 27.71%, process CPU fell 14.84%, and maximum RSS fell 23.42%.

Within each pair the fitted model and Q, returned tree and branch lengths, likelihood, raw search trace and evaluation counts matched. GTR+R4 ran 259,094 topology candidates, 56,935 branch updates and three accepted moves. Branch coordinate verification fell from 165.66 to 60.38 seconds over 56,938 calls. Its final independently verified sequence log likelihood was −1,523,428.9719694522. LG+R4 ran 259,142 topology candidates, 50,561 branch updates and four accepted moves. Branch coordinate verification fell from 165.90 to 48.95 seconds over 50,563 calls. Its final independently verified sequence log likelihood was −579,729.6012271997, with a cached-to-fresh difference of −1.16 × 10⁻¹⁰ in both builds. The two additional DTL capped-root counters were zero in both checkpoint runs.

The original LG comparison, job 134413831, finished the checkpoint arm at 389.19 seconds wall, 829.66 seconds CPU and 3323.10 MiB peak RSS. Its goal-start arm exhausted the quiet preview. The paired LG result comes entirely from the fresh retry. Initial registrations 134413767 and 134413768 stopped during Python 3.6 chooser setup before timing. The corrected registrations reused the verified runtime archive.

The receipt records exact executable and input digests, the CPU affinities, the commands, the output inventories and the original skipped arms. The comparison concerns one fixed-work round of Aioi sequence search. [Machine-readable receipt](cumulative-kew-integrated-20261205.json.gz)

## GTR+R4 coordinate verification breakdown

Native job 134462097 reran the registered DNA round with an observer on `edd254a3`. It sampled 890 of 56,938 branch-coordinate verifications. All sampled calls used eight workers and updated a median of 36 partial rows, with a range from 6 to 80. The observer reproduced the registered fitted model and Q, the tree, search trace, score and verification result at 1,318,709 logical evaluations. Internal sequence candidate and checked row counts differed between the two source checkpoints.

| Component | Share of archived 60.377 s verification phase, s |
| --- | ---: |
| Union of intervals when a pruning worker was in its kernel | 43.93 |
| Weighted root likelihood accumulation | 13.32 |
| Preparation outside worker dispatch | 2.21 |
| Dispatch time outside all worker kernel intervals | 0.82 |

Each estimate scales the observer's measured share to the archived coordinate verification time. The owner's wait overlapped pruning and includes worker preemption. Subtracting the slowest lane's measured thread CPU leaves an optimistic 15.50 seconds, which cannot be attributed to scheduling alone. The directly isolated dispatch intervals correspond to 0.82 seconds. The observer reports where the program spends time during this workload. [Machine-readable receipt](cumulative-kew-integrated-20261205.json.gz)

### Root accumulation replay

Native jobs 134462702 and 134462931 captured and separately replayed all 890 sampled root inputs. One variant omitted a redundant exponential at a finite log-likelihood combine. A second also skipped sufficiently small terms under round-to-nearest, with a bounded normal exponential range and the inexact flag already raised. Both matched all 1,258,460 site contributions, every ordered root sum, floating-point flags and `errno`. The small-term shortcut was eligible for 81.23% of finite combines.

In both qualified one-core run orders, the first variant saved 16.38–16.67 µs per root and the second saved 67.54–68.09 µs. The latter projects to 3.85–3.88 seconds over the observed coordinate verifications, below the 3.98-second screen. Both variants remain on hold. The combined capture job missed quiet admission for timing, so the replay-only allocation supplied both measured orders using the same sealed input. [Machine-readable receipt](cumulative-kew-integrated-20261205.json.gz)
