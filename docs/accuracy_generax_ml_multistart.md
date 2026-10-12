# Held-out ML comparison with GeneRax

The final implementation improves the **prespecified aggregate DL/DTL** comparison on this held-out cohort: mean normalized unrooted RF **0.03961 vs 0.04636**, and **1.35x** aggregate speed. The paired RF interval narrowly excludes zero; these are exploratory intervals on this selected simulation cohort. Individual cases still lose, and no separate DTL condition establishes a universal advantage. **DTLX does not establish accuracy superiority and is about 9% slower overall**; DL/100 sites is worse. No outcome-dependent model switching is used.

Measured 2026-10-11 on Apple M2 Max/macOS arm64. The implementation and protocol were frozen before generating 64 new independent families (32 DL, 32 DTL; seed 20261017). Each family contributes paired 100/500-site alignments. Three methods per regime, three timing repetitions: **1152/1152 successful runs**, no failures or budget exclusions. All methods receive identical species trees, sequence-only NJ initial trees, alignments and mappings.

Implemented native C++20 ML for shared undated D/L/T, X1 eta, DNA HKY/GTR frequencies and exchangeabilities, Gamma shape and invariant fraction. JC has no free substitution parameter. A positive-rate fixed-model warmup (capped at five rounds) precedes alternating topology/parameter optimization. A short sequence-only internal start is also tested, with the input-start result retained and a shared likelihood-evaluation cap; bounded simplex handles correlated DTL parameters, followed by coordinate Brent refinement. Bounds and exact zero/one axes are explicit; subcritical feasibility is enforced. No hidden priors, model fallback or dummy scores are used.

Search now refines a union of joint, sequence, reconciliation and exploratory candidates, scans roots on shortlisted candidates, and verifies optimized single-edge spectral likelihoods with full CPU BEAGLE. Transition matrices are cached only when the model and branch length agree. Native partials/reconciliation are recomputed; no transactional partial/reconciliation cache or global optimum certificate is claimed.

| True process / sites | aioi matched ML | aioi DTLX ML | GeneRax matched ML |
|---|---:|---:|---:|
| DL / 100 | 0.041 | 0.059 | 0.041 |
| DL / 500 | 0.004 | 0.004 | 0.008 |
| DTL / 100 | 0.071 | 0.076 | 0.087 |
| DTL / 500 | 0.041 | 0.041 | 0.049 |

Values are mean normalized unrooted RF; lower is better. Rooted RF, quartet error and root/exact-tree accuracy are also saved. The prespecified primary comparison matches inference DL/DTL to the simulation regime for both tools. This known-regime stratification is an evaluation design, not automatic selection of the best method on each family. DTLX is a prespecified secondary comparison.

| Condition | Pair | RF difference [95% paired CI] | aioi wins / ties / losses | wall ratio aioi / GeneRax [95% CI] |
|---|---|---:|---:|---:|
| DL / 100 | aioi_DL_ml vs GeneRax_DL_ml | +0.0000 [+0.0000, +0.0000] | 0 / 32 / 0 | 0.825 [0.744, 0.919] |
| DL / 100 | aioi_DTLX_ml vs GeneRax_DL_ml | +0.0182 [+0.0000, +0.0417] | 0 / 29 / 3 | 1.298 [1.154, 1.464] |
| DL / 500 | aioi_DL_ml vs GeneRax_DL_ml | -0.0039 [-0.0117, +0.0000] | 1 / 31 / 0 | 0.566 [0.501, 0.638] |
| DL / 500 | aioi_DTLX_ml vs GeneRax_DL_ml | -0.0039 [-0.0117, +0.0000] | 1 / 31 / 0 | 0.737 [0.649, 0.838] |
| DTL / 100 | aioi_DTL_ml vs GeneRax_DTL_ml | -0.0156 [-0.0408, +0.0049] | 4 / 25 / 3 | 0.993 [0.862, 1.134] |
| DTL / 100 | aioi_DTLX_ml vs GeneRax_DTL_ml | -0.0109 [-0.0371, +0.0106] | 4 / 23 / 5 | 1.714 [1.461, 2.001] |
| DTL / 500 | aioi_DTL_ml vs GeneRax_DTL_ml | -0.0075 [-0.0240, +0.0048] | 2 / 29 / 1 | 0.653 [0.572, 0.749] |
| DTL / 500 | aioi_DTLX_ml vs GeneRax_DTL_ml | -0.0075 [-0.0240, +0.0048] | 2 / 29 / 1 | 0.868 [0.745, 1.015] |

RF differences are aioi minus GeneRax; negative favors aioi. Timing uses the median of three whole-command runs for each method/input, then paired log ratios across families. Both lengths are averaged within each family for the overall analysis; this avoids treating 128 inputs or 1152 runs as independent biological replicates. Intervals use 10,000 paired family bootstrap draws, seed 20261016; they are exploratory, without multiple-comparison adjustment.

