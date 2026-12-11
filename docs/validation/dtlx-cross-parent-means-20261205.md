# Reuse recipient means across parents of a DTLX candidate

Large positive-eta undated DTLX candidate scoring can reuse the recipient calculation for an immutable inside token after advancing to a different parent in the same evaluation. The direct-mapped table has 256 slots under a 4 MiB storage limit. Its tags reset for every candidate, while repeated candidates from the same owner reuse the storage. The pipeline copies projected values into the current parent's own vectors. This keeps all values live for their original uses and permits the original fused calculation when two projections are missing. Distinct simultaneous slot collisions use the ordinary scratch for the second operand. Reconciliation inside and raw cache limits, access order, entry insertion and eviction rules remain unchanged.

The table releases its ownership before root scans, a new candidate producer, a noneligible rate or model, an explicit memory-budget path, or an exception. Allocation refusal leaves the ordinary parent-local calculation available. Cache storage participates in the backend working-memory accounting.

## Work census and exact controls

The nonnumerical shadow counters on the 10,000-copy, 1,000-species GTR+R4 Simulation A fixture observed 1,297,218 reusable physical operands at 128 evaluations, and 5,121,374 at 512 evaluations. Every hit came from an earlier parent in the same evaluation. The 512 scan also counted 64,433 same-token alias lanes and one distinct simultaneous slot collision. Both runs preserved the archived scores, tree, trace and independent verification. The projection-cost model screened the candidate for testing. Whole-process timings below use the instrument-free production executables.

Native diagnostic job 134439534 compared 112,498 newly emitted raw and inside values, including 224,883,502 binary64 species rows and their corresponding counts and scales. It independently recomputed all 41,050 reused projections bit for bit. Each backend retained its exact cache order and result. Separate checks exercised real allocation refusal, changed models and candidate owners, explicit memory limits, root scans, positive-eta and eta-zero transitions, and exception cleanup. Job 134440450 verified both ownership directions for a distinct slot collision and the same-token fused-miss and reuse cases. The native product candidate passed 78 CTests.

## Eight-core attempts

The baseline-first eight-core job 134440488 on node-0205f completed its baseline. The candidate missed the launch preview. Job 134440489 completed both arms in the other order. Its full wall times were 221.64 and 196.09 seconds from baseline to candidate, and actual activity on the selected cores rose above the preregistered ceiling in the baseline window. These are unqualified measurements. Three completed arms returned the exact same scientific results under their recorded work cap.

## Matched single-core process timings

Both releases used the same one pinned physical Intel Xeon 6966P-C core on node-e6c8e, `--threads 1`, and hash-identical BEAGLE libraries. Job 134441392 ran the registered Simulation A GTR+R4/DTLX work with fixed parameters, eta 0.5, root and branches. Each arm stopped at exactly 128 evaluations, exited with a verified partial result, and reproduced the same model, Q, tree, trace, cache state and independently verified objective of −2,787,683.5912901093. Process times include independent final verification.

| Order | GNU wall s | Process CPU s | GNU peak RSS MiB | Other activity |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 237.86 → 213.80 | 229.10 → 205.66 | 2167.328 → 2171.074 | 3.686% → 3.812% |
| Cache first | 238.53 → 213.78 | 229.49 → 205.63 | 2167.328 → 2171.078 | 3.794% → 3.816% |

Whole wall fell by 10.12% and 10.38% across the two qualifying orders. Peak RSS rose by 3.75 MiB.

### GTR+R4 through 512 evaluations

Native job 134444438 ran the same two Aioi 0.1.47-dev executables and CPU-4State-Double BEAGLE runtime on physical Xeon 6966P-C core 2 on node-a17f2. This baseline-first pair used the 768-column, 768-pattern Simulation A alignment, one thread and the same fixed model, root, branches and eta as the 128-evaluation pairs. Each arm reached 512 search evaluations and performed one fresh final verification.

| Metric | Baseline | Cross-parent cache |
| --- | ---: | ---: |
| GNU wall s | 833.51 | 738.85 |
| Process CPU s | 815.06 | 721.94 |
| GNU peak RSS MiB | 2167.32 | 2171.08 |
| Other core activity | 2.213% | 2.291% |

