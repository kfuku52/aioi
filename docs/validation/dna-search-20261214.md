# DNA DTLX search and model fitting on medium gene families

## Design

The reference is aioi 0.1.57-dev at `26e6209a`. The original
0.1.56 / 0.1.57 comparison used explicitly disabled NNI and SPR
batching on DNA. The ordinary FreeRate CLI default enables NNI
batching. We kept both of these controls distinct.

The primary DTL simulation has 253 gene copies, 125 species and
768 nucleotide sites. The DTL + ILS holdout has 247 copies and 768
sites. Empirical inputs are Triphyophyllum / Ancistrocladus orthogroups
with 24 species. OG0000057 has 431 copies and 2,094 sites, OG0000068
has 400 and 1,389, and OG0000042 has 502 and 1,503. All methods for an
input used the same starting tree with lengths, alignment, mapping
and species tree. The simulation and OG inputs matched the SHA-256
inventory of the December 12 study. The ILS holdout uses the separate
medium simulation inventory.

```sh
aioi infer --species-tree species.nwk --gene-tree start.nwk --mapping mapping.tsv \
  --alignment alignment.fa --datatype dna --model GTR+R4 --reconciliation DTLX \
  --x-rate auto --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
  --spr-staging radius4-adaptive --spr-stop-gain 1 --sequence-seed screened \
  --spr-batching on --nni-batching positive-start --max-evaluations 1000000000000 \
  --max-rounds 100000 --max-wall-seconds 6800 --profile-timing timing.json \
  --prefix aioi --progress-log progress.jsonl --progress-interval 30
```

The normal runs used the safety limits above, with 21,600 s per arm
on the 502-copy pair. The Mac logged progress at 10 s intervals.
The search may stop at the practical threshold after two small
unrestricted rounds and final refitting. No run is evidence of a
global optimum. Wall time covers the whole process. The same safety
limits do not imply equal work. Peak memory is process RSS in MiB.
Other workloads were allowed on both hosts.

We checked every returned tree against the input taxon set and used
DendroPy to compute unrooted, unnormalized RF distances. Only the
simulations have known generating trees. For empirical data, a zero
between-run RF establishes the same splits, not their correctness.
We rescored the saved rooted trees and lengths in a separate
`26e6209a` process with `evaluate`, the fixed root, fitted GTR
exchangeabilities, frequencies, category rates and weights, D/T/L
rates and η. The reported objective is the sum of sequence and
reconciliation log likelihoods within DTLX. We checked both terms
separately. This test verifies the returned score, not optimality.

## Existing strategies on Shirokane

Job 135796513.1 ran all four settings to normal stops on the same
eight physical cores of node-732cd with GCC 13.2 Release. The rows are in
run order. Other CPU use on those cores averaged 2.0–2.8 cores across
the four runs. There was one timing per setting.

| SPR groups | NNI groups | Wall s | Peak MiB | Rounds | Sequence ln L | DTLX rec ln L | Joint ln L | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| on | on | 175.46 | 397 | 50 | −117766.961 | −722.291 | −118489.252 | 18 |
| on | off | 241.50 | 445 | 61 | −117762.312 | −720.501 | −118482.813 | 14 |
| off | off | 271.91 | 445 | 67 | −117765.534 | −721.404 | −118486.938 | 18 |
| off | on | 175.51 | 410 | 50 | −117766.962 | −722.291 | −118489.253 | 18 |

The two fastest settings lost about 2.31 log units relative to the
unbatched search. An NNI group can be accepted before the SPR scan.
The new option keeps NNI groups out of the primary search and its seeds
while allowing them in the optional independent positive-η search.
It keeps the better fitted result. This preserves the primary candidate
for that run. It cannot guarantee that a faster restart finds the same
optimum as an unrestricted single-move restart.

## Mechanisms and local checks

The second change extends the existing fixed-tree pattern-class scorer
to adaptive GTR+R4 fits on 250–499 copies with flat BEAGLE scales.
It evaluates each distinct subtree pattern once per category, sharing
work across up to four category workers. Branch verification retains
the original backend. LG+R4 and the other staging policies keep their
previous dispatch. Grouping partial likelihoods can change roundoff,
the fitted parameters and the subsequent search trajectory.

