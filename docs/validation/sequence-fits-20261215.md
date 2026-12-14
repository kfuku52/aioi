# GTR+R4 model trials, DNA branch sweeps and LG+R4 projections

## What changed

Three independent tests used the inference code in `9f6fb956`
(unchanged in `b8c9c080`, aioi 0.1.57-dev) as control.

1. Use compact subtree pattern classes in eligible adaptive GTR+R4
   model trials below 250 tips. The prior flat-scaling path ran those
   trials without grouping repeated subtree patterns. This changes
   summation order and can affect continuous estimates.
2. During eligible four-category DNA branch sweeps below 250 tips,
   defer updating ancestors while profiling an edge. Keep the BEAGLE
   verification of the result.
3. Reuse projected child rows on shared-root AVX protein branch sweeps
   at 4,096 or more tips starting at 192 compressed patterns. The old
   threshold was 384. The data budget remains 12 MiB.

The [run table](sequence-fits-20261215.tsv) records every timed invocation
including process CPU seconds, maximum process RSS, executable and tree
hashes and raw search trace hashes. Control and candidate refer to the
two builds within each study. Each Shirokane task ran four invocations
sequentially on the same eight pinned physical cores, GCC 13.2 Release,
BEAGLE CPU. The outer two runs use one build and the inner two use the
other. Each table entry gives the two-run mean for time and competing
core equivalents, and the higher of the two measured peaks for memory.
Competing work is busy time on the assigned logical CPUs beyond the
process CPU time divided by elapsed time. Hosts and load vary between
studies. The reductions cannot be added together.

## 247 gene copies and 125 species

