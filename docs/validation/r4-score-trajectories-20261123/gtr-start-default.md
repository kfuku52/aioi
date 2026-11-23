# Starting large GTR+R4 fits from sister-tip observations

With 120 search CPU seconds, initializing GTR from observed sister tips increased the joint log likelihood by 11,351 on multicopy family A and 15,178 on the independently generated family B. Both have 10,000 tips mapped to 1,000 species. The parent and candidate both recovered RF 66 on each family. On the 10,000-species Kew locus 4757 the candidate gained 28,785 sequence log units at the same limit.

The default applies once at the start of ML inference with GTR+R4, at least 1,000 sequences, estimated branch lengths, automatic memory, and either sequence likelihood alone or constant undated DTL. The search uses the existing starting values when the user supplies GTR frequencies, exchangeabilities or FreeRate parameters. Sister pairs contribute unambiguous observations and the proposal uses one exact whole-alignment likelihood evaluation. The candidate is accepted only if the objective increases. With insufficient substitutions the starting state requires no new evaluation.

## Paired ordinary searches

These 16 fresh fits compare the integrated implementation to its immediate parent, 62c1e090. Multicopy DTL used four workers and searched all root edges. Kew used one worker with a fixed root. RF is measured to simulated truth for A/B and to the supplied tree for Kew. The reach column gives the first recorded candidate search CPU time at or above the terminal parent objective. Wall and RSS include verification and diagnostics.

| Data | Model | Search CPU limit, s | Candidate minus parent | RF, parent → candidate | Reach, s | Whole CPU s, parent → candidate | Wall s, parent → candidate | Peak GiB, parent → candidate |
|---|---|---:|---:|---|---:|---|---|---|
| Multicopy B | GTR+R4 | 15 | +128,578.14 | 120 → 120 | 2.01 | 41.97 → 43.43 | 122.47 → 123.55 | 1.58 → 1.72 |
| Kew 4757 | GTR+R4 | 15 | +29,068.26 | 0 → 0 | 1.09 | 15.84 → 15.77 | 60.94 → 66.74 | 1.82 → 1.30 |
| Multicopy A | GTR+R4 | 15 | +119,712.13 | 106 → 106 | 1.91 | 43.77 → 42.83 | 94.34 → 90.11 | 2.15 → 1.97 |
| Multicopy B | GTR+R4 | 120 | +15,177.54 | 66 → 66 | 71.89 | 152.44 → 152.56 | 485.25 → 548.16 | 1.58 → 1.58 |
| Kew 4757 | GTR+R4 | 120 | +28,784.85 | 0 → 0 | 1.07 | 120.77 → 120.71 | 400.16 → 385.48 | 1.18 → 1.15 |
| Multicopy A | GTR+R4 | 120 | +11,351.20 | 66 → 66 | 72.97 | 148.40 → 149.05 | 306.95 → 411.29 | 2.46 → 1.60 |
| Multicopy A | LG+R4 | 15 | -52.10 | 106 → 106 | — | 43.91 → 43.86 | 66.06 → 69.66 | 3.03 → 3.03 |
| Multicopy B repeat | GTR+R4 | 15 | +127,017.38 | 120 → 120 | 1.66 | 40.39 → 40.47 | 57.15 → 61.74 | 2.16 → 2.16 |

The initial GTR update used 0.26–0.46 process CPU seconds beyond the initial scored checkpoint in the seven eligible runs. At 120 seconds the first SPR occurred later on both multicopy datasets, at 69.39 versus 58.86 seconds on A and 69.16 versus 66.25 on B. All paired reconciliation scores matched. The advantage came from sequence likelihood. The LG control used the same model and search code and reached different numbers of branch evaluations under its CPU limit.

The earlier implementation on family B gained only 25.72 at 120 seconds. Both implementations had the same first-move objective and work index within each arm, but different amounts of terminal parameter optimization fit in the time budget. In an earlier 300-second family A pair, the joint score improved by 34 while RF went from 66 to 68. The size of the timed gain and the final topology depend on the budget. [Earlier cohorts and cross-engine checks](gtr-start.md)