Mac tests used an Apple M2 Max, AppleClang 21 Release, eight requested
threads and the BEAGLE 4.1.0 pre-release CPU libraries. All times below
include initialization, search and output. Each ordinary run stopped
after two small unrestricted rounds. We timed processes with
`/usr/bin/time -l`. Different host loads, including builds and regression
tests during some runs, limit the precision of the timings.

| 253 copies | SPR | NNI | Wall s | Peak MiB | Model fit s | Rounds | Joint ln L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reference | off | off | 241.78 | 1065 | 66.56 | 67 | −118486.938214 | 18 |
| Reference | on | on | 162.96 | 569 | 56.62 | 50 | −118489.251836 | 18 |
| Reference | on | off | 171.87 | 1224 | 44.93 | 61 | −118482.814165 | 14 |
| New batching policy alone | on | positive-start | 115.92 | 579 | 39.60 | 50 | −118482.814165 | 14 |
| Compact fit alone | off | off | 164.22 | 484 | 23.38 | 67 | −118486.938215 | 18 |
| Both changes | on | positive-start | 92.23 | 456 | 15.09 | 50 | −118482.813118 | 14 |

SPR alone and the new restart policy alone returned byte-identical
gene trees, including branch lengths. The primary result won in both
runs. Compact fitting alone preserved the reference splits with a
joint difference of −0.0000014. The combined result changed six splits
by symmetric difference from the unbatched reference and reduced RF to
truth by four. Changing the search options accounts for part of the
total time difference. The 92.23 s run is not a same-settings comparison
against the first row.

A second Mac timing returned 202.40 s for the reference, 152.51 s
with compact fitting and 94.73 s with both changes. The repeats
reproduced their respective tree bytes and objectives. Across two
runs each, mean elapsed time was 222.09, 158.37 and 93.48 s.
Only the comparison between the first two holds move grouping
constant. The compact-only comparison on Shirokane node-5dc31
(job 135797510.1) reached ordinary stops on eight physical cores.
With both groupings disabled the reference took 269.11 s and
445.7 MiB. The candidate took 254.13 s and 418.1 MiB. The time
spent fitting the sequence model fell from 56.51 to 41.98 s.
The trees had identical splits and RF 18 to truth. The joint
difference was −0.00000182. The competing load averaged 2.6 and
2.7 cores. This was one pair and does not establish a universal speedup.

### Short empirical checks

Both Mac binaries ran twice in reference, candidate, candidate,
reference order with grouping of tree moves disabled. All eight runs
ended at the 45,000-evaluation cap in round one with exit code 6.
Peak RSS is the maximum across the two runs per arm. Model fit times
are means in seconds. The score differences are candidate minus
reference. These are partial endpoints, not final accuracy results.

| Family | Tips | Reference s | Compact s | Fit s | Peak MiB | Δ joint ln L | Between-run RF |
| --- | ---: | --- | --- | --- | --- | ---: | ---: |
| OG0000057 | 431 | 6.07, 6.04 | 4.25, 4.17 | 2.83 → 1.09 | 1184 → 800 | −0.000699 | 0 |
| OG0000068 | 400 | 8.51, 8.61 | 4.99, 5.01 | 5.42 → 1.94 | 1550 → 839 | −0.002690 | 0 |

On Shirokane the same 45,000-evaluation design yielded eight partial
runs out of eight planned, all with between-run RF zero. OG0000057
(job 135797513.9) took 11.11 and 11.84 s before, 8.02 and 8.10 s
after, gaining 0.0000094 log units. Peak RSS fell from 921 to 571 MiB.
OG0000068 (135797513.11) took 15.16 and 15.97 s before, 9.49
and 9.41 s after. The difference was below 0.000001 log units.
Peak RSS fell from 952 to 581 MiB.

## Independent probes

The following isolated tests used the same eight physical cores within
each pair and ran to normal stopping on the 253-copy simulation.
Shirokane build 135797027 included experimental switches that do not
ship. All pairs were checked from the archived trees. Each task had
one run in each arm. Rounded times include all stages.