The pair passed the registered activity, wall and memory limits. Whole wall fell by 94.66 seconds (11.36%), and peak RSS rose by 3.75 MiB. The returned tree, all likelihood components, search trace, model, Q, cache fields and independently verified joint objective of −2,787,683.5912901093 matched. Both arms used 11,480,763 current-generation joins, accepted one NNI and exited at the evaluation limit. In the first scheduling attempt, 134443751, the assigned CPU failed all three launch previews. Both arms were omitted. The recovery used an explicit scheduler binding and verified its physical CPU before running. This is one qualifying order at fixed search work. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

The separate eight-core job 134448456 verified the exact input, binaries and requested physical placement. Its three launch attempts observed 3.18–4.26 busy cores over the six preview windows, above the 2.40-core admission limit. Both planned arms were omitted, leaving no matched eight-core 512-evaluation measurement. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

## Matched LG+R4 process timings

The Simulation A protein alignment has 10,000 gene copies from 1,000 species, 256 amino-acid columns and 256 distinct patterns. Job 134444036 compared the same two Aioi 0.1.47-dev executables with the registered LG+R4 model and a common CPU-AVX20-Double BEAGLE runtime. Both orders used one thread on physical Xeon 6966P-C core 13 on node-324bc. Each arm fixed eta at 0.5, the reconciliation rates, root and branches. Every run stopped at 128 evaluations and completed independent final verification.

| Order | GNU wall s | Process CPU s | GNU peak RSS MiB | Other activity |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 245.00 → 223.04 | 233.35 → 211.47 | 3543.00 → 3547.50 | 4.759% → 5.191% |
| Cache first | 244.97 → 220.13 | 233.19 → 210.01 | 3543.00 → 3547.50 | 4.812% → 4.601% |

Whole wall fell by 8.96% and 10.14%, and peak RSS increased by 4.50 MiB. The exact returned tree, search trace, model, Q, likelihood components, cache and solver state matched. All four arms independently verified objective −1,336,329.8689236005, with the same reconciliation difference of 2.292 × 10⁻¹⁰. The earlier job 134443603 verified its inputs and binaries. Its sole assigned CPU did not meet the launch preview, so all four planned arms were omitted. The explicit-core recovery verified scheduler binding and physical topology before admission. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

## Independent candidate owners at positive eta

Native jobs 134465736 and 134466021 used a clean reference path and separately warmed reconciliation owners on the registered 10,000-copy Simulation A DNA tree. They kept the original fixed GTR+R4 parameters, DTL rates of 0.4, 0.001 and 0.2, positive eta of 0.5, and fixed root and branches. The independent owners had their own NNI cursors and mutable caches and shared the immutable species context. The original sequence scorer and candidate selection kept their serial order.

All 31 and all 127 proposal scores, reconciliation components, joint objectives and threshold decisions matched bit for bit in the respective shadows. In the 127-proposal run, candidate 81 passed both thresholds. Candidate 82 passed the original-snapshot threshold and fell below the best-seen comparison. The original CLI accepted one NNI, stopped at 128 evaluations, and verified the same fresh objective of −2,787,683.5912901093 as the archived reference. Candidate-only bilinear work was 2,900,402 joins in both routes. Splitting the candidates over two warmed owners adds 30,212 warm joins on this fixture. The three-owner diagnostic process peaked at 2,373,532 KiB. The replay establishes numerical agreement for the registered partitions. Runtime and memory of a two-owner implementation require a separate comparison. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

In job 134467324, an experimental two-owner CLI alternated eight-proposal packets and consumed every score in the original candidate order. All 127 ordered scores, decisions and the independently verified final state matched the separate oracle. The queue peaked at seven of its 16 slots. The two-owner route performed 2,930,618 physical bilinear joins including warmups, compared with 2,930,614 in the serial oracle. The candidate alone took 112.80 seconds GNU wall and peaked at 2,369,452 KiB on two pinned cores. Three separately registered timing pairs exhausted preview admission before scoring. The candidate's elapsed time and peak RSS are absolute measurements. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

