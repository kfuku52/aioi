# Parallel site preparation and cut scoring in unrestricted SPR

With at least 4,096 tips and the default memory policy, unrestricted
SPR can use more than four workers to score independent prune cuts.
The worker limit uses the size of the outside rows, changed paths and
node pointers. Additional workers are admitted within a 4 GiB scratch
allowance, up to the requested thread count and 64 workers. The same
team prepares independent site ranges when a block is large enough.
The scoring order within each candidate remains the original site
order. An explicit memory plan uses the existing worker limits.

## Isolated placement scores on Shirokane

Simulation B has 10,000 copies, with 768 nucleotide or 256 amino-acid
columns. Each assay used the same tree, FreeRate model and ordered
sequence of 200,000 unrestricted SPR placements. Results matched all
raw double-precision scores. Wall times are means of two repeats
and RSS is the maximum of the two. The last column compares two
allocation widths. The placement ceiling admitted ten workers on
the 16-core allocation.

| Job | Model | Default, 4 workers s / MiB | 8 workers s / MiB | 10 workers s / MiB |
| ---: | --- | ---: | ---: | ---: |
| 135265349 | GTR+R4 | 12.27 / 361.31 | 8.49 / 449.44 | 6.07 / 492.31 |
| 135265350 | LG+R4 | 55.38 / 943.81 | 47.17 / 1144.44 | 31.65 / 1244.69 |

The preparation-only and width-only assays on the same cores took
10.15 and 12.20 seconds for GTR+R4, and 48.40 and 46.94 seconds
for LG+R4. Scoring workers allocate their scratch as the active
batch grows. These measurements isolate sequence scoring, and the
different allocations show placement throughput at the same work.

## Isolated placement scores on Mac

The Apple M2 Max with eight performance and four efficiency cores
ran the same scoring comparison on three 10,000-tip cases. The
simulated alignments have 768 nucleotide or 256 amino-acid columns.
The empirical Kew 4.0 locus 4471 alignment has 472 amino-acid columns.
Each case reproduced all scores for every worker setting. Wall times
are means of two runs for four and eight workers, with one run for
12 workers. RSS is the maximum for each setting.

| Input | Placements | 4 workers s / MiB | 8 workers s / MiB | 12 workers s / MiB |
| --- | ---: | ---: | ---: | ---: |
| Simulated GTR+R4 | 600,000 | 8.77 / 388.83 | 6.00 / 472.75 | 5.56 / 558.89 |
| Simulated LG+R4 | 400,000 | 17.33 / 951.78 | 13.88 / 1152.36 | 12.60 / 1352.67 |
| Empirical Kew LG+R4 | 300,000 | 24.75 / 995.27 | 19.09 / 1197.53 | 17.52 / 1400.00 |

The isolated driver uses the same native SPR sequence workspace as
inference. It writes one binary64 score per placement so the ordered
score array can be checked byte for byte between runs. The input
inventory and per-arm commands are in the Shirokane job receipts.

## Matched CLI comparison

Two runs per build on the Mac used Simulation B GTR+R4, eight
requested threads, sequence likelihood alone, model fitting and
no branch optimization. Unrestricted SPR had a two-million-evaluation
ceiling. The program stopped at that ceiling with the same fitted
model, tree, trace, sequence log-likelihood −2843323.148550896 and
unrooted RF 118 to the latent tree in all four runs.

| Stage or resource | Baseline | Candidate |
| --- | ---: | ---: |
| Mean process wall, s | 118.51 | 111.56 |
| Mean SPR midpoint scoring, s | 22.58 | 16.54 |
| Mean process CPU, s | 317.04 | 333.27 |
| Maximum process RSS, MiB | 8457.02 | 8538.73 |

Two additional Mac pairs used the same sequence-only settings and
two-million-evaluation ceiling with LG+R4. Within each pair, the
fitted model, score, tree and ordered trace matched. Simulation B
kept RF 118 to truth and the paired Kew trees had RF zero.

| Input | Process wall s | SPR midpoint scoring s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Simulation B LG+R4 | 578.63 → 550.25 | 62.76 → 45.22 | 715.86 → 730.11 | 4851.17 → 5051.33 |
| Kew LG+R4 | 568.58 → 541.24 | 115.29 → 82.73 | 820.14 → 871.21 | 7741.17 → 7946.59 |

