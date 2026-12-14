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