## Historical comparison to 899a80c8

All 16 short-run outputs now have matched historical targets measured on the same shared macOS host. At 120 search CPU seconds, A and B improved on 899a80c8 by 54,258 and 32,269 joint log units. RF fell from 106 to 66 on A and from 120 to 66 on B. The new runs first reached the historical terminal scores at 25.46 and 48.83 search CPU seconds. Both new multicopy fits used four workers and the historical fits used one. The two B short-order repetitions at 15 seconds gained 127,140 and 127,626 joint units and reached the same historical target at 2.01 and 1.66 seconds. Both Kew runs used one worker and the 120-second gain was 28,752 sequence log units. The 15-second LG control on family A scored 0.80 lower than the historical output. Each target records the original execution, inventory and date in the archive.

## Verification

All 16 timed runs returned independently verified partial fits at the CPU ceiling. The 16 fixed-work processes and one additional single-evaluation control returned verified partials at their evaluation ceilings. There were zero missing or failed executions and zero wall timeouts in these panels. The fixed controls include explicit GTR parameters, LG, an explicit memory limit and an exhausted initial budget. A one-evaluation stop saved creation of an unused edge profile. The archived record retains the corresponding physical counter differences and both RSS-dependent cache allowances.

The integrated Release binary passed 107 reference-enabled tests and the canonical five-method benchmark. The normal checkout Release build passed its 97 enabled tests. Its ordinary CLI returned the same tree, scores, model, diagnostics and physical counters as the benchmark binary in two additional 10,000-tip two-evaluation checks. [Five-method results](../../five_method_comparison.md) · [Executables, execution keys, inventories, scores and elapsed times](gtr-start-default.json.gz)

## Independent terminal sequence likelihoods

IQ-TREE 3.1.4 and the native checkout separately scored all eight returned states of the two 120-second multicopy GTR pairs, the 120-second Kew 4757 GTR pair and the 15-second multicopy LG control pair. Both engines used each returned tree, all branch lengths, the corresponding fixed frequencies and exchangeabilities and the four fitted FreeRate weights and rates. Each row is one fixed-state evaluation per engine. The table shows the terminal sequence score and the independently computed score minus that value.

| Data | Model | Search CPU cap, s | Source | Sequence log likelihood | Native difference | IQ-TREE difference |
|---|---|---:|---|---:|---:|---:|
| Multicopy B | GTR+R4 | 120 | Sister-pair start | -2795375.266587 | +0.000000000 | -0.000013238 |
| Multicopy B | GTR+R4 | 120 | Parent | -2810552.809962 | +0.000000000 | -0.000037744 |
| Multicopy A | GTR+R4 | 120 | Sister-pair start | -2718016.281074 | +0.000000000 | -0.000026326 |
| Multicopy A | GTR+R4 | 120 | Parent | -2729367.481139 | +0.000000001 | +0.000039303 |
| Kew 4757 | GTR+R4 | 120 | Parent | -786069.840161 | +0.000000000 | -0.000038603 |
| Kew 4757 | GTR+R4 | 120 | Sister-pair start | -757284.988338 | -0.000000000 | +0.000038159 |
| Multicopy A | LG+R4 | 15 | Parent | -1313952.020872 | +0.000000000 | -0.000027551 |
| Multicopy A | LG+R4 | 15 | Sister-pair start | -1314004.123226 | +0.000000000 | +0.000026348 |

All 16 external-process evaluations succeeded. The largest absolute deviation was 0.000039303 log units for IQ-TREE and 0.000000001 for the native replay. The two engines assess the sequence component conditionally on each returned state. End-to-end topology search and the DTL component are evaluated separately. [Eight fitted models and trees, fixed-state commands and output fingerprints](gtr-terminal-replay.json.gz)

