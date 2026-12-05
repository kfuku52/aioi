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

## Memory during the main NNI scan

In the cumulative run, the current process high-water RSS reached 2,689.4 MiB at the end of the common boundary stage. At the main NNI scan it reached 4,067.8 MiB by candidate 81. The cycle-start process stopped during the main fit, before this scan. Final verification accounted for about 10.5 MiB of the current process's high-water increase after that scan.

A separate native diagnostic, 134460897, sampled memory at individual operations in the same current-source workflow. At the first ordinary sequence recheck in the main NNI scan, RSS increased from 2,702.64 to 4,081.54 MiB. The lazy BEAGLE instance contributed 18.36 MiB at creation, followed by 938.42 MiB during tip upload and 422.12 MiB through the first likelihood evaluation after upload. The handle contained zero compact tips. The fast sequence precompute and DTL neighborhood showed unchanged main-stage RSS at the sampled checkpoints. The ordinary reconciliation recheck added 1.07 MiB.

The instrumented run matched the current reference's final tree, Q, model, scores, search record, 83,388 evaluation count and independent verification. Its structured solve counter differed. The reported payload capacities describe allocated buffer sizes. The RSS and PSS changes describe pages resident at the sampled checkpoints. These readings localize the high-water increase and carry no performance comparison. [Machine-readable evidence](cumulative-dtlx-auto-cli-20261205.json.gz)

### Cold ordinary likelihood replay

Native job 134461626 captured the first ordinary sequence recheck in each 19,996-candidate NNI scan. The boundary scan made 38 ordinary rechecks and the main scan made 35. The frozen capture retained the tree in original node and child order and the exact fitted substitution model. Fresh replays on one physical core used the same CPU-4State-Double BEAGLE library. Scoring in successive 192-pattern blocks reproduced the whole-width total and all 768 site log likelihoods bit for bit in both stages and both run orders. Child-order reversal, a duplicated column, and model and tree restoration also matched.

| Captured stage and order | Whole-width wall, s | Blocked wall, s | Whole-width GNU peak RSS, MiB | Blocked GNU peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| Main, whole-width first | 1.424 | 0.804 | 2,084.8 | 484.3 |
| Main, blocked first | 1.408 | 0.811 | 2,084.8 | 484.3 |
| Boundary, whole-width first | 1.390 | 0.793 | 2,084.8 | 484.3 |
| Boundary, blocked first | 1.385 | 0.789 | 2,084.8 | 484.3 |

Elapsed time includes parsing, handle setup and teardown. Competing core activity ranged from 1.46% to 3.01%, with at most 1.35 percentage points between partners. The measured memory and time apply to a fresh workspace for one contender. Later rechecks in the real search can reuse the ordinary whole-width workspace.

### All ordinary rechecks with one resident block

In native job 134462500, the ordinary whole-width scorer retained control of the same 120,000-evaluation-ceiling search. A separate owner rescored each contender from the identical tree view, before the ordinary DTL calculation. All 73 sequence likelihood values matched bit for bit. The full search reproduced the 83,388-evaluation endpoint and independently verified joint score. The four pattern blocks had different compact-tip sets, so the single-resident owner rebuilt four BEAGLE handles at each recheck.

| Stage | Rechecks | Ordinary phase, s | Single-resident block phase, s |
| --- | ---: | ---: | ---: |
| Boundary | 38 | 1.364 | 20.816 |
| Main | 35 | 1.674 | 20.377 |

The measured 38.15-second phase debit exceeded the 6.2-second allowance. The single-resident approach remains on hold. The two owners overlapped in the diagnostic process, so these are scoped durations. In the planned separate-process pair, one whole-width arm completed with competing activity of 31.10% against a 30% ceiling and the single-resident arm exhausted quiet admission. A preceding configure-only attempt ended before either arm launched. [Machine-readable evidence](cumulative-dtlx-auto-cli-20261205.json.gz)

The alignment contains 109,621 missing observations, with at least one in every sequence. The stock BEAGLE API assigns one missing-state padding value per transition matrix. For a tip to use this layout without changing the captured likelihood, all 16 category and parent-state projections of its missing-state vector would have to match that value exactly. In two local linked censuses, on macOS arm64 and a Linux x86-64 container, zero of 10,000 tips qualified in either captured tree and model. The 256 MiB capacity target required 2,819 qualifying tips. [Machine-readable evidence](cumulative-dtlx-auto-cli-20261205.json.gz)

### Warm replay with four resident blocks

Native job 134462926 re-enumerated the actual candidate views from each captured incumbent. It checked candidate ordinals and revisions, exact ordered nodes and lengths at the first contender, the fitted substitution model, and all 73 ordinary score bits from the shadow run. Four resident 192-pattern owners retained their ordinary dependency caches and reproduced all of those scores in both run orders.

| Stage and order | Whole-width scope, s | Four-resident scope, s | Whole-width GNU peak RSS, MiB | Four-resident GNU peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| Main, whole-width first | 1.9149 | 1.6913 | 2,087.78 | 1,519.28 |
| Main, four-resident first | 1.9235 | 1.7186 | 2,087.78 | 1,519.28 |
| Boundary, whole-width first | 1.8892 | 1.7083 | 2,087.78 | 1,519.28 |
| Boundary, four-resident first | 1.8684 | 1.7037 | 2,087.78 | 1,519.28 |

Both orders ran on the same physical core with 1.42–1.78% competing activity. The scope includes construction, candidate traversal, ordinary rechecks and teardown. Within that scope, the calls after construction took about 0.08–0.12 seconds longer per stage in the four-resident version. A preceding manifest check ended before running an arm. These results qualify the candidate for a separate whole-search test. [Machine-readable evidence](cumulative-dtlx-auto-cli-20261205.json.gz)
