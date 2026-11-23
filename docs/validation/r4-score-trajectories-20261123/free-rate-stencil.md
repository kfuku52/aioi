# Estimating the FreeRate gradient on fitted branch lengths

On nine fitted 10,000-tip GTR+R4 and LG+R4 states, using five full tree traversals to estimate the six FreeRate derivatives sped up the gradient calculation by a factor of 2.52–2.67 compared with separate central differences. This timing measures the FreeRate part of one gradient. GTR frequencies and exchangeabilities, the optimizer line search, branch fitting and topology search have their own cost.

The stock calculation evaluates a center and two bounded perturbations for each of three relative rates and three relative weights. Normalizing each proposed model changes all four effective rates. For each category the five-point calculation brackets the effective rates required by those twelve trials. One full pruning at each of five sets of rates supplies conditional log likelihoods per site and category. A local fourth-degree interpolant estimates those quantities at each requested rate. A weighted log sum gives the twelve trial scores. Optimizer proposals use these slopes and must pass a full exact score before being retained. A zero category invokes the original direct calculations.

Each kernel condition was measured twice per arm. Eleven conditions reused the previously measured central arm after input, binary and numerical trace verification. Four held-out states used fresh central and five-point runs in opposite orders. The six columns of the stock gradient were compared individually. Here normalized derivative error means the absolute error divided by one plus the absolute stock derivative.

| Fitted state | Central CPU s | Five-point CPU s | Speedup | Largest normalized derivative error |
|---|---:|---:|---:|---:|
| B-GTR | 1.469 | 0.570 | 2.58× | 6.1e-09 |
| Kew-GTR | 0.755 | 0.283 | 2.67× | 1.2e-10 |
| B-LG | 10.821 | 4.133 | 2.62× | 3.3e-11 |
| Kew-LG | 7.536 | 2.908 | 2.59× | 4e-08 |
| B600-GTR | 1.421 | 0.565 | 2.52× | 3.9e-08 |
| A-GTR | 1.461 | 0.563 | 2.59× | 1.4e-09 |
| A-LG | 10.850 | 4.126 | 2.63× | 2.1e-09 |
| TL17-GTR | 0.687 | 0.261 | 2.64× | 8.3e-07 |
| TL17-LG | 5.793 | 2.208 | 2.62× | 1.8e-08 |

The five-point calculation met both registered tolerances on all 15 conditions, including four held-outs, repeated rates, skewed weights and two zero-rate fallbacks. Its maximum absolute trial-score difference was 6.41 × 10⁻¹⁰ and maximum normalized derivative error was 1.97 × 10⁻⁶. All center scores were independently checked. Three traversals using a quadratic fit were faster on the original fitted states (4.25–4.41×), but exceeded the 0.001 normalized derivative tolerance on the 600-second B GTR endpoint. The error there was 0.001832, falling to 3.92 × 10⁻⁸ with five points. All 82 new kernel processes finished successfully. The 60 comparisons for the five-point method use 38 new executions and 22 verified central executions from the first study.

At a model-evaluation ceiling of two, the initial three-point optimizer spent its budget preparing the stencil and kept the starting Kew LG score. Using the remaining budget for the original exact coordinate trials restored the 2.04-unit gain. The corrected five-point executable passed all 107 CTests and 560 standing fits in stock mode. The standard comparison includes 112 successes each for GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX. The ordinary held-out timed inference comparisons continue separately. [Returned trees and models, both probe sources, all numerical differences, CPU, wall, RSS and five-method protocol](free-rate-stencil.json.gz)

## Direct differentiation of FreeRate on fitted branches

A second prototype differentiates the conditional likelihoods as they propagate up the fixed tree. For each of the four categories it propagates the child derivative through its transition matrix and adds the derivative of that matrix at the effective branch length. The root mixture then accounts for changes in the weights and in the weighted mean used to normalize the rates. One traversal produces the center and all six derivatives for a positive-rate interior state.

The first 75-process comparison identified two discrepancies among 15 states. In multicopy B LG+R4, two equal rates had different weights. Sorting the mixture put those categories in a different order from the optimizer coordinates. The corrected derivative explicitly maps the sorted categories back to those coordinates. On an empirical TL17 GTR+R4 fitted state, the original central estimate for the first rate slope was −0.029059 and a fourfold smaller step gave +4.759711. Independent five-point differences of per-pattern log likelihoods gave +5.079454 and +5.079450 at the two smaller registered steps. The direct derivative was +5.079457.