| Task | Change | Reference s | Probe s | Δ joint ln L | Between-run RF |
| --- | --- | ---: | ---: | ---: | ---: |
| 135797054.1 | Stop grouping after the first five rounds, an unrestricted pass or a gain below one | 195.91 | 237.58 | +0.25235 | 0 |
| 135797054.2 | Space out parameter fits and skip alternate branch sweeps after large gains | 168.38 | 167.89 | +0.00971 | 0 |
| 135797054.3 | Try radius two before four after gains below two, keeping unrestricted checks | 201.17 | 214.92 | 0 | 0 |
| 135797054.4 | Raise accepted SPR group limit from 16 to 48 and test limit from 64 to 128 | 269.41 | 263.10 | 0 | 0 |
| 135797055.5 | Compact model trials without category parallelism | 329.26 | 412.49 | −0.000002 | 0 |
| 135797055.6 | Share NNI likelihoods across the two exchanges and parallelize patterns | 268.98 | 256.15 | 0 | 0 |

The first four controls enabled both types of batches. The others
disabled both. All returned RF 18 to truth. The higher group limit
produced an identical trace, so it did not demonstrate a mechanism for
the small timing difference. Spacing out the fits had a negligible
total effect. Sharing NNI scores changed evaluation counts and needs
more evidence. Compact model trials with a single worker were slower
than the existing parallel trials. The retained implementation permits
four category workers.

## Positive-η unrestricted rescoring

In the original two-group OG0000057 run (135796515.9, first arm),
the process spent 887 s overall. The inclusive sequence evaluator
recorded 725 s and visited 17.9 million candidate rows. Phase counters
can overlap. At a continuous-parameter plateau the optimizer rescored
SPR candidates under the new model. On 250–499 copies the initial
unrestricted scan could share sequence scores when paired with DTLX
workers, but the replay fell back to one traversal per placement at
positive η.

The change allows the existing sequence midpoint workspace on that
replay for DNA only. It requires adaptive FreeRate scoring on a binary
tree, four categories, at least four requested workers, all patterns
in memory, no explicit memory budget and at least 2,048 remaining
comparisons and eligible raw SPR candidates. It does not change which
placements are visited. The replay skips already fitted trees and
evaluates them individually with their fitted lengths and roots.
Reconciliation is recomputed in ordinary order. Contender and shortlist
checks use the original arithmetic.

### Restart from a late empirical tree

We initialized OG0000057 from the December 12 fitted tree and model
(135380548.11, aioi 0.1.57-dev). We held η at 0.19938427835742026,
supplied the fitted GTR, FreeRate and D/T/L parameters as starts,
turned sequence seeding off, enabled both kinds of move groups and
refit through practical stopping with gain one. This setup took
82.85 s and did not exercise the replay. We used its fitted tree,
lengths and parameters for **both** timed commands, now with
`--spr-stop-gain 0 --max-evaluations 2500000 --max-rounds 30 --max-wall-seconds 2400`.
Other settings followed the DNA command above. This measures
convergence from a warm start with fixed η. It does not measure a
complete search from the original input with automatic η.

| Apple M2 Max | Wall s | Peak MiB | Sequence candidate rows | Joint ln L | RF to control |
| --- | ---: | ---: | ---: | ---: | ---: |
| 45fa1ad1 | 358.11 | 2528 | 17,142,625 | −97656.139115 | 0 |
| Shared replay | 98.28 | 1285 | 207,603 | −97656.139115 | 0 |

Both runs reached `free-rate-small-continuous-gain` after three
rounds and 1,672,618 evaluations. The output trees including branch
lengths and the ordered traces matched byte for byte. The model,
scores, parameter diagnostics and search counters matched. A fresh
fixed-parameter evaluation returned the same sequence and
reconciliation scores. The [timing records](dna-replay-20261214.json)
include the progress windows in which the jobs reported rescoring.
Those windows cover only sampled checkpoints. This was one pair
under variable load. The processes briefly overlapped and other
tests ran concurrently. The reduction in row visits is independent
of the wall-time noise.

## Coverage at the first decision

All nine ordinary Mac search runs and eight short Mac controls in
the tables were checked. Of the seven paired Shirokane simulation
probes, six had both arms complete. Cache expansion (135797055.7)
was still running. The four-setting pilot and the two-arm parallel
compact fit test had all six results. Eight short, six-round-per-stage
probes on OG0000057 (135797056.9) were partial as planned. The
OG0000068 repeats in 135797056.11 were still in progress.

