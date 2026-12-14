# DNA DTLX follow-up on Shirokane, December 15

These are development runs, separate from the frozen 0.1.56-dev and
0.1.57-dev comparison. All families and command settings follow the
[December 14 DNA design](dna-search-20261214.md#design). Each task
used eight physical x86-64 cores on one host. All timed runs include
initialization, topology search, fitting and finalization. Other work
could share those cores. All RF values count unrooted split differences.

## Direct comparison with GeneRax

Job 135802960 tested aioi 0.1.57-dev at `29983d97` (build 135802476)
against GeneRax 2.1.3 using the [registered plan](dna-workload-20261214.json).
The two simulations have 125 species and 768 nucleotide sites. Both
programs received the same starting tree and branch lengths, alignment,
mapping and species tree. Aioi used GTR+R4, DTLX with automatic η,
adaptive SPR to unrestricted radius, gain threshold 1, grouped SPR and
`--nni-batching positive-start`. GeneRax ran eight MPI ranks with
GTR+FO+R4, UndatedDTL, SPR at the native default radius, seed 0,
initial D/T/L rates 0.1/0.1/0.2 and `--do-not-reconcile` to omit final
sampling. All four reached normal stopping within 6,800 seconds. Aioi
also had limits of 10¹² evaluations and 100,000 rounds. The algorithms
consume different amounts of work.

| Tips | Host | Method in execution order | Wall s | CPU s | Peak MiB | Other busy cores | Truth RF | Common ln L |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 253 | node-9ee04 | GeneRax DTL | 32.89 | 254.48 | 1357 | 0.11 | 30 | −118533.3594 |
| 253 | node-9ee04 | aioi DTLX | 153.38 | 326.77 | 401 | 2.52 | 14 | −118516.8956 |
| 247 | node-c67be | aioi DTLX | 684.66 | 1170.75 | 404 | 4.12 | 38 | −80102.8048 |
| 247 | node-c67be | GeneRax DTL | 33.73 | 257.96 | 815 | 0.22 | 42 | −80100.4996 |

Between-method RF was 20 on the DTL simulation and 8 on DTL + ILS.
The wall ratios (aioi / GeneRax) were 4.66 and 20.30. In both pairs,
aioi faced substantially more concurrent activity. Each ratio comes
from one pair. Aioi memory is peak process RSS. GeneRax memory is
the peak sampled sum of the MPI process tree. One-second sampling
may miss brief peaks and shared pages can be counted more than once.

The [checked outputs](dna-paired-20261215.json) include native
aioi scores, input-specific hashes and both IQ-TREE refits. The
native DTLX objectives were −118482.813124 and −80068.167423.
An independent aioi `evaluate` at the emitted root and fitted
parameters reproduced both components within 3 × 10⁻¹¹.

### Common scoring recovery

All four initial IQ-TREE scoring attempts stalled at startup after
printing the seed and reached the 1,200 s limit. Jobs 135849414.1
and 135849418.2 repeated only this downstream stage with
`OMP_TOOL=disabled`. Original inference timings and archives were
preserved. The retries verified the original tree digests and used
the same eight-thread IQ-TREE 3.1.4 binary, GTR+FO+R4, seed 7 and
fixed topologies. We checked the archive member digests, tip sets,
eight output tree topologies and each likelihood in the IQ-TREE
reports. We used the better of the emitted-length and uniform-length
fits. The common score adds the best fixed-rate DTL likelihood over
all 503 or 491 roots. Each DTL result matched a fresh evaluation.
All four retries succeeded. The common criterion favors aioi by
16.464 on 253 tips and GeneRax by 2.305 on 247 tips. It measures
a different quantity from distance to the generating tree.

## Isolated changes

All 27 inference runs in the [11 follow-up tasks](dna-returned-20261215.tsv)
stopped normally. No task in this table was missing, failed or timed
out. We verified input digests, archives, all members, tree labels,
RF and component scores with a separate `26e6209a` process. The TSV
records actual order, elapsed time, CPU, peak RSS, competing activity,
fitted likelihoods and trace hashes. The 502-tip run allowed 21,600 s
per method, all other runs 6,800 s. Evaluation and round limits match
the direct comparison.

The following controls hold move grouping fixed within each pair.
Each job reached identical splits. For the simulations, RF measures
distance to truth. Empirical families have no known generating tree.

| Task | Change | Tips | Wall s | CPU s | Peak MiB | Other cores | Tree with lengths and trace |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| 135797511.11 | Compact model trials | 400 | 1289.77 → 1187.83 | 2879 → 2296 | 1045 → 765 | 3.80 → 4.33 | Both changed |
| 135799920.11 | Shared SPR rescoring | 400 | 869.03 → 451.01 | 1534 → 1145 | 1074 → 1069 | 2.73 → 2.74 | Both identical |
| 135799920.9 | Shared SPR rescoring | 431 | 928.44 → 421.29 | 1393 → 913 | 1052 → 1050 | 3.20 → 2.50 | Both identical |
| 135802478.1 | Work-based SPR | 247 | 1302.94 → 436.26 | 1359 → 759 | 288 → 385 | 4.04 → 3.88 | Both identical |

Compact fitting changed the joint objective by less than 2 × 10⁻¹⁰.
The other three comparisons had identical scores. RF to truth remained
38 on the 247-tip holdout. The empirical results show that sequence
reuse during rescoring can materially reduce whole-command time.

## Changes in search policy

In the TSV, `base` and `skip` identify control and candidate.
An arm without grouping flags disables both. The suffixes `spr`,
`nni` and `positive` enable grouped SPR, grouped NNI or grouped
NNI only on the independent positive-η restart. The candidate in
`compact14` uses compact model trials, `restart14` adds the NNI option
alone, and `combo14` combines both. These three use `26e6209a` as
control. The isolated `replay14` test adds shared sequence rescoring
to that control. The `smallfix14` pair tests `a5ac1151` against
`29983d97`.

The table compares disabling both grouping flags against grouped SPR
and restart-only NNI. Positive Δ means the latter gave higher joint
DTLX log likelihood. Times are means where an arm was repeated.
The 502-tip test used the restart-only change. The other rows also
include compact model fitting.

| Task | Tips | Wall s | Peak MiB | Δ joint ln L | Between-run RF | RF to truth |
| --- | ---: | --- | --- | ---: | ---: | --- |
| 135799024.2 | 253 | 349.41 → 190.17 | 459 → 397 | +4.125 | 6 | 18 → 14 |
| 135799026.1 | 247 | 1318.77 → 1305.53 | 288 → 289 | +0.008 | 0 | 38 → 38 |
| 135799027.11 | 400 | 748.66 → 318.59 | 1044 → 759 | −2.236 | 70 | — |
| 135799027.9 | 431 | 879.79 → 1095.35 | 1021 → 717 | +27.342 | 80 | — |
| 135798535.1 | 502 | 6497.32 → 1467.90 | 626 → 623 | +46.682 | 168 | — |

On the 253-tip simulation the independent NNI-only trial
135798530.1 took 202.94 and 198.05 s against 306.61 s for SPR
grouping with single NNIs. The trees with lengths were identical,
with different search histories. On 247 tips the two settings in
135798531.2 took 1430.46 and 1387.86 s with identical histories.
The biological interpretation of empirical differences remains open.
Grouping stays configurable because its effects vary by input.
