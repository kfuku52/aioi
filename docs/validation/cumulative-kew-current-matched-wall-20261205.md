# Kew 4471 at a shared 450-second search ceiling

Kew Tree of Life release 4.0 locus 4471 (D2HGDH) supplies 10,000 empirical species. Its GTR+R4 alignment has 1,416 DNA columns and 1,414 patterns. Its LG+R4 translated alignment has 472 columns and patterns. Within each model, the two Aioi sources use the same alignment, starting tree, model initialization, fixed root and adaptive SPR settings, with branch optimization enabled. Both sources report Aioi 0.1.47-dev. Native build 134417304 packaged goal-start `aff12cd5` and checkpoint `122bf74c` with GCC 13.2 Release and a common BEAGLE runtime. Both passed 78 CTests. [Input registration](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

Each qualified pair used the same eight pinned physical cores within its host, checkpoint first. Both runs in each pair used a 450-second application search ceiling, 5 million evaluation cap, 10,000-round cap and 510-second external ceiling. All five measured arms stopped at the wall limit with application exit 6, between 450.0017 and 450.0187 search seconds. Independent final verification completed for every measured arm.

| Model and job | Source | Evaluations | Rounds completed | Accepted moves | Sequence log likelihood | Whole wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, 134418224 | Goal start | 1,936,591 | 2 | 5 | −1,523,273.639009 | 451.64 | 704.71 | 2870.43 | 25.18% |
| GTR+R4, 134418224 | Checkpoint | 2,948,967 | 4 | 7 | −1,523,042.814263 | 451.93 | 1006.11 | 2680.84 | 27.19% |
| LG+R4, 134417406 | Goal start | 895,671 | 0 | 4 | −580,501.276276 | 454.09 | 874.71 | 4335.53 | 15.78% |
| LG+R4, 134417406 | Checkpoint | 1,251,617 | 1 | 5 | −579,708.935318 | 454.23 | 958.63 | 3316.38 | 7.36% |

At the shared wall ceiling, GTR+R4 completed 52.3% more evaluations and returned a log likelihood 230.8247 units higher. LG+R4 completed 39.7% more evaluations and returned a log likelihood 792.3410 units higher. GNU peak RSS fell by 189.59 MiB and 1019.15 MiB, respectively. The paired search traces have 11 and seven identical initial entries, and the returned trees differ by 14 and 82 unrooted splits. The objective differences quantify progress on the empirical likelihood under an equal wall ceiling.

The original GTR registration, job 134417405, measured its goal-start arm at 451.67 seconds wall, 676.10 seconds CPU, 2876.38 MiB peak RSS and 1,880,964 evaluations. Its checkpoint missed the launch preview. The complete GTR result uses two entirely fresh arms with the same runtime and arguments. The retry preregistered up to 60 seconds of inter-arm preview with a 2.5-busy-core launch threshold. Both reported pairs passed the measured 40% per-arm and 10 percentage-point gap limits. Across the three paired enrollments, five of six arms produced verified budget-limited outputs, one missed preview and zero failed or timed out.

The receipt preserves the frozen commands, input and executable hashes, terminal scheduler records, placement and preview decisions, phase counts, output inventories and independent checks. [Machine-readable receipt](cumulative-kew-current-matched-wall-20261205.json.gz)

## December 11 — Empirical LG+R4 at a 6,800-second search ceiling

Shirokane job 135268200 used the same 10,000-species alignment
and 472 distinct protein patterns for both AArch64 builds. The
published build and afternoon checkpoint fitted branches and
model parameters with a fixed root, radius-four SPR and sequence
likelihood. Both hit the 6,800-second search limit and returned
the same verified sequence log likelihood of −580,775.7582367451
and branch-labelled tree, with RF eight to the starting tree.

The checkpoint completed 1,369,832 evaluations in 6807.94
whole seconds. The published build completed 1,326,550 in
6808.09 seconds. Peak RSS was 3950.88 → 3954.19 MiB.
Competing activity was 1.24 → 0.04 equivalent cores. These
are equal-wall measurements with different completed work
and host activity.
