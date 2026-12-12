# FreeRate search at 8, 16, 32 and 64 cores

The test contrasts four changes against the December 10 eight-core baseline.
The Release baseline source is `8b8c579d`. The wider FreeRate paths preserve
the order of the search decisions and the site's contribution to each
sequence likelihood. Experimental measurements and binaries are frozen under
`/opt/benchmark/user/local-benchmarks/aioi-core-scaling.NuHfu7VQ`. Shirokane evidence is
under `/opt/benchmark/compute/benchmark_work/aioi-core-scaling.Jhkzivk7`.

- The compatibility build uses the existing eight-worker kernels with
  larger requests wherever the preceding kernel's gate required exactly
  eight. Its branch and model fit still use a maximum of eight workers.
- The root-profile prototype assigns two adjacent roots per group at widths
  above eight. Each lane has a private solver and publishes results in the
  original root order. Lookahead admits only funded profiles. The root and
  inside cache byte allowances sum to the preceding eight-lane allowance.
- The positive-eta SPR prototype uses a 3:1 split between reconciliation
  and sequence workers for supported medium trees. Reconciliation chunks
  shrink as the width increases to keep the lookahead within 6,144
  placements. A 16-worker experiment also tests an 8:8 split.
- An early candidate prototype split short changed-row NNI rescoring
  into up to 16 site bands. For eligible radius-four SPR the scaling
  candidate reuses a
  worker team across site blocks, with dynamically assigned cuts and a
  separate limit on the site preparation width.
- The follow-up prototype also widens the initial all-candidate NNI pass.
  It computes independent pattern bands, stores the weighted contribution
  for each candidate and pattern, and sums in the original pattern order.

## Registered Shirokane comparisons

The runner pins one hardware thread per physical core. Both arms use the
same allocation, with the eight-worker arm on a subset in the recorded
socket and NUMA order. Each receipt records NUMA node, affinity, Linux
Release binary and input hashes, command, CPU time, wall time, peak RSS,
stop reason, tree and trace hashes, and RF. The actual affinity is checked
before inference. Run outputs stay in node-local XFS scratch until the runner
publishes a checked archive. Jobs were submitted on December 10 JST.

| Panel | End condition | Widths | Job IDs |
| --- | --- | --- | --- |
| 253 tips, GTR+R4 DTLX | Ordinary stop with safety ceiling | 8, 16, 32, 64 | 135105919–135105922 |
| 253 tips, LG+R4 DTLX | Ordinary stop with safety ceiling | 8, 16, 32, 64 | 135105923–135105926 |
| 253 tips, GTR+R4 / LG+R4 DTLX | 7 rounds, independent worker changes and split | 16 | 135105928, 135105930 |
| 253 tips, GTR+R4 / LG+R4 DTLX | 7 rounds, initial compatibility and combined trial | 8, 16 | 135105973, 135105974 |
| 502 tips, Triphyophyllum OG0000042, LG+R4 DTLX | Ordinary stop with safety ceiling | 8, 16 | 135105992 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | 800,000 evaluations, fixed-parameter candidate rescoring controls | 8, 16 | 135106301, 135106302 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | 800,000 evaluations, ML candidate scans with fixed branch lengths | 16 | 135106297, 135106299 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | 800,000 evaluations, ML candidate scans with fixed branch lengths | 8, 16, 32, 64 | 135106298, 135106300 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 | NNI and radius-four SPR sequence replays | 8, 16 and 8, 16, 32, 64 | 135106269–135106272 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 | NNI and radius-four SPR sequence replays | 8, 16, 32 | 135106607, 135106608 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | Fixed-parameter candidate rescoring on delivery binary | 8, 16 | 135106675, 135106676 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | ML with fixed branch lengths on delivery binary | 8, 16 | 135106775, 135106776 |
| 10k tips, signed simulation A, GTR+R4 / LG+R4 DTL | 600,000 evaluations, crossed thread request and CPU affinity | 8, 16 | 135106882, 135106883 |

The medium simulations have 125 species, 768 DNA columns or 256 amino-acid
columns. Simulation A has 1,000 species and uses the same lengths. The
normal-stop ceiling is 2,355 search seconds and 2,400 whole-command seconds.
The fixed-work ceiling is 915 search seconds and 960 whole-command seconds.
These ceilings are safety limits. Endpoint comparisons require the recorded
work and stopping conditions to match.

Fixed-parameter inference can exercise native candidate rescoring. The
full candidate tables also require the sequence ML path. Jobs 135106062
and 135106063 were withdrawn before starting after checking this admission
condition. Their registered replacement jobs use ML with fixed branch
lengths. Fixed-parameter controls 135105994–135105997 and the first
10k ML jobs were retired or rejected before inference because their
template retained incompatible options. The follow-up register omits
`--spr-stop-gain` and, for fixed-parameter runs, `--sequence-seed`.
The first submissions and failure statuses remain in the receipts.

The historical GeneRax DTL comparison at eight EPYC 9654 cores was
34.88–35.45 seconds for DNA and 180.23–193.23 seconds for protein. It is
listed with the earlier eight-core aioi DTLX crossovers.
[Historical measurements](positive-eta-local-spr-20261210.md)

## Completed ordinary-stop comparisons

Within each pair the candidate uses the requested width and the
compatibility arm uses eight physical cores from the same allocation.
The root, all branch lengths, fitted parameters, native scores, search
trace, stopping reason and work counts match.

| Model | Job / host | Workers | Wall s, base → candidate | CPU s, base → candidate | Peak RSS MiB, base → candidate | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135105919 / node-2fdb1 | 8 → 8 | 813.48 → 807.97 | 3,016.03 → 2,996.83 | 499.54 → 499.56 | 18 |
| GTR+R4 | 135105920 / node-e1ac5 | 8 → 16 | 779.48 → 622.48 | 2,916.28 → 2,836.19 | 499.84 → 716.22 | 18 |
| GTR+R4 | 135105921 / node-0e153 | 8 → 32 | 804.12 → 574.70 | 2,968.45 → 3,025.07 | 499.51 → 1,153.52 | 18 |
| GTR+R4 | 135105922 / node-2b0e5 | 8 → 64 | 740.12 → 503.51 | 2,777.11 → 3,232.18 | 500.03 → 1,545.11 | 18 |
| LG+R4 | 135105923 / node-2fdb1 | 8 → 8 | 1,051.78 → 1,047.57 | 3,931.76 → 3,952.54 | 603.89 → 602.87 | 18 |
| LG+R4 | 135105924 / node-b85d3 | 8 → 16 | 1,065.30 → 829.45 | 3,987.75 → 3,684.72 | 603.14 → 820.48 | 18 |
| LG+R4 | 135105925 / node-08c0c | 8 → 32 | 1,045.80 → 748.70 | 3,904.12 → 3,850.16 | 603.20 → 1,255.84 | 18 |
| LG+R4 | 135105926 / node-595db | 8 → 64 | 959.04 → 651.35 | 3,622.43 → 4,002.79 | 607.56 → 1,652.30 | 18 |
| Triphyophyllum LG+R4 | 135105992 / node-e1ac5 | 8 → 16 | 1,125.14 → 1,061.25 | 2,743.99 → 3,041.63 | 802.65 → 840.93 | — |

All eight DNA fits used 4,115,932 evaluations and returned joint
log-likelihood −118486.93821461417. The mean active-core counts,
computed as process CPU seconds divided by wall seconds, are
4.56 at 16 allocated cores, 5.26 at 32 and 6.42 at 64.
All eight LG+R4 fits used 4,317,117 evaluations and returned joint
log-likelihood −77830.2756472904. The mean active-core counts are
4.44 at 16 allocated cores, 5.14 at 32 and 6.15 at 64.
The empirical pair used 7,110,870 evaluations and returned joint
log-likelihood −80195.31515666666. Both rooted trees and branch lengths
match exactly.

## Seven-round results at 8 and 16 physical cores

