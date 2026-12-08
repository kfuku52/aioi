# Inside cache and independent verification for large X1 fits

The paired Shirokane tests used the existing signed simulations B and C.
Each gene tree has 10,000 tips mapped to 1,000 species. B has 768 DNA
columns and uses GTR+R4. C has 256 protein columns and uses LG+R4. Each
pair uses the same eight bound physical cores and GCC 13.2 Release.
Timings include final verification and publication. Memory is GNU time
peak RSS. Host CPU and exact executables are recorded per run.

## Cache admission

The zero-transfer positive-X1 evaluator can use up to two entries per
gene node, capped at 65,536 for large trees under the standard limits.
The shared cache still charges every clade and raw join against 64 MiB.
The CLI reports both the requested and effective entry ceilings.
At positive transfer, dense inside rows cost about 20 KiB each. The
ordinary large X1 passes retain completed rows for clades of subtree
height four or greater. Raw rotation results live through the current
mixture calculation. Directed root reuse retains its existing policy.
Explicit memory plans and nondefault inside cache limits retain their
existing policies.

Job 134813341 and its recovery 134813801 compared three policies. The
GTR+R4 positive-transfer EPYC pair at 64 evaluations took 171.25 s with
the stock cache, 213.71 s when storing all completed rows and skipping
raw results, and 40.50 s when storing only deep completed rows. The
test reproduced the full scientific and search outputs in both modified
arms. The dense policy reduced current-generation joins from 1,358,527
to 55,172. The same qualitative ordering appeared in the two LG+R4 Xeon
pairs (94.41 / 111.27 / 24.50 and 97.59 / 115.31 / 24.22 s) and the
reverse-order GTR+R4 Xeon pair (101.65 / 120.17 / 22.59 s).
Three original tasks exited before inference because
the original runner allowed AMD CPUs only. The recovery records CPU
models and compares paired arms on the same allocation.

The local GTR+R4 size sweep illustrates the entry limit at T=0. The
8,192 and 16,384-entry caps each still required more than 3.59 million
joins at 160 evaluations. At 32,768 and 40,000 entries the same work
required 45,789 and 38,332 joins. The dense height and byte probes used
24 evaluations at T=.01. Under 64 MiB, height three through five gave
similar short-run wall, and height six was slower, and height two
took more than twice as long. Raising the byte cap to 128 MiB provided
no consistent wall gain.

## Matched inference after cache changes

Job 134814054 completed eight reciprocal pairs at 160 evaluations and
fixed eta .02, rate mixture, rooted start, branches and DTL rates.
T=0 used D=.8372800868004222 and L=.022207158338049683. T=.01 used
D=.19 and L=.23. Every process reached the evaluation limit. For each
pair, the model, separate and joint likelihoods, exact Newick tree
with branches, trace, search counters and independent verifier matched.
RF uses the generating gene tree with all 10,000 verified tip labels.

| Tasks | Panel | Transfer | CPU | Median wall s before → after | Median peak RSS MiB before → after | Joint log likelihood | RF |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 1–2 | GTR+R4 | 0 | EPYC 9654 | 12.77 → 10.21 | 2,104.21 → 2,155.64 | −3,016,942.490 | 120 |
| 3–4 | GTR+R4 | .01 | Xeon 6966P-C | 239.01 → 23.96 | 2,169.51 → 2,163.37 | −3,023,500.976 | 120 |
| 5–6 | LG+R4 | 0 | Xeon 6966P-C | 12.93 → 10.59 | 3,479.96 → 3,563.23 | −1,305,853.774 | 114 |
| 7–8 | LG+R4 | .01 | EPYC 9654 | 372.42 → 44.48 | 3,547.89 → 3,541.18 | −1,312,269.611 | 114 |

The evaluation cap in this panel falls within the NNI scan. Separate
SPR replays exercise placements after initialization.

## Dense final verification on Genoa

Job 134814057 compared the two-worker verifier with the serial paired
tile kernel after the cache changes. Its four pairs use 64 evaluations
with T=.01, eta=.02, on eight bound EPYC 9654 cores. They preserve all
scores, their independent differences, search traces, branches and
parameters. The additional workers accelerate dense tiles in the same
order, with the existing residual checks.