The exact build passed 78 native CTests on Shirokane and 111
reference CTests on Mac. The installed Shirokane GTR+R4 DTL pair
(135266958) reproduced the fitted output at one million evaluations.
Scoring took 95.72 → 50.31 seconds. Whole wall time was
1065.08 → 1426.06 seconds, and sequence model fitting took
558.68 → 913.62 seconds. Other activity on the pinned
cores was 4.13 → 5.19 equivalent cores. The Simulation B LG+R4 pair
in job 135266959 reached the same one million evaluations, joint
log-likelihood −1329212.6925066884 and RF 118 in 2424.18 → 2375.72
seconds. SPR midpoint scoring fell from 150.89 to 100.12 seconds.
CPU time was 3527.70 → 3527.96 seconds and peak RSS 4692.75 → 4892.81
MiB. The Kew LG+R4 pair in job
135266960 completed the same one million evaluations in 1787.50 →
1704.41 seconds and reduced SPR scoring time from 311.93 to 220.95
seconds. Process CPU was 2339.10 → 2352.63 seconds and peak RSS was
7064.44 → 7267.12 MiB. Competing activity rose from 0.26 to 1.03
equivalent cores. Both Kew arms returned exactly the same tree,
trace, fitted parameters and sequence log-likelihood −590752.6658528958.

The native standing suite (135266962) matched all 560 scientific
rows and 336 paired fitted results and ordered traces.

## Site preparation for short blocks

A large unrestricted SPR scan now sizes its preparation team from
the sites in each block. On eight-core LG+R4 runs, a block of eight
sites can use four preparation workers while scoring still uses
eight workers. Both Shirokane comparisons visited the same 600,000
placements and reproduced all scores bit for bit. Wall and CPU
times are means of two repeats. RSS is the maximum per arm.

| Job | 10,000-tip input | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135267096 | Simulation B LG+R4 | 74.27 → 59.88 | 289.80 → 292.53 | 1148.62 → 1148.62 |
| 135267097 | Kew LG+R4 | 137.76 → 111.16 | 539.09 → 543.63 | 1185.75 → 1185.81 |

The installed build passed 78 native CTests. Job 135267497 measures
the Kew CLI path. The native standing suite in job 135267498 verified
all 560 scientific rows and all 336 paired fits, diagnostics and traces.

## Fixed-model unrestricted SPR with optional progress logging

Eligible large four-category FreeRate searches with fixed model and
branch parameters batch sequence likelihoods for unrestricted SPR
with either progress setting. Batch admission uses the same candidate
count and memory and worker limits for both settings. The regression
test verifies the batching phase and compares likelihoods, trees and
ordered search traces for a 4,096-tip GTR+R4 fixture.

The macOS comparisons used eight requested workers, fixed fitted
substitution and reconciliation parameters, the branch-labelled
Simulation B trees from the 12-hour searches, and a limit of 53,000
evaluations. Both timed arms disabled progress logging. Each pair
returned the same likelihoods, fitted parameters, tree and ordered
trace. Both also matched the pre-change executable with progress
logging. The alignments have 10,000 tips.

| Model and columns | Whole wall s | Peak RSS MiB | Paired unrooted RF |
| --- | ---: | ---: | ---: |
| GTR+R4, 768 nt | 101.99 → 6.01 | 2917.78 → 2956.89 | 0 |
| LG+R4, 256 aa | 59.63 → 16.08 | 3975.22 → 4708.56 | 0 |

The corresponding fixed sequence-only Kew locus 4471 check has
10,000 tips and 472 amino-acid columns. It reproduced all 53,000
evaluations, the score, tree and trace at 249.86 → 53.94 seconds.
Peak RSS was 7909.86 → 7586.52 MiB. The pre-change executable with
progress logging took 53.55 seconds and matched the same endpoint.

Shirokane ran the Simulation B protocol on eight pinned AArch64 cores
with the same 53,000-evaluation ceiling. The remaining evaluation
budget admitted a single SPR cut per batch, so the main scoring worker
count stayed at one. The fitted outputs and ordered traces matched
within each pair. The native build (135284938) passed all 78 CTests,
including the progress regression.

| Job | Model | Whole wall s | CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135284939 | GTR+R4 | 421.75 → 26.29 | 246.74 → 15.26 | 2276.06 → 2276.06 | 24 |
| 135284940 | LG+R4 | 225.77 → 49.31 | 224.95 → 49.40 | 3918.12 → 4222.56 | 44 |

