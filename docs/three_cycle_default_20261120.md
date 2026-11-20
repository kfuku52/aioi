# Three-cycle root support in aioi 0.1.39-dev

The default root report for constant-rate DNA, constant undated DTLX and mixed roots evaluates three stationary circulation cycles on the topology, branch lengths and rates returned by inference. Read the highest `weight` in `root_support.roots` to identify the best-supported root. Each entry contains its own `gene_tree_newick`. The `returned_root` flag identifies the primary tree, which eligible searches select with the single-cycle terminal NNI. Under automatic root evidence, representative histories follow the primary tree and event draws use reconciliation root weights. Use `--root-cycles 1` for the 0.1.38 report. Explicit `--root-evidence joint` also uses the selected cycle mixture for event draws.

![Top-ranked root accuracy and three-cycle scoring and full-search wall time](validation/three-cycle-default-20261120/comparison.png)

The simulation comparison used the same 540 independent families of 1,000 nucleotide sites as the earlier study. Each version searched from the same NJ starting tree with the same mapping, species tree, alignment and search budget. The paired reproduction checks the released code on the cohort that motivated adoption. The earlier six-method study contains the separate experiment in which every terminal NNI candidate used three cycles. [Original research comparison](replacement_cycles_20261120.md) · [Reproduction design](../benchmarks/three_cycle_default_20261120/design.md)

## Root and event estimates

| Root metric | Previous default | New default |
|---|---:|---:|
| Highest-support root correct, all 540 | 404/540 (74.8%) | 431/540 (79.8%) |
| Highest-support root correct, two alternate cycles | 160/216 (74.1%) | 187/216 (86.6%) |
| Primary tree root correct, all 540 | 404/540 | 404/540 |
| Directed transfer F1, default mixed-root calls | 0.4190 | 0.4190 |

The top-ranked root changed from incorrect to correct in 45 families and from correct to incorrect in 18. The paired gain was 5.0 percentage points overall (95% stratified bootstrap interval +2.6 to +7.6) and 12.5 points in the two alternate-cycle conditions (+6.5 to +18.5). All 540 returned trees, fitted states, search scores, evaluation counts, representative histories, event votes and calls reproduced the earlier default. Directed transfer TP/FP/FN were 132/143/223 in both versions. The released report agreed with the prototype on all 16,712 edge scores, with maximum absolute errors of 3.64e−12 in log likelihood and 3.85e−13 in normalized weight. Both searches and the prototype fixed-tree evaluation completed for every family (partial 0, failed 0, timeout 0, missing 0). [Paired accuracy audit](validation/three-cycle-default-20261120/audit.json)

Panel endpoints score the highest-weight root split against the simulated root, dividing credit across tied edges. Under a reversible generator or a shift in GC content between the two sides of the root, the number of correct roots was the same with either report. The two alternate-cycle conditions have a directional signal constructed by relabeling bases in the simulation. Independent empirical evidence for an improvement in natural sequences remains open. [Family-level comparisons](validation/three-cycle-default-20261120/families.jsonl.gz)

## Computation and verification

The native scorer constructs the directional rate matrices in the original base coordinates and shares the tree traversal across cycles and amplitudes. Per-edge projections of ambiguous or unambiguous tip states are reused across site patterns. The primary root's single-cycle verification value comes from the same calculation. The five amplitude weights per cycle give the reversible component a total prior of 1/5. [Rate matrices and root weighting](model.md#nonreversible-dna-evidence-for-the-root)

| Median cost | Comparator | Optimized default | Median within-family change |
|---|---:|---:|---:|
| Three-cycle scorer, same output, prototype vs optimized | 5.96 ms | 4.56 ms | −23.7% |
| Full-process wall, 0.1.38 vs 0.1.39 | 1.756 s | 1.675 s | −2.9% |
| Full-process CPU | 1.680 s | 1.622 s | −2.9% |
| Peak RSS | 14.34 MiB | 14.27 MiB | −0.3% |

The 24-family timing compares equivalent three-cycle scores on identical fitted trees, with one warm-up and seven timed repetitions per implementation. The 540-family full-process comparison alternates version order within each family. Times were measured on an Apple M2 Max in a single CPU thread per process, with up to six family pairs in progress and some overlap with the delivery checks. Timing boxes use a linear scale and 1.5 IQR whiskers. The statistics include every observation. [Panel summary](validation/three-cycle-default-20261120/panel.json) · [Warmed kernel times](validation/three-cycle-default-20261120/kernel.json) · [Test and benchmark receipts](validation/three-cycle-default-20261120/checks.json)

To reproduce the panel, run `benchmarks/three_cycle_default_20261120/replay.py OLD_AIOI NEW_AIOI PROTOTYPE_AIOI` with the recorded executables. Run `kernel.py OLD_RELEASE_BUILD NEW_RELEASE_BUILD PROTOTYPE_SINGLE_CYCLE_OBJECT` in the same directory as the script (or invoke it by its full path). Both read the archived inputs. Run `plot.py` to render the PNG and PDF from the family measurements.
