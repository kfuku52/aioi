# Exact compact LG+R4 NNI owner replays and whole-search reachability

Whole timing remains held. HC012i job 134486008 passed initial placement and full independent observer science. All six previews before the first clean arm exceeded the registered quiet threshold. Both timing orders were omitted.

| Check | Result |
| --- | --- |
| Native placement | HC012i package 0, NUMA node 0. Scheduler-bound physical cores 3, 5, 13, 21, 25, 26, 27 and 28. Initial selection was 0.000, 0.025 and 0.122 busy core equivalents. |
| Actual warmup and search | 81,089 evaluations, 39,994 attempted roots, 39,992 NNI candidates, two moves, zero branch updates, and the signed max-rounds result. |
| Actual cold compact owner | Boundary 139 ordered rechecks and main 137. Each stage created one compact owner and reused it for every remaining recheck. All 276 weighted binary64 values matched the signed capture. |
| Verified endpoint | Exact final tree, trace, model, Q, fitted rates, and scores. Objective −1322412.9725300674. Fresh reconciliation difference 2.219167072325945e−10. |
| First clean preview | Six trials, 18 windows at 2.010–3.802 busy core equivalents against the 0.50 threshold. Physical cores 3 and 28 were saturated throughout. |
| Clean measured arms | 0 of 4. First AB-A omitted at preview, AB-B omitted after AB-A, BA-B and BA-A omitted without launch. |

The observed structured solver count was 217,506. Prior observer and recorder values were 215,887 and 215,698. The remaining checked solver/cache fields and scientific work matched. The observer executable was separate from the clean timing executables. It reported 546.715 s application wall and 4,487,315,456 bytes application peak RSS (4,279.44 MiB). The external controller observed 547.048 s. No GNU time record was taken for the observer.

Job 134484861 stopped at the observer staging Git loader after exact native 78/78 and disposable tests. Job 134485284 completed those tests again and both composed two-round controls, then stopped at its initial quiet preview with no observer. Its 60,023-charge all-root control admitted one compact owner during the first complete NNI scan, then accepted only a 32-candidate prefix in the unbooked second scan. Its 39,993-charge fixed-root control created two separate compact owners in two fully booked scans. Both controls matched full stock output and independent verification. The four matched direct cold-owner replays saved about 1,531.5 MiB of GNU peak RSS and 32.36–34.39% elapsed in that phase. No whole CLI elapsed or GNU RSS comparison was obtained.

[Dense-owner memory observation](lg-dtlx-cold-nni-owner-memory-20261206.md) · [Machine-readable evidence](lg-dtlx-cold-nni-compact-replays-20261206.json.gz)

## Separate simultaneous-socket benchmark

Job 134487432 verified the same clean runtime and valid scheduler-owned eight-core placements on each of two physical sockets. Its first measured preview exceeded the registered 0.50 competing-core allowance in both groups. Socket X preview windows ranged over 6.72–20.74% of eight-core capacity and socket Y over 39.77–42.58%. All four clean arms were omitted before a scored process started. The scheduler wrapper returned exit zero while its result ledger recorded these omissions. The direct and actual observer evidence above therefore remain the verified measurements. [Machine-readable evidence](lg-dtlx-cold-nni-compact-replays-20261206.json.gz)