The DNA candidate ran first on pca32 and the protein candidate ran
second on pca27. Other activity averaged 3.06 → 3.12 and 1.30 → 2.62
equivalent pinned cores, respectively.

These are fixed-work results from the same analysis settings. The
branch-optimized ML paths already computed the unrestricted candidate
count and used their existing batching policy.

[Standing five-method comparison](../five_method_comparison.md)

## Share AArch64 LG attachment matrices across two sites

The large unrestricted LG+R4 scorer on GNU AArch64 now loads each coefficient once for two independent site rows. Each row uses the original multiply and fused multiply-add order. Site scores enter the running sum in their original order. An odd last site uses the single-site projection. The existing eligibility checks for the large AArch64 LG workspace also govern the paired path.

Eight-core Shirokane process pairs reached the same 1,500,000-evaluation checkpoint. Each pair had one accepted move and matched the fitted model, native and independently verified scores, diagnostics, tree with branch lengths and ordered search trace. Simulation B retained RF 118 to truth. Kew has no registered truth tree and its paired RF was zero. Both arms in each pair returned partial results at the evaluation limit.

| Data and order | SGE job and host | Process wall s | Process CPU s | SPR midpoint phase s | Peak RSS MiB | Other activity on pinned cores |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Simulation B, 10,000 tips and 256 sites, candidate first | 135285431, pca14 | 304.52 → 295.63 | 473.47 → 454.74 | 120.74 → 115.17 | 4578.19 → 4578.25 | 3.49 → 3.33 |
| Kew locus 4471, 10,000 tips and 472 sites, baseline first | 135285430, pca17 | 436.92 → 430.45 | 799.62 → 779.41 | 224.03 → 218.15 | 7264.19 → 7264.12 | 3.49 → 3.53 |

Values run from baseline to candidate. Other activity is average CPU time from other processes divided by elapsed time across all eight pinned cores. The isolated scorer matched every binary64 score in 240,000 placements per alignment. On Kew, total elapsed was 44.21 and 46.10 seconds for the two baseline observations and 41.01 seconds with paired sites. On Simulation B it was 41.70 and 39.05 seconds for the two baselines and 38.69 with paired sites. The separate Simulation B arithmetic audit compared every projected site row and all 40,000 placement scores. The signed Shirokane receipts are 135284219–135284221. Release build 135285428 passed all 78 GNU AArch64 CTests.

## Share LG attachment projections on Apple silicon

AppleClang 21 arm64 Release builds use the existing ordered two-site
kernel in the eligible large unrestricted LG+R4 scorer. At normal
floating-point settings, it reuses matrix coefficients between sites
and keeps the state and site accumulation order. Singly observed tips
use the same one-hot projection as the GNU AArch64 scorer.

The isolated trials compared all 240,000 ordered placement scores
byte for byte for each dataset with eight requested workers on an
M2 Max. The score phase took 8.69 → 7.24 seconds for 10,000-copy
Simulation B with 256 protein columns and 15.95 → 13.24 seconds for
the 10,000-taxon Kew 4471 alignment with 472 columns. An additional
Simulation B audit matched the original projection bits and scale
for every row scored in its 10,000-placement window.

The installed binaries used fixed DTLX parameters with positive loss
and fixed branches on Simulation B. The Kew run used sequence-only
ML and fitted branches and FreeRate parameters. Both pairs reached
their evaluation ceilings, with the candidate run first for Simulation
B and second for Kew. Each pair matched all returned likelihood
components, fitted parameters, tree bytes and ordered trace. RF is
relative to the generating tree for Simulation B and the input tree
for Kew. Paired RF is zero for each dataset.

| Dataset | Columns | Evaluations | Topology candidates | Wall s | SPR midpoint s | CPU s | Peak RSS MiB | Objective | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simulation B | 256 | 1,500,000 | 1,500,000 | 57.14 → 52.28 | 29.67 → 24.98 | 203.58 → 175.16 | 5065.78 → 5065.25 | -1346706.37189566484 | 118 |
| Kew 4471 | 472 | 1,850,000 | 668,233 | 294.98 → 286.86 | 26.39 → 22.54 | 974.20 → 944.85 | 5726.89 → 5690.69 | -580526.85706465400 | 132 |