The separate empirical pilot 135796515 and compact fit tests
135797511 each cover two OGs. They had no verified
complete pair at the first decision. Independent-start jobs
135798530, 135798531, 135798535 and integrated jobs 135799024,
135799026 and 135799027 were queued. The archived GeneRax 2.1.3
DTL time of 40.39 s with RF 30 on the 253-copy input came from a
different allocation on December 12. It is not a matched comparison
against the new code. No claim about beating GeneRax follows here.

## Follow-up on the probes

Cache expansion in 135797055.7 doubled the main cache byte limit and
quadrupled the entry limit. Both 253-copy arms reached normal stopping
with identical traces and trees. Wall time fell from 278.01 to 267.88 s,
while peak RSS rose from 451 to 491 MiB. Both six-round empirical
screens are also complete (135797056.9 and .11). All 16 fits ended
at the round cap. The larger cache increased mean elapsed time on
both OGs, from 73.82 to 76.43 s and 83.11 to 85.72 s. It was not
adopted. The NNI score-sharing probe gave means of 68.33 and 80.39 s
respectively. Variation in the controls, especially on the second OG,
precludes a general speed claim.

## Compact fitting at ordinary stopping on empirical DNA

The OG0000057 pair in 135797511.9 ran on the same eight physical
cores of node-08c0c, with both groupings disabled. The control and
compact-only builds completed 109 rounds each, with 9,347,718 and
9,347,736 evaluations. The returned trees had the same unrooted
splits and RF 242 to the input. The joint scores were
−97660.648815970 and −97660.648815997, a difference of −2.69 × 10⁻⁸.
Reconciliation scores matched, and both fixed-tree replays agreed
with the respective inference within 5 × 10⁻¹⁰.

| Build | Wall s | Peak MiB | Sequence fit s | Fit workers | Competing cores |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control | 674.97 | 1021 | 183.69 | 8 | 1.70 |
| Compact | 591.13 | 744 | 101.67 | 4 | 1.96 |

The reduced fitting time explains most of the 12.4% reduction in
total wall time in this pair. The OG0000068 pair in 135797511.11
was still in progress. This comparison covers the full inference,
separately from the fixed-η warm-start experiment.

## Grouping on empirical DNA

The empirical pilot ran all six settings of `26e6209a` to ordinary
stops on node-abe13 (135796515.11, OG0000068, 400 tips) and node-78718
(135796515.9, OG0000057, 431 tips). Every tree was rescored
successfully. Competing load averaged 3.95, 2.90 and 2.88 of eight
cores on node-abe13 and 3.60, 3.22 and 2.72 on node-78718 in run order.
There was one run per setting and no known truth.

| Tips | SPR groups | NNI groups | Wall s | Peak MiB | Joint ln L | RF to start |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 400 | on | on | 892.84 | 1071 | −75576.515510 | 352 |
| 400 | on | off | 395.60 | 1039 | −75570.146739 | 344 |
| 400 | off | off | 789.16 | 1040 | −75567.911114 | 346 |
| 431 | on | on | 887.40 | 1055 | −97652.389490 | 264 |
| 431 | on | off | 973.77 | 1051 | −97633.306333 | 274 |
| 431 | off | off | 585.92 | 1017 | −97660.648816 | 242 |

At 400 tips SPR grouping alone reduced time but lost 2.236 log units
relative to disabling both. At 431 tips the same change increased
time and gained 27.342 log units. These controls do not test the new restart-only option.
They argue against universally enabling grouped moves in primary searches.

On the 253-copy simulation, a Mac control with compact fitting and SPR
groups but single NNIs took 141.32 s and 524 MiB. The 94.73 s repeat
with restart-only NNI groups on the same executable reduced evaluations
from 3,759,497 to 3,174,670 and returned an identical fitted tree.
The final integrated executable took 138.39 s with 438 MiB and reproduced
the 94.73 s run's score, fitted state, tree and ordered trace. Model
fitting alone took 37.15 s compared with 16.21 s in that repeat.
The integrated run overlapped both a five-method suite and other
inferences. The variation limits any inference about small speed differences.

## Work-based DNA SPR

The 247-copy DTL + ILS holdout exposed a discontinuity. The earlier
dispatcher disabled shared SPR evaluation below 250 copies even with
over 200,000 placements in an unrestricted pass. For DNA the decision
now uses the existing work thresholds below 500 copies. An eligible
scan requires at least 2,048 placements and evaluations, or 8,192 for
joint unrestricted positive-η scoring. Protein cutoffs are unchanged.
An explicit memory limit disables this additional work sharing.