## Independent multicopy B at 600 search CPU seconds

With one worker for all three fits, the new start recovered the same unrooted topology as its immediate parent and finished 2.62 joint log units below it. It improved on historical 899a80c8 by 12,191.70 joint units and first reached the historical terminal score at 71.26 search CPU seconds. The immediate parent reached that same target at 196.85 seconds. This 600-second cohort and the four-worker 120-second cohort have different thread settings.

| Version | Final joint log likelihood | RF to truth | First accepted topology change, search CPU s | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|
| 899a80c8 | -2,830,234.57 | 120 | — | 623.99 | 1297.21 | 5.25 |
| Immediate parent | -2,818,040.25 | 68 | 56.93 | 628.02 | 1429.85 | 2.15 |
| Sister-pair start | -2,818,042.87 | 68 | 68.43 | 629.83 | 2187.65 | 1.58 |

All three returned verified partial fits at their CPU ceiling. The immediate parent and new start had identical reconciliation and ascertainment terms. Scoring all nine tree/model combinations in aioi and IQ-TREE reproduced the sequence scores within 0.0001. On the reported branch lengths, swapping the model and averaging its effect on both trees gave +0.84 sequence log units for the new model. The branch-length contribution averaged −3.46. Optimizing a common branch multiplier on each pairing changed these contributions to −3.02 and +0.39. The terminal difference after scale optimization was −2.63. The four fast scale profiles used 6–7 full traversals per pairing and recovered the same best observed scores as the 49–50-traversal reference. This comparison covers the first of five registered longer-run cohorts. [Three returned trees, score trajectories, independent replays and scale profiles](long-b600-crossover.json.gz)

## Matching the work around the first SPR

On independent family B, each of the four 120-second terminal states was reproduced exactly by applying its recorded evaluation ceiling to the corresponding integrated executable, including its tree, fitted model, sequence and reconciliation scores. The comparison used four workers, GTR+R4 and unrestricted DTL search. All ten new fixed-ceiling fits returned verified partial results. The reported ceiling includes branch trials and full parameter evaluations, which have different CPU costs.

| Requested evaluation ceiling | Evaluations used, parent / new start | RF to truth, parent / new start | RF between fits | New minus parent joint log likelihood | Whole CPU s, parent / new start |
|---|---:|---:|---:|---:|---:|
| 528,838 | 528,838 / 528,838 | 66 / 120 | 54 | -3,624.87 | 134.72 / 79.19 |
| 528,912 | 528,912 / 528,911 | 66 / 120 | 54 | -18,849.75 | 141.00 / 78.61 |
| 561,431 | 561,431 / 561,431 | 66 / 66 | 0 | -2,187.34 | 248.29 / 131.72 |
| 561,499 | 561,498 / 561,499 | 66 / 66 | 0 | -2,112.74 | 246.63 / 138.18 |
| 432 after first SPR | 528,861 / 561,506 | 66 / 66 | 0 | +15,266.82 | 135.78 / 138.40 |

At the parent's two observed ceilings the new start had yet to reach its first SPR. The parent first accepted an SPR at 528,429 evaluations and the new start at 561,074. Even after both had reached RF 66, the parent scored higher at both shared ceilings. When each had exactly 432 evaluations after its own first SPR, the new start scored 15,266.82 units higher. It used 32,645 more total evaluations to reach that checkpoint.

The previously observed 120-second gain changed from 25.72 to 15,177.54 across two executable pairs. The parent gained 15,226.52 units between evaluations 528,838 and 528,912 on identical returned branches. The new start gained 74.70 between evaluations 561,431 and 561,499. Both pairs ended within these narrow intervals. This accounts for the change in the observed gain on this family. At the same evaluation cap, whole-process CPU also differed by almost a factor of two in some rows. Both elapsed CPU and the stopping rule matter when comparing search quality.

