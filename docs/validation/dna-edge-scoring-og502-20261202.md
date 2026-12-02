# 502-tip DNA DTL branch and SPR scoring

On Shirokane, the six same-allocation comparisons of the selected implementation and its parent returned identical scores, branch lengths, model, topology, and complete objective traces. The median elapsed times were 373.39 s for the parent, 215.39 s for the selected Aioi, and 251.15 s for GeneRax. GeneRax finished first in one of six comparisons. The median paired speedups were 1.72× against the parent and 1.14× against GeneRax.

## Workload and convergence

Triphyophyllum OG0000042 contains 502 gene copies in 24 species, 1,503 aligned DNA sites and 1,500 distinct patterns. Each search started at the same IQ-TREE 3.1.4 tree and lengths. The parent was `e3275c8f`. GeneRax 2.1.3 used SPR, UndatedDTL and GTR+FO+R4 on eight local MPI ranks. Aioi used GTR+R4, all roots, a screened sequence seed, adaptive radius-four SPR followed by unrestricted search, no SPR batching of accepted moves and a stop gain of one log unit. Eight distinct physical cores were bound for both programs. Each paired allocation ran its arms in sequence. Other allocations could overlap. Process elapsed time includes initialization and final output. The GeneRax rank preflight is excluded. Peak RSS for a GeneRax MPI process does not give aggregate memory across the eight ranks. [Protocol, commands, run order, hashes and individual scores](dna-edge-scoring-og502-20261202.json)

| Paired allocation | Parent, s | Selected, s | GeneRax, s | Parent / selected | GeneRax / selected |
| --- | --- | --- | --- | --- | --- |
| confirm 1 | 372.69 | 214.86 | 265.59 | 1.73× | 1.24× |
| confirm 2 | 421.48 | 235.04 | 208.06 | 1.79× | 0.89× |
| confirm 3 | 391.82 | 247.38 | 252.19 | 1.58× | 1.02× |
| best 1 | 374.10 | 215.75 | 264.38 | 1.73× | 1.23× |
| best 2 | 365.05 | 215.03 | 239.92 | 1.70× | 1.12× |
| best 3 | 367.14 | 214.99 | 250.11 | 1.71× | 1.16× |

Aioi evaluated 4,117,253 topology candidates in 5,010,096 evaluations and 26 rounds. Its stopping rule was two successive small-gain unrestricted SPR rounds. The native sequence, DTL and joint log scores were −151912.996339398, −2277.577363920 and −154190.573703319. The alignment has no known true topology. Retaining the better of two IQ-TREE 2.4.0 fixed-topology refits per endpoint gave Aioi an advantage of 6.3911 sequence log units over GeneRax. The joint advantages under shared fixed DTL rates and under GeneRax EVAL were 9.1611 and 0.9511, respectively.

## Which changes contributed

In the medium-tree BEAGLE branch optimizer, a profiled edge consumes its inside row and sibling rows along its path. Deferring updates to the strict ancestors lets several probes share that work. BEAGLE still verifies every accepted coordinate. For broad DNA SPR scans, increasing the maximum cut group from 16 to 128 reuses each site's inside pass over more cuts. On AVX-capable x86, the four-state midpoint kernel now keeps the projected partial within one call. Its state, category and site sums retain their existing order.

| Paired experiment | Reference | Trial | Runs | Median reference / trial |
| --- | --- | --- | --- | --- |
| stages | regional | demand | 2 | 1.487× |
| stages | regional | blocks | 2 | 1.060× |
| full | regional | both | 3 | 1.601× |
| grafts | compact | fused | 3 | 1.078× |
| grafts | both | fused | 3 | 1.052× |
| classpair | both | repeats | 3 | 1.015× |
| best | fused | enhanced | 3 | 1.008× |

The last two rows test reuse of repeated DNA subtree patterns in this medium-tree branch workspace. With the other improvements in place, its ratios were 0.999×, 1.009× and 1.008×, and peak RSS grew by about 12 MiB. The selected version keeps the existing repeat-class dispatch. In the instrumented pair, inclusive branch optimization fell from 196.8 to 75.6 s and SPR midpoint scoring from 115.5 to 84.6 s. Profiling phase totals can overlap.

## Equivalent results and budgeted controls

The selected and baseline implementations yielded bit-identical score streams across 1,981,452 legal SPR placements on the initial and emitted trees at unrestricted distance and radii two and four. Independent whole-tree pruning on 378 sampled placements gave a maximum finite difference of 5.53×10⁻¹⁰. The emitted tree has exact-zero branches. The original finite-only diagnostic stopped at an impossible placement, so the corrected check counted and compared negative infinities explicitly. It found 916 such entries on the emitted tree across the three neighborhoods. All 20 negative-infinity samples also gave negative infinity under ordinary scoring.

At the wall ceilings measured from the same-allocation GeneRax runs, the two parent fits stopped at the wall budget. All four selected or repeat-class fits reached their usual stopping condition. In the two parent/selected comparisons, the selected process took 216.54 and 221.66 s, compared with GeneRax at 265.89 and 262.04 s. The capped LG+R4 controls on Shirokane took 140.24, 134.74 s for the parent and 91.63, 90.25 s for the selected implementation at 250,000 evaluations. The corresponding trees, traces, models and likelihoods matched. The four original protein commands exited during argument parsing because the benchmark launcher specified the evaluation limit twice. Their four corrected runs are reported separately.

Across the 80 registered Shirokane executions, 70 finished normally, six returned verified partial fits at their specified ceiling, and four had the command-line failure described above. No timeout or missing rows remained. On macOS arm64, two order-reversed pairs also reproduced the outputs at matched work for DNA and protein. The 108-test reference suite and 84-test sanitizer suite passed on macOS. Linux passed all 75 native tests. The 112-input five-method regression reproduced all 560 previous trees, metrics and reported objectives, with 1,120 independent RF checks. [Default-method comparison](../five_method_comparison.md)
