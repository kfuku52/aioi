# Kew LG+R4 under a shared 450-second search budget

The preregistered input is Kew 4471, an empirical 10,000-sequence protein alignment with 472 distinct patterns. Both builds used sequence-only LG+R4 and the same frozen start, model initialization and search parameters. Both report Aioi 0.1.47-dev. Source commits and executable digests distinguish them. Each ordered pair used eight identical pinned Shirokane physical CPUs on its own host. The common search ceiling was 450 seconds, with equal five-million-evaluation and 10,000-round limits.

All four timed runs returned exit 6 at the requested wall ceiling. Measured search elapsed was 450.003–450.007 seconds. The independent fresh sequence check passed in every run, with a maximum absolute objective difference of 3.49e−10.

| Job and order | Source | Whole process wall s | Process CPU s | Peak RSS MiB | Evaluations | Rounds completed | Final sequence log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 134399801, baseline first | `63efc092` | 455.17 | 794.03 | 3314.86 | 1,046,528 | 0 | −579860.021555 |
| 134399801, baseline first | `9da929a6` | 453.95 | 901.48 | 3315.74 | 1,195,941 | 1 | −579722.136560 |
| 134399802, candidate first | `9da929a6` | 454.00 | 959.40 | 3317.78 | 1,225,280 | 1 | −579713.871927 |
| 134399802, candidate first | `63efc092` | 455.11 | 799.31 | 3315.82 | 1,061,561 | 0 | −579859.282501 |

The candidate used 14.28–15.42% more evaluations and returned sequence log likelihoods 137.885–145.411 units higher. It reached 1,181,013 evaluations and completed the first round at 405.93 and 375.54 search seconds. It accepted a fifth move from the second round in both runs. The corresponding baseline returned four accepted moves in each order. The paired returned trees differ by two and eight unrooted splits. The first eight trace entries agree within each pair.

The candidate used 13.5–20.0% more process CPU in the shared wall window. Peak RSS rose by 0.88 and 1.96 MiB. Estimated residual activity on the selected cores rose from 26.97% to 31.90% and from 16.47% to 24.32%. The complete measurement includes initialization and final verification in the process time.

## Equal work from the start of the optimization cycle

A separate pair on node-324bc used the registered first-round stop to compare goal-start `aff12cd5` with `9da929a6`. Each run used 1,181,013 evaluations, 259,142 topology candidates, 50,561 branch updates and four accepted moves. The fitted model, sequence score, returned tree and branch lengths, and native search trace matched exactly. Both independently verified results differed from the cached objective by −1.16e−10. Shared profiling counters matched. The two newer DTL root-prefix counters were zero on this sequence-only input.

| Build | Process wall s | Process CPU s | Peak RSS MiB | Branch coordinate verification s | Estimated residual core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| `aff12cd5` | 530.26 | 988.08 | 4329.65 | 181.34 | 26.14% |
| `9da929a6` | 395.02 | 866.39 | 3316.50 | 46.74 | 19.42% |

Whole wall fell 25.50%, process CPU fell 12.32% and peak RSS fell 23.40% in this pair. The branch optimization phase fell from 271.54 to 128.87 seconds. The observed wall difference includes the recorded host activity.

The receipt contains the frozen inputs, pinned cores, binary digests, exact argument arrays and the independent verification and output hashes. [Machine-readable receipt](lg-kew-matched-wall-20261205.json.gz)