The first pair per model compares the compatibility build and the combined
root/SPR build on the same allocation. The DNA pair runs eight workers
first and the protein pair runs sixteen first. All four arms returned
verified partials at seven rounds. The tree including root and lengths,
scores, parameters, ordered trace, evaluation counts and RF match within
each pair. CPU seconds sum user and system time.

| Model | Job / host | Wall s, 8 → 16 | CPU s, 8 → 16 | Peak RSS MiB, 8 → 16 | Evaluations | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135105973 / node-2fdb1 | 176.20 → 144.78 | 579.66 → 603.32 | 488.55 → 708.95 | 873,238 | 24 |
| LG+R4 | 135105974 / node-e1ac5 | 195.01 → 164.30 | 609.87 → 618.74 | 589.11 → 810.25 | 801,736 | 38 |

The corresponding root-scoring timers fell from 32.30 to 22.33 seconds
for DNA and from 28.97 to 19.02 seconds for protein. SPR sequence
scoring changed from 9.86 to 8.92 seconds and from 21.26 to 23.29 seconds.
These are inclusive phase timers. The whole-run comparison covers both
wider worker changes and their overlap.

The five-arm comparison uses the same 16-core allocation within each
model. The columns show wall seconds. All five fits reproduce the
scientific endpoints and evaluation counts above.

| Model | Compatibility | Wider roots | Wider SPR | Both, 8:8 SPR split | Both, 12:4 SPR split |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, job 135105928 | 174.52 | 166.61 | 145.65 | 152.90 | 142.05 |
| LG+R4, job 135105930 | 208.30 | 197.62 | 181.86 | 178.39 | 169.71 |

## 10k-tip sequence scorer replays at 8 and 16 physical cores

Jobs 135106269 and 135106271 used one 16-core NUMA allocation per
model on node-09ae2, with the eight-core runs pinned to a subset.
Each model and scorer ran in both orders. All scores and move IDs
match byte for byte across the four runs in each comparison.
The NNI replay scores the complete neighborhood. The radius-four SPR
replay returns the first 8,192 placements.

| Model | Scorer | Median kernel wall s, 8 → 16 | Median peak RSS MiB, 8 → 16 |
| --- | --- | ---: | ---: |
| GTR+R4 | NNI | 1.437 → 0.501 | 302.19 → 321.75 |
| LG+R4 | NNI | 3.490 → 1.660 | 490.12 → 495.59 |
| GTR+R4 | SPR | 0.847 → 0.585 | 260.88 → 267.63 |
| LG+R4 | SPR | 2.595 → 2.281 | 625.99 → 636.09 |

The NNI stage uses one lane in the eight-core arm and 16 in the
wider arm. The SPR stage uses four placement workers in the eight-core
arm and 16 in the wider arm. The kernel interval includes workspace
preparation and scoring. These timings describe sequence candidate
scoring on the frozen tree.

The independent 32-core ladders repeated all scores exactly on node-09ae2
(DNA) and node-b4530 (protein), with two executions per width. The full
allocation included two NUMA nodes. The table gives median kernel
wall seconds.

| Model | Scorer | 8 cores | 16 cores | 32 cores |
| --- | --- | ---: | ---: | ---: |
| GTR+R4 | NNI | 1.435 | 0.499 | 0.388 |
| LG+R4 | NNI | 3.098 | 1.537 | 1.187 |
| GTR+R4 | SPR | 0.833 | 0.577 | 0.577 |
| LG+R4 | SPR | 2.312 | 1.973 | 1.936 |

The 64-core replays then ran on node-08c0c with 24, 24 and 16 cores across
three NUMA nodes. Each width used a nested subset of the same allocation.
Every move and score matched across the two execution orders and all
four widths. The table gives median kernel wall seconds.

| Model | Scorer | 8 cores | 16 cores | 32 cores | 64 cores |
| --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4 | NNI | 1.335 | 0.489 | 0.432 | 0.383 |
| LG+R4 | NNI | 3.540 | 1.727 | 1.436 | 1.509 |
| GTR+R4 | SPR | 0.815 | 0.606 | 0.564 | 0.564 |
| LG+R4 | SPR | 2.673 | 2.299 | 2.259 | 2.232 |

Median peak RSS on the 64-core NNI runs was 322 MiB for DNA and
1,104 MiB for LG. The larger LG site block accounts for the memory
increase at the widest setting.

The integrated GTR+R4 ML pair (135106297) held branch lengths fixed and
returned identical verified trees, parameters, scores, trace and RF 82
at 800,000 evaluations. On the same 16-core allocation the full NNI
sequence timer for three scans fell from 4.052 to 1.381 seconds. Whole
process times were 209.10 and 210.33 seconds. Initial sequence model
fitting took 157.69 and 160.12 seconds in the respective runs. The
full command shows no elapsed reduction in this pair.

The delivery GTR+R4 pair (135106775) used the same work and reproduced
its tree, trace and score. At 8 and 16 workers the whole-command elapsed
times were 215.46 and 215.95 seconds. The NNI table timer fell from
4.179 to 1.359 seconds and SPR sequence scoring fell from 31.722 to
27.154 seconds. Initial sequence model fitting took 158.149 and
165.352 seconds, respectively. Peak RSS was 2,809.64 and 2,822.20 MiB.

The matching LG+R4 delivery pair (135106776) returned identical
parameters, trace, likelihood and RF 82 at 800,000 evaluations. Wall
times at 8 and 16 workers were 431.82 and 442.58 seconds at peak RSS
4,838.34 and 4,838.15 MiB. NNI table scoring took 10.138 and 4.455
seconds and SPR sequence scoring took 83.031 and 75.669 seconds. The
initial model fit took 309.514 and 332.133 seconds.

The fixed-parameter GTR+R4 and LG+R4 controls (135106301 and 135106302)
exercise the short changed-row candidate path. At 800,000 evaluations the
wider changed-row prototype raised elapsed time from 205.99 to 245.10
seconds for DNA and from 178.88 to 226.48 seconds for protein. The DNA
native preparation timer rose from 132.83 to 168.78 seconds. Both pairs
returned exact trees and scientific outputs, with RF 104. The delivery
keeps the four-worker limit for short candidate rechecks.
In the delivery rerun, both models still return exact results. The
effective parallel width is identical between the allocations for each
model. GTR+R4 took 222.37 and 242.68 seconds at 8 and 16 requested
workers, and LG+R4 took 185.09 and 222.69 seconds. The crossed-affinity
experiment tests thread requests and allowed cores independently.

At 600,000 evaluations on the delivery binary, allowing 16 cores
increased elapsed time for both thread requests in both models.
Effective worker counts stayed at eight for DNA and four for protein.
All four scores, branch-labelled trees, traces and RF values per model
match exactly. Each cell has one observation.

| Model | Requested workers | 8 allowed cores, s | 16 allowed cores, s |
| --- | ---: | ---: | ---: |
| GTR+R4 | 8 | 106.59 | 110.45 |
| GTR+R4 | 16 | 107.74 | 118.01 |
| LG+R4 | 8 | 76.30 | 87.44 |
| LG+R4 | 16 | 78.35 | 89.05 |

The native preparation timer follows the same direction in all four
crosses. This isolates the wider affinity mask as a contributor to the
fixed-parameter slowdown under the measured conditions.

The first LG+R4 ML pair stopped before publishing an endpoint
(135106299, scheduler exit 152). Accounting records peak virtual memory
of 6.230 GiB, peak RSS of 4.738 GiB and a job-wide virtual limit of
6 GiB. The delivery rerun requests a 12 GiB virtual limit.

## Local checks

The expanded macOS Release/reference suite passed 111 of 111 CTests.
The wider regression cases cover root-profile batches and budget tails
through 64 requested workers, radius-four reconciliation batches with
16 workers, radius-four sequence scoring with 32 workers and numerical
agreement of the large candidate scorer. ThreadSanitizer passed all
three targeted suites for the initial root and SPR prototype. A
separate focused run exercised the final NNI and SPR site workers.

The fresh one-worker standing suite has 560 successful fits, no reused
results and exact scientific matches to the preceding binary. Its
independent checks cover 560 inventories, 336 native traces and 1,120 RF
calculations. [Five-method table](../five_method_comparison.md)

