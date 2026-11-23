# Site sampling for a terminal FreeRate update

A five-evaluation update used a tangent and two intermediate trials on a stratified subset of the sites, then checked the two proposed steps on the full 10,000-tip alignment. Only a verified full score could replace the incumbent. All comparisons start with the same topology, branches, model and score within each row. The full-site control also tried the two midpoints as possible incumbents. A second full-site control applied the same acceptance restriction as the subset runs and obtained the same six scores.

| Fixed endpoint | Full-site gain in log L | Half sites | Quarter, seed 0 | Quarter, seed 1 | Fit CPU s, full / quarter 0 / quarter 1 |
|---|---:|---:|---:|---:|---|
| Multicopy B, LG+R4 | 741.67 | 737.82 | 755.33 | 754.81 | 5.17 / 3.74 / 3.71 |
| Kew 4757, GTR+R4 | 2,481.04 | 2,439.27 | 2,511.98 | 2,236.20 | 0.53 / 0.54 / 0.51 |
| Displaced tree, GTR+R4 | 162.03 | 161.81 | 155.59 | 153.00 | 0.95 / 0.74 / 0.79 |
| TL17, LG+R4 | 446.49 | 416.69 | 408.40 | 482.09 | 2.78 / 2.27 / 2.28 |
| Kew 4471, LG+R4 | 89.90 | 66.38 | 29.73 | 17.51 | 5.63 / 4.12 / 4.09 |
| Multicopy A, GTR+R4 | 599.89 | 596.98 | 592.26 | 599.19 | 0.92 / 0.73 / 0.75 |

Both quarter samples improved the final full-alignment score over the full-site update on B protein. On Kew 4471 the same two samples preserved only 33% and 19% of the improvement. The seed changed which method ranked first on TL17 and Kew 4757. These results cover six of eight registered endpoints at five evaluations. The two family-C endpoints were pending when this panel was frozen. Of the first 30 original processes, 28 succeeded. Both TL17 quarter samples had fewer than 64 distinct patterns. A companion executable allowed smaller samples when explicitly requested and supplied both missing estimates. All 30 reported states passed independent native and IQ-TREE fixed-state scoring.

A separate 20-process experiment released the subset scoring workspace before constructing the full candidate workspace. Five conditions each used two fresh runs per executable in reversed order. Scores, accepted parameters, trial histories and evaluation counts agreed in all 20 runs. For B protein with ten evaluations, peak RSS ranged from 3.52 to 3.64 GiB with the subset retained and from 3.14 to 3.45 GiB after release. With five evaluations on the same input the observed ranges overlapped (2.71–4.56 versus 2.70–2.93 GiB), and the TL17 released runs had higher peaks than the retained runs. Whole-process peak RSS on this shared machine did not consistently decrease. These CPU and memory measurements cover one fixed-tree update, including separate whole-process measurements in the archive. [Inputs, commands, frozen rows, original failures, recovery checks and timing](terminal-sample-first-panel.json.gz)

## Two full-data checks after estimating a FreeRate step on fewer sites

All eight registered 10,000-tip states are available. Each table entry is the increase in the log likelihood of the complete alignment at a ten-evaluation ceiling. The two quarter samples used different predetermined seeds.

| Starting state | Full sites | Half sites | Quarter, seed 0 | Quarter, seed 1 |
|---|---:|---:|---:|---:|
| B LG+R4 | 825.92 | 831.94 | 862.42 | 842.55 |
| Kew 4757 GTR+R4 | 2,672.41 | 2,694.17 | 2,616.13 | 2,481.82 |
| Displaced clade GTR+R4 | 164.95 | 164.24 | 160.06 | 160.07 |
| TL17 LG+R4 | 533.31 | 420.05 | 411.61 | 505.50 |
| Kew 4471 LG+R4 | 96.19 | 80.66 | 54.24 | 31.67 |
| A GTR+R4 | 646.15 | 596.98 | 673.20 | 689.12 |
| Independent C LG+R4 | 748.37 | 781.25 | 662.47 | 581.31 |
| Independent C GTR+R4 | 1,857.18 | 2,230.64 | 2,207.33 | 2,892.05 |

Summing each input once, full fits used 44.67 CPU seconds versus 34.68 and 34.19 for the quarter samples. Whole-process CPU was 75.89, 66.50 and 64.69 seconds respectively. In both quarter arms three of eight endpoints exceeded the full-site update and five fell short. On independent C the two alphabets moved in opposite directions. The original 100 processes produced 94 verified fits and six rejected small-workspace requests. A separate build recovered all six and reproduced six overlapping control fits. All 100 enrolled states passed full-alignment native and IQ-TREE checks. [Registered fits, both executable identities, resources and independent scores](terminal-site-complete.json.gz)

## Stratifying on fitted-tree parsimony