All 17 corrected states passed in 70 new processes. Fifteen positive-rate states included both models, empirical loci, tied rates, uneven weights and deliberately permuted categories. The largest absolute derivative error divided by one plus the absolute numerical reference was 0.00000329 at step factor 0.00000625 and 0.00001713 at step factor 0.0000015625. Both zero-rate controls returned exactly the original 13-evaluation bounded differences. The frozen experimental optimizer passed all 107 reference-enabled tests. These measurements establish numerical agreement on fixed trees. End-to-end scores and timings require separate optimizer runs. [Both trials, individual slopes, original failures and independent reference calculations](ordered-gradient.json.gz)

## Fixed-tree optimizer under evaluation limits

The full optimizer was run on seven 10,000-tip fitted states. At 112 counted evaluations, five states gained 11.82–453.77 sequence log units with the five-traversal gradient. The B 600-second and empirical TL17 GTR starts changed by less than 0.00001. The table shows changes against the stock 13-traversal gradient and whole-process CPU for the same runs.

| Fixed state | Δ log L, three traversals | Δ log L, five traversals | CPU s, stock / three / five |
|---|---:|---:|---:|
| B GTR | +84.39 | +11.82 | 14.89 / 14.68 / 14.56 |
| Kew GTR | +275.39 | +274.71 | 7.92 / 7.77 / 7.75 |
| B LG | +462.55 | +453.77 | 95.95 / 96.00 / 97.99 |
| Kew LG | +30.41 | +30.40 | 67.58 / 68.93 / 68.80 |
| B 600 s, GTR | +0.00 | -0.00 | 14.79 / 14.48 / 14.51 |
| TL17 GTR | +0.00 | +0.00 | 7.48 / 7.18 / 7.81 |
| TL17 LG | +39.61 | +39.60 | 51.62 / 52.77 / 53.54 |

At a ceiling of 384 evaluations on TL17 LG, all three optimizers converged to the same score within 0.000001. Stock used 372 evaluations and 167.18 process CPU seconds. The three- and five-traversal gradients used 248 and 260 evaluations, taking 114.45 and 118.86 seconds. On B GTR at a 1,800-evaluation ceiling, all three also converged within 0.000001. CPU times were 110.87, 117.52 and 94.47 seconds, respectively. All 54 processes returned independently checked scores across 18 settings, including the short-budget controls. Each timing represents one fixed-tree optimizer run per arm and ceiling on the shared host. [All settings, commands, models, resources and scientific checks](five-traversal-optimizer.json.gz)

## One FreeRate update before further branch adjustment

On fixed 10,000-tip trees with their previously fitted branch lengths, a prototype computed the six analytical FreeRate slopes and a curvature approximation from the outer products of per-pattern slopes. It tested up to four step lengths and kept the highest full-data score. Each row below used at most five evaluations per arm, including the derivative traversal. The two proposed directions were tested independently. Choosing the better direction with advance knowledge would overstate the expected gain.

| Fitted state | Δ sequence log L, stock | Δ with rates only | Δ with rates and weights | CPU s, stock / rates / both |
|---|---:|---:|---:|---:|
| Kew GTR | +0.28 | +2,336.86 | +1,218.75 | 2.22 / 1.97 / 2.05 |
| B GTR | +0.57 | +0.00 | +1,266.78 | 2.84 / 2.94 / 2.83 |
| Kew LG | +2.04 | +252.33 | +117.34 | 7.52 / 8.28 / 8.53 |
| B LG | +13.36 | +2,616.25 | +2,531.01 | 9.80 / 11.00 / 10.95 |
| B 600 s, GTR | +0.01 | +0.00 | +0.00 | 2.67 / 2.56 / 2.29 |
| A GTR | +0.31 | +0.00 | +659.46 | 2.64 / 2.56 / 2.60 |
| A LG | +10.88 | +853.96 | +585.15 | 9.63 / 10.79 / 10.65 |
| TL17 GTR | +0.00 | +0.00 | +0.00 | 1.84 / 1.80 / 1.69 |
| TL17 LG | +3.01 | +493.06 | +396.12 | 5.47 / 5.91 / 6.33 |