In a later diagnostic, job 134468211 ran both routes consecutively on the same two physical cores after ranking the allocation by idle activity. The 127 scores and the final independently verified inference matched. The FIFO and serial arms took 117.61 and 209.89 seconds of GNU wall under competing activity of 5.43% and 50.37%. The actual activity gap exceeded the registered timing limits. The FIFO's maximum RSS was 2,370,828 KiB versus 2,223,600 KiB for serial, a 6.62% increase against a 5% allowance. The FIFO had already reached 2,357,004 KiB at the first NNI checkpoint and 2,369,292 KiB by search end. The final verifier added 1,536 KiB to the high-water mark in each arm. The additional owner accounted for 75,230,605 bytes during scoring. The early high-water increase makes reducing memory during the scan the relevant target. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

Job 134469038 lowered only the clone's allowance from 64 MiB and 4,096 entries to 24 MiB and 1,536 entries. Both instrumented FIFO arms matched all 127 ordered proposal scores, thresholds, final inference and physical join counts. GNU peak RSS fell from 2,368,976 to 2,324,224 KiB (43.70 MiB). The original owner retained its full allowance. The decrease was already present during clone warming and persisted through final verification. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

The separate uninstrumented job 134469614 compared stock serial with the 24 MiB clone on the same two pinned physical cores. Scores, decisions, search trace and verified result matched at the 128-evaluation stop. GNU peak RSS rose from 2,224,712 to 2,325,848 KiB (4.55%), within the 5% gate. GNU wall was 203.74 seconds in serial and 147.14 seconds with the FIFO. Competing activity was 35.56% and 12.04%, exceeding the registered 10% ceiling and three-percentage-point maximum gap. The timing is unqualified, the reversed pair was omitted, and this parallel path remains experimental. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

The canonical inside cache can use one key for subtrees whose child order differs. A local structural census of the signed Sim A input found 434 such clade keys in the incumbent, 453 across the incumbent and first 127 NNI candidates, and 3,297 across the incumbent and one full 19,996-proposal scan. The census records possible shared keys without simulating cache lifetimes. The exact 127-proposal comparison therefore verifies that prefix under its observed cache histories. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

Job 134470832 repeated the 24 MiB FIFO comparison on HC010 physical cores 11 and 15 with the latest tracked scoring code. The 127 ordered scores, decisions and fresh verified output again matched. GNU peak RSS was 2,223,176 KiB serial and 2,325,844 KiB with the FIFO (+4.62%). The FIFO-first run observed 204.87 and 153.77 seconds in serial and FIFO, respectively. Actual competing activity was 15.38% and 8.64% after four initial quiet previews. The serial activity and the 6.75-point gap exceeded the registered limits. The timing remains unqualified and the reverse was omitted. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

### Complete 10,000-tip NNI replays on December 11

Two AArch64 Shirokane studies scored every one of the 19,996 ordered
NNI placements of the signed Simulation X1 input trees. Each owner
warmed its own inside cache on the starting tree and then scored
its contiguous share of the cursor at fixed rates and eta 0.35.
The allocation was eight pinned physical cores. Both input families
have 1,000 species. X1 B has 1,536 nucleotide columns and X1 A has
768 amino-acid columns. Within each dataset, all recorded ordered
binary64 score arrays matched bit for bit at 1, 4 and 8 workers.

| Job | Model | Workers | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135270950 | GTR+R4 | 1 | 898.05 | 897.67 | 202.31 |
| Same | Same | 4 | 278.43 | 997.06 | 421.56 |
| Same | Same | 8 | 144.52 | 1028.52 | 702.38 |
| 135270951 | LG+R4 | 1 | 895.56 | 895.49 | 144.13 |
| Same | Same | 4 | 264.89 | 966.65 | 361.44 |
| Same | Same | 8 | 141.98 | 1037.61 | 650.13 |

The GTR+R4 serial reference is the mean of two runs that bracketed
the parallel arms. The LG+R4 order was 8, 4 and 1. Competing activity
varied from 0.01 to 1.14 core equivalents in GTR+R4 and from 0.01 to
0.71 in LG+R4. The measured work is reconciliation candidate scoring.
The inference comparisons separately exercise ordered candidate
selection, branch scoring, the fitted output and the search deadline.

### Ordered CLI replays and wall limits

Shirokane jobs 135275620 and 135275621 exercised the installed
experimental scorer on the same X1 trees with eight pinned cores,
fixed branches and fixed DTL and FreeRate parameters. The DNA fit
used eta 0.35 and the protein fit eta 0.45. Each arm examined all
19,996 proposals and one initial tree, accepted one NNI and stopped
at the one-round limit. Tree, fitted state, ordered search trace
and final independently verified likelihoods matched exactly.

