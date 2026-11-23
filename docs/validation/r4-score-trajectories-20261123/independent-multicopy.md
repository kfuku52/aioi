# An early SPR on a second 10,000-tip multicopy family

On a new simulated family with 1,000 species and 10,000 gene tips, one early joint-scored subtree prune-and-regraft (SPR) brought the starting unrooted RF distance from 120 to 66 under GTR+R4 and to 68 under LG+R4. Both changes occurred within 15 search CPU seconds, in both execution orders. The other five methods retained the starting topology through that limit. At 120 seconds the ordinary GTR search caught up to RF 66 and finished with a higher joint score. Under LG the early move still improved both RF and the joint score relative to the same warm-start procedure without either intervention.

## Search outcomes

The second simulation generated a new species tree, its multicopy gene tree, the displaced starting topology, and DNA and amino-acid alignments. The four seeds came from fixed role labels before running inference. Regeneration reproduced all ten registered input hashes. Each method used one worker, the supplied gene tree, constant undated DTL, all-edge root search and the default unrestricted joint SPR distance. The Linux AArch64 GNU build ran with two container vCPUs and a 6,500 MiB memory limit with no additional swap. [Frozen suite and seed derivation](../../../benchmarks/cpu_budget_r4/asymmetric_confirmation_suite.json)

The 899a80c8 and Q columns show absolute joint log objectives. The other score columns show the difference from Q in the same group. Q is the sister-pair GTR initialization on the 7970c0b3 experimental code line. LG keeps its published exchangeabilities. The current comparison binary is 1c027103. The 32-pattern screen ranks FreeRate proposals and checks its selection on the complete alignment. The delayed arm screens after one branch pass. The early-move arm screens before the branch pass and then tests an SPR using the full joint score.

| Model | Search CPU ceiling (s) | Run order | 899a80c8 | Q | Current Δ | Early screen Δ | Delayed screen Δ | Early screen + SPR Δ | RF Q / early / early + SPR | First early SPR (CPU s) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GTR+R4 | 15 | First | -3,014,854.64 | -2,884,462.90 | -128,630.28 | +36,977.29 | +4.25 | +34,986.79 | 120 / 120 / 66 | 11.59 |
| LG+R4 | 15 | First | -1,350,381.66 | -1,350,248.02 | +89.39 | +18,188.89 | +51.84 | +18,517.89 | 120 / 120 / 68 | 13.90 |
| LG+R4 | 120 | First | SIGKILL | -1,325,701.28 | +467.33 | +4,223.05 | +510.95 | +4,567.85 | 120 / 120 / 68 | 13.63 |
| GTR+R4 | 120 | First | -2,849,807.87 | -2,821,328.66 | -15,546.92 | -793.92 | +0.35 | -766.36 | 66 / 66 / 66 | 11.91 |
| LG+R4 | 15 | Reverse | -1,350,390.45 | -1,350,317.20 | +110.64 | +18,805.09 | +130.92 | +18,548.70 | 120 / 120 / 68 | 14.22 |
| GTR+R4 | 15 | Reverse | -3,015,322.40 | -2,884,407.42 | -129,376.72 | +36,800.50 | -81.18 | +35,133.82 | 120 / 120 / 66 | 11.29 |

In each short GTR repeat, the early move corrected 150,732,300,632 quartets relative to the starting tree and lost zero. In the LG repeats it corrected the same number and lost 19,992. The denominator is 416,416,712,497,500 resolved four-tip sets. The short joint gains included an improvement of 8.13 log units in the reconciliation component. Most of the score gain came from the sequence component.

At 120 seconds, the early GTR move reached RF 66 at 11.91 seconds. Q accepted its first SPR at 71.55 seconds and reached the same RF. Its final joint objective was 766.36 log units higher. The early LG move reached RF 68 at 13.63 seconds. Q stayed at RF 120. The early arm gained 4,567.85 log units against Q and 344.80 against the early screen alone. Both terminal model and topology matter when choosing a default. The move-only arm on these same inputs is a separate follow-up experiment.

## What the saved search time cost

CPU, wall and RSS pairs below are Q / early screen + SPR. The reach columns give the first recorded primary-search CPU time when the early arm matched the corresponding verified terminal objective within 10⁻⁷. Final verification and program setup are included in whole-process time. GNU process times describe the recorded runs, including shared-host load.