A smaller Kew checkpoint at 1,060,000 evaluations stayed in
initialization and did not reach unrestricted midpoint scoring.
The Release/reference build passed all 111 CTests. The signed input
manifests, raw commands, profiles and endpoint records are under
`apple-lg-broad-spr-projection-dec12-mac` and
`apple-lg-broad-spr-projection-dec12-integrated-mac` in the December
11–12 benchmark workspace.
[Standing five-method comparison](../five_method_comparison.md)

## Cache original GTR+R4 rows across large SPR batches

Eligible unrestricted DNA searches reuse the original full-edge and
midpoint rows across cut batches. The scorer caches at most 2 GiB of
complete site blocks and uses its standard block workspace for the
remaining sites. The candidate score order and changed-row values
are preserved. Cache admission requires an optimized ARM build,
at least eight requested workers, 8,192 tips and 128 patterns, and
at least 1,000,000 available evaluations. The ordinary explicit
memory policy retains the standard workspace.

The installed GTR+R4 comparisons ran on an M2 Max with eight
requested workers. Simulation B has 10,000 copies and 768 DNA
columns and used DTLX with fixed zero eta, fixed transfer zero
and positive loss. Kew 4471 has 10,000 taxa, 1,416 DNA columns
and 1,414 patterns and used sequence-only scoring. Both pairs
fixed their branches and substitution parameters and reached
1,500,000 evaluations with 1,500,000 charged topology candidates.
The two arms matched their tree including branch lengths, model,
likelihood components and ordered trace. The paired RF was zero.
The final column gives RF to the generating tree for Simulation B
and RF to the input tree for Kew 4471.

| Dataset | Wall s | SPR midpoint s | Process CPU s | Peak RSS MiB | RF |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simulation B DTLX | 35.61 → 35.21 | 12.91 → 11.48 | 87.55 → 85.11 | 2976.86 → 4627.50 | 118 |
| Kew 4471 sequence only | 36.39 → 33.94 | 23.60 → 21.39 | 131.79 → 121.92 | 5341.23 → 6678.88 | 2 |

A separate matched 1,500,000-evaluation prototype on the same Mac
measured 36.43, 34.68 and 33.76 seconds for Simulation B with the
original workspace, 2 GiB and 4 GiB, respectively. Kew measured
36.79, 34.41 and 34.35 seconds. The installed cap uses 2 GiB.
Earlier 4 GiB probes on Shirokane AArch64 at the same evaluation
count took 317.27 → 288.24 seconds on Simulation B and
143.40 → 127.73 seconds on Kew 4471 with matching likelihood,
model and trees (135287843 and 135287846). Those probes used older
builds and Simulation B DTL. The installed macOS Release/reference
build passed 111 CTests. The benchmark records are under
`apple-gtr-broad-spr-site-cache-dec12-mac` and
`apple-gtr-broad-spr-site-cache-dec12-integrated-mac` in the
December 11–12 benchmark workspace.
[Standing five-method comparison](../five_method_comparison.md)

### Shirokane AArch64 verification at the installed 2 GiB cap

The GNU 13.2 Release build from job 135308715 used the committed cache
implementation and passed 78/78 native CTests. Each comparison used
eight pinned Neoverse-N1 cores. Simulation B used fixed DTL rates
with zero transfer and positive loss. Kew used sequence-only scoring.
Branch lengths, substitution parameters, root and the work ceiling
were fixed. Both pairs reached 1,500,000 evaluations and matched in
likelihood components, model, tree bytes, unrooted RF and ordered trace.

| Job | Dataset | Wall s | SPR midpoint s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135308717.0 | Simulation B DTL | 458.18 → 419.99 | 114.22 → 87.54 | 248.84 → 213.71 | 2427.12 → 4417.88 | 118 to truth |
| 135308718.0 | Kew 4471 sequence only | 108.76 → 96.89 | 77.02 → 65.15 | 346.19 → 288.84 | 4150.25 → 6142.44 | 2 to input |

The candidate ran second on Simulation B and first on Kew. Mean
competing activity on the pinned cores was 6.05 → 5.89 on Simulation B
and 1.94 in both Kew arms. The measured wall reductions are 8.3% and
10.9% for these fixed-work replays.

## Transition columns for observed LG tips on GCC x86-64