| Job | Model | Wall s | Process CPU s | Peak RSS MiB | Joint log likelihood | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135275620 | GTR+R4 | 890.55 → 197.55 | 919.96 → 1065.33 | 2592.12 → 3149.56 | −7,095,943.667929 | 126 |
| 135275621 | LG+R4 | 932.35 → 274.61 | 961.47 → 1110.04 | 5711.00 → 6010.94 | −4,387,005.822484 | 120 |

The GTR baseline ran first. Competing activity was 1.38 → 0.41
equivalent cores. The LG candidate ran first. Competing activity
was 0.74 → 0.46 in baseline-to-candidate order. The experiment archives
and member inventories passed independent digest verification.

The DNA wall tests measured how much of the ordered scan each arm
completed. At a 90-second search ceiling (135275622)
both arms spent their allowance before scoring any NNI. At 135
seconds (135276269), both arms hit the ceiling during the scan
and returned the same verified tree, likelihood and RF 126. The
ordinary cursor charged 2,824 evaluations and the independent
lanes published an ordered prefix of 2,337 evaluations. At 180 seconds
(135275973), the ordinary cursor hit the wall ceiling with 3,851
evaluations. Parallel scoring finished the full 19,997-evaluation
round and returned the same endpoint. Competing activity differed
in the 180-second case. These runs have different completed work.

The separate 650,000-evaluation GTR fit control (135275978)
kept branch and parameter fitting enabled. It reached the
evaluation cap before NNI scoring. Both arms returned RF 128
and the same verified fitted endpoint. Its wall measurement
does not include work from the experimental NNI scorer.

An independent macOS comparison used the same registered inputs
and fixed model, root and branch settings. The candidate build
enabled the scorer without an environment option. Both arms ran
three ordered NNI rounds and returned the same 59,989 evaluations,
tree with branch lengths, scores, parameter diagnostics and search
trace. RF to simulation truth matched within each pair.

| Model | Wall s | Process CPU s | Peak RSS GiB | Joint log likelihood | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 279.90 → 76.78 | 289.02 → 397.81 | 3.24 → 3.81 | −7,095,116.321997 | 122 |
| LG+R4 | 313.49 → 100.25 | 323.15 → 432.60 | 6.05 → 6.51 | −4,386,403.133247 | 116 |

These are round-limited comparisons on a shared Apple arm64
host with eight requested threads. The GTR control ran first and
the LG candidate ran first. The independent reconciliation
verification stayed enabled.

Two native installed fixed-work replays before wall admission used
the same 19,997 evaluations and preserved the scientific results.
GTR+R4 took 1604.86 → 344.48 seconds, with 3.36 → 3.42 equivalent
competing cores (135276363). LG+R4 took 938.16 → 242.77 seconds,
with 1.56 → 0.34 equivalent competing cores (135276364). GNU
peak RSS rose 557.43 and 299.88 MiB, respectively. CPU rose
924.86 → 1072.92 seconds and 966.24 → 1140.40 seconds.

Keeping the first partition in the existing reconciliation owner
improved charged work in the 16-second Mac GTR+R4 control. The
same LG+R4 control returned a lower likelihood at fewer evaluations.
At three full rounds, moving that partition to the main owner
also increased elapsed time in both models and peak RSS in each
pair. The adopted scheduler measures the first 32 serial placements
when a wall budget is active. It starts parallel scoring only when
the measured rate leaves enough time for the assigned work, with
an allowance for warming and uneven partitions. In both 16-second
controls the adopted scheduler stayed serial. It reproduced the
baseline tree, objective and RF at the shared search wall ceiling.

The installed scheduler also repeated all three Mac rounds.
GTR+R4 took 278.83 → 80.74 seconds, with process CPU
288.16 → 398.53 seconds and peak RSS 3.24 → 3.86 GiB.
LG+R4 took 305.97 → 105.96 seconds, with process CPU
315.26 → 436.54 seconds and peak RSS 5.65 → 6.38 GiB.
Each pair reproduced its 59,989 evaluations, scientific
output, RF and ordered trace. The integrated Mac build passed
111 CTests and the native AArch64 build 135277059 passed 78.