| Model | Ceiling (s) | Run order | Whole CPU (s) | Wall (s) | Peak RSS (GiB) | Reach Q (CPU s) | Reach 899a80c8 (CPU s) |
|---|---:|---|---:|---:|---:|---:|---:|
| GTR+R4 | 15 | First | 75.26 / 74.06 | 75.95 / 74.12 | 1.549 / 1.553 | 6.35 | 6.08 |
| LG+R4 | 15 | First | 77.65 / 76.03 | 78.41 / 76.09 | 2.083 / 2.088 | 8.73 | 8.73 |
| LG+R4 | 120 | First | 180.93 / 179.59 | 181.05 / 179.67 | 2.085 / 2.088 | 72.01 | — |
| GTR+R4 | 120 | First | 195.72 / 195.97 | 195.78 / 196.09 | 1.621 / 1.621 | — | 15.12 |
| LG+R4 | 15 | Reverse | 77.15 / 76.65 | 77.26 / 76.80 | 2.084 / 2.088 | 8.98 | 8.98 |
| GTR+R4 | 15 | Reverse | 79.21 / 73.79 | 78.96 / 73.82 | 1.549 / 1.553 | 6.27 | 6.01 |

Of 36 planned processes, 35 returned verified budget-limited results (exit 6). The 120-second historical LG process was killed by SIGKILL and its cgroup OOM-kill counter rose by one. It returned no verified likelihood or tree, so the 120-second LG comparison has no historical target. No process hit the wall timeout, and all 36 execution outcomes are represented. The archive contains commands, source and executable identities, library and input hashes, objective components, RF and quartet checks, progress timings, cgroup observations, and output inventories. [All 36 measurements](independent-multicopy.json.gz) · [First-family and empirical experiments](linux-six-arm.md)

The follow-up isolated an early topology proposal from its starting FreeRate model. Both alphabets reached RF 66 with the isolated proposal on family B. [Move-only scores, correct-start controls and empirical contrasts](early-spr-linux.md)

## Two or three early SPR moves on independent family B

This macOS comparison used the same 10,000 gene copies mapped to 1,000 species and the same simulated truth as the GNU study above. It compared historical 899a80c8 and four schedules in a single frozen experimental executable. All four schedules used the same initial rate screen and accepted an early SPR only after its full joint score improved. Each fit used one worker and the registered 15- or 120-second search CPU ceiling. All 20 runs returned verified partial fits. Four historical runs and 16 prototype runs completed, with zero failures or wall timeouts.

| Model | Search CPU limit, s | Schedule | Joint log likelihood | Gain vs 899a80c8 | RF to truth | First SPR, search CPU s | Whole CPU s |
|---|---:|---|---:|---:|---:|---:|---:|
| GTR+R4 | 15 | 899a80c8 | -3,011,095.14 | +0.00 | 120 | — | 39.31 |
| GTR+R4 | 15 | One early | -2,846,313.95 | +164,781.20 | 66 | 2.94 | 39.91 |
| GTR+R4 | 15 | Two early | -2,845,931.70 | +165,163.44 | 28 | 2.82 | 40.23 |
| GTR+R4 | 15 | Three early | -2,845,848.64 | +165,246.50 | 8 | 2.70 | 40.21 |
| GTR+R4 | 15 | Second after a branch prefix | -2,845,969.09 | +165,126.05 | 28 | 2.75 | 40.17 |
| LG+R4 | 15 | 899a80c8 | -1,348,190.92 | +0.00 | 120 | — | 42.78 |
| LG+R4 | 15 | One early | -1,329,794.65 | +18,396.27 | 68 | 5.26 | 42.96 |
| LG+R4 | 15 | Two early | -1,329,710.80 | +18,480.12 | 28 | 5.17 | 43.22 |
| LG+R4 | 15 | Three early | -1,329,695.54 | +18,495.38 | 8 | 5.28 | 43.22 |
| LG+R4 | 15 | Second after a branch prefix | -1,329,926.36 | +18,264.56 | 28 | 5.58 | 43.53 |
| GTR+R4 | 120 | 899a80c8 | -2,853,582.26 | +0.00 | 120 | — | 144.48 |
| GTR+R4 | 120 | One early | -2,818,637.30 | +34,944.96 | 66 | 2.71 | 148.08 |
| GTR+R4 | 120 | Two early | -2,818,333.78 | +35,248.48 | 28 | 2.62 | 147.74 |
| GTR+R4 | 120 | Three early | -2,820,913.22 | +32,669.04 | 8 | 2.73 | 148.10 |
| GTR+R4 | 120 | Second after a branch prefix | -2,818,333.24 | +35,249.02 | 28 | 2.76 | 148.00 |
| LG+R4 | 120 | 899a80c8 | -1,320,012.79 | +0.00 | 120 | — | 148.37 |
| LG+R4 | 120 | One early | -1,309,829.57 | +10,183.22 | 68 | 5.36 | 151.64 |
| LG+R4 | 120 | Two early | -1,309,572.52 | +10,440.26 | 28 | 5.19 | 151.32 |
| LG+R4 | 120 | Three early | -1,310,051.04 | +9,961.75 | 8 | 5.04 | 150.93 |
| LG+R4 | 120 | Second after a branch prefix | -1,309,572.52 | +10,440.26 | 28 | 5.19 | 151.11 |