We repeated quarter-site selection after ordering sites by Fitch parsimony score on the fitted tree, then by diversity and coverage. A separate deterministic selector chose a central site in each diversity stratum. At ten evaluations that diversity-center rule recovered 94.07 of the full update's 96.19 units on Kew 4471 protein. The two random diversity quarters had recovered 54.24 and 31.67. The same center rule reduced the Kew 4757 DNA gain to 2,536.61 from 2,672.41 with the full update. On C protein the two random Fitch quarters gained 837.45 and 784.32, above the full gain of 748.37. On C DNA those Fitch gains were 1,911.68 and 1,854.52, below both original diversity-quarter gains. No single stratification recovered the best full score on all inputs. Of 147 processes, 140 returned full scores confirmed by both independent engines and seven rejected the deliberately invalid zero evaluation limit. [All selectors, samples, fit times, peak memory and controls](terminal-site-fitch.json.gz)

## Computing short 10,000-tip likelihoods with compact subtree patterns

An AppleClang 21 arm64 Release prototype lowered the fixed-model subtree-pattern threshold from 64 to 16 when at least 8,192 tips are present. We used 47 distinct observed columns from each of two empirical alignments, retaining observations for all 10,000 tips. The official fixed-tree fitting benchmark ran on the fitted topology with the usual model initialization, with 21 likelihood evaluations per process. Each input had two runs per binary in opposite orders.

| Empirical subset | Final log L, both | Model-fit CPU s, previous → candidate | Whole CPU s | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Kew 4757, GTR+R4 | −52,320.24 | 0.893 → 0.261 | 1.047 → 0.396 | 4.10 → 0.92 | 220.4 → 221.5 |
| TL17, LG+R4 | −47,663.19 | 9.690 → 6.489 | 11.074 → 7.905 | 53.61 → 39.39 | 1,505.1 → 1,394.2 |

Both matched pairs per input returned identical model parameters, scores and evaluation counts. Each of the eight returned states passed native and IQ-TREE fixed-state scoring. Whole CPU fell by 62.2% on the DNA subset and 28.6% on the protein subset. Wall times reflect shared-machine contention. These are 8 of 28 scheduled fixed-tree fits. Whole inference, boundary controls and the five-method benchmark have separate registrations. [Full input provenance, threshold patch, resources and eight verified fits](short-pattern-empirical.json.gz)

## Short-pattern acceleration in ordinary inference

On 10,000-tip alignments with 16–63 distinct patterns the AppleClang 21 arm64 Release build now also uses compact subtree pattern classes during eligible fixed-tree GTR+R4 and LG+R4 model fits. The shorter-alignment threshold requires at least 8,192 tips. The native inference command on one simulated DNA alignment and one empirical protein alignment reached identical fitted trees, scores, model coefficients and evaluation counts.