The all-candidate NNI pass was replayed on the full 10k-tip simulation A
alignment for each sequence model. All per-candidate scores matched at
1, 16, 32 and 64 requested workers. The local Apple M2 Max has 12 cores.
These oversubscribed comparisons establish numerical equivalence at
the requested widths.

A fixed-evaluation run on the same Mac held eta at 0.2 and stopped at
160,000 evaluations. The 253-tip baseline at eight workers and the
scaling candidate at 8, 16, 32 and 64 matched the ordered trace,
rooted tree with branch lengths, scores, parameters, and work counts.
GTR+R4 returned objective −118556.77484087988 and RF 40. LG+R4
returned objective −77934.29551411755 and RF 58.


A separate experimental prefetch starts the next funded reconciliation
chunk before sequence scoring. At eight requested workers and 160,000
evaluations on the Mac, the instrumented peak increased from six to eight
concurrent candidate scoring workers. The GTR+R4 pair took 27.36 and
26.43 seconds and the LG+R4 pair took 44.97 and 43.32 seconds.
Both pairs matched scientifically. These single local comparisons
keep the prefetch experimental.

## Whole-process scaling and the next optimization

The 253-tip DTLX fits use the normal unrestricted-SPR stopping rule. The 10,000-tip DTL fits optimize the sequence model with the input root, branch lengths and reconciliation rates held fixed (transfer propensity zero). They search NNI and radius-four SPR neighborhoods. They stop at 800,000 evaluations and verify the returned score. The runner independently measures RF. Both cohorts are simulations, with 125 and 1,000 species in the respective species trees. The DNA and protein alignments have 768 and 256 columns, respectively. All runs use aioi 0.1.53-dev on AMD EPYC 9654 physical cores.

| Tips / reconciliation | Sequence model | Cores | Elapsed s | Peak RSS MiB | Joint log-likelihood | RF to truth | Paired 8-core s | Job / node |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 253 / DTLX | GTR+R4 | 8 | 807.97 | 499.56 | -118,486.938215 | 18 | 813.48 | 135105919 / node-2fdb1 |
| 253 / DTLX | GTR+R4 | 16 | 622.48 | 716.22 | -118,486.938215 | 18 | 779.48 | 135105920 / node-e1ac5 |
| 253 / DTLX | GTR+R4 | 32 | 574.70 | 1,153.52 | -118,486.938215 | 18 | 804.12 | 135105921 / node-0e153 |
| 253 / DTLX | GTR+R4 | 64 | 503.51 | 1,545.11 | -118,486.938215 | 18 | 740.12 | 135105922 / node-2b0e5 |
| 253 / DTLX | LG+R4 | 8 | 1,047.57 | 602.87 | -77,830.275647 | 18 | 1,051.78 | 135105923 / node-2fdb1 |
| 253 / DTLX | LG+R4 | 16 | 829.45 | 820.48 | -77,830.275647 | 18 | 1,065.30 | 135105924 / node-b85d3 |
| 253 / DTLX | LG+R4 | 32 | 748.70 | 1,255.84 | -77,830.275647 | 18 | 1,045.80 | 135105925 / node-08c0c |
| 253 / DTLX | LG+R4 | 64 | 651.35 | 1,652.30 | -77,830.275647 | 18 | 959.04 | 135105926 / node-595db |
| 10,000 / DTL | GTR+R4 | 8 | 201.54 | 2,810.67 | -2,757,955.876146 | 82 | 201.54 | 135106298 / node-e3000 |
| 10,000 / DTL | GTR+R4 | 16 | 189.91 | 2,823.73 | -2,757,955.876146 | 82 | 201.54 | 135106298 / node-e3000 |
| 10,000 / DTL | GTR+R4 | 32 | 191.37 | 2,873.89 | -2,757,955.876146 | 82 | 201.54 | 135106298 / node-e3000 |
| 10,000 / DTL | GTR+R4 | 64 | 189.34 | 2,888.62 | -2,757,955.876146 | 82 | 201.54 | 135106298 / node-e3000 |
| 10,000 / DTL | LG+R4 | 8 | 383.41 | 4,836.89 | -1,320,340.075793 | 82 | 383.41 | 135106300 / node-2b0e5 |
| 10,000 / DTL | LG+R4 | 16 | 393.67 | 4,839.57 | -1,320,340.075793 | 82 | 383.41 | 135106300 / node-2b0e5 |
| 10,000 / DTL | LG+R4 | 32 | 394.07 | 4,871.89 | -1,320,340.075793 | 82 | 383.41 | 135106300 / node-2b0e5 |
| 10,000 / DTL | LG+R4 | 64 | 403.77 | 5,312.39 | -1,320,340.075793 | 82 | 383.41 | 135106300 / node-2b0e5 |

Each medium-tree row is a paired run on one node. The 8-core control uses the compatibility executable and its paired candidate uses the reported width. Each large-tree model uses one allocation and one experimental scan executable for all four widths. DNA runs from 8 to 64 and protein runs from 64 to 8. Each cell has one timing observation. The four 64-core jobs finished on the Shirokane7 shared queue on node-e3000, node-2b0e5 and node-595db. Queue eligibility was widened to reach these nodes. Each archive records its node, CPU model and actual physical-core mask. RF is the unrooted Robinson–Foulds distance to the simulated true gene tree. Peak RSS is the measured maximum resident memory of the process.

The completion audit covers 28 executions in 12 allocations, including four production-binary controls. It compares archive and member digests, raw returned scores, models, tree and branch lengths, search traces, stopping reasons and evaluations across widths. It also recomputes RF from each distinct inferred tree and the registered truth. For the 10k panel the production 8/16-core controls are jobs 135106775 and 135106776. Their scientific endpoints are included in the same equality check. The medium-tree compatibility and wide builds also precede the final source commit. The scan executable includes an experimental widening of short changed-row rechecks. These ML runs record zero native preparation calls, so the changed path is idle.

| 10,000 tips | Cores | Initial fit s | Share of elapsed | Fit workers used | NNI sequence s | SPR sequence s | Mean active cores over entire run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 8 | 148.17 | 73.5% | 4 | 3.81 | 29.35 | 3.52 |
| GTR+R4 | 16 | 146.09 | 76.9% | 4 | 1.12 | 22.18 | 3.85 |
| GTR+R4 | 32 | 148.84 | 77.8% | 4 | 0.95 | 19.95 | 3.89 |
| GTR+R4 | 64 | 148.90 | 78.6% | 4 | 0.69 | 18.72 | 3.98 |
| LG+R4 | 8 | 275.05 | 71.7% | 8 | 8.76 | 72.90 | 2.59 |
| LG+R4 | 16 | 296.31 | 75.3% | 8 | 3.59 | 65.44 | 2.76 |
| LG+R4 | 32 | 301.73 | 76.6% | 8 | 3.91 | 61.16 | 2.78 |
| LG+R4 | 64 | 307.03 | 76.0% | 8 | 2.81 | 64.53 | 3.06 |

The initial-fit timer has exactly one call in every large-tree run. The phase timers are inclusive. Mean active cores equals user plus system CPU time divided by whole-process elapsed time.

On the 253-tip DTLX runs, the matched 8-to-64-core elapsed reductions were 32.0% for DNA and 32.1% for protein. The DNA search used 4,115,932 evaluations at every width and the protein search used 4,317,117. The 64-core runs averaged 6.42 and 6.15 active cores, respectively.

On the 10k panel, DNA took 6.1% less time at 64 cores than at eight. Sixteen cores came within 0.57 seconds of the 64-core result. Protein took 5.3% longer at 64 than at eight. Its initial fit cost an additional 32.0 seconds while the NNI and SPR sequence timers together fell by 14.3 seconds. The separate delivery-binary comparisons on other nodes also showed variation in initial fit time. Repeat both orders on the same allocation before choosing a default width.

At 64 cores the first fit accounts for 78.6% of DNA wall and 76.0% of protein wall. Halving this fit while holding every other phase constant would reduce whole-run times from 189.3 to 114.9 seconds for DNA and from 403.8 to 250.3 seconds for protein. These are projections from the measured phase shares.