At 120 search CPU seconds the third early move reduced RF from 28 to 8 with both models. Compared with two moves, the three-move GTR fit changed the joint log likelihood by -2,579.44, including -2,593.80 in the sequence term and +14.35 in reconciliation. The corresponding LG differences were -478.51, -492.87 and +14.35. At 15 seconds the third move improved both RF and the joint criterion under both models. RF is measured against known simulated truth. The joint objective also depends on the fitted branch lengths and model parameters at the stopping time. Both alphabets share this family’s three deliberately perturbed clades, so their RF results describe the same starting topology.

The GTR two- and three-move trees had 10,648,229,535 and 61,770,960 discordant quartets, respectively, out of 416,416,712,497,500. The LG two- and three-move trees had 10,602,108,276 and 15,649,701 discordant quartets, respectively, out of 416,416,712,497,500. These exact counts use the same reference and tip set for all arms. [All fitted states, exact quartet counts, scores, historical crossings, time and memory](independent-topology-work.json.gz)

## Third independently generated family at 120 CPU seconds

Family C was registered before inference. Its 10,000 gene tips map to 1,000 species, and its starting gene tree is 114 unrooted RF splits from the known truth. The two LG+R4/DTL ordinary controls used the same 256-site alignment, supplied tree, all-root search, seed and one worker. Both programs exhausted the 120-second search CPU allowance. All ten registered input hashes across DNA and protein matched an independent regeneration.

| Executable | Sequence log L | DTL log L | Joint score | RF to truth | Counted evaluations | Search CPU s | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical 899a80c8 | −1,265,224.98 | −36,359.97 | −1,301,584.96 | 114 | 539,166 | 120.86 | 149.70 | 707.50 | 4.33 |
| Adopted 831dae40 | −1,264,145.05 | −25,873.09 | −1,290,018.15 | 76 | 539,200 | 120.57 | 141.63 | 561.72 | 2.10 |

The adopted build gained 11,566.81 joint log units. Its first improving topology change, at 97.97 search CPU seconds, also reached the historical terminal score. The historical fit retained the input topology. Fixed-state native and IQ-TREE checks verified both terminal sequence scores, and the independent native DTL check passed for each. This is one execution per binary on a shared host and the first two of 24 registered fits. Each comparison includes the accumulated changes from 899a80c8 to 831dae40. [Prospective suite, input and executable fingerprints, scientific outputs and recorded time to the historical score](third-family-baselines.json.gz)

## All eight 120-second protein searches on family C

Family C was generated independently from the previous simulations, using the same model of a 10,000-tip gene family in 1,000 species. All eight pre-specified LG+R4/DTL schedules started from the same tree at unrooted RF 114 to the known generating tree, and used one worker. The early-search prototype combined an initial rate screen and early SPR groups that assigned a proposed length to the moved stem. The optional subsequent five-edge polish was disabled. Its two- and three-group variants were each run with ordinary continuation and with a short terminal rate fit. Each schedule had a 120-search-CPU-second ceiling. Verification and reporting were charged to whole-process CPU.

| Schedule | First accepted topology move, search CPU s | True unrooted RF | Final joint score | Search CPU s | Whole CPU s | Shared-host elapsed s |
|---|---:|---:|---:|---:|---:|---:|
| Historical 899a80c8 | none | 114 | −1,301,584.96 | 120.86 | 149.70 | 707.50 |
| Production 831dae40 | 97.97 | 76 | −1,290,018.15 | 120.57 | 141.63 | 561.72 |
| Default topology, ordinary continuation | 97.40 | 76 | −1,290,018.15 | 120.73 | 141.68 | 529.39 |
| Default topology, adaptive terminal fit | 95.87 | 76 | −1,290,078.55 | 115.99 | 137.30 | 537.22 |
| Two early groups, ordinary continuation | 4.75 | 42 | −1,274,297.05 | 120.08 | 149.16 | 543.86 |
| Two early groups, terminal rates | 4.63 | 42 | −1,272,612.62 | 115.36 | 145.04 | 573.37 |
| Three early groups, ordinary continuation | 4.54 | 16 | −1,274,106.16 | 120.56 | 149.33 | 554.92 |
| Three early groups, terminal rates | 4.49 | 16 | −1,272,418.87 | 116.03 | 147.09 | 688.07 |

The three-group schedule with terminal rates gained 17,599.28 joint units relative to production and reduced unrooted RF from 76 to 16. It first matched production's final score in a recorded checkpoint at 41.08 search CPU seconds. Whole-process CPU increased from 141.63 to 147.09 seconds. The two-group schedule with terminal rates crossed that threshold at 38.46 seconds. At fixed early-search policy, five terminal rate evaluations improved the final score by 1,684.43 units after two groups and 1,687.29 after three, at the same respective RF. The adaptive terminal fit with default topology lost 60.40 units against its ordinary continuation.