At two evaluations the Kew GTR rates-only step gained 2,291.75 log units, compared with 0.05 for stock. At one available evaluation the proposal deferred and stock gained 0.05. Neither proposal improved the externally refitted Kew start. Both deferred on the exact zero-rate B LG control, where stock gained 99.08. These counts and timings cover the isolated model fit. Ordinary early scheduling has its own opportunity cost in branch and tree search.

Two separately compiled prototypes ran all 39 combinations each. All 39 corrected outputs matched the prior prototype exactly in fitted scientific fields. Across the 78 fits there were 32 distinct fixed input/model states for replay. Each had an independently verified aioi and IQ-TREE replay, with a maximum difference from the model-fit score of 0.000045 in IQ-TREE. Repeat states reused only exact model, tree, input and binary hashes with complete output inventories. [Fits, numerical method, resources and independent model replays](r4-early-step.json.gz)

## CPU cost of the corrected analytical gradient

On one shared Apple silicon host, the five-traversal numerical gradient and the single-traversal analytical gradient were timed twice per state in alternating order, using the same binary and inputs. All 68 processes completed. Every center score matched the separately scored tree within 0.000001, and each analytical slope repeated the numerical-validation experiment exactly. The two zero-rate controls exercised the original 13-traversal path in both arms.

| Model | State | States | Gradient CPU speedup | Whole probe CPU speedup | Peak RSS ratio, analytical / numerical |
|---|---|---:|---:|---:|---:|
| GTR+R4 | fitted | 5 | 3.88–5.49 | 1.20–1.57 | 1.00–1.01 |
| GTR+R4 | all interior | 8 | 3.35–5.49 | 1.07–1.57 | 1.00–1.01 |
| GTR+R4 | zero | 1 | 1.00 | 0.98 | 1.00 |
| LG+R4 | fitted | 4 | 2.28–2.40 | 1.38–1.48 | 0.96–1.12 |
| LG+R4 | all interior | 7 | 2.21–2.40 | 1.37–1.49 | 0.82–1.12 |
| LG+R4 | zero | 1 | 0.99 | 1.01 | 1.00 |

Ranges span the registered states. The interior rows include the fitted rows. Whole-probe CPU includes reading the data, initialization and independently scoring the tree. Each ratio compares the two-run means within its own state. Peak RSS compares the larger measurement in each arm. These are fixed-state measurements. [Commands, input hashes, gradients, CPU, wall time and RSS from all 68 executions](ordered-gradient-speed.json.gz)

## Step length and joint FreeRate directions

An early-update prototype uses the observed per-pattern score covariance with a 5% diagonal ridge. Two ways of scaling its direction were compared. The first made the largest coordinate change equal to one before line search. The second kept the natural step and reduced it only if a coordinate exceeded one. Both used the same derivative, fixed branches and full sequence likelihood. A third schedule tested both clipped directions within the same budget. Every fitted-state row used up to five evaluations. Values are gains in sequence log likelihood.

| State | Unit, rates | Unit, rates and weights | Clipped, rates | Clipped, rates and weights | Both clipped directions |
|---|---:|---:|---:|---:|---:|
| Kew-GTR | +2,336.86 | +1,218.75 | +284.64 | +284.27 | +284.27 |
| B-GTR | +0.00 | +1,266.78 | +510.29 | +584.44 | +584.44 |
| Kew-LG | +252.33 | +117.34 | +30.32 | +32.21 | +32.21 |
| B-LG | +2,616.25 | +2,531.01 | +381.83 | +402.22 | +402.22 |
| B600-GTR | +0.00 | +0.00 | +2.23 | +4.77 | +4.77 |
| A-GTR | +0.00 | +659.46 | +442.64 | +539.10 | +539.10 |
| A-LG | +853.96 | +585.15 | +313.17 | +342.57 | +342.57 |
| TL17-GTR | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| TL17-LG | +493.06 | +396.12 | +73.81 | +74.13 | +74.13 |