| Model | Paired wall s before → after | Final verification s before → after | Peak RSS change MiB |
| --- | ---: | ---: | ---: |
| GTR+R4 | 42.71 → 35.22 | 31.16 → 23.80 | +0.59 |
| GTR+R4 | 44.71 → 35.83 | 33.04 → 24.07 | +0.85 |
| LG+R4 | 46.43 → 39.93 | 33.40 → 25.96 | +1.23 |
| LG+R4 | 45.75 → 39.71 | 32.21 → 25.86 | +0.98 |

## Parallel and batched prototypes

The scratch structured solver processed two right-hand sides in the
same species-tree traversal. On 108 captured RHS vectors and 400
repetitions per arm, all six alternate-order AMD pairs reproduced the
individual outputs, the recorded vector bits and independent residual
checks. The replay also compared individual and paired results in the
four supported rounding modes. Median serial and pair times were
approximately 2.60 and 2.48 seconds. The initial scratch harness
exited with a segmentation fault because the residual reader still
referenced the scalar solver's RHS buffer. Giving the verifier the
current RHS and its own scratch fixed the fault. Jobs 134813522 and
134813580 retain both results. The paired solver remains a prototype.

A local 192-placement unrestricted SPR probe compared one reconciliation
worker with four and eight independent workers. Under a shared 64 MiB
budget, duplicating the backends and partitioning the cache made the
positive-transfer case take 34–60 seconds against 3.29–3.58 seconds
with one worker. Giving each worker 64 MiB produced only small
positive-transfer wall savings, used more CPU and increased the
reconciliation-only peak substantially. All ordered scores matched.
Independent workers remain experimental at this size.

Keeping the recipient-mean table populated between candidate evaluations
matched all four 256-evaluation positive-transfer pairs in job 134814347.
The measured aggregation phase saved 0.10–0.14 s, while whole-process
effects ranged from a 0.91 s reduction to a 2.02 s increase. Candidate
crossing reuse remains experimental.

## Ordered SPR work

Job 134814276 replayed the first 64 radius-four placements and 64
unrestricted placements starting at offset 100,000 for B and 1,000,000
for C. All 24 paired streams reproduced the move identities and the
three likelihood components byte for byte. The indexed cache changes
how many raw joins need computing, so the replay keeps those separate
work counters outside the score comparison. The first run, 134814158,
ended its comparison after treating the join count as a score field.
Its saved first-window likelihoods agree.

| Simulation | Radius | Transfer | Median reconciliation replay wall s before → after |
| --- | ---: | ---: | ---: |
| B | 4 | 0 | 0.83 → 0.06 |
| B | 0 | 0 | 0.97 → 0.11 |
| B | 4 | .01 | 89.06 → 3.48 |
| B | 0 | .01 | 100.50 → 3.85 |
| C | 4 | 0 | 0.93 → 0.07 |
| C | 0 | 0 | 1.31 → 0.40 |
| C | 4 | .01 | 95.68 → 3.43 |
| C | 0 | .01 | 101.06 → 4.08 |

These are three pairs per row on one bound physical Xeon core.
The replay includes opening the signed files, iterator advancement and
score publication. It measures reconciliation alone.

## Sequence repeat-class screen

A parent of a child whose site classes are all singletons has the
identity representative map. One prototype skips the hash construction
for those rows. The other also shares the representative token to
avoid propagating an unchanged identity map along the frontier.

Jobs 134813375 and 134813874 exposed an invalid empty-table read in
the DNA projected branch kernel. The DNA candidate runs exited 139.
They supplied no timing endpoints. The repaired kernels support an
implicit identity map, including branch-length updates. Job 134814200
completed all twelve repaired and baseline fits at 800,000 evaluations.
Six scientific fields agreed in all four allocations, including the
exact published tree, trace and independent final difference.

| Model | Baseline wall s | Identity map s | Shared identity token s |
| --- | ---: | ---: | ---: |
| GTR+R4 | 235.47 | 224.19 | 257.80 |
| GTR+R4 | 235.57 | 241.78 | 236.33 |
| LG+R4 | 198.28 | 199.19 | 205.16 |
| LG+R4 | 201.49 | 213.06 | 233.63 |