### Next experiments

1. Instrument the first fit on the existing 10k starts. Record wall time in model installation, matrix generation and publication, pruning, ordered site reduction, worker launch and wait, and the finite-difference, line-search and scalar optimizer stages. Capture trials, active worker counts and peak memory separately. The ordered traces charge 1,986 evaluations between initialization and the end of this fit for DNA, and 680 for protein. Measure how many are eligible for independent evaluation. [Sequence parameter fitter](../../src/search/parameters.cpp)
2. Evaluate the independent finite-difference perturbations of one quasi-Newton gradient concurrently. Try two and four independent model workspaces first, with the current site bands inside each workspace and a single cap on all workers. The interior stencil has up to 28 scores for GTR+R4 and 12 for LG+R4. Publish scores in the current coordinate order and reserve only the evaluations available. Preserve state-dependent line searches and scalar refinements. Share immutable tree data, keep each mutable BEAGLE handle private and measure incremental RSS before widening. Test a budget that ends midway through a batch, ties and a wall deadline during a batch. [Finite-difference implementation](../../src/search/optimize.cpp)
3. Compare persistent fit workers in compact physical-core groups against the current per-evaluation worker creation, using the same number of lanes. First-touch each mutable workspace on its assigned NUMA node. Test worker persistence and CPU placement separately before combining them with trial-level concurrency. Use a wider placement team only in the phases where it reduces whole-run elapsed time. [Fixed-tree scoring workers](../../src/sequence/likelihood.cpp)
4. On 253-tip DTLX, profile the root/eta and SPR worker waits at ordinary stop. Test dynamically distributing funded two-root groups or overlapping the next funded reconciliation chunk with sequence scoring, one change at a time. Compare 32 and 64 cores directly on the same allocation in opposite run orders.

Validate candidates first on the same two fixed-work 10k fits, then on the independent 10k simulation B and a Kew empirical locus with branch optimization enabled, plus the 253-tip DTLX ordinary stops. Run baseline and candidate in both orders on the same allocation. Use whole-process wall as the selection metric, report peak RSS and retain the existing precision, ordered scores, evaluation counts, tree and RF checks. Use normal-stop runs with branch optimization to establish effects on converged inference.

## Eight site workers for large NNI scans on Apple silicon

The normal AppleClang 21 arm64 Release build uses the existing
site partitioning for eligible cached NNI scans from 4,096 tips
when eight workers are requested. Per-pattern contributions are
summed in their original order.

The installed builds ran three NNI rounds on the 10,000-copy
Simulation B alignments with fixed DTLX rates, eta zero, fixed
substitution and branch lengths, and positive loss. The DNA
and amino-acid alignments have 768 and 256 columns, respectively.
Each arm scored 59,988 topology moves in 59,989 evaluations and
returned a verified partial result at the round limit. Models,
likelihoods, rooted tree bytes and ordered traces matched. The
last column gives unrooted RF to the generating tree.

| Model | Whole wall s | NNI sequence scoring s | CPU s | Peak RSS MiB | RF |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 5.88 → 4.12 | 2.25 → 0.70 | 6.06 → 7.96 | 2969.20 → 3034.14 | 28 |
| LG+R4 | 14.75 → 8.49 | 8.66 → 2.24 | 15.19 → 22.60 | 4531.17 → 4516.45 | 48 |

The standalone scores matched byte for byte across one, four
and eight workers. In the isolated same-executable whole fits,
one-to-eight sequence workers took 5.91 → 4.50 seconds for DNA
and 15.38 → 8.78 seconds for protein. The installed CLI pairs
reversed the corresponding prototype orders. The macOS Release/reference
build passed 111 CTests. The raw per-candidate score streams and
whole-fit records are under `apple-nni-observed-tips-dec12-mac`,
`apple-nni-site-workers-dec12-mac` and
`apple-nni-site-workers-dec12-integrated-mac` in the December 11–12
benchmark workspace.
[Standing five-method comparison](../five_method_comparison.md)

## Eight site workers for large NNI scans on Shirokane

The GCC 13 Linux Release build uses the existing ordered site
partitioning when eight workers are requested for eligible cached
NNI scans from 4,096 tips. Workers compute independent pattern
bands and sum their contributions in the original pattern order.

The comparisons used eight pinned physical cores, 10,000 tips and
three NNI rounds. Simulation B used fixed DTLX parameters with zero
eta and transfer, positive loss, and 768 DNA or 256 amino-acid
columns. Kew used fixed sequence models without reconciliation,
with 552 DNA columns at locus 4691 and 195 amino-acid columns at
locus 4757. Every arm returned a verified partial at 59,989
evaluations. Scores, models, rooted trees with branch lengths,
RF and ordered search traces matched within each job. RF is to
truth for Simulation B and to the supplied tree for Kew.

| Job | Input and host | Whole wall s | NNI sequence s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135346822 | Simulation B GTR+R4, pca31 | 12.92–14.59 → 8.81–9.42 | 6.62–6.74 → 1.50–2.11 | 12.90–14.78 → 18.04–18.10 | 2286.00–2286.06 → 2306.50–2306.50 | 28 |
| 135346823 | Simulation B LG+R4, pca13 | 108.90–111.57 → 44.35–44.46 | 78.95–80.14 → 12.40–12.41 | 60.15–60.33 → 67.32–67.36 | 3929.19–3929.31 → 3935.12–3935.19 | 48 |
| 135347642 | Simulation B GTR+R4, node-2fdb1 | 9.69–9.81 → 7.89–8.56 | 4.17–4.20 → 2.14–2.33 | 9.85–9.99 → 14.67–16.30 | 2287.00–2288.03 → 2306.29–2306.50 | 28 |
| 135347643 | Simulation B LG+R4, node-08c0c | 20.71–21.96 → 16.11–16.33 | 10.00–11.52 → 5.47–5.97 | 21.80–23.37 → 36.59–39.28 | 3929.96–3930.04 → 3935.23–3935.36 | 48 |
| 135349275 | Kew 4691 GTR+R4, node-257f5 | 9.16–9.40 → 7.19–7.24 | 3.27–3.28 → 1.19–1.24 | 9.08–9.31 → 11.23–11.30 | 1706.80–1706.80 → 1726.41–1726.41 | 6 |
| 135349276 | Kew 4757 LG+R4, node-78718 | 41.34–46.62 → 33.22–37.36 | 10.47–11.31 → 4.10–4.48 | 162.87–164.35 → 175.06–179.60 | 3163.02–3163.89 → 3166.50–3168.37 | 6 |

Ranges give both observations per executable. The fixed-work comparisons
show lower wall time and the corresponding CPU and memory costs. A
separate study runs the registered inputs toward ordinary stopping.

The AArch64 integration check also enabled ordered BEAGLE scale
reuse. Both Kew inputs reproduced the same 59,989-evaluation
endpoint and RF 6. Wall time was 90.48–92.28 → 20.15–20.23 seconds
for GTR+R4 in job 135349953 and 285.29–290.56 → 169.97–172.11
seconds for LG+R4 in job 135349955. Peak RSS rose by about 22–24 MiB
for DNA and 6 MiB for protein. The integrated native build passed
78 CTests.
Standing jobs 135346824 on AArch64 and 135349274 on x86-64 each
verified 560 outcomes, 1,120 RF distances and 336 matching fitted
states and ordered traces.
The macOS Release/reference build passed 111 CTests. Its unchanged
executable reused 560 exact-key standing outcomes.
[Standing five-method comparison](../five_method_comparison.md)

### Observed LG tip columns in the x86-64 NNI prefilter

The GCC 13 AVX build uses the existing transition-column projection
for one-hot observed tips during large LG+R4 NNI scans. It still runs
the ordered matrix projection for ambiguous and missing states. The
path requires ordinary floating-point controls, at least 4,096 tips
and at least 128 patterns.