The installed scheduler was then replayed on Shirokane. GTR+R4
took 883.96 → 207.39 seconds with peak RSS 2592.19 → 3148.94
MiB (135277060). LG+R4 took 941.93 → 256.29 seconds with peak
RSS 5711.06 → 6007.75 MiB (135277061). Each pair matched
19,997 evaluations, likelihoods, branch-labelled trees, ordered
traces and RF. Competing activity was 0.88 → 0.13 and
1.90 → 1.18 equivalent cores, respectively.

At 135 search seconds on Shirokane (135277062), the scheduler
kept the ordinary serial scan. The two runs charged 2,790
and 2,784 evaluations and matched the final tree, likelihood
and RF 126. Both peaked at 2592.25 MiB.

Separate Shirokane ABBA comparisons at eight cores removed the
per-worker warmup and still matched all 19,996 binary64 scores
(135276079–80). Mean LG kernel wall was 134.32 → 135.08 seconds.
GTR wall was 390.27 → 400.65 seconds with about five competing
cores in both variants. Process CPU increased in both replays.

### Certified single-operand recipient projections

The AArch64 scorer can certify one recipient projection with the
same error bounds used for the existing paired computation. When
the rounded result cannot be certified, the usual binary128
aggregation computes the entire projection. This covers a common
case where the other operand's projection is already cached.

The two 10,000-tip Shirokane comparisons used eight pinned cores,
fixed rates and branches, and a 1,200-evaluation ceiling. The
ordered traces, likelihoods, rooted trees with lengths, diagnostics
and RF matched. The fit archives and all members passed independent
digest verification.

| Job | Model | Recipient aggregation seconds | Whole wall s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135276839 | GTR+R4 | 22.54 → 12.12 | 108.47 → 102.65 | 142.62 → 136.32 | 2431.06 → 2432.50 | 126 |
| 135276840 | LG+R4 | 26.28 → 13.28 | 126.36 → 111.56 | 158.50 → 142.50 | 5285.38 → 5285.69 | 120 |

Measured competing activity was 0.36 → 0.83 and 0.94 → 1.31
core equivalents, respectively. The timing phases report the
exclusive time accumulated in the scorer. The separate GTR+R4
audit 135276841 compared every certified single projection
against the original binary128 result during a 120-evaluation
replay. Its final fitted state, trace and RF also matched.

The installed AArch64 build passed 78 CTests (135277452).
Its GTR+R4 replay (135277453) made 44,190 single-projection
checks and certified 43,962. At the same 1,200 evaluations and
exact scientific endpoint, recipient aggregation took
22.39 → 12.01 seconds and whole wall fell from 106.08 to
96.76 seconds. Process CPU fell from 134.93 to 125.27 seconds.
Peak RSS increased from 2433.12 to 2433.62 MiB. Competing
activity was 1.84 → 1.92 equivalent cores. The integrated Mac
build passed 111 CTests and verified all 560 standing results.

The installed LG+R4 replay (135277455) certified 53,751 of
53,865 projections. At the same 1,200 evaluations and exact
scientific endpoint, recipient aggregation took 26.20 → 13.27
seconds and whole wall fell from 122.52 to 108.50 seconds.
Process CPU fell from 157.01 to 143.41 seconds. Peak RSS
was 5284.06 → 5283.12 MiB and competing activity averaged
0.77 → 1.16 equivalent cores.

### Single-operand projections with ordered parallel NNI scoring

Shirokane job 135277984 compared the installed NNI scorer
before and after enabling single-operand certificates. The
X1 B GTR+R4 run used eight pinned cores, fixed branches and
model parameters, and fixed η 0.35. Both arms completed
three rounds and 59,989 evaluations. They returned identical
trees with branch lengths, likelihoods, trace and RF 122.

| Metric | Paired certificates | Paired and single certificates |
| --- | ---: | ---: |
| Whole wall s | 525.42 | 424.61 |
| Process CPU s | 3112.62 | 2475.18 |
| GNU peak RSS MiB | 3149.00 | 3148.94 |
| Accumulated recipient aggregation s | 1186.78 | 526.40 |
| Other busy core equivalents | 0.57 | 0.59 |