All eight fits stopped at budget with final joint verification, and independent native and IQ-TREE checks on the returned sequence states. The search suite contains 24 runs. This completed panel covers its eight 120-second protein conditions, with single executions on one independently generated family. The archive includes first target crossings, stop reasons, actual resource use and all model parameters. [Full protein panel and cross-scorer receipts](third-family-protein-search.json.gz)

## Crossing fitted branch vectors and rate mixtures on family C

The four pre-specified LG+R4 schedules each supplied their 10,000-tip tree with fitted lengths and their four-category mixture. All 16 combinations were scored independently by aioi and IQ-TREE with every parameter fixed. The rows give the tree and branch lengths, and columns give the FreeRate mixture. Higher sequence log likelihood is better.

| Tree and branch lengths | Production mixture | Default adaptive | Two early groups + rates | Three early groups + rates |
|---|---:|---:|---:|---:|
| Production | −1,264,145.05 | −1,264,205.45 | −1,251,588.96 | −1,251,579.94 |
| Default adaptive | −1,264,145.05 | −1,264,205.45 | −1,251,588.96 | −1,251,579.94 |
| Two early groups + rates | −1,265,783.37 | −1,266,228.87 | −1,246,739.43 | −1,246,734.59 |
| Three early groups + rates | −1,265,593.57 | −1,266,040.43 | −1,246,550.38 | −1,246,545.57 |

Installing the three-group mixture on the production tree and lengths gained 12,565.12 sequence units. The same mixture change on the three-group tree gained 19,048.00. Changing the tree and lengths together lost 1,448.52 units under the production mixture and gained 5,034.37 under the three-group mixture. Averaging over the two orders of replacement assigns 15,806.56 units to the mixture and 1,792.93 to the tree with its branch lengths. Their interaction is 6,482.88 units. The fitted DTL component changed by −0.20 between these endpoints. RF to the simulation truth still fell from 76 to 16. The score decomposition is conditional on these fitted states and combines topology and branch length in the tree block. The registered DNA panel was pending at this snapshot. [All 16 crossed states, input and model identities, RF, resources and scorer receipts](third-family-protein-blocks.json.gz)

## Preparing multiple starting trees on the same 10,000-tip alignments

Four starting trees displaced 0, 1, 6 and 12 clades on family C, yielding unrooted RF distances of 0, 44, 226 and 408 to truth. All eight DNA and protein input sets matched across methods on all 40 registered file hashes. The reusable generator checked the existing alignments, shared immutable files and parsed the true tree once. It released each cyclic tree after computing its RF distance. The reference regenerated all four inputs with AliSim. The final generator reduced mean setup CPU from 9.95 to 6.23 seconds (37.4%) and elapsed time from 42.72 to 25.10 seconds. Mean peak RSS went from 159.7 to 150.5 MiB. Both methods ran twice in reversed order on the same shared Apple arm64 host. These timings start with the existing family alignment available for reuse and exclude inference. Corrupted input, duplicate starts, concurrent output creation and moving the generated panel were checked. [Commands, per-run timings, source and hash inventories](asymmetric-input-reuse.json.gz)

## Comparing the two protein topologies at matched branch lengths

The production and early three-SPR trees on family C share 19,953 of 19,997 unrooted edges. Each has 44 internal splits absent from the other, for a pairwise RF distance of 88. We gave every shared split the same length on both trees and set each unmatched edge to 0.1. At either fitted mixture, the early topology had the higher sequence likelihood under both choices of shared lengths. The numbers below are early minus production log likelihood.

| Common branch-length assignment | Production LG+R4 mixture | Early LG+R4 mixture |
|---|---:|---:|
| Production lengths on shared edges | +326.08 | +283.03 |
| Early-fit lengths on shared edges | +908.74 | +882.01 |
| All 19,997 edges fixed to 0.1 | +1,030.94 | +1,068.53 |

Keeping each topology's independently fitted lengths instead gave −1,448.52 at the production mixture and +5,034.37 at the early mixture. Thus the sign reversal in the first column depended on those fitted lengths. The topology contrasts in the table are conditional on the stated assignments. Every serialized tree was checked for the complete split set and all branch lengths, and all 20 fixed-state protein scores agreed between aioi and IQ-TREE within 0.000050 log units. The corresponding 20 GTR+R4 states are the other half of the registered experiment. [Branch vectors, unchanged-edge checks, both models and engine receipts](family-c-shared-edges.json.gz)

## Exact quartet accuracy on family C and counting time