The large unrestricted LG scorer shares the transition-column
projection for one-hot tip observations with the AArch64 code.
The observed state selects a column for each of the full and half
transition matrices. Ambiguous or missing states use the ordered
projection. The GNU x86-64 path checks the AVX backend and the
floating-point environment.

The eight-core Shirokane standalone comparisons scored the same
600,000 placements on both datasets. Each LG candidate score and
the audited projection values matched bit for bit. The installed
CLI replays used 1,500,000 evaluations with the fitted-model
parameters and branches held fixed. Simulation B DTLX fixed eta
and transfer at zero and loss at 0.005. Its RF is to the generating
tree. Kew RF is to the starting tree.

| Shirokane job | Input | Columns | Wall s | Process CPU s | Peak RSS MiB | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135325179 | Simulation B DTLX | 256 | 106.62–107.30 → 105.77–106.31 | 323.64–327.37 → 313.27–328.35 | 4572.62–4573.66 → 4572.70–4574.70 | 118 |
| 135325180 | Kew 4471 sequence only | 472 | 134.14–139.16 → 131.69–136.48 | 529.25–559.57 → 514.21–553.00 | 7259.27–7260.23 → 7260.30–7260.84 | 2 |

Ranges show both observations per arm. The wall-time differences
were modest on these installed runs. Both outputs preserved
likelihoods, RF, tree branch lengths, fitted state and ordered
trace. The GCC Release build passed all 78 CTests. The native
standing job 135330819 verified 560 results and 1,120 RF values
with 336 fresh fitted states matching the baseline and 224
verified GeneRax results reused from the same job. Mac Release/
reference passed all 111 tests and the 560-result common audit.
[Standing five-method comparison](../five_method_comparison.md)

## GCC x86-64 GTR row-cache trials at several pattern counts

The installed GCC Release experiment reused full- and half-edge
site rows in a two-GiB cache for eligible unrestricted GTR+R4
scans through 768 patterns. Each eight-core Shirokane run stopped
at 1,500,000 evaluations with the same branch lengths,
substitution parameters, score, tree and ordered trace as its
paired control. Kew RF is relative to the starting tree.
Simulation B RF is relative to truth. Its DTLX run fixed eta
and transfer at zero and used a loss rate of 0.005.

| Job | Input | Patterns | Whole wall s | Process CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135341945 | Kew 4691, sequence only | 552 | 17.99–18.10 → 15.55–15.87 | 76.78–77.36 → 66.90–67.50 | 1844.45–1844.54 → 3835.81–3835.89 | 2 |
| 135341944 | Simulation B, DTLX | 768 | 71.29–72.84 → 74.49–74.73 | 159.76–165.07 → 175.97–181.36 | 2425.87–2426.79 → 4418.65–4418.78 | 118 |
| 135341946 | Kew 4471, sequence only | 1414 | 42.88–59.62 → 45.62–57.38 | 204.11–205.30 → 200.55–203.79 | 4149.83–4149.83 → 4149.83–4149.84 | 2 |

Ranges show both observations from the alternating orders.
The empirical 552-pattern run benefited in both orders.
Simulation B's CPU and elapsed times increased in both orders.
The 1,414-pattern control exercised the upper admission limit.
The GNU candidate passed 78 CTests. The Mac build was
byte-identical to the preceding executable, passed 111 CTests
and verified all 560 standing execution inventories.
The cache variant remains experimental on GCC x86-64.

### Test of the minimum row-cache coverage

The follow-up admitted the same two-GiB cache when it covered
at least three fifths of the original site blocks. It used eight
physical cores per Shirokane run. Every pair again matched
likelihoods, fitted states, branch-labelled trees, and traces at
1,500,000 evaluations. The 512-column simulation uses the first
512 columns from the registered Simulation B alignment.

| Job | Input | Whole wall s | Process CPU s | Peak RSS MiB | RF |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135343583 | Kew 4757, 585 columns | 21.89–27.61 → 20.14–24.96 | 90.33–93.12 → 80.64–85.44 | 1930.95–1930.95 → 3922.44–3922.44 | 2 |
| 135343581 | Simulation B, first 512 columns, DTLX | 60.86–66.51 → 61.39–65.24 | 108.49–111.19 → 110.08–114.44 | 1543.02–1543.73 → 3531.37–3533.87 | 118 |
| 135344911 | Simulation B, first 512 columns, sequence only | 24.31–26.23 → 20.48–24.88 | 88.17–89.13 → 85.88–120.47 | 1535.45–1535.45 → 3527.53–3528.18 | 118 |
| 135344565 | Simulation B, 768 columns, DTLX control | 63.11 → 62.20 | 134.11 → 132.56 | 2423.29 → 2421.79 | 118 |