The candidate certified 2,790,662 of 2,806,127 single
projections. The number of paired projections and tree solves
matched. Independent audit verified every archived output and
the fitted state. Native suite 135277986 verified all 560
one-worker standing runs and 336 fitted diagnostic and trace
pairs. Fresh aioi timings were recorded at 20:08:54–20:18:09
JST on December 11 on pca10. The 224 GeneRax records
reuse exact timings from 19:57:28–20:08:28 on the same allocation.

### Positive NNI scoring with fitted branches and models

The worker dispatch permits ordered parallel NNI scoring after
branch and model fitting when root eta profiling is inactive.
The comparisons held positive η fixed while fitting branches and
model parameters. Native job 135276855
used eight pinned AArch64 cores on X1 B GTR+R4 and η 0.35.
It retained the same fitted tree, ordered trace, joint log
likelihood (−6,666,431.127415624) and RF 126 at 1,599,999
evaluations. Whole wall was 1758.20 → 1240.59 seconds and
process CPU was 2697.24 → 2810.52 seconds. Peak RSS rose
from 2946.50 to 3487.31 MiB. Other activity was 2.23 → 2.33
equivalent cores. The run used the precursor without the wall
admission check.

The macOS comparison used the scheduler with wall admission.
At 1,649,999 evaluations and a 1,200-second wall allowance,
whole wall was 327.03 → 254.01 seconds, process CPU was
626.47 → 653.10 seconds and peak RSS was 3.69 → 4.49 GiB.
Both GTR+R4 arms returned joint log likelihood
−6,666,429.719609, RF 126 and identical fitted trees,
parameters, diagnostics and traces. The candidate recorded eight
reconciliation workers. The native and Mac comparisons used
distinct evaluation limits and separate binaries.

The installed Shirokane GTR+R4 pair (135278612) reproduced
the fitted model, tree, scores, diagnostics and trace at
1,599,999 evaluations. Both kept RF 126. The candidate ran on
the same eight pinned cores before the baseline. Wall was
1226.41 → 748.43 seconds and process CPU was 2544.05 →
2689.36 seconds. Peak RSS was 2942.88 → 3486.75 MiB, and
other activity was 1.00 → 0.59 equivalent cores.

The macOS LG+R4 control ran the candidate first on X1 A with
positive η 0.45. Both arms stopped after their first round and
1,573,005 evaluations. They matched the fitted tree, model,
diagnostics, ordered trace and joint log likelihood
−4,225,917.6161254635, with RF 120 to simulation truth. Whole
elapsed was 749.09 → 675.58 seconds and process CPU was
1845.91 → 1882.75 seconds. Peak RSS was 5.95 → 6.63 GiB.

The installed Shirokane LG+R4 pair (135278614) ran on the same
eight pinned pca31 cores and stopped after one round. Both arms
matched at 1,570,960 evaluations with RF 120 and joint log
likelihood −4,225,915.588047387. The complete tree, model,
parameter diagnostics and ordered trace also matched. Whole wall
fell from 2226.95 to 1803.18 seconds. Process CPU was 7841.22 →
7980.65 seconds and peak RSS was 6009.81 → 6294.44 MiB. Other
activity fell from 0.59 to 0.17 equivalent cores in the later
candidate run. This benchmark ended at its round ceiling.

### Retaining more clades within AArch64 NNI workers

Each eligible Linux AArch64 worker can retain clades of height
three with a private limit of 128 MiB and 8,192 entries. The
scope covers 1,023–2,047 species-tree nodes with the default
memory policy. Only the independent positive-η NNI workers
use the larger allowance. The ordinary receiving evaluator
still verifies close placements in cursor order.

Both Shirokane pairs scored all 19,996 placements after the
initial tree. The candidate ran first for GTR+R4 and second
for LG+R4. At the same 19,997 evaluations, likelihoods, fitted
trees, ordered traces and independently computed RF matched.

| Job and model | Whole wall s | Process CPU s | Peak RSS MiB | Reconciliation joins | RF |
| --- | ---: | ---: | ---: | ---: | ---: |
| 135278849 GTR+R4 | 298.73 → 286.72 | 868.52 → 781.08 | 3148.94 → 3491.31 | 2733688 → 2382186 | 126 |
| 135278850 LG+R4 | 209.10 → 195.66 | 897.69 → 802.17 | 6007.94 → 6347.38 | 2738525 → 2362225 | 120 |