At the 120-search-CPU-second limit, production's family-C protein tree disagreed with the generating tree on 7,039,369,785,965 of 416,416,712,497,500 quartets (1.69046%). Three early SPR groups and the terminal FreeRate update reduced that count to 743,094,133 (0.00017845%). The early tree corrected 7,039,369,765,973 resolutions and lost 743,074,141 that production had recovered. It retained the wrong resolution on another 19,992 quartets. The eight-arm inference results above give the CPU, joint scores and true RF (76 versus 16). The quartet counts measure one independent simulated protein family.

The benchmark now compares distance differences for pairs of representatives and counts fourth-tip resolutions together using exact integer weights. On the six- versus twelve-displacement family-C starts, 217 shared-subtree representatives stand for 89,857,530 representative quartets. The old script took 45.31 CPU seconds in the first completed reference run. The new script used 7.22 and 6.51 seconds, about 6.6-fold faster on average, and produced exactly the same JSON. Elapsed time was 258.53 seconds versus a 37.48-second mean on shared Apple arm64. Peak RSS was 86.5 versus 89.0 MiB. The larger timing panel still had outstanding reference repetitions at this snapshot.

When fewer independent groups remained, file parsing and subtree identification accounted for more of the cost. Across two matched runs per arm, family C with 65 groups used 1.73 versus 1.71 CPU seconds, the original C start with 75 groups used 2.22 versus 1.82, and family B with 56 groups used 1.57 versus 1.45. All 20 timed runs on five inputs agreed on every count. An independent implementation reproduced the original five conditions, including the three fitted 10,000-tip comparisons. Separate direct four-point enumeration matched 48 small-tree cases on both Python 3.9 and 3.12. [Input hashes, counts, complete-process timings and independent checks](quartet-rank-counts.json.gz)

With the reversed-order reference repetition complete, the six-versus-twelve comparison averaged 43.09 CPU seconds for the scalar counter and 6.87 seconds for the shipped counter (6.28-fold). Mean elapsed time was 220.19 versus 37.48 seconds. For the original versus six and original versus twelve starts, CPU was 14.14 versus 3.50 and 66.12 versus 9.25 seconds, respectively (one run per version per pair). All eight registered reference/prototype runs and four shipped-script runs finished. The independent implementation reproduced all reported integer counts across the eight small and large input triplets in this panel. [Complete hard-start timing and independent comparison](quartet-hard-complete.json.gz)

### Fitting the 44 topology-specific lengths

After three passes of length optimization on the 44 internal edges unique to each tree, the early protein topology continued to win all four comparisons. With production lengths on the 19,953 shared edges its gain was 325.28 log units under the production mixture and 279.89 under the early mixture. With early-fit lengths on shared edges the gains were 918.77 and 890.68. The four pre-optimization contrasts were 326.08, 283.03, 908.74 and 882.01, respectively.

Both trees started at length 0.1 on their unique edges. Each trial used the exact edge likelihood, and each accepted coordinate was checked with a full-tree likelihood evaluation. Three passes through the 44 edges took 0.59–0.66 fitting CPU seconds per state, excluding alignment preparation and external checks. All 24 intermediate trees from the eight forward-order fits passed native and IQ-TREE rescoring, and all their shared lengths and all splits were checked. The full protocol also includes reverse order and DNA. [Per-pass updates, trial counts, CPU, input/output inventories and score replays](family-c-discordant-lengths.json.gz)

Reversing the order of the 44 optimized edges in each protein tree reproduced all four final early-topology advantages within 0.00011 log units. The eight reverse-order fits contributed another 24 independently verified pass endpoints. Across both visit orders, 48/48 pass endpoints passed the two fixed-state scorers. [Reverse-order results and numerical contrasts](family-c-reverse-discordant-lengths.json.gz)

## GTR exchangeabilities, frequencies and FreeRate on family C

At 120 search CPU seconds the three-early-SPR schedule with a terminal rate step reached RF 16 on the known 10,000-tip DNA tree. The schedule with ordinary topology order and an adaptive terminal model update reached RF 76 and a **501.39-unit higher joint score**. See the fixed-state comparisons below. Each branch vector stayed attached to its fitted tree. The GTR block contains all stationary frequencies and exchangeabilities. Each FreeRate mixture contains all four rates and weights.

| Tree and lengths | GTR block | FreeRate mixture | Joint log likelihood |
|---|---|---|---:|
| Adaptive | Adaptive | Adaptive | −2,913,029.17 |
| Adaptive | Early | Adaptive | −2,914,050.50 |
| Adaptive | Adaptive | Early | −2,976,720.90 |
| Adaptive | Early | Early | −2,975,525.69 |
| Early | Early | Early | −2,913,530.56 |
| Early | Adaptive | Early | −2,912,243.22 |
| Early | Early | Adaptive | −2,960,909.57 |
| Early | Adaptive | Adaptive | −2,958,467.32 |