On the 600-second B GTR model, the smaller joint step gained 4.77 log units where both unit-scaled directions found no improvement. On the Kew GTR and B LG models the smaller steps recovered substantially less of the available gain. The mixed clipped schedule returned the same scores as the clipped joint direction on these nine five-evaluation starts. At two evaluations on B LG, unit-scaled rates alone gained 2,615.25 and the mixed clipped schedule gained 194.30. All methods deferred at an exact zero rate except the stock optimizer, which gained 99.08. These results concern a single model update on fixed branches.

All 96 fits completed and the 39 overlapping stock or unit-direction controls repeated the earlier fitted scientific results exactly. Independent aioi and IQ-TREE replays verified every fitted state. There were 34 new external/native replay pairs and 62 verified exact-state reuses including earlier fits. The largest IQ-TREE discrepancy was 0.000049 log units. [All conditions, exact step choices, previous controls, independent scores and resources](freerate-step-length.json.gz)

## Early FreeRate updates in ordinary 120-CPU-second Kew inference

On Kew locus 4757, the ordinary sequence-only search started from the same 10,000-tip tree with GTR+R4 and one worker. Its historical 899a80c8 endpoint at this budget was -786,037.29. The table reports the verified unsplit and split-sweep fits and the two updates made after the first complete branch sweep. Times to target are the first recorded search CPU times reaching each endpoint. Wall times reflect the shared host.

| Schedule | Final sequence log L | Δ vs stock | CPU s to stock target | CPU s to 899 target | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Unsplit stock | -757,251.45 | +0.00 | 120.02 | 1.11 | 120.76 | 451.76 | 1.12 |
| Split sweeps, no update | -757,240.56 | +10.89 | 120.03 | 0.91 | 120.76 | 433.08 | 1.31 |
| Split sweeps, rates | -754,491.05 | +2,760.41 | 61.29 | 0.96 | 120.76 | 394.78 | 1.13 |
| Split sweeps, rates and weights | -755,742.75 | +1,508.70 | 62.43 | 0.97 | 120.85 | 426.83 | 1.14 |

All four fits exhausted the 120-second search CPU limit and retained the starting topology. Independent fixed-tree IQ-TREE and aioi replays of each returned model and its branch lengths agreed within 0.0001 log units. The rates-only update reached the higher endpoint while using 633,392 counted evaluations versus 693,539 in stock. The matched split-sweep control changed the terminal score by only 10.89 log units. These four fits are the first verified portion of a 24-fit external-replay panel covering four dataset/model conditions and six schedules per condition. The two before-sweep schedules and the other three conditions are outside this table. The five-method default-mode comparison on this same binary returned 112 successes per method, including all 336 freshly executed aioi fits. [Inputs, final models, trajectories, historical timing date, external replays and five-method audit](kew-early-r4-cpu.json.gz)

## Repeat of the Kew schedule comparison

On the same 10,000 sequences, one worker and a 120 search CPU-second limit, the advantage of updating FreeRate after the first branch sweep changed sign across two frozen experimental builds. Both builds used the same rates-only intervention for this comparison. The second build also contained an optional GTR proposal, disabled in both rows below. The table includes a third unsplit control from the step-length study. All five fits retained the input topology (unrooted RF 0). Within each schedule, the emitted Newick including branch lengths was byte-identical across builds.

| Frozen build | Schedule | Sequence log L | Δ vs same-build unsplit | Counted evaluations | Parameter trials | First CPU s reaching original unsplit |
|---|---|---:|---:|---:|---:|---:|
| Ordered FreeRate | Unsplit | -757,251.45 | +0.00 | 693,539 | 12 | 120.02 |
| Ordered FreeRate | After first sweep | -754,491.05 | +2,760.41 | 633,392 | 79 | 61.29 |
| GTR proposal study | Unsplit | -754,264.42 | +0.00 | 693,674 | 147 | 120.03 |
| GTR proposal study | After first sweep | -754,896.97 | -632.54 | 633,337 | 24 | 62.61 |
| Step-length study | Unsplit | -757,251.73 | +0.00 | 693,529 | 2 | unreached |

