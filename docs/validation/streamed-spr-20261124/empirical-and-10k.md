# Search quality and cost on OG0000042 and the 10,000-tip simulation

The original OG0000042 comparison used the complete 502-copy alignment, the same starting tree and one worker for each program. The input was selected from 27,899 Triphyophyllum orthogroups before scoring. It spans 24 species, with 501 amino-acid columns, 1,503 corresponding coding DNA columns and 58.8% gaps in the protein alignment. Native stop rules governed the runs. The elapsed times below are historical measurements from shared-host runs of aioi `755151f0`, IQ-TREE 3.1.4 and GeneRax 2.1.3.

| Model | Program and objective | Common fixed-topology sequence lnL | Wall hours | RF to IQ-TREE |
|---|---|---:|---:|---:|
| LG+R4 | IQ-TREE sequence | -77,950.47 | 2.95 | 0 |
| LG+R4 | aioi sequence | -78,418.07 | 15.59 | 492 |
| LG+R4 | GeneRax DTL | -78,123.27 | 8.94 | 472 |
| LG+R4 | aioi DTL | pending | pending | pending |
| GTR+R4 | IQ-TREE sequence | -151,909.19 | 0.58 | 0 |
| GTR+R4 | aioi sequence | -152,152.60 | 6.70 | 380 |
| GTR+R4 | GeneRax DTL | -152,185.90 | 1.21 | 308 |
| GTR+R4 | aioi DTL | pending | pending | pending |

Six of eight searches had reached their native stopping rule at this snapshot. The two original aioi DTL searches were still running. For each completed tree, IQ-TREE refitted branches and model on the fixed topology from the returned lengths and a common branch-length start. The table takes the better profile. Sequence-only and reconciliation programs optimize different objectives. [Common sequence and reconciliation fits, native times and stopping evidence](empirical-and-10k-snapshot.json)

