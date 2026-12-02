# Can a rooted NNI improve the five-hour 10,000-tip trees?

One rooted NNI improved the saved GTR+R4 DNA tree by **0.312652123 joint log-likelihood units** with its branch lengths and sequence/DTL parameters held fixed. It recovered a true split, reducing unrooted Robinson–Foulds (RF) distance from 98 to 96. The LG+R4 protein tree had no fixed-branch NNI gain above 10⁻⁷. After normal ML inference reoptimized the branches and sequence model, one topology move improved each alphabet. These are simulated data from family A, with 10,000 gene copies across 1,000 species, 768 DNA sites and 256 protein sites. [Original five-hour searches](large-freerate-workers-20261202.md)

## All 19,996 moves at fixed branches and parameters

The two original five-hour executables and their two repeats returned the same tree, model and scores within each alphabet. The scans start from those saved values with uniform origin, observed-family ascertainment, complete species detection and D/T/L propensities 0.4/0.001/0.2. Each executable reconstructs the starting sequence and DTL score, builds the same sequence NNI table and visits both rooted swaps at every eligible edge in native order. One scorer evaluates the DTL for each swap. The prototype propagates shared DTL likelihood contributions across the tree with eight requested workers. [Model parameters, source and executable digests, all checks](five-hour-terminal-nni-20261203.json.gz)

| Model | Saved joint | Best independent joint gain | Sequence gain | DTL gain | NNI above 10⁻⁷ | Max joint difference between scorers | Different rank positions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | -2,741,916.104006 | 0.312652123 | 0.3126427 | 9.42324186e-06 | 1 | 4.66e-10 | 0 / 19,996 |
| LG+R4 | -1,311,238.117960 | 5.3551048e-09 | 1.16415322e-09 | 4.16184776e-09 | 0 | 2.33e-10 | 0 / 19,996 |

The sequence score was bit-identical at all 39,992 positions. Both scorers selected exactly the same top 20, top 100 and full ranking in each alphabet, with stream position breaking exact ties. The DNA winner was zero-based candidate 17,357 at child 17,347, swap 1. Its rebuilt tree was rescored by a fresh full sequence calculation and an independent uncached dense DTL solver using positive sibling-subtree sums. Its independent joint score differed from the enumerated result by 4.66×10⁻¹⁰. The analogous protein gain of 5.36×10⁻⁹ falls within the scoring tolerance, with 76 candidates within 10⁻⁷ of the best. Six additional predetermined positions per arm were independently recalculated on a complete tree.

| Model | Ordinary → transposed timed wall s | Process CPU s | DTL work after sequence table, wall s | Process peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 66.19 → 8.53 | 17.80 → 3.36 | 59.45 → 1.80 | 3,110 → 3,712 |
| LG+R4 | 69.10 → 14.38 | 20.66 → 6.60 | 50.35 → 1.05 | 5,696 → 6,284 |

The timer covers input, model reconstruction, starting-objective checks, sequence and DTL preparation, ordered evaluation and checkpoint writes. The six fresh spot checks follow the timer. Peak process RSS includes those checks. Each method ran once per alphabet on a shared Apple M2 Max. The single complete-neighborhood measurements gave 7.76× and 4.81× lower elapsed times for DNA and protein. At 2,560 candidates the DTL portion alone was already faster in elapsed time on both models. Its accumulated CPU cost fell below ordinary scoring after 2,816 DNA and 3,072 protein candidates in these runs. Shorter native searches can also use a different sequence-scoring path.

## Normal inference restarted from the saved parameters

The stock executables use the same five-hour adaptive SPR, all-root, screened sequence-seed and candidate batching settings. Each scored process repeats normal branch and model optimization and scans all 19,997 roots. The registered cutoff allows exactly 19,996 NNI comparisons in that first round. Both processes then verify the resulting tree with an independent dense DTL evaluation and exit at the evaluation limit. A separate pilot determines the evaluation count at first-round entry on each machine and alphabet. Eight requested workers on the shared Mac and eight physically bound cluster cores represent separate conditions.

| Machine and model | Evaluations | Joint before NNI | Final joint | Unrooted RF to truth | Ordinary → transposed wall s | CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac GTR+R4 | 626,108 | -2,741,893.476607 | -2,741,893.473031 | 98 → 96 | 276.93 → 137.94 | 195.43 → 191.47 | 2,373 → 2,504 |
| Mac LG+R4 | 400,745 | -1,311,236.038888 | -1,311,234.625991 | 194 → 192 | 585.42 → 437.99 | 482.66 → 480.92 | 4,246 → 3,252 |
| Shirokane GTR+R4 | stopped before either arm started | — | — | — | — | — | — |
| Shirokane LG+R4 | stopped before either arm started | — | — | — | — | — | — |

