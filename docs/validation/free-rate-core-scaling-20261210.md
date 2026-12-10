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
| LG+R4 | 135105923 / node-2fdb1 | 8 → 8 | 1,051.78 → 1,047.57 | 3,931.76 → 3,952.54 | 603.89 → 602.87 | 18 |
| LG+R4 | 135105924 / node-b85d3 | 8 → 16 | 1,065.30 → 829.45 | 3,987.75 → 3,684.72 | 603.14 → 820.48 | 18 |
| LG+R4 | 135105925 / node-08c0c | 8 → 32 | 1,045.80 → 748.70 | 3,904.12 → 3,850.16 | 603.20 → 1,255.84 | 18 |
| Triphyophyllum LG+R4 | 135105992 / node-e1ac5 | 8 → 16 | 1,125.14 → 1,061.25 | 2,743.99 → 3,041.63 | 802.65 → 840.93 | — |

All six DNA fits used 4,115,932 evaluations and returned joint
log-likelihood −118486.93821461417. The mean active-core counts,
computed as process CPU seconds divided by wall seconds, are
4.56 at 16 allocated cores and 5.26 at 32 allocated cores.
All six LG+R4 fits used 4,317,117 evaluations and returned joint
log-likelihood −77830.2756472904. The mean active-core counts are
4.44 at 16 allocated cores and 5.14 at 32 allocated cores.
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

## Outstanding measurements

At 14:41 JST the 64-core ordinary-stop pairs and 10k ML ladders were
waiting in Grid Engine for single-node allocations. The dependent
readout job is 135106225. It preserves successful, partial, failed
and missing results.