The paired installed comparisons used the eight-site-worker prefilter
in both executables. Both 10,000-tip inputs reached 59,989 evaluations
at three fixed-parameter NNI rounds. Kew used sequence-only scoring.
Simulation B used fixed DTLX with zero eta and positive loss. All
eight outputs matched their paired models, likelihoods, RF and ordered
traces. RF is to the input for Kew and to truth for Simulation B.

| Job | Input | Whole wall s | NNI sequence s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135351158 | Kew 4757, 195 aa | 30.65–32.76 → 30.41–30.56 | 3.14–3.18 → 2.76–2.78 | 170.09–170.17 → 167.35–167.36 | 3168.45–3169.28 → 3168.46–3168.80 | 6 |
| 135351159 | Simulation B, 256 aa | 11.56–11.97 → 11.16–11.20 | 2.82–3.04 → 2.28–2.30 | 31.29–31.55 → 27.08–27.51 | 3935.07–3935.15 → 3934.60–3935.07 | 48 |

The separate Kew audit, job 135348434, recomputed each optimized
projection using the standard projection and found identical bits.
The installed native build passed 78 CTests. Standing job 135352286
verified 560 outcomes, 1,120 RF distances and 336 exact fitted states
and traces. The macOS Release/reference build passed 111 CTests and
verified all 560 reused inventories with its unchanged executable.
[Standing five-method comparison](../five_method_comparison.md)

## Two concurrent GTR trials with four pruning bands

Each private BEAGLE GTR+R4 band uses one worker in the existing four-band
workspace. With eight workers requested, the initial fit can evaluate
two independent stencil trials simultaneously and publish their scores
in the original coordinate order. The new width applies to the existing
four-band GTR workspace that passed its normal resource checks.

The Shirokane runs used eight pinned physical cores and 10,000 tips.
Kew 4471 used 1,416 nucleotide columns and sequence-only scoring.
Simulation B used 768 columns with DTLX and eta fixed at zero. The
first two jobs hold branches fixed and repeat the first 350 evaluations
twice per arm. The two branch-optimization controls ran a fitted NNI
round. All comparisons preserved model parameters, likelihoods, tree
bytes, RF and ordered search traces. The fixed-branch fits used four
model-fit workers before the change and eight after it.

| Job | Input and branch policy | Evaluations | Fit s | Whole wall s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 135353515 | Kew 4471, fixed | 350 | 39.23–39.57 → 24.85–26.68 | 41.94–42.29 → 27.64–29.44 | 2162.88–2163.96 → 3222.96–3222.96 |
| 135353518 | Simulation B, fixed | 350 | 28.87–32.81 → 23.52–25.94 | 39.05–43.07 → 34.36–36.42 | 2362.54–2363.21 → 3153.19–3159.27 |
| 135353516 | Kew 4471, optimized | 1999999 | 54.25 → 49.23 | 235.78 → 213.74 | 2663.79 → 2666.58 |
| 135353519 | Simulation B, optimized | 1734699 | 34.93 → 42.40 | 131.21 → 139.69 | 1671.68 → 1670.61 |

Both branch-optimization controls exercised the same eight-worker native
model fit. The BEAGLE fit pruning timer recorded zero calls in those runs.
Mean competing activity was 0.92 → 0.37 core equivalents on fitted Kew
and 0.81 → 1.40 on the fitted simulation.

Native build job 135353514 passed 78 CTests and standing job 135355161
verified 560 outcomes, 1,120 RF distances and 336 exact fitted states
and traces. The Mac Release/reference build passed 111 CTests and
verified another 560 standing outcomes.
[Standing five-method comparison](../five_method_comparison.md)

## Preserve and reuse BEAGLE scale groups on Apple silicon

The incremental CPU backend retains the log-scale totals of its
existing 64-row groups during eligible large FreeRate topology scans.
A group reuses its previous total when its scale IDs have the same
order and none of their local scale factors was rewritten. The final
root total adds the groups in the existing order. This path requires
the AppleClang 21 arm64 Release build with ordinary floating-point
controls, at least 4,096 tips and 128 patterns, and a full workspace
under the default memory policy.

Paired CLI runs used eight requested workers on Apple M2 Max. Each
returned a verified partial result after three NNI rounds, 59,989
evaluations and 59,988 topology comparisons. Rooting, branch
lengths and model parameters were fixed. Kew rows used the empirical
alignments without reconciliation. Simulation B used DTLX with
fixed eta zero, zero transfer and loss 0.005. RF is unrooted and
compares Kew with its starting tree and Simulation B with its
generating tree.

| Panel | Model | Columns | Wall s | Sequence evaluation s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4757 | LG+R4 | 195 | 78.32 → 70.69 | 77.50 → 69.90 | 89.00 → 80.97 | 3328.62 → 3893.27 | 6 |
| Kew 4691 | GTR+R4 | 552 | 16.97 → 5.99 | 16.13 → 5.21 | 19.55 → 8.59 | 2506.17 → 2494.66 | 6 |
| Simulation B | LG+R4 DTLX | 256 | 8.84 → 8.56 | 5.69 → 5.28 | 23.01 → 22.77 | 4529.91 → 3984.00 | 48 |
| Simulation B | GTR+R4 DTLX | 768 | 4.25 → 3.84 | 1.27 → 0.85 | 8.31 → 7.86 | 2991.11 → 2992.53 | 28 |

Each pair had equal fitted parameters, likelihood components,
trees with branch lengths and ordered search traces. In the
alternating-order Kew prototype, the LG+R4 medians were 80.43 → 68.25
seconds and the GTR+R4 medians were 17.59 → 6.10 seconds. The
prototype reused 92.7% and 94.8% of ordered groups, respectively.
The Release/reference build passed 111 CTests including fresh
likelihood comparisons after repeated, skipped and interleaved
NNI views. The standing audit verified all 560 rows. Commands and
records are under `beagle-scale-groups-dec12-mac`,
`ordered-beagle-scale-groups-dec12-product-mac` and
`ordered-beagle-scale-groups-simulation-b-dec12-product-mac` in
the December 11–12 benchmark workspace.
[Standing comparison](../five_method_comparison.md)

### GCC 13 x86-64 replication

The same reuse is enabled on GNU 13 Release builds for Linux
x86-64 with default floating-point controls. The two Shirokane jobs
ran baseline and candidate twice in alternating order in one
eight-physical-core allocation per dataset. Both used the same
fixed-parameter empirical NNI protocol and completed the same
three search rounds. All eight results matched the corresponding
baseline in likelihood, fitted model, diagnostics, tree and
ordered trace. RF was 6 to the input tree in each case.

| Job | Model | Dataset and host | Baseline wall s | Candidate wall s | Baseline peak RSS MiB | Candidate peak RSS MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 135311813.0 | GTR+R4 | Kew 4691, AMD EPYC 9654 node-f3eaa | 49.26, 37.82 | 18.52, 12.91 | 1705.08–1705.91 | 1705.62–1706.39 |
| 135311811.0 | LG+R4 | Kew 4757, Intel Xeon 6966P-C node-324bc | 158.55, 157.00 | 142.37, 142.54 | 3162.00–3162.00 | 3162.00–3162.00 |

Median wall was 43.54 → 15.72 seconds for GTR+R4 and
157.78 → 142.46 seconds for LG+R4. Average competing activity on
the selected cores ranged from 4.00 to 6.18 core equivalents on
the GTR job and from 5.39 to 5.72 on the LG job. The signed native
build 135311808 passed 78 CTests. Shirokane job 135314009 checked
the standing five-method comparison with the installed candidate
executable. Archive hashes, archive members and fitted outputs
were independently verified.

### GCC 13 Linux AArch64 replication

The optimized AArch64 build enables the same ordered BEAGLE cache
when FPCR has its default value. Shirokane comparisons used eight
pinned Neoverse-N1 cores and two executions per arm. Kew 4691 and
4757 respectively have 10,000 tips and 552 nucleotide or 195
amino-acid columns. The root, branches and substitution parameters
were fixed. The R4 tests ran for three rounds and 59,989 evaluations.
The G4 tests capped work at 12,000 evaluations. All paired trees,
likelihoods, substitution states and ordered search traces matched.
RF is unrooted RF to the input tree.