These Mac runs use the command above with SPR groups enabled and NNI
groups **off**. The full control is `45fa1ad1`. The intervening change
`a5ac1151` had a minimum of 250 tips and could not affect this input.
The prototype and installed candidate implement the same dispatch.
All three runs reached the ordinary stop, with two small unrestricted
rounds, 46 total rounds, 2,728,575 evaluations, η = 0.03558846 and
joint ln L = −80068.168740. The fitted state, ordered search trace
and tree with lengths matched byte for byte where serialized. RF to
truth was 38. Standalone evaluation agreed within 2 × 10⁻¹¹.

| Build | Wall s | User + system s | Peak MiB | End of η = 0 stage, s | Peak SPR scoring workers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control | 814.13 | 844.90 | 537.5 | 356.27 | 1 |
| Prototype | 316.18 | 589.88 | 1115.2 | 101.22 | 7 |
| Installed | 331.80 | 605.66 | 976.4 | 117.31 | 7 |

The installed candidate used 59.2% less wall time and 81.7% more
peak RSS than the control. There was one run per build with variable
overlapping work. The η = 0 stage used 1,950,362 evaluations. The end score
was −80080.777540 each time. The root and η profile still took
127.96 s in the installed run.

Two shorter controls used `a5ac1151` and the installed candidate,
in candidate-first order. From the same 247-copy family, retain
the labels `g%04d` at zero-based indices `floor(247*i/n)` for
`0 <= i < n`. Prune the rooted starting and truth trees, retain
the associated alignment rows and mappings, and keep the complete
species tree. Both sizes used 768 sites and `--max-rounds 7`.
All four runs were partial with exit 6. Fitted states, scores and
trees with lengths matched at the cap, though traces and evaluation
counts differed. These runs test dispatch and do not establish
normal-stop accuracy.

| Tips | Wall s | Peak MiB | Evaluations | Joint ln L | RF to truth |
| ---: | --- | --- | --- | ---: | ---: |
| 64 | 32.78 → 28.50 | 119 → 192 | 164,253 → 164,128 | −31809.351704 | 14 |
| 127 | 88.93 → 41.31 | 171 → 353 | 331,449 → 331,752 | −53337.621639 | 22 |

The original worker test assumed eight cut workers for unrestricted
scans at all sizes. The smaller workspaces use four. The new 127-
and 247-tip tests check four workers and retain the eight-worker
500-tip tests. They compare scores with a serial pass and full-tree
evaluation, including skips during replay. Linux build 135801942
failed this initial assertion, so the queued measurement 135801944
was withdrawn before execution. Corrected build 135802476 passed
78/78 native tests and the Mac build passed 111/111 tests. The
replacement 247-copy pair 135802478 awaited eight cores.

The [checked records and paired-study plan](dna-workload-20261214.json)
include a separate Shirokane comparison, 135802960, with the final
binary and GeneRax 2.1.3. Both tasks were queued at this decision.
Each input uses the same eight physical cores sequentially, reversing
method order between 253 and 247 tips. GeneRax uses eight MPI ranks
and its own SPR default with GTR+FO+R4. Aioi uses the command above
including restart-only NNI grouping. Each inference has a 6,800 s
ceiling. The plan scores both returned trees under the same fixed-rate
DTL criterion after IQ-TREE refits and also measures RF to truth.
Native DTLX and DTL likelihoods are not directly ranked.

## Reproducibility

The [checked run records](dna-search-20261214.json) include the input
and tree digests, work counters, replay deltas, process RSS and process
times. On Shirokane we used `qsub -wd` in each study directory,
`-pe def_slot 8 -binding linear:8`, checked the physical cores, and
unpacked inputs under the job's XFS `TMPDIR`. Each completed run group
wrote one compressed archive and one JSON receipt to shared results.
We verified the archive SHA-256 and every member before replay.
Diagnostic phase times can overlap and should not be summed.
The Mac's `rss_mib` comes from the process monitor and Shirokane's
`rss_kib` from GNU time. `rf_start` measures
distance from the input tree. An empirical starting tree is not truth.
