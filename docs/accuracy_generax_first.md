# First GeneRax accuracy comparison

Measured 2026-10-11 on Apple M2 Max/macOS arm64: 336 single-family runs across 24 independent families, 48 paired-length inputs. This is a small pilot, not general biological validation.

The product change adds bounded continuous substitution-branch coordinates, full-recompute rooted SPR, and all-edge root search. Fixed substitution/DTL/eta parameters are still required; this does not complete M1/M4. Adaptive root mode currently uses the same full scan as all mode. Candidate branch refinement is limited to the eight highest-scoring topology candidates, so stopping is heuristic.

AsymmeTree 2.3.2 independently simulates Yule species trees (8 species), continuous-time DL/DTL histories and JC69 sequences. Each regime has 12 accepted families, with 6–24 surviving genes, observable duplication, and observable HGT for DTL. Gene losses are unconstrained; the entire planted stem and complete event history are saved. HGT is nonreplacement between contemporaneous species. Detection is complete; no ILS or X1 is simulated. The 100-site alignment is the prefix of its paired 500-site alignment. The NJ initial tree uses sequences only and is rooted on a seeded random edge. Selection/rejections, seeds and all input hashes are preserved.

aioi DL/DTL and GeneRax fixed DL/DTL use d=0.1, l=0.2, t=0 for DL or 0.1 for DTL. These are undated dimensionless inference propensities, not the simulator’s continuous-time rates (D=L=0.35, T=0/0.35). aioi DTLX fixes eta=0.1. GeneRax ML modes additionally estimate D/L/T. JC has no free substitution parameter; both tools optimize substitution branch lengths.

All methods receive identical species trees, initial gene trees, alignments and gene/species mappings. One active family job/effective CPU worker is used; GeneRax spawns serial subprocess jobs with MPI disabled. Searches differ: aioi scans all SPR distances, with eight local branch refinements; GeneRax uses its standard maximum SPR radius 5. No equal-search-budget speed superiority is claimed. GeneRax’s default PARENTS transfer restriction allows descendant recipients, whereas aioi v0.3.0 excludes ancestors and descendants. The models’ recursion/label conventions and solvers also differ; raw joint LL values are never used to rank accuracy.

GeneRax 2.1.3 is pinned at 56f3ed0fb55a6e57397d2816348b70e4c31a3890 with recursive submodules recorded. Its source is unchanged. MPI is disabled. The official install script selects CMake’s Debug configuration while upstream forces -O3; this retains assertions. A preflight Release/NDEBUG build failed because SPR apply/rollback calls are inside assert expressions. Failed preflight outputs are retained separately and excluded from all results. The actual help and pinned argument-parser evidence are archived; the fixed-rate switch is verified by final rate files.

Accuracy below is normalized unrooted RF averaged per family (lower is better). Each table cell uses 12 independent families. The two alignment lengths reuse families and must not be treated as 48 independent replicates.

| True process / sites | Initial NJ | aioi DL | aioi DTL | aioi DTLX eta=.1 | GeneRax DL fixed | GeneRax DTL fixed | GeneRax DL ML | GeneRax DTL ML |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DL / 100 | 0.162 | 0.096 | 0.093 | 0.081 | 0.102 | 0.086 | 0.102 | 0.090 |
| DL / 500 | 0.055 | 0.000 | 0.010 | 0.000 | 0.013 | 0.000 | 0.013 | 0.013 |
| DTL / 100 | 0.232 | 0.177 | 0.114 | 0.120 | 0.184 | 0.145 | 0.177 | 0.151 |
| DTL / 500 | 0.097 | 0.061 | 0.069 | 0.069 | 0.087 | 0.012 | 0.057 | 0.064 |

Paired normalized-RF differences below are aioi minus GeneRax; negative favors aioi. Intervals are percentile bootstrap intervals over the 12 families, 10,000 draws, seed 20261013. They are exploratory intervals; no multiple-comparison significance claim is made.