The 585-column empirical alignment improved in both run orders.
The 512-column DTLX simulation was similar in wall time, and
CPU time varied in the sequence-only simulation. The guard
kept the 768-column control's peak RSS near 2,423 MiB. The GNU
candidate passed 78 CTests and native standing job 135344564
verified 560 results and 1,120 independent RF distances with
336 identical fitted states and traces.

## Ordered AVX midpoint scoring for longer LG alignments

The GCC 13 Release x86-64 scorer keeps the adjacent partial in the
AVX kernel through outside propagation and the midpoint join. It
adds the 20 state terms, then the rate categories and sites, in the
same order as the preceding scorer. The change applies to unrestricted
multithreaded LG+R4 with at least 8,192 tips and 384 patterns, under
default floating-point controls and memory policy.

Each Shirokane comparison used eight pinned physical cores and
10,000 tips. The first two rows used 1,500,000 evaluations with
branches and parameters fixed. The Simulation X1 replay used DTLX with
fixed zero eta. The fitted Kew run optimized the model and branches,
then stopped at its 2,000,000-evaluation ceiling. All three comparisons
preserved the likelihood components, parameters, branch lengths,
rooted tree, RF and ordered trace. RF is to the input tree for Kew
and to the generating tree for Simulation X1.

| Job | Input | Columns | Whole wall s | SPR midpoint s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135346038 | Kew 4471, fixed state | 472 | 148.24–160.36 → 136.36–158.60 | 106.87–117.74 → 96.91–117.22 | 599.51–633.84 → 530.27–569.86 | 7262.48–7263.07 → 7262.97–7263.15 | 2 |
| 135346040 | Simulation X1 A DTLX, fixed state | 768 | 185.56–186.48 → 176.74–181.61 | 121.70–122.35 → 112.97–117.57 | 763.67–769.71 → 716.34–720.50 | 6283.18–6284.67 → 6283.17–6284.70 | 120 |
| 135348577 | Kew 4471, fitted model and branches | 472 | 276.25 → 274.20 | 46.22 → 40.08 | 911.42 → 890.61 | 3444.45 → 3444.51 | 132 |

The fixed-state results include two runs per executable. The fitted
pair measured 1.43 and 1.28 competing core equivalents. Standalone
replays returned identical score bytes after 600,000 placements on
each long input. The 256-column Simulation B standalone replay had
mixed wall times and is outside the installed pattern range. The
GNU Release build passed 78 CTests. Native standing job 135348575
verified 560 results, 1,120 RF distances and 336 exact fitted states
and ordered traces. The macOS Release/reference build passed 111
CTests. Its executable matched the preceding SHA-256 and the
standing audit verified all 560 reused inventories.
[Standing five-method comparison](../five_method_comparison.md)

## Radius-four LG scratch pages across cut batches

The experiment used lazy Linux scratch pages on the supported large
LG+R4 radius-four workspaces and retained touched pages between cut
batches. It compared the same executable settings with the existing
scratch policy. Two runs per arm used fixed substitution and branches,
no reconciliation, and eight pinned cores. Each input has 10,000 tips.
Every likelihood, branch length, unrooted RF and ordered trace matched
its baseline at the three-round stopping limit.

| Job | Input | Evaluations | Whole wall s | SPR midpoint s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 135347465 | Kew 4471, 472 aa | 777303 | 522.80–538.96 → 533.72–536.95 | 118.75–119.65 → 120.63–131.06 | 6646.44–6650.30 → 6714.13–6714.22 |
| 135347467 | Simulation B, 256 aa | 837009 | 103.57–116.25 → 105.27–129.29 | 83.77–94.98 → 85.38–109.09 | 4054.62–4054.84 → 4013.51–4014.09 |

All runs had zero major faults. Minor faults had overlapping ranges
in both comparisons. The SPR midpoint window did not show a
repeatable time improvement, so the scratch policy remains experimental.

## Exact SPR rechecks on Linux AArch64