Overall model_matched (64 families): RF difference **-0.0068 [-0.0141, -0.0004]**; wall ratio **0.742 [0.688, 0.799]**.
Overall DTLX (64 families): RF difference **-0.0010 [-0.0102, +0.0080]**; wall ratio **1.092 [1.003, 1.191]**.

| True process / sites | aioi matched median s | aioi DTLX median s | GeneRax matched median s |
|---|---:|---:|---:|
| DL / 100 | 0.203 | 0.347 | 0.250 |
| DL / 500 | 0.379 | 0.459 | 0.622 |
| DTL / 100 | 0.434 | 0.715 | 0.405 |
| DTL / 500 | 0.834 | 1.067 | 1.326 |

Conditions and limits:

- Single effective CPU worker for both tools; MPI disabled in GeneRax; OMP/BLAS/Accelerate threads fixed to one. Runs are sequential with cyclic balanced method ordering; this task performs no overlapping builds, tests, generation or verification during measurements. OS background activity and CPU-core placement are uncontrolled. Both outputs and startup are included.
- Both use maximum SPR radius 5, but candidate enumeration, scoring budgets and stopping criteria differ. aioi uses a shared cap of 500000 likelihood trials and 100 joint rounds per start and a joint shortlist of 24 plus other score/exploratory candidates. GeneRax uses its standard search. End-to-end achieved accuracy and runtime are compared, not equal numbers of likelihood calls.
- GeneRax 2.1.3 is unchanged, pinned at 56f3ed0fb55a6e57397d2816348b70e4c31a3890. Its official installer uses Debug with upstream -O3/assertions; MPI is disabled. The prior Release/NDEBUG SPR failure is archived separately. No GPL/AGPL implementation is copied or linked into aioi.
- DTL definitions differ: GeneRax PARENTS permits descendant recipients while aioi v0.3.0 excludes ancestors and descendants. DL has no transfer constraint difference. Raw cross-tool reconciliation/joint log likelihoods are never used to rank accuracy.
- Independent AsymmeTree 2.3.2 simulates continuous-time D/L/T (0.35 each, T=0 for DL), nonreplacement contemporaneous transfer, complete detection and JC69 sequences. Selection is 6–24 observed genes, binary, observable duplication and observable HGT in DTL; all rejections and histories are kept. Undated inference propensities are not the simulator time rates.
- Native DNA/ASRV parameter estimation is tested separately; this benchmark evaluates JC and therefore cannot establish its advantage on HKY/GTR/ASRV. No ILS, true X1, incomplete detection, AA/codon, dated likelihood, large families or other CPUs/platforms are covered. DTLX eta must not be interpreted as an ILS-rate estimate.
- Some per-family rate estimates reach a numerical boundary or have flat conditional slices. These are reported; slices hold all other parameters fixed, are not profile likelihoods, and provide no confidence intervals. Representative reconciliation/event precision-recall, checkpoint/resume and the full output contract remain pending.

Evidence: [frozen evaluation protocol](../benchmarks/results/generax-ml-multistart-heldout/evaluation-protocol.json), [raw CSV](../benchmarks/results/generax-ml-multistart-heldout/accuracy.csv), [summary](../benchmarks/results/generax-ml-multistart-heldout/summary.json), [all runs](../benchmarks/results/generax-ml-multistart-heldout/results.json), [binary/source provenance](../benchmarks/results/generax-ml-multistart-heldout/provenance.json), [independent verification](../benchmarks/results/generax-ml-multistart-heldout/verification.json), [figure](../benchmarks/results/generax-ml-multistart-heldout/accuracy.png).

Primary sources: [GeneRax paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC8312565/), [pinned GeneRax source](https://github.com/BenoitMorel/GeneRax/tree/2.1.3), [AsymmeTree](https://github.com/david-schaller/AsymmeTree). Reproduction commands are in [benchmark README](../benchmarks/generax/README.md).

Independent verification: DendroPy agrees on **2304** RF comparisons; **768** output trees re-evaluate with fixed final estimated parameters within **9.10e-13**. All minimum schemas and monotone best-state traces pass, and all timing repetitions have identical tree bytes. **256** GeneRax output trees scored at the same fixed final aioi parameters yield **0** better external candidates; two candidates have exactly zero reconciliation probability and are retained explicitly. This tests only those GeneRax candidate trees at their saved branches, not all topologies/parameters, and certifies no global maximum.

The earlier frozen ML experiment is retained in [its separate report](accuracy_generax_ml.md). It found speed improvement but no accuracy superiority. Its search counterexamples were used to develop the extra internal start; it is not held-out evidence for this final changed version. The second cohort was generated only after freezing this implementation. Both experiment results, including the unsuccessful accuracy result and the DTLX losses, are retained.