We used the 768-nucleotide DTL + ILS simulation with the
[DNA command](dna-search-20261214.md#design) and `--nni-batching off`.
Both builds use ML, automatic η, screened starts and adaptive unrestricted
SPR with grouped moves. The limits per run were 6,800 s, 100,000 rounds
and 10¹² evaluations. Each isolated test ran control first. The first row
separately checks the earlier [root optimization](dna-root-20261215.md)
from `29983d97` to `9f6fb956`.

| Change and job | Host | Wall s | Reduction | CPU s | Peak MiB | Other cores | Affected phase s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous root change 135850588.1 | node-e0a17 EPYC 9654 | 716.10 → 402.85 | 43.7% | 1187.6 → 873.0 | 405 → 440 | 4.06 → 3.64 | Roots 330.76 → 25.87 |
| Model trials 135851031.1 | node-af65d Xeon 6966P-C | 242.34 → 211.10 | 12.9% | 568.6 → 543.7 | 422 → 399 | 1.91 → 2.18 | Model fitting 61.89 → 29.98 |
| Deferred updates 135851054.1 | node-15268 EPYC 9654 | 424.50 → 382.23 | 10.0% | 992.6 → 966.4 | 441 → 436 | 2.84 → 2.56 | Branches 96.45 → 52.89 |

All 12/12 runs reached ordinary stopping. For both changes in this
revision the candidate finished sooner in both orders. The deferred
updates reduced native partial computations from 422,638 to 60,974.
They reproduced the tree including lengths, raw trace, fitted joint
log likelihood of −80068.16742255 and 2,701,808 evaluations. The
model trials changed the fitted joint log likelihood to −80068.16437777
and evaluations to 2,702,200. The ordered action names matched but
branch lengths, scores and traces differed. The earlier root comparison
changed only evaluation indices within the ordered trace.

Unrooted, unnormalized RF was zero between builds and 38 to the
generating tree in every run. The leaf sets were checked. Re-evaluating
each saved rooted tree at its fitted GTR, category, D/T/L and η
parameters with `26e6209a` reproduced both likelihood terms and the
joint score within 3 × 10⁻¹¹. These checks establish agreement on this
input. No global optimality guarantee follows.

### Combined change on Shirokane

Job 135888653.1 on node-700f1 (Xeon 6966P-C) used the same command
and limits, with the candidate first and last. All 4/4 runs reached
the same ordinary stop at 46 rounds. The 247-copy mean wall time
fell by 25.3% (1.34×). Both orders favored the new build. The
candidate saw slightly less competing activity.

| Build | Wall s in execution order | Mean wall s | Mean CPU s | Peak MiB | Other cores | Fit s | Branch s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Control | 251.73, 250.62 | 251.18 | 577.78 | 428 | 3.12 | 65.55 | 68.09 |
| Integrated | 188.42, 186.73 | 187.58 | 518.29 | 400 | 2.86 | 32.16 | 39.65 |

The two control runs reproduced the isolated control. Both integrated
runs reproduced the isolated compact-fit tree with lengths, fitted
joint score, evaluation count and raw trace. Unrooted RF was zero
between builds and 38 to truth. Separate likelihood replay errors
were below 3 × 10⁻¹¹. The installed Linux build also passed the
[paired JC audit](../five_method_comparison.md) on job 135888657.

## 10,000-tip protein searches on Shirokane

Use the same eight-thread seed-0 ML interface with `--model LG+R4`,
`--datatype aa`, fixed root, SPR radius 4, staging, sequence seed and
both batching switches off. Use sequence only on Kew4757 and DTL on
simulation B. Each run had 2,400 s, 100,000 rounds and 1,500,000
evaluations available. Both hosts used Intel Xeon 6966P-C processors.

| Input and job | Patterns | Wall s | Reduction | CPU s | Peak MiB | Other cores | Branch s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew4757, node-78718, 135851073.29 | 195 | 273.11 → 262.68 | 3.8% | 696.6 → 670.1 | 1793 → 1796 | 2.15 → 1.76 | 153.93 → 143.76 |
| Simulation B, node-5dc31, 135851075.24 | 256 | 189.57 → 183.61 | 3.1% | 571.5 → 551.9 | 2534 → 2537 | 1.79 → 1.68 | 97.78 → 93.67 |

All 8/8 runs were partial at 1,499,999 evaluations (exit 6). None reached
ordinary stopping. Both orders reduced branch and CPU time. One simulation
pair was 0.06 s slower in wall time and the second was 11.99 s faster.
The change in competing load limits inference about the exact wall gain.
All four runs per input matched in fitted diagnostics, branch-labelled
tree and ordered trace. The respective objectives were −216369.94692138
and −1307804.78550915. Between-build RF was zero. Simulation B had RF
112 to truth. The empirical Kew input has no known true tree.
These measurements cover bounded sequence-only and DTL searches.
We have no full-search DTLX timing from this experiment.

## Integrated Apple Silicon checks

On Apple M2 Max, AppleClang 21 Release, the 247-copy control and
integrated build were run sequentially without another benchmark
active. The first candidate measurement overlapped tests and the
standing panel. The protein AVX change is inactive on this host.
The progress interval was 10 s. The [pruned inputs](dna-root-20261215.md)
used the same settings with seven rounds per stage.

| Input and conditions | Wall s | CPU s | Peak MiB | Model fitting s | Branch s | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 247 sequential | 158.84 → 115.86 | 415.11 → 356.70 | 614 → 459 | 42.06 → 14.06 | 34.86 → 21.16 | 38 |
| 247 overlapping work | 156.83 → 131.65 | 409.43 → 379.40 | 572 → 544 | 41.42 → 17.70 | 34.77 → 24.50 | 38 |
| 127 capped | 32.85 → 18.97 | 58.07 → 48.97 | 341 → 269 | 13.64 → 3.04 | 4.92 → 3.30 | 22 |
| 64 capped | 25.68 → 19.58 | 29.63 → 27.62 | 184 → 178 | 8.00 → 2.34 | 3.06 → 2.20 | 14 |

All four 247-tip runs reached ordinary stopping. The sequential
pair reduced wall time by 27.1%. Both pairs changed the fitted joint
log likelihood from −80068.16874029 to −80068.16821964 and the
evaluation count from 2,703,120 to 2,702,360. The four smaller
runs stopped at the round limit (exit 6). Their respective score
changes were +0.00001838 and −0.00000111. All pairs had RF zero,
identical action sequences and different raw traces. The separate
fixed-parameter replay agreed within 2 × 10⁻¹¹. Neither the Mac nor
the Shirokane panel had missing results, inference failures or timeouts.

Apple Release passed 111/111 tests including reference checks. GCC
13.2 Release passed 78/78 in build 135888652. The new 127-tip tests
exercise model trials and compare deferred branch sweeps against
eager pruning. The [standing five-method audit](../five_method_comparison.md)
verified 560/560 results. These are development runs kept separate
from the frozen public-version benchmark.

## Direct comparison after integration

Shirokane job 135889550.1 ran the [same direct comparison](dna-shirokane-20261215.md#direct-comparison-with-generax)
on the 247-copy holdout using build 135888652, commit `00554354`.
It used the same eight physical EPYC 9654 cores on node-15268, aioi first,
with 6,800 s per program. Aioi used `--nni-batching positive-start`
here. Both programs reached their ordinary stops. A stale build ID
in the first submission (135889281.1) triggered the executable check
before inference. The corrected study used a fresh directory,
updated build and patch hashes, and retained the check.

| Program | Version | Wall s | CPU s | Peak MiB | Other cores | Truth RF | Common DTL log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| aioi DTLX | 0.1.57-dev | 340.99 | 919.09 | 404 | 1.81 | 38 | −80102.8051 |
| GeneRax DTL | 2.1.3 | 44.68 | 343.22 | 812 | 0.21 | 42 | −80100.4969 |

Aioi took 7.63 times the elapsed time of GeneRax in this allocation.
The aioi executable, fitted tree, native score and raw trace matched
the integrated runs above.
The pair had different competing loads. In particular, the [earlier
direct pair](dna-root-20261215.md#direct-comparison-after-the-change)
used another CPU model. Comparing those ratios would confound
hardware and code changes. The peak is maximum process RSS for aioi
and sampled aggregate MPI RSS for GeneRax. Aggregate RSS can count
shared pages more than once.

The two trees differed by RF 8. Aioi recovered four more RF units
relative to the generating tree. GeneRax scored 2.308 log units
higher on the common criterion. For each returned topology we
checked the two fixed-topology IQ-TREE 3.1.4 GTR+FO+R4 refits,
using the better of the reported and uniform starting lengths.
We added the best fixed-rate DTL score over all 491 roots and
verified a fresh evaluation. The original aioi DTLX objective was
−80068.16437777. The common criterion uses a different model.