One returned state occurred twice. IQ-TREE 3.1.4 and the native evaluator independently scored all nine distinct fixed tree/model states in 18 successful processes. Maximum absolute differences from the terminal sequence score were 0.000044949 and 0.000000001, respectively. [Fixed and timed runs, trees, models, external scores, CPU, wall time and RSS](post-spr-work.json.gz)

## How much likelihood remained on two returned topologies?

On Kew locus 4757, IQ-TREE 3.1.4 increased the sequence log likelihood by **4,094.73** on the exact topology returned by the 120-search-CPU-second GTR+R4 run. It held all 19,997 unrooted edge lengths fixed and estimated 14 substitution and FreeRate parameters. The largest edge difference after serializing both trees was 5.50 × 10⁻¹¹. The 10,000-tip aioi endpoint retained substantial model-fitting headroom at that budget.

On multicopy family B, an IQ-TREE branch-only refit of the 600-search-CPU-second GTR+R4 endpoint gained **0.44** sequence log units over all 19,997 free branch lengths. This measures a different source of headroom on a different dataset. Both optimized topologies had RF zero to their corresponding input.

| Native endpoint | Fixed-topology refit | Native input sequence log likelihood | IQ-TREE fitted sequence log likelihood | External whole CPU s | Wall s | Peak GiB |
|---|---|---:|---:|---:|---:|---:|
| Kew 4757, 120 s | Model only | -757,284.988338 | -753,190.2563 | 161.33 | 413.92 | 0.89 |
| Family B, 600 s | Branches only | -2,792,105.122680 | -2,792,104.6867 | 35.10 | 85.39 | 1.26 |

Independent aioi and IQ-TREE fixed-state evaluations of the serialized fitted models and branches agreed within 0.000021 on both states. On Kew the replays were 0.00609 and 0.00610 log units above the external optimizer's printed endpoint. On B the corresponding deviations were 0.000021 and zero. The external timings use a single worker and a separate wall ceiling of 1,800 seconds.