Competing activity was 3.33 → 3.47 and 0.02 → 0.05
equivalent cores. Earlier independent tests with the larger
cache on both the receiver and workers gave 175.72 → 155.65
seconds for GTR+R4 (135278645) and 217.83 → 192.23 seconds for
LG+R4 (135278646), with exact scientific outputs. The
deeper cache at 64 MiB exhibited a long stall in the earlier
protein benchmark. The installed build passed 78 AArch64
CTests and 111 macOS CTests. The Mac executable independently
verified all 560 standing fits.

### Sixteen positive-eta NNI workers for large AArch64 DNA fits

Eligible GNU 13 AArch64 Release DNA runs can use 16 private
reconciliation scorers when requested. The existing positive-eta
admission checks apply, with at least 8,192 gene copies and
1,023 species-tree nodes for this width. The ordered receiver
retains ordinary likelihood verification for close placements.

All three Shirokane comparisons used 16 pinned physical cores and
scored 19,996 NNI placements from the same starting tree with
GTR+R4, fixed root, fixed model and eta 0.35. All returned RF 126,
identical scores, branch-labelled trees and ordered traces at 19,997
evaluations. Both arms in the installed comparison returned joint
log likelihood −7,095,943.667928963. The benchmark used one round.

| Job | Build | Whole wall s | Process CPU s | GNU peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135281150 | Prototype | 151.55 → 119.72 | 782.49 → 924.43 | 3492.25 → 4553.88 | 0.92 → 1.42 |
| 135281409 | Installed | 167.92 → 134.21 | 804.45 → 949.68 | 3492.31 → 4553.75 | 5.37 → 4.16 |

An earlier candidate-first prototype (135280135) also matched the
19,997-evaluation endpoint at 171.31 → 137.22 seconds. Its competing
activity was 3.22 → 1.46 core equivalents. The installed pair ran
baseline first on pca32. Its independent archive and member digests
were verified. The wider search reduced elapsed time with roughly
one additional GiB of peak RAM and higher process CPU time.

The installed AArch64 build passed 78 CTests (135281407). The integrated
macOS build passed 111 CTests and verified the unchanged executable's
560 cached execution keys and 336 exact fitted states and traces.
[Standing five-method comparison](../five_method_comparison.md)

The installed pair 135281410 also included initial GTR+R4 model
fitting, branch optimization and one NNI round at fixed root and eta
0.35. Both 16-core runs on pca16 returned the same 1,599,999
evaluations, branch-labelled tree, model, diagnostics and trace, with
RF 126 and joint log likelihood −6,666,431.127415624. Whole wall was
594.53 → 561.42 seconds, CPU 2617.92 → 2741.63 seconds and GNU peak
RSS 3833.00 → 4889.50 MiB. Competing activity was 1.37 → 1.08
equivalent cores in the candidate-first comparison. The search
reached its evaluation ceiling.

### Bounds on compact species-count storage

Native job 134468666 sampled 94 live-cache states in the registered 40-evaluation Simulation A prefix. At the largest observed sample, 3,327 handles referred to 3,308 distinct count rows with 12.62 MiB of payload. A bound covering the cache and its transient owners put complete removal at 13.01 MiB and byte-wide packing at 9.76 MiB before metadata. The largest species multiplicity was 16. All sampled base and outer-rotation counts matched their corresponding mixed parent; the inner rotations had their own counts. Scores, scientific output and same-source work remained exact in the observer. The measured savings bound fell below the 16 MiB screen, so the count changes are held. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)

### Reusing an evicted RHS buffer

The Simulation A fixed-eta census in job 134470643 found a recyclable, last-owner buffer for 810,906 of 815,719 raw misses. Job 134471064 tested moving one such buffer into the next raw miss while preserving cache admission, eviction and fill order. On one pinned physical core the actual 40-score reconciliation phase took 50.6377 → 48.6536 seconds stock-first and 50.4985 → 50.0296 seconds candidate-first. Both quiet orders matched every score and work counter and passed fresh DenseLU verification. The reverse-order savings of 0.575 µs per miss fell below the 1.29 µs screen for both directions. Peak RSS rose by 28 and 32 KiB. The optimizer follow-up was omitted and the allocation path remains unchanged. [Machine-readable evidence](dtlx-cross-parent-means-20261205.json.gz)