The two prototypes showed no consistent end-to-end improvement.

Enabling stable-child projection reuse on the shared-token prototype
preserved the same outputs in all four further pairs (134814494).
The GTR+R4 pairs took 253.10 → 302.64 s and 350.69 → 351.97 s.
The LG+R4 pairs took 238.13 → 259.56 s and 240.45 → 274.41 s.
This projection mode remains experimental.

## Reproduction

Use the signed A–C simulation suite from the [earlier large-tree tests](shirokane-six-hour-x-20261208.md).
The cache baseline is `58fefe9a`. The cache commits are `4860d447` and
`1511a9f6`. Genoa's dense final verifier change is `099fdf36`.
Build Release with GCC 13.2 and the same registered BEAGLE source.
The fixed-work CLI uses the following settings with the corresponding
species tree, gene tree, alignment, mapping, datatype and rates file.

```sh
/usr/bin/time -v aioi infer \
  --species-tree "$species" --gene-tree "$gene" --alignment "$alignment" \
  --mapping "$mapping" --datatype "$datatype" --model "$model" \
  --reconciliation DTLX --parameter-mode fixed --dtl-parameters "$rates" \
  --x-rate fixed:0.02 --free-rate-rates 0.25,0.75,1.25,1.75 \
  --free-rate-weights 0.25,0.25,0.25,0.25 --threads 8 --seed 0 \
  --root-search fixed --root-support off --traceback-mode off \
  --branch-optimization off --topology-moves spr --spr-radius 0 \
  --spr-staging off --spr-batching off --nni-batching off \
  --max-evaluations 160 --max-rounds 100000 --max-wall-seconds 420 \
  --prefix "$prefix" --profile-timing "$profile"
```

The verification study uses 64 evaluations and a 360-second ceiling.
For the 800,000-evaluation DTL controls, branch optimization is enabled,
the X-rate flag is omitted and a 900-second ceiling protects each arm.
The archived commands also emit progress logs.

## Normal stopping on the 502-tip plant family

Job 134814076 tested the baseline and both cache changes on
Triphyophyllum OG0000042, with 502 copies across 24 species. The
alignments have 1,503 nucleotide columns and 501 protein columns.
Both programs in each pair start from the same stored IQ-TREE 3.1.4
tree. The fits use ML DTLX with auto eta, adaptive radius-four and
unrestricted SPR, all-root search and the one-log-unit stopping
threshold. Search starts from the observed tree without sequence
seeding. Each arm has eight bound Xeon cores and a 3,600-second
safeguard.

| Model | Evaluations | Joint log likelihood | Fitted eta | Wall s before → after | Peak RSS MiB before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 13,924,328 | −154,189.899263 | 0 | 1,026.18 → 1,074.19 | 599.98 → 601.58 |
| LG+R4 | 7,082,865 | −80,195.315157 | .128016555 | 1,075.98 → 1,045.50 | 799.75 → 799.41 |

All four fits exited successfully after two small unrestricted SPR
rounds. Tree hashes including branches, likelihood components, fitted
parameters, trace and independent verification agree within each
pair. RF between each pair of unrooted fitted trees is zero on all
502 tip labels. The exact cache changes target larger sizes than this
family. The single timing pair per model shows different wall
variation in the two directions. The biological gene tree is unknown.

## Ordinary DTL controls

The 800,000-evaluation zero-transfer DTL controls exercise branch and
topology search with eta zero. Job 134814055 reproduced all scientific
fields in two pairs. Elapsed time was 235.96 → 316.34 s on GTR+R4 Xeon
and 335.00 → 325.56 s on LG+R4 EPYC. The GTR+R4 CPU times were
517.42 → 526.23 s, and most of the elapsed difference was in the
sequence preparation phase.

Job 134815407 repeated the 800,000-evaluation controls in alternating
orders on EPYC. GTR+R4 took 351.30 → 375.14 and 397.76 → 403.26 s.
LG+R4 took 353.71 → 368.96 and 333.05 → 361.06 s. The scientific
fields, candidate order, branch lengths and independent checks agree.
The estimate of other activity on the selected cores ranged from
58.50 to 66.53%, calculated by subtracting GNU time process CPU from
the nonidle core ticks. Paired activity was 1.53 to 3.14 percentage
points higher in the slower arms. CPU varied by +0.06–1.37% for
GTR+R4 and +2.16–2.31% for LG+R4.