| Job | Input and model | Whole wall s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: |
| 135346930 | Kew 4691 GTR+R4 | 51.85–57.13 → 15.02–15.25 | 51.80–56.26 → 15.00–15.23 | 1702.75–1702.81 → 1705.88–1705.88 | 6 |
| 135346932 | Kew 4757 LG+R4 | 267.03–291.90 → 194.60–195.56 | 266.55–289.09 → 194.07–195.37 | 3161.75–3161.81 → 3162.81–3162.81 | 6 |
| 135349368 | Kew 4691 GTR+G4 | 93.95–98.72 → 37.45–38.57 | 93.90–98.13 → 37.34–38.49 | 1566.56–1566.75 → 1566.56–1569.31 | 2 |
| 135349370 | Kew 4757 LG+G4 | 243.74–244.45 → 202.66–205.76 | 134.91–135.23 → 115.19–115.52 | 2843.62–2843.62 → 2843.81–2843.88 | 2 |

Mean competing activity on the assigned cores was 0.13–1.61
versus 2.01–2.03 for GTR+R4, and 2.54–3.31 versus 3.35–3.36
for LG+R4. The native build in job 135346929 passed 78 CTests.
Native standing job 135346933 verified all 560 outcomes and
1,120 RF distances with 336 exact fitted states and traces.
The macOS Release/reference build passed 111 CTests, returned an
identical executable and verified all 560 exact-key reused results.
[Standing five-method comparison](../five_method_comparison.md)

## Reuse the BEAGLE NNI frontier after skipped candidates

Two NNI proposals from the same source tree differ only at their
exchanged child lists. When the rechecker skips proposals, it joins
the two recorded sets of changed parents and follows their current
paths to the root. The resulting pruning operations preserve
postorder. The ordered scale accumulation also retains the full
current postorder. The reuse is scoped to the existing large
FreeRate CPU path on Apple silicon and GCC 13 x86-64.

The Apple M2 Max pairs requested eight workers and held the model,
root and branches fixed. They returned verified partial results
after the same three rounds, 59,989 evaluations and 59,988
NNI comparisons. The Simulation B DTLX runs fixed eta and transfer
at zero and loss at 0.005. RF is to the input tree for Kew and the
generating tree for Simulation B.

| Panel | Model | Columns | Wall s | Fully checked sequence rows | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Kew 4757 | LG+R4 | 195 | 68.40 → 65.79 | 178,471,076 → 159,992 | 3331.88 → 3620.23 | 6 |
| Kew 4691 | GTR+R4 | 552 | 5.85 → 5.19 | 75,516,224 → 139,993 | 2489.95 → 2443.17 | 6 |
| Simulation B | LG+R4 DTLX | 256 | 8.33 → 8.11 | 8,859,557 → 159,992 | 4497.00 → 3985.05 | 48 |
| Simulation B | GTR+R4 DTLX | 768 | 4.03 → 3.73 | 2,179,891 → 139,993 | 2989.16 → 3014.61 | 28 |

The paired scores, fitted model, trees with branch lengths and
ordered traces matched in all four Apple comparisons. The native
eight-core pairs repeated each order with the same fitted states
and diagnostics. The table gives the ranges across two repeats
per binary. Both inputs had RF 6 to the starting tree.

| Job | Model | Host | Wall s | Peak RSS MiB |
| --- | --- | --- | ---: | ---: |
| 135317867.0 | GTR+R4 | node-257f5 | 14.54–14.65 → 12.70–12.70 | 1706.17–1706.17 → 1706.47–1706.48 |
| 135317865.0 | LG+R4 | node-257f5 | 142.32–143.29 → 138.40–138.78 | 3163.14–3163.14 → 3163.54–3163.54 |

The Apple Release/reference build passed 111 CTests. The native
build passed 78 CTests. The standing comparisons each verified 560
rows and 336 paired fitted states and ordered traces. Shirokane
job 135318963 ran the five methods on one bound core on node-f21d6.
Its 336 fresh aioi rows ran from 07:23:35 to 07:27:18 JST on
December 12. Its 224 GeneRax rows reuse verified executions from
the baseline in the same job, recorded from 07:18:43 to 07:23:15.
All rows succeeded and both audits checked 1,120 RF distances.
[Standing comparison](../five_method_comparison.md)

## Eight workers in one BEAGLE instance for LG+R4 NNI rechecks

Fixed-model NNI rechecks for large LG+R4 alignments on Apple
silicon can reuse one synchronous CPU BEAGLE instance across
eight worker-owned site ranges. The joins finish before scale
accumulation and the root uses its original pattern order.
Admission requires the ordered Apple Release build, at least
8,192 tips and eight requested workers, the default FP and
memory settings, no CPU deadline, and at most 5,120,000 tip-pattern pairs.
The Wall-time comparison uses matching evaluations and fixed
branches and model parameters. The Simulation B DTLX pairs
fixed eta and transfer at zero and loss at 0.005. RF is to the
input topology for Kew and to the generating tree for Simulation B.

| Input | Model | Columns | Evaluations | Wall s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Kew 4757 | LG+R4 | 195 | 59,989 | 66.69–67.14 → 26.51–26.95 | 3892.28–3894.59 → 3782.72–3897.19 | 6 |
| Kew 4471 | LG+R4 | 472 | 19,997 | 26.39–27.14 → 13.32–13.48 | 7636.41–7636.66 → 6853.16–7389.05 | 2 |
| Kew 4691 | GTR+R4 | 552 | 59,989 | 5.11 → 5.02 | 2444.58 → 2557.86 | 6 |
| Simulation B DTLX | LG+R4 | 256 | 59,989 | 8.15 → 7.55 | 4403.78 → 4533.95 | 48 |
| Simulation B DTLX | GTR+R4 | 768 | 59,989 | 3.79 → 3.73 | 3007.88 → 3007.81 | 28 |

Both LG loci used reciprocal repetitions on the same M2 Max. The
GTR control and each Simulation B pair ran once per binary. All
five comparisons preserved likelihoods, model parameters, tree
branch lengths and ordered traces. These are bounded NNI runs.

The single-instance prototype also recorded every exact candidate
score for Kew 4757. The 19,635 values and their candidate revisions
matched bit for bit between the serial and 4- and 8-worker runs.
The upstream worker and aioi worker prototypes reproduced that
same score stream. The installed change uses aioi workers with
the audited synchronous CPU backend.

The Apple Release/reference build passed 111 CTests.

[Standing five-method comparison](../five_method_comparison.md)

## Reuse ordered BEAGLE scale groups for four-category Gamma

The ordered CPU scale cache covers four-category Gamma as well
as FreeRate. Both paths retain their ordered rate weighting.
The comparisons hold model parameters and branches fixed and
stop at the same 12,000 evaluations on 10,000-tip Kew 4691
(GTR+G4) and Kew 4757 (LG+G4). Both platforms used eight
requested threads. Shirokane jobs ran on eight bound physical
cores. RF is to the starting tree.

| Host | Model | Columns | Wall s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: |
| Apple M2 Max | GTR+G4 | 552 | 28.93–30.87 → 7.68–7.86 | 1810.08–3238.69 → 1866.39–2197.52 | 2 |
| Apple M2 Max | LG+G4 | 195 | 47.22–49.36 → 39.18–40.27 | 5182.81–5413.73 → 2894.16–4059.34 | 2 |
| Shirokane node-257f5, 135318893 | GTR+G4 | 552 | 40.77–41.71 → 17.07–17.09 | 1569.88–1569.88 → 1569.89–1569.89 | 2 |
| Shirokane node-e0a17, 135318892 | LG+G4 | 195 | 81.09–84.06 → 62.82–65.41 | 2844.29–2844.63 → 2843.95–2844.46 | 2 |

All pairs matched the likelihood components, tree, branch
lengths, model and ordered trace. The Apple Release/reference
build passed 111 CTests and the paired GCC 13 Shirokane build
passed 78. These measurements use fixed work.