The first Kew model-only command ended with exit 2 when the default FreeRate optimizer required rescaling the fixed branches. The successful run used IQ-TREE’s simultaneous one-block BFGS optimizer, which normalizes the mean rate while updating weights and rates. This interim record contains two verified fits, one rejected command and 21 further registered comparisons outstanding at the snapshot. The original design has 18 commands and the explicit optimizer follow-up has six. The end-to-end IQ-TREE and GeneRax searches have separate completion and timing records. [Fixed states, independent replays and failed command](iq-refit-first.json.gz) · [IQ-TREE rate normalization](https://github.com/iqtree/iqtree3/blob/v3.1.4/model/ratefree.cpp#L435-L480) · [Fixed-length check](https://github.com/iqtree/iqtree3/blob/v3.1.4/model/modelfactory.cpp#L1715-L1723)

## Which model coefficients account for the fixed-tree gap?

On two 10,000-tip GTR+R4 endpoints, we substituted the IQ-TREE 3.1.4 fitted frequencies, exchangeabilities, FreeRate rates and weights in all 16 combinations. The branches and topology were fixed to each aioi endpoint. Categories were paired by ascending rate, with weights normalized and rates rescaled to a weighted mean of one for each mixture. Aioi and IQ-TREE independently scored all 32 mixtures and agreed within 0.000050 log units. Each average marginal gain in the table averages over all 24 possible orders for substituting the four blocks.

| Fixed endpoint | Frequencies | Exchangeabilities | R4 rates | R4 weights | All four, Δ sequence log L |
|---|---:|---:|---:|---:|---:|
| Kew locus 4757, 120 search CPU s, sequence only | +687.11 | +530.56 | +2,827.56 | +49.51 | +4,094.74 |
| Simulated multicopy B, 600 search CPU s, DTL | −0.08 | +1.38 | +4.62 | +0.90 | +6.82 |

The Kew fit used 33,175 branch updates, evaluated zero topology candidates and finished with four weights of 0.25. Substituting the R4 rates alone gained 2,734.14. Substituting frequencies alone lost 1,262.76, exchangeabilities alone lost 1,519.77, and the two together gained 1,016.52. On B, substituting the rates alone lost 1.45 and the weights alone lost 5.42, while substituting both gained 5.02. These conditional effects make a case for testing joint model proposals early and accepting them against the full-data likelihood.

Refitting one global branch multiplier preserved the ranking of the four whole-Q / whole-R4 combinations on both endpoints. Eight evaluations reproduced their order from 41–51 evaluations with a wider search, with a worst loss of 0.879 on Kew. Only the common scale was refitted. This interim archive covers two of the six enrolled model-only refits. Each endpoint uses its own alignment, branches and budget. [Scores, timings, model mixtures, branch-scale traces and independent replays](iq-model-blocks-dna.json.gz)

## Joint frequency and exchangeability updates on fixed branches

The prototype estimated derivatives of each observed site pattern on the current tree and used their outer products with a 5% ridge to choose a trial direction. It adjusted three equilibrium-frequency log ratios, five exchangeability log ratios, or all eight. Each arm increased the full score or retained its starting model. The runs used the actual fitted GTR+R4 model, with the FreeRate categories and tree branches held fixed.

Each pair shows the stock optimizer followed by the prototype at the same evaluation ceiling. Scores are gains in sequence log likelihood from the same start. The last column gives whole-process CPU for the 21-evaluation comparison. Each timing is from one process per arm on a shared host.

| Fixed state | Frequency, 11 evaluations | Exchangeabilities, 15 | Joint, 21 | CPU s, stock / joint |
|---|---:|---:|---:|---:|
| Kew-GTR | +0.57 / +18.26 | +0.57 / +16.33 | +11.21 / +59.81 | 3.01 / 2.25 |
| B-GTR | +2.61 / +219.99 | +2.61 / +421.64 | +2.61 / +448.14 | 4.34 / 3.74 |
| TL17-GTR | +0.00 / +0.00 | +0.00 / +0.00 | +0.00 / +0.00 | 2.79 / 2.14 |
| B600-GTR | +0.09 / +0.09 | +0.09 / +0.86 | +0.57 / +0.91 | 4.47 / 3.63 |
| A-GTR | +0.51 / +77.56 | +1.26 / +303.35 | +1.26 / +350.86 | 4.65 / 3.61 |
| Kew-IQ | +0.00 / +0.00 | +0.00 / +0.00 | +0.01 / +0.01 | 2.97 / 2.89 |
| Kew-after-R4 | +0.84 / +15.11 | +0.84 / +23.28 | +0.84 / +71.42 | 3.42 / 2.21 |

The two registered numerical step sizes changed the joint gain by at most 1.34e-05 log units. All 49 successful fits were checked independently. IQ-TREE and aioi each replayed 38 distinct fitted states, with maximum absolute discrepancies of 0.000048 and 9.3e-10, respectively. The first stock driver rejected the fitted-start argument in 21 invocations. All 21 were rerun using the verified stock driver. This experiment measures a model update on fixed branches. Ordinary search also spends part of the same budget on branch lengths and topology. [Inputs, rejected invocations, corrected fits, source and all external scores](gtr-site-updates.json.gz)

## Five longer searches at 300 or 600 CPU seconds

The original GTR initialization study continued all three executables on five prespecified 10,000-tip conditions, one worker each. The two multicopy families have 1,000 species and use all-root DTL. Kew uses sequence likelihood. The two difference columns distinguish changes accumulated since 899a80c8 from the incremental contribution of the GTR starting proposal relative to its immediate parent, 62c1e090. These runs used the frozen GTR study executable. Later branch-kernel changes have separate benchmarks.

| Data and model | Search CPU ceiling s | Δ log score vs 899 | Δ vs immediate parent | RF, 899 → candidate | First recorded CPU s reaching 899 | Candidate whole CPU s | Candidate peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Multicopy A GTR | 600 | +11,545.44 | +0.44 | 106 → 68 | 65.74 | 628.3 | 1.67 |
| Multicopy B GTR | 600 | +12,191.70 | −2.62 | 120 → 68 | 71.26 | 629.8 | 1.58 |
| Kew 4757 GTR | 600 | +47.70 | +8.46 | 0 → 8 | 247.70 | 601.0 | 1.28 |
| Kew TL17 GTR | 300 | +375.95 | +8.36 | 0 → 2 | 114.88 | 300.9 | 1.08 |
| Multicopy A LG | 300 | +10,641.67 | 0.00 | 106 → 66 | 100.19 | 330.3 | 2.10 |

For the simulated families, RF measures distance to truth. For the empirical loci, it measures displacement from the supplied tree. The candidate and immediate parent had the same RF to the reference in all five conditions. In these runs the GTR starting proposal's terminal score advantage on the multicopy families was much smaller than the early 120-second advantage previously observed; those earlier comparisons used four workers. All 15 runs exhausted their common search CPU ceilings and passed final verification. None failed or timed out. Dates span November 23 in Japan, and wall times in the archive reflect the shared host.

We separately evaluated all 45 combinations of returned models and trees including their branches in both aioi and IQ-TREE. The maximum between-engine discrepancy was 0.000050 log units. Twenty additional parent/candidate combinations tested a common branch multiplier. The 6–8 evaluation search agreed within 0.000001 log units with the 41–54 evaluation reference on all 20 states. Both choices for each state were independently rescored in both engines. These are fixed-topology diagnostics of the reported endpoints. [All fits, time-to-target snapshots, crossover scores, scale profiles and output inventories](long-warm-starts.json.gz)

## Estimating the GTR update in 13 likelihood evaluations

A forward finite difference reuses the current site-pattern likelihoods when estimating the eight GTR coordinate derivatives. One center, eight perturbations and four scored proposals require 13 likelihood evaluations. The centered-difference method used 21. Both used the same regularized score outer product, a common four-point line search and the tree's own fitted lengths and FreeRate mixture. Their gains differed by at most 0.0182 log units on ten fixed states, including empirical loci, independent multicopy families, and near-stationary controls.

| Fixed state | Stock gain, 13 evaluations | Forward gain, 13 | Centered gain, 21 | Forward / centered fit CPU s |
|---|---:|---:|---:|---:|
| C, early three SPR moves | +3.83 | +653.01 | +652.99 | 1.52 / 2.46 |
| C, adaptive/default | +1.14 | +292.93 | +292.92 | 1.55 / 2.48 |
| C, production | +0.05 | +1.37 | +1.37 | 1.51 / 2.40 |
| Multicopy A | +0.51 | +350.85 | +350.86 | 1.61 / 2.52 |
| Multicopy B | +2.61 | +448.14 | +448.14 | 1.53 / 2.49 |
| B, after 600 search CPU s | +0.09 | +0.91 | +0.91 | 1.55 / 2.71 |
| Kew 4757 | +0.57 | +59.81 | +59.81 | 0.74 / 1.19 |
| Kew 4757, after a FreeRate step | +0.84 | +71.42 | +71.42 | 0.81 / 1.26 |
| Kew 4757, IQ-TREE model start | +0.003 | +0.005 | +0.005 | 0.85 / 1.32 |
| TL17 | +0.00 | +0.00 | +0.00 | 0.77 / 1.14 |

Giving each state equal weight, the sum of per-state mean fitting CPU fell from 19.98 to 12.44 seconds (37.7%). Including input, setup and independent native verification, process CPU fell from 33.36 to 25.71 seconds (22.9%). The corresponding elapsed times were 164.32 and 119.09 seconds on the shared host. Mean peak RSS across the ten states was 1.76 GiB for centered and 1.78 GiB for forward. On early C a ten-evaluation forward update with just one scored proposal gained 353.68 sequence units. All 64 recorded fits passed native and IQ-TREE scoring checks. One earlier successful probe had its stdout discarded by the timing driver and was repeated to capture the score and gradient. These costs apply to fitting the substitution block on fixed branches. [All 64 fits, measured CPU and memory, full model states and independent score receipts](forward-gtr-fits.json.gz)

## Choosing all four GTR step lengths at the same evaluation cost

On ten fixed 10,000-tip GTR+R4 states, both methods used the same starting score and eight forward perturbations to estimate the update direction. The reference priced lengths 1, 0.5, 2 and 0.25. The candidate used the four trials to expand while scores improved, up to length 8, and to refine a bracket when scores turned down. Each arm retained its best full-data likelihood including the starting point. All 24 fits consumed exactly 13 evaluations. Independent checks reproduced all 96 trial-length decisions and verified each fitted sequence likelihood in aioi and IQ-TREE.

| Fixed branches | Gain, four preset lengths | Gain, four adaptive lengths |
|---|---:|---:|
| Family C, early topology | +653.01 | +1,191.33 |
| Family C, adaptive/default topology | +292.93 | +302.93 |
| Family C, production | +1.37 | +1.42 |
| Multicopy B | +448.14 | +502.52 |
| Multicopy A | +350.85 | +371.87 |
| B, after 600 search CPU seconds | +0.909 | +0.914 |
| Empirical Kew 4757 | +59.81 | +225.82 |
| Kew 4757 after a rate step | +71.42 | +268.10 |
| Kew 4757 after external model fitting | +0.0052 | +0.0193 |
| Empirical TL17 | +0.00 | +0.00 |

Nine states gained more with adaptive lengths and one tied within 0.000001 log units. On the early C tree this reduced the 1,431.52-unit deficit to the original production endpoint to 240.19 units, using an extra fixed-tree fit; production's own extra fit gained 1.42. Across the ten equally weighted states the sum of per-state mean fitting CPU was 12.01 seconds for preset lengths and 12.32 seconds for adaptive lengths. Whole-process CPU was 24.77 and 25.13 seconds, respectively. The ordinary-search experiment charges these proposals to the original search budget. [Step lengths, gains, all timings, full output inventories and independent checks](adaptive-gtr-lines.json.gz)

## Estimating a GTR direction from a subset of sites

We estimated all eight GTR-coordinate slopes and their covariance on a stratified half or quarter of the sites. Each of four trial step lengths and the final incumbent used full-alignment likelihood. The full algorithm needed 13 full traversals. Each sampled algorithm needed nine partial and five full traversals, including a separate full center. All 48 returned fits on 11 states passed independent native and IQ-TREE checks. The old and new full implementations reproduced the gains on all ten overlapping controls within 0.00001 log units.

| Fixed GTR+R4 state | Full-site gain | Half | Quarter, seed 0 | Quarter, seed 1 |
|---|---:|---:|---:|---:|
| Independent C, three early SPR groups | 1,191.33 | 1,014.18 | 1,279.47 | 1,120.31 |
| Held-out empirical Kew 4471 | 4,230.38 | 4,305.64 | 4,372.92 | 4,246.69 |
| Kew 4757 | 225.82 | 224.53 | 200.02 | 200.29 |
| B, original 120-second endpoint | 502.52 | 489.44 | 456.74 | 472.01 |
| Kew 4757 after FreeRate fitting | 268.10 | 249.73 | 185.43 | 248.09 |

Averaging repetitions within each state and summing across all eleven, the full, half, quarter-0 and quarter-1 methods used 13.56, 14.00, 11.54 and 11.36 fit CPU seconds. Whole-process CPU was 24.86, 25.23, 23.30 and 22.59 seconds respectively. Each quarter seed surpassed the full-direction update on two states, tied on one and fell short on eight. Halving the sites increased total time in this panel. Full-data adaptive GTR remains the ordinary-search comparator. [All eleven states, traced step lengths, selected coefficients, independent scores, time and RSS](gtr-sampled-forward.json.gz)