Large LG+R4 candidate rechecks use the synchronous CPU-Double BEAGLE
instance with eight site workers when at least eight workers are
requested. Each worker updates disjoint sites. Root scale accumulation
and the final likelihood reduction keep the original order. CPU-time
budgets retain serial pruning. The fast path uses the GCC 13 Release
build, default floating-point controls, the existing memory policy,
at least 8,192 tips and 128 or more patterns within the measured
tip-by-pattern size ceiling.

An SPR view can also reuse the preceding view's partials when candidates
were skipped. The update visits the ancestors of changed parents in
both placements on the same immutable source. On Kew 4757, the full-scan
row counter drops from 277,446,127 to 139,993 while the number of
recomputed BEAGLE partials stays at 2,681,982. Kew 4691 drops from
4,499,775 to 119,994 with 445,621 partials in both builds.

The paired timed arms used eight physical Shirokane cores. Both repeats
on each input stopped at 160,000 counted evaluations. The three
empirical Kew 4.0 alignments have 10,000 tips and use fixed LG+R4
parameters, fitted input trees and disabled branch fitting. RF below is
the unrooted distance to the supplied tree. Likelihoods, returned trees,
branch lengths, ordered traces and evaluation counts match within each
comparison.

| Input and change | Job | Columns | RF | Baseline wall s | Candidate wall s | Baseline CPU s | Candidate CPU s | Max RSS baseline → candidate MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4757, both changes | 135363872 | 195 | 2 | 340.59–354.55 | 196.87–203.12 | 372.56–388.36 | 507.50–508.97 | 3768.19 → 3768.31 |
| Kew 4691, both changes | 135365079 | 184 | 40 | 61.49–64.12 | 59.04–62.73 | 93.89–98.39 | 90.75–97.70 | 3630.75 → 3631.00 |
| Kew 4471, both changes | 135363875 | 472 | 2 | 387.91–388.55 | 388.20–391.33 | 215.24–217.07 | 216.58–217.14 | 7212.75 → 7212.62 |
| Kew 4757, site workers only | 135359691 | 195 | 2 | 341.26–344.65 | 204.21–205.47 | 377.01–378.25 | 506.66–515.78 | 3768.19 → 3768.31 |
| Kew 4757, changed parents only | 135359795 | 195 | 2 | 411.65–422.92 | 377.70–382.53 | 447.94–456.95 | 412.29–416.85 | 3768.56 → 3768.25 |

The simulated 256-column DTLX boundary control reached the same
evaluation count in 35.58–37.15 versus 36.38–37.18 seconds and made
181 sequence calls (job 135359692). Kew 4757 made 42,768 calls,
including substantial work on SPR. The change prioritizes elapsed
time and can consume more summed CPU time. At the same evaluation
limit Kew 4471 had 6,855 sequence calls and one BEAGLE SPR check in
the raw audit. Other work on the pinned cores occupied about five
core equivalents on this Kew 4471 node. On 16 allocated cores,
increasing the recheck team from eight to sixteen workers took
209.99–213.10 → 219.25–227.90 seconds on Kew 4757 (135364531).
The eight-worker team remains the default. These runs measure
search throughput at the evaluation limit.

At the longer 1,500,000-evaluation limit, Kew 4471 exercised the
site workers substantially more. All four runs made 26,208 sequence
calls and reproduced sequence log likelihood −581236.7213380348,
RF 2 and the ordered trace. Elapsed time was 871.18–881.83 versus
547.89–560.78 seconds. Summed CPU was 1019.93–1026.96 versus
1120.31–1125.64 seconds and maximum RSS was 7264.62 → 7265.19 MiB
(135365082). Other pinned-core activity averaged 3.49–3.61 core
equivalents across the four runs.

Raw binary64 likelihoods matched in all 31,142 SPR checks from the
separate Kew 4757 transcript (135365286), and in the one SPR check on
Kew 4471 (135365288). The ordered transcript SHA-256 values are
`3425c032bced8b03a635daa03a0c558e4971b3a4c4e39517aa6c37416d9fc927`
and `e2f81932d6a6cce4e2c95b422851a9c3e35065ae7a3b8b86f9f5d1216d67e075`,
respectively. Native build 135363870 passed 78 tests. Mac Release
passed 111 reference-enabled tests and the 560-outcome standing audit.
The Mac ASan/UBSan build passed all 87 tests with LeakSanitizer disabled.