The two rates-only fits reached the original unsplit score after about 61–63 recorded search CPU seconds. Only the first surpassed its own unsplit endpoint. The unsplit branch optimizer accepted 37,842 branch updates on all three runs. Counted evaluations excluding the reported parameter trials were identical at 693,527. The final likelihood difference therefore concerns the returned continuous model on identical branches. Whole-process CPU ranged from 120.75 to 121.07 seconds across these five fits and wall time from 372.64 to 461.26 seconds on the shared host. The three executables and host conditions differed. Same-binary paired runs with matched evaluation limits and repeated CPU limits are registered separately to resolve how reproducibly the schedule improves the endpoint.

Independent fixed-tree evaluations with aioi and IQ-TREE 3.1.4 verified all 16 terminal states across the three panels, including all 6 ordered schedules, 6 GTR-study schedules and 4 step-length schedules at this locus and budget. All 16 fits stopped at the requested CPU ceiling and emitted a verified partial result. Maximum absolute discrepancy was below 0.000001 for aioi and 0.00005 for IQ-TREE. Each earlier five-method default-mode suite on the GTR-proposal and step-length executables had 112 successes per method and matched its reference in all 560 scientific outputs and counted evaluations. The 60-second common wall ceiling applied separately to each fit. [All 16 fitted states, independent replays, phase traces and five-method inventories](kew-schedule-repeat.json.gz)

## Timing an early FreeRate step across four 10,000-tip conditions

The ordinary 120-search-CPU-second runs compared the original two branch sweeps, splitting those sweeps without a parameter update, and inserting a FreeRate update before or between them. The table gives terminal log-likelihood differences from the unsplit control. Kew used one worker and sequence likelihood. Family B used four workers with all-root DTL. Within each family B condition all six reconciliation scores agreed, so the joint differences below came from the sequence component.

| Data and model | Split only | Rates before sweeps | Rates and weights before sweeps | Rates between sweeps | Rates and weights between sweeps |
|---|---:|---:|---:|---:|---:|
| Kew 4757, GTR+R4 | +10.89 | +2,218.21 | +2,605.22 | +2,760.41 | +1,508.70 |
| Kew TL17, LG+R4 | −57.76 | +485.54 | +352.82 | +480.10 | +420.79 |
| Multicopy B, GTR+R4 | −138.48 | −39,131.71 | −1,631.90 | −3,449.29 | −116.72 |
| Multicopy B, LG+R4 | 0.00 | −17,767.96 | +84.88 | +622.08 | −2,160.45 |

The rates-only step before the sweeps delayed the first accepted SPR on B from 58.4 to 61.4 search CPU seconds for DNA and from 98.7 to 100.4 for protein. Final RF to simulated truth was 66 under every B schedule. Both empirical comparisons retained the initial topology. The full 24/24 fits returned verified budget-limited results. Fresh fixed-model replays of every terminal state agreed with its native sequence score to within 0.000049 in IQ-TREE and 5 × 10⁻¹⁰ in aioi. Each cell represents one run on a shared host. The inventory distinguishes times to the paired control and to the historical one-worker 899a80c8 endpoint, and includes realized work, wall, peak RSS and stop reasons. These four six-arm blocks cover 24 of the 60 registered ordinary fits. [Timings, empirical and multicopy comparisons, model parameters and both independent score checks](early-rate-four-families.json.gz)

### Why the early rate step lost 39,132 joint units on multicopy B DNA

The six GTR+R4 schedules on B returned the same unrooted topology (pairwise RF zero against stock) and the same DTL score. Their final branch lengths and models differed. We evaluated each of the five interventions' fitted models on its own and on the stock branch vector, then performed the reciprocal comparison with the stock model. There were ten fresh cross states and six independently verified diagonal states. For the before-sweep rate step, splitting the sequence difference equally between the two orders of substitution attributed −16,485.21 units to the fitted model and −22,646.50 to the branch vector. These contributions depend on the scale of the branches.

With up to nine full likelihood evaluations to adjust a common branch multiplier independently for each tree/model combination, the fitted early model lost **39,602.97** on the stock branch vector and **39,497.56** on its own. On those same two vectors, swapping the GTR frequencies and exchangeabilities accounted for −26.14 and −26.02 units, respectively, averaged over the two orders of block substitution. Swapping the four FreeRate rates and weights accounted for **−39,576.83** and **−39,471.54**. All mixed models were independently evaluated with native aioi and IQ-TREE at the original and selected scales. This localizes the loss in this family and budget to the returned rate mixture. The observed interaction between the nucleotide and FreeRate blocks was less than four log units after scale adjustment on both trees.