Shirokane standing job 135321610 verified all 560 results and
1,120 independent RF distances with the paired GCC build. Its
336 fresh aioi runs span 07:42:33–07:46:15 JST on December 12.
The 224 GeneRax results reuse exact verified executions from
the baseline of the same job, recorded from 07:37:40 to 07:42:12.
The fitted states, diagnostics and ordered traces matched.

[Standing five-method comparison](../five_method_comparison.md)

## Reuse ordered BEAGLE scale ranges across NNI candidates

The cached NNI rechecker records each source subtree's range in
the original BEAGLE scale list. Each proposal then assembles its
postorder from the unchanged subtree ranges and two changed
parent slots. This preserves the arithmetic order for every
site. The optimization applies to the existing ordered scale
path with memory available for the source ranges.
Kew RF is to the input topology. Simulation B DTLX RF is to
the generating tree. The simulations used fixed zero eta and
zero transfer with loss 0.005.

| Input | Model | Columns | Evaluations | Wall s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Kew 4757 | LG+R4 | 195 | 59,989 | 26.55–26.73 → 22.20–22.38 | 3890.28–3895.22 → 3332.53–3334.23 | 6 |
| Kew 4471 | LG+R4 | 472 | 19,997 | 13.49–13.84 → 12.55–12.66 | 7407.02–7481.44 → 7391.33–7606.05 | 2 |
| Kew 4691 | GTR+R4 | 552 | 59,989 | 4.93 → 3.92 | 2557.91 → 2495.69 | 6 |
| Simulation B DTLX | LG+R4 | 256 | 59,989 | 7.60 → 7.53 | 4485.12 → 4297.67 | 48 |
| Simulation B DTLX | GTR+R4 | 768 | 59,989 | 3.88 → 3.81 | 3018.86 → 2939.61 | 28 |

The bounded Mac comparisons matched evaluations, likelihoods,
fitted states, trees with branch lengths, RF and ordered traces.
The implementation passed all 111 Release/reference CTests.
The earlier same-binary audit checked each assembled scale ID
against ordinary postorder, including rechecks after skipped NNI
candidates.

The native GCC 13 build passed 78 CTests. All four runs per
Shirokane pair matched fitted state, rooted trees with lengths,
ordered search trace and RF 6 to input at 59,989 evaluations.
Both jobs used eight bound physical cores on node-0205f.

| Shirokane job | Model | Wall s | Peak RSS MiB |
| --- | --- | ---: | ---: |
| 135323860 | GTR+R4 | 13.25–13.34 → 9.40–10.12 | 1706.47–1706.47 → 1706.80–1706.80 |
| 135323861 | LG+R4 | 144.08–144.25 → 123.31–125.15 | 3163.54–3163.54 → 3163.69–3164.00 |

[Standing five-method comparison](../five_method_comparison.md)

## Eight workers in one BEAGLE instance on GCC x86-64

The native AVX20 synchronous backend can share one ordered LG+R4
workspace across eight site ranges. Both CPU backends report the
workers used for these NNI rechecks in the ordinary runtime
output, including invocations without a timing profile. The
native tests use eight physical cores and hold parameters,
branches and root fixed during the NNI comparisons.

| Shirokane job | Input | Columns | Host | Evaluations | Wall s | Peak RSS MiB | RF to input |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 135320400 | Kew 4757 | 195 | node-732cd | 59,989 | 137.76–138.36 → 81.00–83.98 | 3163.28–3163.54 → 3163.70–3166.48 | 6 |
| 135322491 | Kew 4471 | 472 | node-abe13 | 19,997 | 43.68–45.21 → 27.92–28.94 | 6607.13–6607.13 → 6607.13–6607.14 | 2 |
| 135324896 | Kew 4757 | 195 | node-7dff8 | 59,989 | 104.62–106.39 → 58.76–66.34 | 3163.32–3163.49 → 3163.57–3164.33 | 6 |
| 135328970 | Kew 4757 | 195 | node-0df84 | 59,989 | 125.03–125.11 → 54.18–54.21 | 3163.68–3164.00 → 3163.45–3163.78 | 6 |

Each timing range contains two matched runs in reciprocal order.
All scores, fitted states, rooted trees with branch lengths
and traces reproduced their respective baseline. The Kew 4691
GTR+R4 negative control (135324897) used 13.32 seconds in each
arm at 59,989 evaluations and about 1,706.48 MiB peak RSS.

The refreshed native standing suite (job 135329460) verified
560 results and 1,120 RF distances. The 336 newly fitted states,
parameter diagnostics and ordered traces matched. The Release
build passed 78 native CTests. The Mac Release/reference build
passed all 111 tests and verified all 560 standing results.
[Standing five-method comparison](../five_method_comparison.md)

## Parallel native NNI rechecks during fitted FreeRate search

The shared native likelihood reuses the union of the previous and
current NNI parents after skipped revisions. It follows their current
paths to the root and retains ordinary pruning order. The affected
rows can also use the existing ordered site workers on Apple silicon.
The search links both optimizations to the candidate epoch and fitted
substitution model.

The installed M2 Max comparison starts from the registered 10,000-tip
Kew input trees, fits the substitution model and branches and stops
at a common evaluation or round ceiling in each pair. RF is to the
starting tree. The fitted likelihoods, model, tree with branch lengths
and ordered trace matched per pair.

| Input | Model | Columns | Evaluations | Wall s | Peak RSS MiB | Fully checked rows | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4691 | GTR+R4 | 552 | 1,999,999 | 65.59 → 62.13 | 1962.58 → 1966.56 | 59,217,039 → 29,298,535 | 2 |
| Kew 4757 | LG+R4 | 195 | 1,333,612 | 191.66 → 161.00 | 3596.56 → 2940.47 | 53,397,330 → 9,539,523 | 2 |

The following same-binary prototype ran both orders on the same
inputs. All three modes matched each other's numerical output.

| Model | Original wall s | Frontier reuse wall s | Frontier reuse and site workers wall s |
| --- | ---: | ---: | ---: |
| GTR+R4 | 65.05–65.29 | 63.70–64.06 | 62.28–62.88 |
| LG+R4 | 188.61–192.80 | 189.22–190.15 | 157.75–158.17 |

Native GCC replays at eight physical cores used the same fit and search
settings. Fitted diagnostics, likelihood components, branch-labelled
trees and ordered traces matched.

| Shirokane job | Model | Host | Evaluations | Wall s | Peak RSS MiB | RF |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 135328977 | GTR+R4 | node-abe13 | 1,999,999 | 102.72–103.91 → 94.97–98.47 | 1169.17–1169.47 → 1172.48–1172.49 | 2 |
| 135328978 | LG+R4 | node-2565d | 1,333,442 | 228.35–229.50 → 220.95–221.04 | 1635.30–1636.50 → 1633.50–1633.54 | 2 |

The Mac Release/reference build passed 111 CTests, including the new
native NNI work-bound check. The standing suite verified 560 results
and 1,120 RF distances.
The installed GNU build passed 78 CTests, including the native NNI
work-bound check. Shirokane standing job 135331480 verified 560 rows
and 1,120 RF values. Its 336 fresh aioi runs (08:57:03–09:00:46 JST) match
the preceding fitted states, diagnostics and ordered traces. Its
224 GeneRax results reuse verified executions from the job baseline
(08:52:06–08:56:42 JST).

[Standing five-method comparison](../five_method_comparison.md)

## Fitted LG NNI worker-width measurements on Apple silicon

These M2 Max runs fit sequence parameters and branch lengths on
registered 10,000-tip Kew alignments with eight requested threads.
Each pair used the same completed work at one round or the
evaluation ceiling. Likelihoods, fitted parameters, branch
lengths and traces matched. RF to the starting tree was two.