On the early tree, retaining its lengths and FreeRate mixture and replacing only its GTR block gained **1,287.34 sequence units**, putting the resulting joint score 785.95 above the adaptive search endpoint. Replacing only its FreeRate mixture lost 47,379.01 units. The original DTL scores differed by 0.20 units. These eight cells show a large dependence between fitted lengths and mixture in this family. The favorable crossed GTR block required a separately completed fit. The two original inference endpoints and all eight crossed sequence scores passed native and IQ-TREE checks. The wider three-arm panel has 27 registered cells. [Original CLI and inputs, fixed-state scores, parameter blocks, conditional effects and engine receipts](family-c-dna-blocks-first-pair.json.gz)

## Exact quartet accuracy of the DNA search schedules

On the third 10,000-tip simulation, the two-step schedule at 120 search CPU seconds recovered RF 42 and misresolved 4,842,888,702,833 quartets (1.162991%). Three early SPR moves and a terminal rate adjustment reached RF 16 and misresolved 729,937,678 (0.00017529%). The production and adaptive/default-topology schedules returned the same unrooted splits, RF 76 and 7,039,369,785,965 erroneous quartets (1.690463%). The denominator was 416,416,712,497,500 in all cases. Every count in all six pairwise comparisons was independently reproduced.

The corresponding production and three-move joint scores were −2,912,099.04 and −2,913,530.56, respectively. On this alignment the closer tree therefore finished 1,431.52 joint units lower at the common CPU limit. [All pairwise counts, score components, RF, generating-tree and inference hashes](family-c-dna-exact-quartets.json.gz)