The original, unmixed endpoint scores changed by only +1.19 (stock) and +3.52 (early) under common rescaling. The best common factors for the reciprocal swaps were 1.692 and 0.594. The sequence loss after common rescaling was 39,129.38. Allocating some of the same nine evaluations to separate terminal and internal branch multipliers left a loss of 39,154.38. With the rate step placed between sweeps, the loss after common rescaling was smaller at 3,383.91. The budget-limited scalar searches provide an explicit sensitivity analysis. The remaining empirical and protein comparisons are separate registered cells. [Branch vectors, topology comparisons, substituted model blocks, tested scales and independent scores](early-branch-model-crossover.json.gz)

### Model and branch contributions across all four conditions

For each of the four 10,000-tip conditions, every intervention and its stock control returned the same unrooted topology. Swapping the fitted models between their original branch vectors gave the following sequence-log-likelihood decomposition. The model and branch columns average each contribution over the two orders of substitution and sum to the observed score difference. These values use the emitted branches before any common rescaling.

| Condition | Before sweeps, model | Before sweeps, branches | Between sweeps, model | Between sweeps, branches |
|---|---:|---:|---:|---:|
| Kew 4757 GTR | +2,259.10 | −40.89 | +2,765.98 | −5.58 |
| Kew TL17 LG | +505.88 | −20.33 | +481.26 | −1.16 |
| Multicopy B GTR | −16,485.21 | −22,646.50 | −3,371.43 | −77.86 |
| Multicopy B LG | −2,234.37 | −15,533.59 | +411.52 | +210.56 |

On both empirical loci the improvements from rates-only steps came primarily from the fitted model. On B LG, the branch vector accounted for most of the early loss at the emitted model scales. The full comparison covers 20 interventions against their within-condition stock controls, including the split-sweep sham and the rates-and-weights arms. All 64 fixed states passed native and IQ-TREE checks, with 24 verified same-state reuses and 40 fresh cross evaluations in each engine. [All conditional effects, interactions, RF, command and executable hashes, and independent score inventories](early-schedule-crossovers.json.gz)

### Opposite FreeRate effects on empirical and simulated DNA

On empirical Kew 4757 GTR+R4, the four-category FreeRate mixture accounts for nearly all of the gain from updating rates before the two initial branch sweeps. The same schedule on multicopy B DNA loses about 39,500 log units through the mixture. Here each pair uses the stock branch vector first and the intervention's branch vector second. For each vector, the model-block swaps were scored after fitting a common branch multiplier independently to each model. Contributions average the two orders of substitution. They sum to the full-model difference at that vector.

| 10,000-tip DNA input | Rate update timing | GTR frequencies and exchanges | FreeRate rates and weights | Full-model difference |
|---|---|---:|---:|---:|
| Kew 4757 | Before both sweeps | +0.38 / +0.39 | +2,226.24 / +2,233.02 | +2,226.62 / +2,233.41 |
| Multicopy B | Before both sweeps | −26.14 / −26.02 | −39,576.83 / −39,471.54 | −39,602.97 / −39,497.56 |
| Kew 4757 | Between sweeps | +86.95 / +91.19 | +2,662.34 / +2,677.61 | +2,749.30 / +2,768.80 |
| Multicopy B | Between sweeps | −988.84 / −991.68 | −2,376.94 / −2,381.54 | −3,365.78 / −3,373.22 |

All 32 DNA block combinations passed independent checks in aioi and IQ-TREE at their original and selected branch scales. Sixteen full-model combinations reused exact verified states and 16 hybrid combinations were new. A separate 56-fit comparison covered four DNA and protein conditions. Given up to nine evaluations on each of 28 states, spending some trials on separate terminal and internal branch factors beat spending them all on the common multiplier in four states, all on B DNA. On the other 24 states the common-only search scored higher. The two largest deficits of the split budget were 8,264.62 and 8,140.70 units on the B DNA reciprocal branch/model swaps. This comparison measures how to spend nine trials on these returned states. [Branch factors, all evaluated likelihoods, returned models, timing, inventories and two-engine checks](scale-and-rate-blocks.json.gz)