| Input | Columns | Evaluations | Run | Wall s, four → six | Process CPU s, four → six |
| --- | ---: | ---: | --- | ---: | ---: |
| Kew 4757, LG+R4 | 195 | 1,333,612 | Same binary, opposite orders | 164.81 → 155.47 / 163.16 → 157.44 | 665.06 → 654.68 / 667.49 → 660.99 |
| Kew 4471, LG+R4 | 472 | 1,739,615 | Same binary | 360.42 → 279.25 | 1216.10 → 1083.24 |
| Kew 4757, LG+R4 | 195 | 1,333,612 | Installed, up to 512 patterns | 193.06 → 178.48 | 734.42 → 704.07 |
| Kew 4471, LG+R4 | 472 | 1,739,615 | Installed, up to 512 patterns | 283.23 → 313.14 | 1071.79 → 1138.15 |
| Kew 4757, LG+R4 | 195 | 1,333,612 | Installed, up to 256 patterns | 235.45 → 258.91 | 838.55 → 893.23 |
| Kew 4691, LG+R4 | 184 | 1,418,587 | Installed, up to 256 patterns | 144.91 → 129.08 | 469.12 → 467.21 |
| Kew 4691, GTR+R4 | 552 | 1,999,999 | Same binary, opposite orders | 62.35 → 61.54 / 64.58 → 65.18 | 196.16 → 192.44 / 193.44 → 206.28 |

For the 184-column pair, other host CPU activity averaged about
5.8 cores in the four-worker arm and 4.8 cores in the six-worker
arm. Peak RSS was 2833.80 → 3299.05 MiB. Both installed builds
passed 111 CTests and verified 560 standing runs, including
1,120 independent RF measurements. The mixed whole-process
measurements leave the six-worker option experimental.

## Installed GNU fitted NNI rechecks

The composed GNU 13.2 Release binary and its reference used the
same registered Kew trees and alignments, eight pinned physical
cores, and fitted branches and substitution parameters. Each
pair returned the same likelihoods, branch-labelled tree, RF,
fitted diagnostics and ordered search trace at the same work.
The GTR+R4 candidate ran first. The LG+R4 reference ran first.

| Shirokane job | Input | Model | Columns | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | Other pinned cores | RF to start |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135331013 | Kew 4691 | GTR+R4 | 552 | 1,999,999 | 163.43 → 160.34 | 389.23 → 404.62 | 1175.83 → 1175.98 | 2.21 → 1.92 | 2 |
| 135331015 | Kew 4757 | LG+R4 | 195 | 1,333,442 | 299.15 → 263.99 | 559.78 → 560.72 | 1639.38 → 1639.58 | 1.55 → 1.72 | 2 |

Both alignments have 10,000 tips. The runs used sequence
likelihood and stopped at an evaluation or round ceiling.
Archive digests, fitted outputs and independent RF calculations
were verified using the registered inputs.

## Ordered Apple LG FreeRate edge derivatives

The AppleClang 21 LG+R4 kernel evaluates each pair of categories
in NEON lanes at the ordinary floating-point settings. Each
category retains the reference 20-state addition order and its
fused final four derivative terms. Category and site reductions
retain scalar order. The existing evaluator handles short effective
distances, zero-weight categories and probabilities that require
positive transition products.

The prototype verified 103,392 real Kew 4757 derivative calls
bit for bit. The separate synthetic audit ran 84 calls at each
optimization level, O2 and O3, including zero-rate and short
branches. The installed library's 126 direct LG, WAG and GTR
calls matched the reference raw results.

The M2 Max runs used eight requested threads. Roots and starting
trees match within each pair. Fits include branch optimization
and reached the same round or evaluation ceiling. Final
likelihoods, models, branch-labelled trees and traces matched.
RF is relative to the starting tree. Other host cores are the
mean delivered CPU time outside the benchmark during each run.

| Input | Tips | Columns | Evaluations | Derivative phase s | Whole wall s | Process CPU s | Peak RSS MiB | Other host cores | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4757, sequence only | 10,000 | 195 | 1,333,612 | 32.15 → 28.33 | 416.45 → 328.42 | 1212.59 → 1082.45 | 2897.41 → 3331.33 | 8.58 → 7.73 | 2 |
| Kew 4691, sequence only | 10,000 | 184 | 1,418,587 | 34.96 → 29.88 | 314.31 → 282.06 | 778.66 → 717.19 | 3057.75 → 2794.72 | 9.18 → 8.97 | 2 |
| Triphyophyllum OG0000042, DTLX | 502 | 501 | 550,000 | 3.83 → 3.16 | 131.33 → 116.31 | 210.83 → 192.56 | 752.28 → 991.38 | 9.03 → 6.84 | 20 |

The Mac Release/reference build passed all 111 CTests. The
five-method suite independently verified 560 executions and
1,120 RF distances. All 336 aioi diagnostics and search
traces matched the preceding build.

[Standing five-method comparison](../five_method_comparison.md)

## Parallel fitted NNI rechecks on Linux AArch64

The existing ordered native site workers can prune the changed rows of
eligible NNI candidates during fitted FreeRate search. On Shirokane,
isolated GTR+R4 and LG+R4 probes each rescored the same 3,000 candidates
with one and four workers and returned identical scores. The fitted CLI
comparisons used eight pinned Neoverse-N1 cores, optimized model and
branch lengths, and evaluated one NNI round subject to the work ceiling.
The 10,000-tip Kew inputs used sequence-only scoring. Each matched pair
returned the same likelihoods, model, rooted tree, RF 2 to its input and
ordered search trace.

| Job | Model and columns | Evaluations | Whole wall s | CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 135345082 | Kew 4691 GTR+R4, 552 nt | 1999999 | 360.32–368.03 → 346.53–347.68 | 594.16–595.06 → 590.90–593.45 | 1174.31–1177.12 → 1174.75–1175.94 |
| 135345083 | Kew 4757 LG+R4, 195 aa | 1333221 | 887.45–926.56 → 687.90–704.61 | 2598.09–2598.21 → 2542.37–2543.39 | 2064.56–2067.75 → 2066.06–2067.06 |
| 135356070 | Kew 4691 GTR+R4, 552 nt, current integration | 1999999 | 232.73 → 228.45 | 606.73 → 622.73 | 1193.94 → 1192.75 |
| 135356074 | Kew 4757 LG+R4, 195 aa, current integration | 1333221 | 858.43 → 611.44 | 2711.25 → 2619.79 | 2070.81 → 2073.00 |

The first two jobs repeated each executable twice. On LG+R4, measured
competing activity was 1.91–1.97 versus 1.07–1.14 equivalent cores.
The integrated LG pair measured 0.68 versus 0.43 competing cores and
summed native preparation of 1455.46 versus 1192.17 seconds.
The isolated measurements reduced the 3,000-candidate GTR phase from
10.02–10.17 to 5.98–6.07 seconds and the LG phase from 60.98–61.15 to
15.39–15.72 seconds. These phase measurements isolate the changed scorer.

Native build 135356068 passed 78 CTests. Standing job 135356075
verified 560 results, 1,120 RF distances and 336 exact fitted states
and traces. The Mac Release/reference build passed 111 CTests and
verified all 560 reused inventories with its unchanged executable.
[Standing five-method comparison](../five_method_comparison.md)

## First-touch initialization for approximate NNI arrays

The experimental scorer filled transition and site arrays directly
in the tasks that produce their values. Root exponents and aggregate
score rows were still explicitly initialized. Every paired run used
eight pinned cores and reached 59,989 evaluations in three rounds.
All 16 runs matched their baseline likelihoods, RF 6 to input, trees
and ordered traces. Both Kew inputs had 10,000 tips.

| Job | Dataset, system | Whole wall s | NNI sequence scoring s |
| --- | --- | ---: | ---: |
| 135358477 | Kew 4691 GTR+R4, x86-64 | 6.59–7.95 → 6.44–6.56 | 1.37–1.48 → 1.43–1.49 |
| 135358479 | Kew 4757 LG+R4, x86-64 | 36.84–42.92 → 41.60–41.77 | 3.04–4.33 → 3.71–4.36 |
| 135358481 | Kew 4691 GTR+R4, AArch64 | 11.62–11.69 → 11.33–11.46 | 1.31–1.59 → 1.22–1.25 |
| 135358482 | Kew 4757 LG+R4, AArch64 | 284.11–295.06 → 282.71–287.54 | 9.61–9.96 → 9.08–9.60 |

The effect was small on AArch64 and varied in the x86-64 comparisons.
This initialization variant remains experimental.