| Input and model | Workers | Actual evaluations | Objective | Whole CPU before → after (s) | Wall before → after (s) | Peak RSS before → after (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Multicopy C, 63 patterns, GTR+R4 / DTL | 1 | 600,000 | −219,762.47203 | 113.97 → 59.61 | 581.27 → 322.10 | 629 → 538 |
| TL17, 47 patterns, LG+R4 / sequence only | 4 | 709,999 | −42,391.75891 | 208.64 → 132.54 | 1,099.49 → 667.13 | 1,284 → 1,395 |

These are single equal-work pairs on a shared machine. Process CPU fell by 47.7% and 36.5%, respectively. Four-worker TL17 used 111 MiB more peak memory. The DNA pair had RF 76 to simulated truth and both empirical outputs had RF zero to the submitted tree. Each endpoint passed a separate aioi and IQ-TREE fixed-state sequence check. Both stopped at the evaluation ceiling. The 28 fixed-tree model-fit processes also reproduced the same fitted science fields in all ten comparison groups, including the 15- and 64-pattern controls. For the reversed order pairs on family C, mean whole process CPU fell from 1.47 to 0.55 seconds for DNA and from 14.42 to 11.43 seconds for protein.

At this snapshot 12 of 40 registered ordinary runs had verified outputs, including the two fixed-work pairs above and the 15-pattern control. The other 28 had no completed process receipt. The complete 107-test suite passed on the measured candidate and all 560 fresh five-method comparisons succeeded. All tracked CMake, source, header, test and reference inputs used for qualifying the candidate matched the working checkout. A second build rooted at the working checkout and a separate test of the short-pattern optimization on Linux AArch64 were in progress. [Inputs, source hashes, fixed-work scientific equality, per-process timing and the five-method results](short-pattern-ordinary.json.gz)

## Short-pattern qualification on Linux arm64 and an independent macOS repeat

On Linux arm64 with GCC 13.3, compact fixed-tree model fitting for 16–63 patterns reduced CPU time in both of the first completed, equal-work, 10,000-tip inference pairs. The GTR+R4/DTL pair (multicopy C, one worker, 600,000 evaluations) used 233.96 → 185.12 CPU seconds, a 20.9% reduction. Both trees had RF 76 to the generating tree. The LG+R4 pair (empirical TL17, four requested workers, 709,999 evaluations) used 336.31 → 177.33 CPU seconds, a 47.3% reduction. Both matched the submitted tree's unrooted topology. Peak RSS was 660 → 660 MiB on DNA and 1,559 → 1,558 MiB on protein. The old and new Linux builds returned exactly the same fitted tree, model, score components and search record within each pair. Native and IQ-TREE fixed-state replays agreed for every returned endpoint. A second Linux binary with the proposed cross-platform dispatch repeated those two scores, trees and evaluation counts at 189.08 and 175.30 CPU seconds.

All 20 Linux fixed-model probes passed independent sequence scoring and matched across builds in all six groups. Of eight prescribed ordinary runs, five returned verified results at this snapshot, with two complete pairs. The candidate passed all 103 Linux CTests registered in this environment. The full Linux five-method comparison was in progress with the qualified non-MPI GeneRax build. The MPI-enabled executable failed the registered output contract. A non-MPI build with assertions disabled failed during gene-tree optimization. The independently verified five-method smoke run with the matched non-MPI build succeeded.

On macOS, reversing the 10,000-tip multicopy C GTR+R4 comparison gave 67.81 CPU seconds for the compact method followed by 137.11 for its parent. Across both execution orders the whole-process means were **125.54 → 63.71 CPU seconds**, a 49.3% reduction. The two pairs reproduced the same complete model, objective and tree. These CPU-limited and fixed-work qualifications do not establish convergence of a terminal 10,000-tip tree search. [Linux and macOS receipts, scientific comparisons, resource measurements and test scope](short-pattern-linux-arm64.json.gz)

## Short-pattern fits on GNU/Linux arm64

Optimized GCC 13 arm64 builds now use compact fixed-tree GTR+R4 and LG+R4 model fits at 8,192 or more tips with 16–63 distinct patterns. The four ordinary inference pairs used 10,000 tips each, with 63 distinct patterns on multicopy C and 47 on the empirical alignments. The table gives the actual counted evaluations, whole-process CPU, peak resident memory, verified joint objective on C and sequence log likelihood on the empirical inputs. RF compares C with the simulated truth and empirical inputs with their submitted topology.

| Input | Requested threads | Counted evaluations | CPU seconds, parent → compact | Reduction | Peak MiB, parent → compact | Objective, both | RF, both |
|---|---:|---:|---:|---:|---:|---:|---:|
| Multicopy C, GTR+R4/DTL | 1 | 599,999 | 233.96 → 185.12 | 20.9% | 660 → 660 | -219,762.612 | 76 |
| Multicopy C, LG+R4/DTL | 1 | 600,000 | 1,040.44 → 612.29 | 41.2% | 2,202 → 2,202 | -272,025.794 | 76 |
| Kew4757, GTR+R4 | 1 | 710,000 | 53.00 → 17.77 | 66.5% | 348 → 348 | -41,803.351 | 0 |
| TL17, LG+R4 | 4 | 709,999 | 336.31 → 177.33 | 47.3% | 1,559 → 1,558 | -42,391.758 | 0 |

All four pairs matched in every reported scientific field, the full output tree including lengths, and counted work. The initial comparisons used an arm64 Linux container with a four-CPU quota and 6,500 MiB RAM. A fresh Linux build of the unified dispatch reproduced the same four scientific outputs in a separate two-CPU, 4,000 MiB container. Its individual whole-process CPU times were 189.08, 643.62, 18.21 and 175.30 seconds in table order. The four comparisons have one original process per arm. The repeated runs had different resource limits. The combined implementation passed all 103 Linux tests and 107 macOS tests. Twenty fixed-model probes, the eight original ordinary outputs and their independent native and IQ-TREE sequence checks are in the archive. All matched-work 10,000-tip searches reached the evaluation budget.

The standard five-method Linux comparison independently verified both 560-run inventories and all 560 matched scientific results. Across operating systems some fitted scores and byte-level tree outputs differ. The table uses only within-Linux pairs. [Executables, build and resource settings, all run inventories, independent scores and platform differences](short-pattern-gnu-qualification.json.gz)

A macOS four-worker repeat on empirical TL17 reversed the process order. Mean CPU over the two orders fell from 224.35 to 145.77 seconds (35.0% less), finishing with the same tree, complete model and score in all four runs. Peak RSS went from 1,284 to 1,395 MiB in the first pair and from 1,225 to 988 MiB in the second. This panel establishes a CPU improvement and leaves the direction of the memory change uncertain. [Both timing orders and fixed-state checks](short-pattern-gnu-qualification.json.gz)

## Short-pattern searches at equal CPU budgets on macOS

Three executables used the same initial tree and search CPU ceiling on 10,000 tips. The historical baseline is 899a80c8. The immediate parent and short-pattern build differ in the fixed-tree model fitter. Four of six enrolled three-arm groups had independently verified endpoints at this snapshot. Scores are sequence-plus-DTL objectives on multicopy C and sequence log likelihoods on empirical TL17. RF is unrooted split distance to simulated truth or the submitted empirical tree. The last two columns record the first observed candidate snapshot reaching each comparison arm’s final objective. Progress records can fall just after a soft CPU ceiling.

| Input | CPU budget (s) | Historical score | Parent score | Short-pattern score | RF, historical / parent / short | First accepted SPR, short (s) | Historical score reached (s) | Parent score reached (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C-dna | 30 | -233,498.75 | -220,232.58 | -219,918.53 | 114 / 76 / 76 | 9.78 | 3.21 | 30.02 |
| C-aa | 30 | -285,644.22 | -275,074.74 | -275,074.74 | 114 / 76 / 76 | 27.24 | 27.24 | 28.7 |
| C-dna | 120 | -230,651.19 | -219,701.80 | -219,701.80 | 114 / 78 / 78 | 14.44 | 18.55 | 120.18 |
| TL | 120 | -42,404.37 | -42,404.37 | -42,404.15 | 0 / 0 / 0 | none | 120.2 | 120.2 |

At 30 CPU seconds short-pattern fitting improved the C DNA joint objective by 314.05 over its immediate parent with the same RF distance. The two DNA objectives matched at 120 seconds. C protein at 30 seconds also matched its parent, while TL17 at 120 seconds gained 0.22 without moving topology. C protein and Kew DNA at 120 seconds lacked a complete three-arm comparison at this snapshot. Each comparison of final scores uses independent native and IQ-TREE fixed-parameter rescoring of the sequence component. [Enrolled jobs, reported targets, process resources and standing-suite timeouts](short-pattern-cpu-targets.json.gz)

## Four-worker R4 model fitting on GNU/Linux arm64

The experimental native fitter evaluates the four discrete rate categories concurrently on a fixed topology. Each worker visits the same pattern classes, keeps its own partials and transition cache, and writes its category's root likelihoods. The final weighted sum follows the serial order. The test used 10,000 tips, 21 model-optimizer evaluations per process, a four-vCPU Linux arm64 allowance and 6,500 MiB memory. Each condition included the production serial fitter, one worker on the experimental executable, two workers and four workers. Short empirical one- and four-worker runs included both execution orders. The entries compare one and four workers on the **same executable**. Counts give repetitions in each arm. Whole-probe wall time includes process startup, reading inputs and independent rescoring.

| Dataset, alphabet, alignment | Runs at 1 / 4 workers | Fit wall at 1 (s) | Fit wall at 4 (s) | Fit speedup | Fit CPU change | Whole-probe speedup |
|---|---:|---:|---:|---:|---:|---:|
| TL-aa-short | 2 / 2 | 7.563 | 2.393 | 3.16× | +8.1% | 2.25× |
| K-dna-short | 2 / 2 | 0.281 | 0.156 | 1.80× | +46.2% | 1.34× |
| C-aa-short | 1 / 1 | 12.922 | 3.884 | 3.33× | +10.6% | 2.44× |
| C-dna-short | 1 / 1 | 0.412 | 0.248 | 1.66× | +66.1% | 1.35× |
| K-dna-full | 1 / 1 | 1.182 | 0.678 | 1.74× | +57.5% | 1.15× |
| B-aa-full | 1 / 1 | 18.562 | 5.464 | 3.40× | +10.7% | 2.17× |
| C-dna-full | 1 / 1 | 2.220 | 1.024 | 2.17× | +44.7% | 1.55× |
| TL-aa-full | 1 / 1 | 10.447 | 3.124 | 3.34× | +3.9% | 1.95× |

All 36 fits across eight conditions returned the same per-condition final likelihood, frequencies, exchangeabilities, four rates and weights, rate matrix and evaluation count as the serial production build. Every distinct output model was independently evaluated on the same data, tree and branches with aioi and IQ-TREE 3 (absolute tolerances 1e−6 and 1e−4). C and B are simulated multicopy families. K denotes Kew4757 and TL denotes TL17. The short alignments have 47 empirical or 63 simulated patterns. Fixed-tree fit wall speedups were 3.16–3.40× for LG+R4 and 1.66–2.17× for GTR+R4. Aggregate fit CPU rose 4–11% and 45–66% respectively. The ordinary tree-search timings, CPU-capped search quality and the choice of whether to enable the parallel path require their own comparisons. [Prototype diff, input and executable hashes, all times, memory and independent score checks](category-workers-linux-fixed.json.gz)

## Elapsed time to an identical 10,000-tip search result

Both GNU arm64 executables received four threads and the same fixed work allowance. The experimental build also uses the requested workers during compact FreeRate model fitting. The original build used one worker in this phase and could use four for reconciliation. Each arm ran separately in the shared Linux VM with the same four-vCPU and 6,500 MiB allowance. The wall column covers the complete infer process, including independent final verification and output. All three pairs matched exactly on the final tree with branch lengths, model parameters, counted search work and likelihood components. Each stopped at its evaluation limit. The final sequence score was independently reproduced with native aioi and IQ-TREE. Scores are sequence log likelihood on Kew4757 and TL17 and the joint DTL objective on multicopy C.

| Dataset | Counted evaluations | Whole wall seconds, original → parallel | Speedup | Process CPU seconds | Peak MiB | Final score, both | RF, both | First SPR/NNI wall seconds | First recorded final score, wall seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TL-aa-short | 709,999 | 197.07 → 113.96 | 1.73× | 196.9 → 202.5 | 1558 → 1558 | -42,391.758 | 0 | — / — | 195.8 / 112.8 |
| C-dna-short | 599,999 | 162.66 → 146.93 | 1.11× | 211.9 → 214.9 | 894 → 898 | -219,762.612 | 76 | 56.6 / 56.8 | 131.1 / 115.7 |
| K-dna-short | 710,000 | 21.27 → 13.39 | 1.59× | 21.2 → 22.5 | 349 → 348 | -41,803.351 | 0 | — / — | 21.1 / 13.2 |

The following differences compare the most recently published committed incumbent at the same elapsed time. Positive values favor the parallel build. Real-time checkpoints use time since the native progress logger started. Once the command has exited, its verified terminal score is carried forward. Scores between checkpoints are unobserved. C reached its first improving tree move at practically the same time in both arms, then reached the same final objective 15.4 seconds earlier with parallel fitting.

| Dataset | 15 s | 30 s | 60 s | 90 s | 120 s | 180 s |
|---|---:|---:|---:|---:|---:|---:|
| TL-aa-short | +85.31 | +98.11 | +10.79 | +0.00 | +67.61 | +12.39 |
| C-dna-short | +0.00 | +0.00 | +0.00 | +0.00 | +1,766.28 | +0.00 |
| K-dna-short | +522.76 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

The short empirical inputs have 47 patterns and C has 63. This first snapshot has independently checked endpoints for six of 28 enrolled processes across fixed-work primary, full-length, controls, reversed orders and same-executable thread-scaling comparisons. The other 22 had no final process receipt in this snapshot. Each displayed speedup is one paired observation. The fixed-work endpoints do not establish convergence of a full external tree search. [All enrolled arms, progress events, peak RSS, command receipts, independent scores and 560 five-method checks](category-ordinary-wall.json.gz)

### Multicopy LG+R4/DTL and serial controls

On multicopy C with 10,000 tips, 1,000 species and 63 protein patterns, the fourth prespecified comparison reached 600,000 counted evaluations on both builds. Wall time for the complete search fell from **658.71 to 303.83 seconds (2.17×)**. Process CPU rose from 709.80 to 768.76 seconds, and peak RSS rounded to 2,202 MiB on both runs. The fixed-work endpoint, including tree, branch lengths, fitted parameters and joint objective (−272,025.794, RF 76), matched. Both native and IQ-TREE sequence rescoring passed. The first improving SPR appeared at 95.0 and 76.2 elapsed seconds. The same final objective first appeared at 622.8 and 270.2 seconds, before the independent postsearch verification. At 30 elapsed seconds the last published experimental incumbent was 4,761.31 joint units higher, at 120 the two matched, and at 300 the difference was +3,048.95.

Both prespecified serial controls used one effective worker and matched all scientific fields. Kew4757 with one requested thread took 21.29 versus 21.52 elapsed seconds. C DNA with a memory limit and a 30-evaluation cap took 67.35 versus 66.62 seconds. This snapshot checks 12 of 28 enrolled processes, including all eight primary short-alignment runs and four control processes. The first ordering gives whole-process speedups of 1.11–2.17× across the four primary pairs. Reversed-order timings and full-length runs have separate enrollments. [New receipts and equal-wall checkpoints](category-ordinary-wall-protein.json.gz)

### Comparison with the original single-worker revision

The original 899a80c8 executable supports one worker. It was rerun on all four reduced 10,000-tip inputs in the same Linux arm64 environment as the four-worker prototype. The original had a 180-search-CPU-second ceiling in addition to the evaluation cap so that it could return a verified fit. Both original DNA jobs reached the evaluation cap. The two original protein jobs reached the CPU ceiling. The parallel jobs reached their evaluation caps. Each number below is a single run. Each final tree and parameter set passed independent sequence scoring in aioi and IQ-TREE. The multicopy objectives include DTL and the empirical objectives are sequence log likelihoods.

| Dataset | Counted evaluations, original / parallel | Whole wall seconds | Process CPU seconds | Final objective, original / parallel | Objective gain | RF, original / parallel |
|---|---:|---:|---:|---:|---:|---:|
| K-dna-short | 710,000 / 710,000 | 96.17 / 13.39 | 96.10 / 22.49 | -41,820.440 / -41,803.351 | +17.09 | 0 / 0 |
| C-dna-short | 600,000 / 599,999 | 204.06 / 146.93 | 203.86 / 214.86 | -230,375.178 / -219,762.612 | +10,612.57 | 114 / 76 |
| TL-aa-short | 657,306 / 709,999 | 181.08 / 113.96 | 181.00 / 202.50 | -42,404.504 / -42,391.758 | +12.75 | 0 / 0 |
| C-aa-short | 495,522 / 600,000 | 260.01 / 303.83 | 259.58 / 768.76 | -284,913.271 / -272,025.794 | +12,887.48 | 114 / 76 |

At 120 elapsed seconds on multicopy C, the parallel build’s last published incumbent was 10,888.58 joint units higher on DNA and 10,573.36 higher on protein. It first reached the original terminal objective after 104.2 seconds on DNA and 92.1 on protein. The verified protein command ran for longer than the original because it continued to 600,000 evaluations. Both original C runs finished without an accepted topology move. The parallel runs accepted their first SPR at 56.8 and 76.2 elapsed seconds. This comparison includes intervening changes to branch fitting, model estimation and search. The preceding immediate-parent comparison isolates category parallelism. [All four original builds’ outputs, budgets, resource use, common-time trajectories, fixed-state checks and links to their paired runs](category-ordinary-historical-wall.json.gz)

## Production category-parallel FreeRate fitting

The ordinary inference command now uses up to four requested threads to fit GTR+R4 or LG+R4 on eligible native arm64 workspaces with at least 8,192 tips and 16 compressed site patterns. It assigns the four rate categories to separate workers. Each worker owns its pruning buffers and transition-matrix cache. The final mixture combines category contributions in the original order. The optimization applies during model fitting, including sequence-only and joint inference. A live memory limit selects the existing serial fitter. Release qualification covers Apple clang 21 and GNU 13 on Linux arm64.

For the following GNU Release pairs, both executables had four CPUs available and the ordinary CLI requested four threads. The previous product fitted the model serially. Each row reached the same evaluation count, returned identical tree bytes, branches, model parameters and scores, and passed separate aioi and IQ-TREE sequence rescoring. Times cover the complete command, including final verification. These are single paired observations on the shared VM.

| 10,000-tip input | Counted evaluations | Previous → new wall s | Speedup | Previous → new process CPU s | Previous → new peak MiB |
|---|---:|---:|---:|---:|---:|
| TL17 protein, sequence only | 709,999 | 206.51 → 121.88 | 1.69× | 206.25 → 215.99 | 1,556 → 1,558 |
| Kew 4757 DNA, sequence only | 710,000 | 24.12 → 16.41 | 1.47× | 23.90 → 28.29 | 348 → 348 |
| Multicopy C DNA, joint DTL | 599,999 | 168.43 → 161.31 | 1.04× | 218.15 → 236.98 | 875 → 892 |

The short alignments used 47 or 63 patterns. Both initial attempts at multicopy C protein terminated with signal 9 before returning a fitted tree, at 438.9 and 62.6 elapsed seconds. No whole-command speed ratio is available for that pair. The earlier prototype's timings are listed separately above. Across the 72 registered Linux executions, 68 process receipts were available at this snapshot. Five returned signal 9, including three of the full-length fixed-fit runs. The four ordinary full-length arms were outstanding. All 32 boundary controls completed, including 8,191/8,192 tips, 15/16/63 patterns and requests for 1, 3 and 8 workers. All 103 Linux CTests passed. The standard five-method comparison finished 560/560 fresh runs with identical scientific fields and counted work. [GNU build identity, all enrolled arms, standard suite and audited output inventories](category-checked-gnu.json.gz)

On Apple arm64, all 107 CTests passed, including a comparison at 8,192 tips with ambiguous observations and zero or repeated category rates. In a separate 21-evaluation model-fitting benchmark on the same production executable, going from one to four requested threads reduced elapsed time from 8.90 to 4.19 seconds on TL17 protein, 12.74 to 5.47 on multicopy C protein, 0.55 to 0.48 on Kew DNA and 0.67 to 0.60 on C DNA. All 12 measurements, including four parent controls, returned identical per-input fitted models and scores. Independent native and IQ-TREE rescoring verified all 12. Each time covers the fixed-fit probe process. [Apple fixtures, Release build fingerprint, CTest log, timing and independent full-state scores](category-checked-apple.json.gz)

### Four completed Apple production comparisons

Both Release executables received four requested threads. The parent used serial fixed-tree rate fitting. All eight ordinary 10,000-tip searches stopped at the evaluation ceiling, returned identical paired trees including branch lengths, fitted models, reconciliation and counted evaluations, and passed independent native and IQ-TREE sequence rescoring. Each time is one whole-command observation on the shared Apple arm64 host.

| Input | Counted work | Parent → production wall s | Wall speedup | Parent → production CPU s | Parent → production peak MiB |
|---|---:|---:|---:|---:|---:|
| TL17 LG+R4, sequence only | 709,999 | 145.50 → 124.33 | 1.17× | 119.34 → 126.80 | 1,628 → 2,348 |
| Kew 4757 GTR+R4, sequence only | 709,999 | 27.80 → 27.76 | 1.00× | 17.56 → 24.02 | 408 → 362 |
| Multicopy C GTR+R4, DTL | 600,000 | 55.39 → 50.81 | 1.09× | 55.82 → 63.85 | 953 → 871 |
| Multicopy C LG+R4, DTL | 600,000 | 596.81 → 270.09 | 2.21× | 414.77 → 438.93 | 2,320 → 2,483 |

The C protein fit first reached its common terminal joint score of −272,026.108 after 578.54 seconds in the parent and 253.53 in production. Its first accepted topology move occurred at 33.47 and 38.87 seconds respectively. These runs used 47 or 63 site patterns. The fresh Apple default five-method suite succeeded on 560/560 runs. The archive includes search scores at common elapsed checkpoints, the 12 model-fit probes and complete 107-test Release results. [Production commands, timings, endpoint replays, returned models and suite](category-production-apple-standing.json.gz)

For a separate **full 256-site** LG+R4/DTL multicopy family B on Linux arm64, the earlier parallel prototype finished 481,324 evaluations in 484.77 seconds against 832.53 for its parent (1.72×). Peak memory was 2,210 MiB in each arm. The first SPR occurred at 266.9 versus 260.8 seconds, and the common joint score of −1,307,730.400 was first observed at 433.3 versus 794.0 seconds. At 120 seconds the prototype was 697.84 log units behind the parent; by 600 seconds it was 3,782.24 ahead. Both independently verified trees and models were identical within the pair. The refactored production binary's initial full-length Linux attempts on B ended with signal 9, so this full-length observation belongs to the prototype. [All enrolled stages, original receipts, score trajectories and cross-engine checks](category-ordinary-full-prototype.json.gz)

### Linux protein rerun and full-length empirical DNA

The two previously interrupted Linux C protein commands were rerun in reverse order after waiting for more VM memory. At 600,000 evaluations the parent and production release returned identical trees, branches, sequence and DTL scores, model parameters and independently verified RF 76. Whole-command elapsed was **1,120.03 → 385.19 seconds (2.91×)**. Aggregate CPU was 940.22 → 985.72 seconds and peak RSS was 2,200 → 2,202 MiB. Both cgroup memory-event counters stayed unchanged throughout the new processes. The two original signal-9 exits remain in the separate initial archive.

The first accepted SPR appeared at 440.14 → 89.39 seconds, and the same terminal joint score (−272,025.794) first appeared at 1,081.39 → 349.69 seconds. At 300 elapsed seconds the production incumbent was 10,573.36 log units ahead. Both binaries requested four threads. The rerun is one pair on a shared VM. Variation in elapsed time before model fitting also affects these observations.

On the **full-length empirical Kew 4757 DNA** input under GNU arm64, 900,000 fixed evaluations gave 257.41 → 261.77 seconds and an identical final log likelihood of −753,099.228. At 693,674 evaluations the released run used one active worker and measured 123.20 → 138.63 seconds. The full empirical DNA pair at the larger cap exercised four workers without an observed end-to-end gain. In a separate Apple **same-binary** Kew short control, requested workers ran in order 1, 4, 4, 1. Mean elapsed was 41.31 seconds at one worker and 29.86 at four (1.38×). The four results matched at 709,999 evaluations. [Initial full-length failures, rerun memory counters, per-worker results, all registered arms and elapsed score checkpoints](category-production-extra-panel.json.gz)

### Reusing protein child projections inside four-worker fitting

An experimental Apple Release build of the production code reused the transition projection for each distinct LG child pattern when many parent patterns share that child. For a single unambiguous tip it read the corresponding matrix column directly. The trial kept the original state summation order for ambiguous tips and internal children. The per-worker scratch ceiling was 2 MiB. All 32 fixed-work fitter and boundary runs returned identical per-input fitted states and passed native and IQ-TREE independent scoring.

On the empirical TL17 short protein alignment, two whole-inference pairs with reversed order went from 126.43 to 95.76 seconds (1.32×) and from 147.91 to 136.89 seconds (1.08×). On the first multicopy C protein pair, elapsed increased from 283.23 to 301.98 seconds. The Kew DNA control measured 29.41 to 29.93 seconds. All these pairs used four threads and the ordinary evaluation ceiling; every paired tree, model, score and count matched. The full-length B protein fixed-fit probe also took longer in its first four-worker pair, 21.01 to 28.99 seconds. The evidence supports retaining this change as a prototype while the additional full-length and reverse-order runs complete. At capture 40/54 registered process receipts had passed both independent scorers and 14 were outstanding. All 107 CTests and 560 fresh five-method comparisons passed. [Implementation patch, full enrollment, completed pairs, source and exact repeated-fit evidence](protein-child-projection-pilot.json.gz)

### Full-length multicopy protein and empirical whole-search scaling

The released Apple arm64 executable completed the 10,000-tip multicopy B LG+R4 joint DTL inference on all 256 sites in **421.78 s**, compared with **863.38 s** for its release parent (2.05×). Both requested four threads and returned the same tree, branch lengths, model coefficients and joint score (−1,307,730.393) at 481,325 evaluations. The first recorded attainment of that score moved from 839.10 to 398.97 s. The model-fitting phase took 630.63 → 230.90 s. Whole-process CPU increased from 465.34 to 498.14 s and peak RSS from 2,148 to 2,771 MiB. The separate GNU VM pair on this full input ended with signal 9 in both arms.

The full empirical TL17 LG+R4 sequence-only pair on the shared GNU arm64 VM went in the other direction. At 899,999 evaluations the parent took 780.87 s and the new executable took 988.16 s, both returning −201,525.206. Model fitting took 292.73 → 103.56 s, but the branch sweep took 482.53 → 879.37 s, including 432.66 → 786.23 s verifying branch coordinates. The verified terminal score first appeared at 777.18 → 984.43 s. Both runs peaked near 1,528 MiB. A single pair under concurrent workloads cannot isolate the cause of the difference in the branch sweep.

With the **same released executable**, these shorter 10,000-tip ordinary searches reached identical results at one and four requested workers. Kew used the mean of two runs per worker count, the other cells one run each. Apple and GNU endpoints were verified separately.

| Input and objective | System | One worker, elapsed s | Four workers, elapsed s | Speedup |
|---|---|---:|---:|---:|
| Kew 4757 short, GTR+R4 sequence | Apple | 41.31 | 29.86 | 1.38× |
| Kew 4757 short, GTR+R4 sequence | GNU | 22.27 | 20.70 | 1.08× |
| TL17 short, LG+R4 sequence | Apple | 287.24 | 140.97 | 2.04× |
| TL17 short, LG+R4 sequence | GNU | 225.30 | 131.92 | 1.71× |
| Multicopy C short, GTR+R4 joint DTL | Apple | 86.90 | 69.05 | 1.26× |

At capture, 25 of 32 registered runs had verified receipts, two had exited with signal 9 and five had no completed receipt. Every reported comparison passed both native and IQ-TREE fixed scoring. [Registered pairs, hash-verified outputs, resource use, timing phases and elapsed score trajectories](category-production-full-and-scaling.json.gz)

### One, two and four workers in the same Apple release

The same production executable ran each short 10,000-tip search sequentially at the registered worker counts. All twelve commands returned identical scientific results within each input, including tree bytes, model, scores and actual evaluations. Each distinct sequence state passed independent aioi and IQ-TREE scoring. Kew has two observations per count, TL17 and multicopy C have one. The physical host had concurrent workloads.

| Condition | Elapsed s, 1 / 2 / 4 | Seconds to common terminal score, 1 / 2 / 4 | Four-worker speedup | Process CPU s, 1 / 2 / 4 |
|---|---|---|---:|---|
| Kew 4757 GTR+R4 sequence | 33.95 / 33.74 / 30.19 | 33.55 / 33.53 / 29.88 | 1.12× | 18.74 / 24.75 / 27.34 |
| TL17 LG+R4 sequence | 221.37 / 136.06 / 82.88 | 220.72 / 134.64 / 82.03 | 2.67× | 131.43 / 131.48 / 130.97 |
| Multicopy C GTR+R4 joint DTL | 60.43 / 59.46 / 54.37 | 45.28 / 42.94 / 42.88 | 1.11× | 56.75 / 59.67 / 69.36 |

Four-worker parallel efficiencies were 28%, 67% and 28% respectively. The two-worker comparison shows that most of the protein speedup survived through four workers in this run. Earlier one-versus-four trials above measured different absolute elapsed times on the same shared host. [All twelve production measurements, fixed scores, worker counts, elapsed trajectories and memory](same-release-one-two-four.json.gz)

The completed LG child-projection experiment verified all 54 registered processes. Full-length multicopy B measured 337.81 → 328.08 s, full empirical TL17 345.89 → 353.25 s, and the reverse-order short multicopy C pair 232.73 → 231.96 s. Repeat fixed-tree probes on both full protein inputs were slower on average. The mixed full-inference results leave the production kernel at `34ff7fdb`. [All completed projection trials, independently checked outputs and five-method verification](protein-projection-confirmation.json.gz)

### Full empirical runs on both systems

On the Apple host, full-length Kew 4757 GTR+R4 at 900,000 evaluations took 262.93 → 208.93 s (1.26×) and full TL17 LG+R4 took 299.91 → 242.35 s (1.24×) in parent/current order. Both pairs returned identical tree bytes, model, scores and counts. The common final objectives first appeared at 262.10 → 207.65 s and 297.71 → 239.74 s respectively. CPU consumption went from 157.7 to 194.7 s for Kew and 286.7 to 315.5 s for TL17. On GNU arm64 the same nominal 900,000-evaluation ceilings gave wall ratios of 0.98× for Kew and 0.79× for TL17. Scores and tree equivalence were evaluated independently within each platform. Different binaries, system loads and run orders preclude attributing the difference to operating system alone.

The full and same-executable follow-up panel closed with 30 independently verified endpoints and two signalled full-protein VM runs out of 32 enrolled commands. Its GNU multicopy C short DNA one/four-worker pair also returned identically at 231.66 → 186.81 s. [Final status by platform, verified additional receipts and all fixed-work comparisons](category-production-completion.json.gz)