The GTR+R4 check used 552 nucleotide columns from the same 10,000 Kew
4691 tips, with lengths fitted under GTR+R4. All four arms matched at
160,000 evaluations, sequence log likelihood −719312.5050624146 and
RF 2 to the start. The full-scan counter fell from 239,988 to 119,994.
Wall time was 12.05–12.72 versus 13.16–13.52 seconds at similar CPU
time and at most 1826.12 MiB in either build (135369845). The separate
audit matched all ten raw likelihoods (135369849). A preliminary
run had reused the protein-fitted zero-length branches and returned
no finite DNA likelihood with either build (135367968).

## Reuse immutable subtree scale order during SPR rechecks

The Linux AArch64 build stores the source tree's ordered local BEAGLE
scale IDs and each subtree's contiguous range. After a cut and graft,
the scale list follows the current paths from the edited parents. Each
unchanged subtree contributes its original range in the current
postorder. The input to BEAGLE's scale accumulation has the original
ordering, so the same floating-point additions run in the same order.

Both matched 10,000-tip LG+R4 cases used eight Shirokane cores and
stopped at 160,000 evaluations. The baseline already included the
eight-worker SPR rechecks and changed-parent partials. All fitted
states, likelihoods, trees, RF values and ordered traces matched.

| Kew 4.0 locus | Job | Columns | RF to start | Baseline wall s | Candidate wall s | Baseline CPU s | Candidate CPU s | Max RSS baseline → candidate MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4757 | 135368445 | 195 | 2 | 230.83–237.73 | 159.95–166.40 | 509.60–522.74 | 410.79–424.10 | 3768.31 → 3768.38 |
| 4471 | 135368449 | 472 | 2 | 129.27–138.79 | 128.68–131.29 | 208.59–231.06 | 206.99–213.01 | 7212.62 → 7212.75 |

An independent build on Kew 4757 measured 203.60–208.32 →
151.11–157.30 seconds and identical scientific outputs (135365891).
The corresponding Kew 4471 repeat varied around the same elapsed
time (135365892). Separate audits verified all 31,142 Kew 4757
and one Kew 4471 SPR binary64 likelihoods (135368453 and 135368455).
The native build passed 78 tests (135368441). Mac Release passed
111 reference-enabled tests and verified 560 standing outcomes.

## Exact SPR rechecks on Linux x86-64

The GCC 13 Release build extends the original eight-worker LG+R4
BEAGLE NNI path to SPR rechecks with CPU-AVX20-Double. Between
skipped SPR views, the same changed-parent update retains partials
outside the edited paths. The likelihood reduction keeps its original
order. The recheck throughput benefit varies with the number of scored
SPR placements. Scoring under an explicit CPU-time budget uses serial
pruning.

The empirical Kew 4.0 tests used eight pinned Shirokane cores, 10,000
tips, fixed LG+R4 parameters and 160,000 evaluations. Branch fitting
was disabled. Both arm orders returned equal sequence likelihoods,
branch-labelled trees and byte-identical ordered traces. Both loci
returned RF 2 to their starting trees.

| Locus | Job | Columns | Baseline wall s | Candidate wall s | Baseline CPU s | Candidate CPU s | Max RSS baseline → candidate MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4757 | 135370019 | 195 | 158.84–160.72 | 75.90–77.92 | 235.77–236.25 | 291.50–291.74 | 3766.28 → 3764.61 |
| 4471 | 135370020 | 472 | 45.33–45.43 | 45.34–46.73 | 128.88–130.97 | 130.15–131.46 | 7211.52 → 7211.66 |

The Kew 4757 node's other pinned-core activity averaged 2.32–2.75
core equivalents in the baseline and 0.77–0.79 in the candidate.
An independent Kew 4757 run measured 163.01–163.08 → 75.47–94.55
seconds (135367723), including pairs with comparable other activity.
The simulated 10,000-tip DTLX boundary replay reproduced the joint
score, RF 118 to truth and all 160,000 evaluations in 22.62–23.75
versus 23.21–24.04 seconds (135367727).

The raw x86-64 audits reproduced all 31,142 Kew 4757 scores and the
single Kew 4471 score (135370022 and 135370025). The first transcript
SHA-256 is `9a40680721e016bed6bc57fede710a655921f3ec92764ee566b09b48389766a5`.
The x86-64 Release build (135370016) passed 78 tests. The native
five-method audit (135370017) verified all 560 outcomes, including
336 matching fitted states and ordered search traces.