The unconstrained IQ-TREE sequence search remains ahead of the finite-budget grouped-NNI trials. On the primary OG, refitting the two finite-budget sequence-only topologies in IQ-TREE from their returned lengths gave -156,618.01 (ordinary) and -156,147.91 (grouped) for GTR+R4. -79,436.93 (ordinary) and -79,282.85 (grouped) for LG+R4. Each fixed-topology refit preserved all input splits. [Matched-budget empirical searches](README.md#grouping-improving-nnis-before-an-spr-scan)

## Where 10,000-tip evaluation budgets went

The simulated family has 10,000 copies from 1,000 species, 256 amino-acid sites in the protein case, a displaced starting tree and DTL with all candidate roots. Each run requested four workers. The standard branch optimizer performs two full initial sweeps before its targeted SPR probes. One trial kept both sweeps and moved the existing probes between them. The other tried a physical branch-length endpoint when the first-sweep Newton step crossed a bound. All returned states passed independent native verification.

| Model | Initial search strategy | Evaluations | Topology proposals / accepted | RF to generating tree | Objective | Elapsed s |
|---|---|---:|---:|---:|---:|---:|
| AA | ordinary | 481,325 | 9 / 1 | 66 | -1,314,962.39 | 103.92 |
| AA | probe after one sweep | 481,325 | 8 / 1 | 66 | -1,325,385.68 | 108.04 |
| AA | try Newton at a physical endpoint | 481,325 | 9 / 1 | 66 | -1,311,527.20 | 246.46 |
| DNA | ordinary | 500,000 | 0 / 0 | 106 | -2,763,737.70 | 53.34 |
| DNA | probe after one sweep | 500,000 | 13 / 1 | 66 | -2,763,262.11 | 56.74 |
| DNA | try Newton at a physical endpoint | 500,000 | 0 / 0 | 106 | -2,763,737.28 | 51.33 |

At these ceilings DNA gained an earlier topology move when the probes ran between sweeps. Protein lost model-fitting work under that schedule. The endpoint trial reached a stronger protein model at the cost of additional elapsed time. Neither prototype is enabled by default. Rooted SPR enumeration, the number of candidates actually scored and convergence are separate measurements. [Timing, scores, split distances, parallel and whole-kernel trials](empirical-and-10k-snapshot.json)

IQ-TREE 3.1.4 independently scored all six native states with each tree, its branch lengths, exchangeabilities, frequencies and four rate classes fixed. The largest absolute difference from the reported native sequence log likelihood was 0.000042. This checks scoring at the returned state. It provides no stopping criterion for topology search.

## Elapsed time at equal work and at a shared wall-clock limit

The table compares the original empirical-comparison executable with the current default on the same displaced 10,000-tip DTL simulation, with four requested workers, 500,000 GTR+R4 evaluations or 481,325 LG+R4 evaluations. Each datatype has two runs per executable in reversed order. The commands ran on a shared Apple M2 Max alongside other jobs. The elapsed measurements include final verification. Partial schedules show the actual denominator.

| Model | Original wall seconds | Current wall seconds | Completed / scheduled | Trees, fitted models, scores and work |
|---|---|---|---:|---|
| GTR+R4 | 59.23, 55.74 | 63.87, 54.94 | 4/4 | identical |
| LG+R4 | 134.89 | 117.42, 103.97 | 3/4 | identical |

Each of the following six runs was assigned the same 75 elapsed-second allowance. The search can overshoot at a cooperative check, and final verification and serialization use additional time. The returned objective includes DTL. RF counts differing unrooted splits from the generating tree.

| Model | Initial strategy | Search wall s | End-to-end s | Proposals / accepted | RF | Joint objective |
|---|---|---:|---:|---:|---:|---:|
| GTR+R4 | ordinary | 75.01 | 86.44 | 14 / 1 | 66 | -2,747,866.20 |
| GTR+R4 | probe after one sweep | 75.00 | 88.62 | 13 / 1 | 66 | -2,747,753.66 |
| GTR+R4 | try Newton at a physical endpoint | 75.04 | 86.15 | 14 / 1 | 66 | -2,744,419.73 |
| LG+R4 | ordinary | 75.00 | 85.36 | 0 / 0 | 106 | -1,325,983.12 |
| LG+R4 | probe after one sweep | 75.00 | 86.07 | 8 / 1 | 66 | -1,328,418.29 |
| LG+R4 | try Newton at a physical endpoint | 75.00 | 85.52 | 0 / 0 | 106 | -1,328,237.07 |

## Empirical fits with grouped NNI and exact rescaling

The opt-in grouped search and the ordinary search below used each condition's existing evaluation ceiling on the full OG0000042 alignment. Elapsed time is for one whole command per arm. A positive change means a higher value of the objective optimized by that command.

| Model | Objective | Ordinary s | Grouped s | Objective change |
|---|---|---:|---:|---:|
| GTR+R4 | SEQUENCE | 150.71 | 95.01 | +451.44 |
| GTR+R4 | DTL | 249.44 | 103.00 | +965.02 |
| LG+R4 | SEQUENCE | 197.44 | 163.48 | +134.93 |
| LG+R4 | DTL | 355.51 | 222.80 | +211.14 |

Exact four-category rescaling was measured separately on the same full OG. Its complete paired observations preserved the tree including branch lengths, the model, scores and counted work. The two measurement orders were scheduled independently.

| Condition | Order | Before s | After s |
|---|---:|---:|---:|
| dna-aioi-dtl | 1 | 258.23 | 182.53 |
| aa-aioi-dtl | 1 | 346.22 | 262.37 |
| dna-aioi-sequence | 1 | 104.45 | 83.52 |

3 of 8 scheduled timing pairs had finished when this snapshot was recorded. For the four-worker 10,000-tip protein search, two separate prototypes also split pruning by rate category. At 90,000 evaluations, dispatching once per node and dispatching across a path both increased mean elapsed time over their paired native controls. These prototypes were excluded from the defaults. [Registered comparisons and per-run results](empirical-and-10k-snapshot.json)