Job 134817796 ran alternating 400,000-evaluation controls on two
separate Xeon allocations. The matched GTR+R4 wall times were
28.45 → 29.03 and 29.29 → 30.76 s. The LG+R4 times were
34.51 → 34.34 and 34.86 → 35.35 s. All scientific fields agree
and process CPU varies by at most 0.49% per pair. Other core activity
ranged from 35.83 to 57.56%. These results document the elapsed
variation and the limits of attributing it to either binary.

## Prioritize cuts after the radius-four search

The prototype records the best radius-four objective gain for each
pruned edge in the preceding round. During the next unrestricted
round it scans the 128 highest-ranked cuts first, then resumes the
ordinary order for the remaining cuts. Targets within each cut keep
their ordinary order. It can change which representation of an
NNI-equivalent move is visited first. An enumeration test retained the
same 666 distinct rooted topologies with changed order.

Job 134814270 compared the cache build and this prototype on two
eight-core Xeon 6966P-C allocations with the original ML stopping
settings. The search caps were 2,400 s per arm. These elapsed times
include final verification and output. All four runs stopped at the
wall ceiling. RF uses all tips and the generating tree.

| Model | Native joint log likelihood before → trial | RF | Evaluations before → trial | Wall s before → trial | Peak RSS MiB before → trial |
| --- | ---: | ---: | ---: | ---: | ---: |
| B GTR+R4 DTL | −2,814,511.408030 → −2,814,511.408030 | 16 → 16 | 15,631,151 → 15,364,399 | 2,402.86 → 2,402.98 | 2,212.32 → 2,036.46 |
| C LG+R4 DTLX | −1,269,463.952836 → −1,269,462.985770 | 44 → 44 | 12,825,810 → 12,627,391 | 2,404.13 → 2,404.22 | 2,728.18 → 2,729.78 |

The B endpoints have identical tree files, likelihood components and
fitted parameters. In C, the two traces agree through the decision to
broaden. The final move is an NNI in the cache arm and an SPR in the
priority arm. The fitted parameters and reconciliation likelihood
agree, and the sequence log likelihood accounts for the +0.967067
change. Both C arms finish in the eta-zero boundary stage. The C
result motivated a two-hour paired comparison. The prototype is
outside the default search.

### Two-hour follow-up on C LG+R4 DTLX

Job 134820175 ran two repetitions of each arm with a 7,200-second
search ceiling and eight bound physical cores on Xeon 6966P-C hosts.
The four independent allocations allowed concurrent runs. The attempt
to schedule a same-node 16-core allocation, job 134819976, remained
pending and was canceled after the separate runs started. Other core
activity ranged from 39.37 to 47.34%. The result compares objective
and RF at a shared wall ceiling on the same processor model.

| Task | Arm | Native joint log likelihood | RF | Evaluations | Wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Cache | −1,269,463.952836 | 44 | 21,207,612 | 7,204.43 | 3,446.04 |
| 2 | Priority | −1,269,462.985770 | 44 | 21,177,259 | 7,204.41 | 3,445.68 |
| 3 | Priority | −1,269,462.985770 | 44 | 19,885,946 | 7,204.28 | 3,643.84 |
| 4 | Cache | −1,269,463.952836 | 44 | 20,944,556 | 7,204.33 | 3,692.32 |

All four fits reached the ceiling and independently reproduced the
returned reconciliation score. Each arm's two-hour endpoint had the
same joint score and RF as its own forty-minute endpoint. The +0.967067
gain therefore replicated on Simulation C and RF stayed at 44.
The baseline's last progress ticks covered 9.90–10.16 million
unrestricted placements and the priority arm covered 8.84–10.13
million. The scan has 399,540,726 distinct placements. Both arms
ended in the eta-zero boundary stage. The result is limited to one
protein family with a small objective gain and equal RF. The priority
prototype remains outside the default, and the six-hour and
normal-stop 10,000-tip follow-ups were deferred.