Crossing in the 831 production endpoint completed the full set of 27 fixed DNA states. Retaining the early tree's branches and FreeRate mixture and replacing only its GTR block with production's gained 1,734.15 sequence units, giving joint −2,911,796.41, or 302.63 units above the actual production endpoint. Production and the adaptive/default arm gave the same fixed-tree score at each matched combination of GTR and mixture. The largest discrepancy between aioi and IQ-TREE over all 27 cells was 0.000050 sequence units. This crossed state uses two completed searches. The recipient-only fitting experiment below measures how much one tree can recover by estimating its own GTR block. [All 27 fixed states and input records](family-c-dna-blocks-all.json.gz) · [Ten-state recipient-only fit](gtr-start-default.md#estimating-the-gtr-update-in-13-likelihood-evaluations)

Swapping whole fitted DNA models across the four schedules completed a separate 16-cell comparison (32/32 across both alphabets). Using the three-move model on the two-move branch tree gained 22.83 sequence units over its own fitted model. Using the two-move model on the three-move tree lost 22.69 units. For the comparison between production and three moves, switching to the early tree and lengths lost 50,432.58 sequence units at the production model and gained 61,995.33 at the early model. This dependence motivated crossing the GTR and FreeRate blocks separately above. [All sixteen fixed DNA cells, RF, source parameters and independent scores](third-family-dna-blocks.json.gz)

## All eight 120-second DNA searches on family C

All eight 10,000-tip GTR+R4/DTL searches on the same alignment and starting tree returned verified endpoints. With one worker, current production exceeded the historical 899a80c8 endpoint by 82,143.86 joint units. Three early SPR groups with the terminal rate update exceeded it by 80,712.35. Both passed the historical target at the initial substitution update (1.75 and 2.04 search CPU seconds, respectively). The first accepted topology move came much later in production. Each score in the table was checked by a native final reconciliation and by separate native and IQ-TREE fixed-state sequence evaluations.

| Schedule | Sequence log L | DTL log L | Joint log L | RF to truth | First topology, CPU s | Search CPU s | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical 899a80c8 | −2,957,882.93 | −36,359.97 | −2,994,242.90 | 114 | None | 120.20 | 145.65 | 820.17 | 2.68 |
| Production 831dae40 | −2,886,225.94 | −25,873.09 | −2,912,099.04 | 76 | 52.05 | 120.09 | 139.89 | 663.48 | 1.57 |
| Default topology order, no reserve | −2,887,407.70 | −25,873.09 | −2,913,280.79 | 76 | 56.16 | 120.05 | 138.95 | 706.01 | 1.51 |
| Default order, adaptive terminal update | −2,887,156.07 | −25,873.09 | −2,913,029.17 | 76 | 51.85 | 107.05 | 126.90 | 625.03 | 1.55 |
| Two early groups, no reserve | −2,890,202.90 | −25,873.19 | −2,916,076.09 | 42 | 2.42 | 120.02 | 146.56 | 653.93 | 1.58 |
| Two early groups, terminal rates | −2,887,988.63 | −25,873.19 | −2,913,861.82 | 42 | 2.37 | 110.91 | 137.71 | 632.40 | 1.60 |
| Three early groups, no reserve | −2,889,889.18 | −25,873.29 | −2,915,762.47 | 16 | 2.54 | 120.12 | 147.68 | 710.92 | 1.52 |
| Three early groups, terminal rates | −2,887,657.26 | −25,873.29 | −2,913,530.56 | 16 | 2.71 | 111.03 | 138.33 | 667.02 | 1.55 |

The three reserved runs stopped with `reserved-model-budget`. The other five reached `max-cpu-seconds`. The measured 111.03 seconds on the three-move rate schedule left about nine search CPU seconds for a potential extra model update. Verification and reporting account for additional process CPU outside the search budget. Wall time includes shared-host contention. [All eight process receipts, target crossings, stop reasons, counts and exact input hashes](third-family-dna-search.json.gz)

The two DNA trees shared 19,953 edges and differed by 44 unrooted splits per tree. Setting those 44 lengths to 0.1 in both trees and assigning the same lengths to all shared splits preserved an early-topology sequence advantage across both full GTR+R4 models. With production's shared lengths the differences were +548.54 (production model) and +417.12 (early model). With the early tree's shared lengths they were +1,580.34 and +1,408.51, respectively. All 20 matched-length DNA cells passed independent scoring, completing the 40-cell DNA and protein study. [Branch assignments, split sets and fixed-sequence receipts](family-c-dna-shared-edges.json.gz)

We then fitted lengths on the 44 splits unique to each topology, leaving the shared lengths fixed. After three coordinate passes the early DNA tree still scored higher under all four assignments. At production shared lengths it gained 546.64 and 411.16 sequence units for the production and early models respectively. At early shared lengths it gained 1,606.32 and 1,445.24. Reversing the order of edge updates changed these four contrasts by at most 0.00021. All 48 DNA pass endpoints from 16 optimizations passed native and IQ-TREE scoring, completing 96 checked endpoints across DNA and protein. [Branch movements, both traversal orders and independent DNA scores](family-c-dna-local-edges.json.gz)

## Early SPRs on easier and more displaced starting trees

On simulated family C with 10,000 gene tips in 1,000 species, allowing another early SPR group while the previous one improved the full joint objective recovered more of the known splits on the two most displaced starts tested so far. All three experimental schedules shared the initial model grid, candidate scoring, moved-stem fit and final five-evaluation rate update. The three-group and twelve-group schedules stopped at the first unsuccessful group. A third schedule checked whether another group after the third was likely to fit in one eighth of the search budget. Historical 899a80c8 and 831dae40 used their respective default searches. Each run had one worker.

| Starting displacements | Model | Search CPU limit (s) | RF 899a80c8 | RF 831dae40 | RF for three / up to twelve / paced | Joint gain, up to twelve vs three | Whole CPU (s), three / up to twelve / paced |
|---|---|---:|---:|---:|---:|---:|---:|
| C12 | GTR+R4 | 30 | 408 | 408 | 316 / 30 / 316 | +3,034.61 | 54.1 / 53.9 / 53.2 |
| C0 | GTR+R4 | 30 | 0 | 0 | 0 / 0 / 0 | +110.30 | 52.0 / 51.8 / 51.3 |
| C6 | LG+R4 | 30 | 226 | 226 | 118 / 10 / 118 | +411.82 | 60.2 / 58.0 / 58.6 |
| C0 | LG+R4 | 30 | 0 | 0 | 0 / 0 / 0 | +158.38 | 57.6 / 56.9 / 58.2 |
| C3 | LG+R4 | 120 | 114 | 76 | 16 / 16 / 16 | +0.00 | 144.2 / 143.2 / 144.9 |

RF is the unrooted Robinson–Foulds distance to the generating tree. On the correct starting topology both models retained every split. At 120 search CPU seconds on the three-displacement protein start, the paced schedule gained 10,473.98 joint units over the three-group method at the same RF of 16. This was one time-limited run per arm on a shared Apple arm64 host. CPU limits allow different amounts of branch and model work, and setup and final verification add to whole-process time.

At the snapshot, five of thirteen five-arm comparisons had completed. Of 65 enrolled endpoints, 30 had verified native reconciliation and separate native and IQ-TREE fixed-state sequence scores. One more had a process receipt awaiting checks and 34 had no completed receipt. Two historical timings were reused with matching commands and inventories. The study binary passed 107 CTests and the 560-run common five-method suite. Its early groups ran on the experimental optimizer. The production integration and empirical comparisons were still in progress. [All conditions, target crossing times, score components, execution records and inputs](early-spr-challenges.json.gz)

## Reusing nearest-tip distances as the topology changes

For a given set of tips cut from the tree, the nearest alignment tip outside the cut depends only on those tips' sequences, observation masks and site weights. The early SPR prototype can therefore reuse the previously computed nearest tip and distance when the same set of tip labels occurs again. It recalculates the current attachment edges, clade height, stem length and validity on the current tree. Each search keeps up to 128 entries during its early phase.

A proposal-generator benchmark applied deterministic legal moves over eight successive rounds per input. The old implementation, a fresh uncached build, and the cached build generated identical ordered proposals, stem lengths and chosen moves on all ten inputs. The cut selection was exercised on changing trees. The benchmark did not evaluate likelihoods or select a move by its likelihood. Multiple positions in the execution order repeated the cached arm on C12, C6, K and TL.

| Input | Alignment model | Proposals | Applied moves | Cache hits / queries | Generator CPU before → after (s) | Whole process CPU before → after (s) |
|---|---|---:|---:|---:|---:|---:|
| C12 | GTR+R4 | 106 | 8 | 65/80 | 0.687 → 0.207 | 0.92 → 0.48 |
| K | GTR+R4 | 106 | 8 | 66/80 | 0.508 → 0.138 | 0.68 → 0.32 |
| C0 | GTR+R4 | 56 | 5 | 70/80 | 0.684 → 0.113 | 0.90 → 0.32 |
| 4471 | GTR+R4 | 111 | 8 | 67/80 | 1.519 → 0.224 | 1.89 → 0.56 |
| B | GTR+R4 | 71 | 8 | 67/80 | 0.686 → 0.138 | 0.90 → 0.36 |
| C6 | LG+R4 | 93 | 8 | 66/80 | 0.228 → 0.065 | 0.36 → 0.19 |
| TL | LG+R4 | 111 | 8 | 67/80 | 0.157 → 0.061 | 0.25 → 0.15 |
| C0 | LG+R4 | 75 | 8 | 70/80 | 0.294 → 0.061 | 0.44 → 0.20 |
| 4471 | LG+R4 | 110 | 8 | 66/80 | 0.543 → 0.163 | 0.73 → 0.41 |
| B | LG+R4 | 90 | 8 | 68/80 | 0.230 → 0.060 | 0.34 → 0.17 |

Across the five DNA inputs, generating the proposals took 4.08 → 0.82 CPU seconds (4.98-fold). Across five protein inputs it took 1.45 → 0.41 seconds (3.53-fold). Whole-process times including input and limb preparation fell by 2.61-fold and 1.88-fold, respectively. The cached column averages the repetitions available for that input. All 34 processes returned and the ten complete comparisons covered both simulated and empirical alignments. Normal search at a shared CPU or evaluation limit has a separate protocol because likelihood pruning, reconciliation and branch optimization add costs. [Complete proposal traces, input identities and resource records](nearest-cut-cache.json.gz)

## Early SPR accuracy across both models and an empirical alignment

Four paired stress tests now cover both models on simulated family C at a 30-second search CPU ceiling. Each alignment has 10,000 tips in 1,000 species. Each column compares at most three early groups with up to twelve, breaking on the first group without an improving move. Both arms tested the full joint objective before accepting a move. RF counts differing unrooted splits against the simulated truth.

| Displaced clades at start | Model | Initial RF | Final RF, up to 3 → up to 12 | Change in final joint score | Accepted early moves, up to 3 → up to 12 |
|---:|---|---:|---:|---:|---:|
| 6 | GTR+R4 | 226 | 118 → 10 | +155.16 | 3 → 6 |
| 6 | LG+R4 | 226 | 118 → 10 | +411.82 | 3 → 6 |
| 12 | GTR+R4 | 408 | 316 → 30 | +3,034.61 | 3 → 12 |
| 12 | LG+R4 | 408 | 320 → 34 | +1,298.89 | 3 → 12 |

With a single displaced clade, each experimental GTR schedule accepted one early move and recovered the exact simulated splits (RF 44 → 0). Their final joint scores spanned 1,474.42 units. The CPU ceiling also controls how far branch and model fitting proceed. Both models kept RF zero when started on the correct topology.

On empirical Kew locus 4757, all three experimental schedules accepted three early moves and returned RF 16 to the submitted tree at 120 search CPU seconds. The final sequence log likelihoods were −754,606.18 for up to three groups, −754,614.52 for up to twelve and −754,618.24 for the time-paced policy. The production reference `831dae40` returned −753,786.17 with RF zero. Its branch and model schedule also differs. The three-versus-twelve contrast within the experimental schedule was −8.34. The empirical tree's true splits are unknown.

This snapshot contains 49 independently checked runs of 65 registered (two reused with exact inventories), with nine of thirteen five-arm groups complete. Sixteen enrolled slots were pending. The native final reconciliation check and native and IQ-TREE fixed-model sequence replays apply to the simulated endpoints. The empirical fits used sequence only. Each input and schedule has one run on a shared host. Search CPU, whole-process CPU, wall time and peak RSS are recorded separately. [Per-run inventories, target crossings, budgets, scores and pending slots](early-spr-challenges-extended.json.gz)
