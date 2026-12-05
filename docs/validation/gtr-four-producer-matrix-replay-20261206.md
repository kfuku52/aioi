# GTR four-producer matrix replay

The four-producer packet missed the 3% install-and-fit gate on the signed Sim A GTR+R4 fixture with 10,000 tips and 768 patterns. Native job 134477161 replayed the same physical 100 trials on eight pinned, same-package physical cores with four scalar BEAGLE bands. The controller stopped after the first quiet order. The candidate remains experimental.

| First order | Ordinary | Four producers |
|---|---:|---:|
| 100 install-and-fit intervals, s | 8.151178 | 8.340898 |
| GNU elapsed, s | 10.16 | 10.56 |
| GNU CPU, s | 33.40 | 32.42 |
| GNU peak RSS, KiB | 2,213,156 | 2,222,368 |
| Competing activity | 3.75% | 3.40% |

The install-and-fit interval grew by 0.189720 s, or 2.328%. The candidate added 9.00 MiB to GNU peak RSS. Planning took 0.042538 s, four-producer fill and join took 0.197704 s, and hit materialization and ordered cache update took 0.032438 s. The earlier sampled critical-path model estimated 0.905 s gross headroom when removing all private preparation. Subtracting only measured shared preparation suggests 0.632 s in that counterfactual. The measured interval instead grew. For this measured packet schedule, even removing all 0.273 s of shared preparation while retaining its other elapsed work would leave a 1.02% gain, below the gate. The stage experiment does not isolate the cause of that difference.

Both arms matched the 100 signed score values, active site/cache digests, signed final restore and a fresh independent score. The four ordered private handles each retained their uploads, 7,999,200 total across the replay. The first trial initialized the normal handles in both arms. On the other 99 trials the one shared 64-slot plan handled 7,364,682 misses and 554,526 hits, then published 7,919,208 matrix rows across four handles. The ordinary history recorded 29,778,648 scalar misses and 2,218,152 hits over all 100 trials. The candidate used one 10,238,976-byte matrix packet.

Untimed job 134476910 compared both ordinary owners on the first model and ordinary versus packet on four subsequent signed models. It matched all 399,960 fetched matrix rows, ordered cache states, active site values, raw root partials and cumulative scales. The unit-root scale diagnostic restored the actual root data and recovered its previous site bytes. Two injected miss failures selected the first ordered error without committing data. Reinstalling identical values required no packet uploads.

The initial scheduler request had unequal memory resource values and was rejected before allocation. Job 134476610 stopped during the untimed audit because the scratch checker compared all 1,536 slots of the site array. Only the first 768 slots were defined for this fixture. The corrected native audit scoped the comparison to active sites and sealed the exact executable used for timing. The timing pair used the same BEAGLE core and plugin as the corrected audit.

[Machine-readable evidence](gtr-four-producer-matrix-replay-20261206.json.gz)
