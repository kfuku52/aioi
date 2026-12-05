# Cumulative auto-eta DTLX CLI comparison on Simulation A

Native job 134458321 compared the cycle-start source `aff12cd5` with `edd254a3`. Both builds were Aioi 0.1.47-dev, compiled with the same GCC 13.2 Release settings and using the same BEAGLE CPU runtime. The registered Simulation A dataset has 10,000 gene copies from 1,000 species and 768 DNA columns with 768 distinct patterns. The native CLI used GTR+R4, the same starting tree and D/T/L parameters, auto eta, all-edge root search and one NNI round without branch optimization or an alternate sequence seed. Each arm requested eight threads, used the same eight pinned physical Xeon cores, and had a 120,000-evaluation allowance and a 900-second search wall limit.

| Metric | Cycle start `aff12cd5` | Current `edd254a3` |
| --- | ---: | ---: |
| Stop reason | Search wall limit | Round limit |
| Search evaluations | 43,095 | 83,388 |
| Roots scored | 19,997 | 39,994 |
| NNI candidates | 19,996 | 39,992 |
| Accepted moves | 1 | 2 |
| GNU whole wall, s | 930.27 | 312.70 |
| Process CPU, s | 928.82 | 1123.79 |
| GNU peak RSS, GiB | 2.368 | 3.987 |
| Other selected-core activity | 43.34% | 27.38% |
| Independently verified joint objective | −2,754,055.138804271 | −2,754,034.124738564 |

Both processes returned verified exit 6 at their configured stopping conditions. GNU wall includes setup and final verification after the search. Other-core activity differed by 15.96 percentage points, and the baseline exceeded the 30% activity limit. The run ends also differ in work, model, Q and tree. No matched whole-process speedup qualified. The peak RSS values are observed process high-water marks at different stopping points.

## Exact common progress milestones

The first five search trace rows matched. At the completed initial sequence fit and the first accepted boundary NNI, the two programs recorded the same scores and charged evaluations. The elapsed columns below are the observed progress timestamps for those exact states on this allocation, with its measured activity differences.

| Milestone | Evaluations | Joint objective | Cycle start elapsed s | Current elapsed s |
| --- | ---: | ---: | ---: | ---: |
| Boundary initial fit complete | 1,987 | −2,760,257.8370499541 | 559.955 | 160.811 |
| Accepted boundary NNI | 41,980 | −2,760,236.3292013258 | 567.637 | 166.748 |

The registered candidate and baseline both completed their independent sequence and reconciliation checks. The receipt preserves the raw output and exact model and work comparisons. [Machine-readable evidence](cumulative-dtlx-auto-cli-20261205.json.gz)