For both matched Mac pairs the fitted parameters, final score components, tree with branch lengths, full search trace and work counters were identical. The initialization and branch fitting alone raised the DNA objective by 22.6274 and the protein objective by 2.0791. The subsequent NNI gains on those updated branches were 0.0035761 and 1.412897. In each alphabet, the best fixed-parameter swap and the move accepted after refitting changed different splits (unrooted RF 4 between those two neighbor trees). The full runs include one attempted topology after budget saturation, while the profiling counters confirm exactly 19,996 NNI moves and 19,997 root positions per process. The progress profiles count zero generated SPR moves in DNA and one in protein. Both pairs reached the cap after the full NNI and accepted a single NNI. The final dense DTL log-likelihood differences were at most 2.26×10⁻¹⁰.

The two-second progress checkpoints bound the Mac DNA NNI phase at 38.13–40.96 s for ordinary scoring and 4.01–6.96 s for the prototype. Protein ranges were 88.35–92.19 s and 20.07–22.55 s. The shared Mac also showed materially different elapsed times in identical initialization code. The respective whole-run CPU savings were 2.0% and 0.36%. The comparisons stop after this neighborhood and provide no global convergence estimate.

The prototype selects binary rooted trees with 4,096–10,000 tips, at least 511 species-tree nodes, four DNA or protein FreeRate categories under ML, zero η, full unblocked site patterns, default inside-cache limits and at least one eighth of the NNI neighborhood remaining. It requires the native undated tree-elimination solver, available row workspace, inactive MAD rooting and no process memory cap. Nonfinite candidate scores fall back to ordinary calculation, and near-incumbent contenders use the ordinary objective recheck. The 384 MiB eligibility estimate bounds the prospective row workspace. Total process RSS includes additional buffers, worker storage and the sequence calculation.

## Execution and reproducibility

Shirokane job 134096052 registered two alphabet tasks with a concurrency limit of one, binding eight physical cores for both sides of each pair. The weekly quota stop at 06:36:48 JST on 3 December occurred with both tasks queued. Neither calibration nor any timed arm had started. Coverage was 0/2 pairs, so this experiment has no dedicated eight-core restart timing. The machine-readable record preserves the queue snapshot and the stop time.

## Replaying the original five-hour scoring software

The original `fused` software was reconstructed from the exact source archive that built the five-hour Linux executable. All three scoring paths below were freshly timed on the same shared 12-core Apple M2 Max with 64 GiB of RAM. Ordinary and historical candidate DTL evaluation used the calling thread, and the transposed evaluator requested eight lanes. Each cell represents one 19,996-move scan at a fixed checkpoint. The timer includes model/input reconstruction and the sequence table. The six independent audits per cell ran after it.

| Saved model | Original → cache-improved ordinary → transposed wall s | Process CPU s | Original vs ordinary bit-identical positions | Different joint rank positions, original vs transposed |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 3,355.54 → 66.19 → 8.53 | 985.08 → 17.80 → 3.36 | 19,996/19,996 for sequence, DTL and joint | 0/19,996 |
| LG+R4 | 3,103.31 → 69.10 → 14.38 | 1,011.24 → 20.66 → 6.60 | 19,996/19,996 for sequence, DTL and joint | 0/19,996 |

Shirokane job 134004510 provided the checkpoints. Its two DNA allocations were on node-09ae2 and node-e1ac5, and its protein allocations were on node-b85d3 and node-0e153. Each ran both original executables on the same eight physically bound cores. Both original versions and repeats returned byte-identical trees and the same fitted coefficients within each alphabet. The archive preserves the exact checkpoint SHA-256 digests, machine assignments, memory and process CPU receipts. The full-neighborhood timings measure rooted NNI at these two saved trees. They do not establish a speed ratio for new five-hour searches, alternative SPR radii or convergence.

The ordinary source matches all 190 build, implementation, header and test files at Git commit `cff809b7f1cc`. The supplied eight-file patch reconstructs all 192 files of the exact transposed source. The archive contains both input alignments, species tree, mapping, simulation truth, original fitted endpoint trees and parameters, every score from all four main scans, their fresh checks, independently reconstructed winning trees, both Mac CLI pairs, source patches and replay instructions. From the extracted archive, `python3 verify.py` checks the file manifest, exact ordering, scores, independent winners and CLI endpoints. [Data, measured scoring sources and replay instructions](five-hour-terminal-nni-20261203.tar.gz)