| True process / sites | Pair | Mean difference [95% CI] | aioi wins / ties / GeneRax wins |
|---|---|---:|---:|
| DL / 100 | aioi_DL vs GeneRax_DL_fixed | -0.006 [-0.067, +0.042] | 1 / 9 / 2 |
| DL / 100 | aioi_DTL vs GeneRax_DTL_fixed | +0.007 [-0.060, +0.060] | 1 / 8 / 3 |
| DL / 100 | aioi_DTL vs GeneRax_DTL_ml | +0.003 [-0.061, +0.055] | 2 / 7 / 3 |
| DL / 100 | aioi_DTLX_eta01 vs GeneRax_DL_ml | -0.021 [-0.076, +0.014] | 2 / 9 / 1 |
| DL / 100 | aioi_DTLX_eta01 vs GeneRax_DTL_ml | -0.009 [-0.069, +0.038] | 2 / 8 / 2 |
| DL / 500 | aioi_DL vs GeneRax_DL_fixed | -0.013 [-0.038, +0.000] | 1 / 11 / 0 |
| DL / 500 | aioi_DTL vs GeneRax_DTL_fixed | +0.010 [+0.000, +0.031] | 0 / 11 / 1 |
| DL / 500 | aioi_DTL vs GeneRax_DTL_ml | -0.002 [-0.038, +0.031] | 1 / 10 / 1 |
| DL / 500 | aioi_DTLX_eta01 vs GeneRax_DL_ml | -0.013 [-0.038, +0.000] | 1 / 11 / 0 |
| DL / 500 | aioi_DTLX_eta01 vs GeneRax_DTL_ml | -0.013 [-0.038, +0.000] | 1 / 11 / 0 |
| DTL / 100 | aioi_DL vs GeneRax_DL_fixed | -0.007 [-0.028, +0.012] | 2 / 9 / 1 |
| DTL / 100 | aioi_DTL vs GeneRax_DTL_fixed | -0.031 [-0.091, +0.022] | 4 / 6 / 2 |
| DTL / 100 | aioi_DTL vs GeneRax_DTL_ml | -0.037 [-0.110, +0.035] | 3 / 8 / 1 |
| DTL / 100 | aioi_DTLX_eta01 vs GeneRax_DL_ml | -0.057 [-0.105, -0.018] | 5 / 7 / 0 |
| DTL / 100 | aioi_DTLX_eta01 vs GeneRax_DTL_ml | -0.031 [-0.098, +0.035] | 3 / 8 / 1 |
| DTL / 500 | aioi_DL vs GeneRax_DL_fixed | -0.026 [-0.054, +0.000] | 3 / 9 / 0 |
| DTL / 500 | aioi_DTL vs GeneRax_DTL_fixed | +0.057 [+0.008, +0.114] | 0 / 8 / 4 |
| DTL / 500 | aioi_DTL vs GeneRax_DTL_ml | +0.005 [-0.056, +0.060] | 1 / 9 / 2 |
| DTL / 500 | aioi_DTLX_eta01 vs GeneRax_DL_ml | +0.011 [-0.028, +0.052] | 2 / 7 / 3 |
| DTL / 500 | aioi_DTLX_eta01 vs GeneRax_DTL_ml | +0.005 [-0.056, +0.060] | 1 / 9 / 2 |

The saved summary also reports rooted RF, exact quartet error (all quartets), root bipartition correctness, exact rooted-tree recovery, and root correctness conditional on exact unrooted topology. Root bipartition error can include topology error. Runtime/RSS are subprocess measurements from macOS time -l, with startup/output costs included; they are ancillary and were measured sequentially with no overlapping builds from this task. OS background activity was uncontrolled.

All 336 runs completed successfully; 0 hit a search budget. No failed or partial run was silently excluded.

Independent verification: DendroPy 5.0.8 agrees on 768 rooted/unrooted RF comparisons; 144 aioi final trees re-evaluate within 1.82e-12, all minimum schemas and monotone traces pass, and 96 GeneRax fixed-rate records match the requested values. A further 576 evaluations score GeneRax trees under the same aioi objective: 20 of 144 aioi model/input runs have a better GeneRax candidate, with maximum objective gain 7.312. This identifies actual search/branch-optimization gaps beyond differences between model definitions. It is not an accuracy claim based on cross-model LLs. See [verification](../benchmarks/results/generax-first/verification.json) and [same-model cross-scores](../benchmarks/results/generax-first/cross-scores.json).

D/T/L precision/recall and loss-versus-undetected calibration are not measured: aioi representative reconciliation/traceback remains unimplemented. Incomplete detection, ILS, true X1, rate heterogeneity, substitution misspecification, AA/codon, other CPUs/platforms and large families are outside this pilot. No broad accuracy or speed superiority follows from these results.

Evidence: [protocol](../benchmarks/results/generax-first/protocol.json), [raw CSV](../benchmarks/results/generax-first/accuracy.csv), [summary and paired intervals](../benchmarks/results/generax-first/summary.json), [all runs](../benchmarks/results/generax-first/results.json), [provenance](../benchmarks/results/generax-first/provenance.json), [figure](../benchmarks/results/generax-first/accuracy.png), [execution log](validation/generax/comparison.log).

Reproduce with the commands in [benchmarks/generax/README.md](../benchmarks/generax/README.md). Scientific references: [GeneRax, Morel et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC8312565/), [GeneRax pinned source](https://github.com/BenoitMorel/GeneRax/tree/2.1.3), [AsymmeTree](https://github.com/david-schaller/AsymmeTree), [AsymmeTree 2.3.2 release](https://pypi.org/project/asymmetree/2.3.2/).
