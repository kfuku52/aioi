# Held-out ML comparison with GeneRax

Measured 2026-10-11 on Apple M2 Max/macOS arm64. The implementation and protocol were frozen before generating 64 new independent families (32 DL, 32 DTL; seed 20261015). Each family contributes paired 100/500-site alignments. Five methods, three timing repetitions: **1920/1920 successful runs**, no failures or budget exclusions. All methods receive identical species trees, sequence-only NJ initial trees, alignments and mappings.

Implemented native C++20 ML for shared undated D/L/T, X1 eta, DNA HKY/GTR frequencies and exchangeabilities, Gamma shape and invariant fraction. JC has no free substitution parameter. A positive-rate fixed-model warmup precedes alternating topology/parameter optimization; bounded simplex handles correlated DTL parameters, followed by coordinate Brent refinement. Bounds and exact zero/one axes are explicit; subcritical feasibility is enforced. No hidden priors, model fallback or dummy scores are used.

Search now refines a union of joint, sequence, reconciliation and exploratory candidates, scans roots on shortlisted candidates, and verifies optimized single-edge spectral likelihoods with full CPU BEAGLE. Transition matrices are cached only when the model and branch length agree. Native partials/reconciliation are recomputed; no transactional partial/reconciliation cache or global optimum certificate is claimed.

| True process / sites | aioi DL ML | aioi DTL ML | aioi DTLX ML | GeneRax DL ML | GeneRax DTL ML |
|---|---:|---:|---:|---:|---:|
| DL / 100 | 0.044 | 0.044 | 0.044 | 0.044 | 0.048 |
| DL / 500 | 0.003 | 0.003 | 0.003 | 0.005 | 0.005 |
| DTL / 100 | 0.153 | 0.090 | 0.090 | 0.157 | 0.085 |
| DTL / 500 | 0.066 | 0.024 | 0.028 | 0.065 | 0.021 |

Values are mean normalized unrooted RF; lower is better. Rooted RF, quartet error and root/exact-tree accuracy are also saved. The prespecified primary comparison matches inference DL/DTL to the simulation regime for both tools. This known-regime stratification is an evaluation design, not automatic selection of the best method on each family. DTLX is a prespecified secondary comparison.

| Condition | Pair | RF difference [95% paired CI] | aioi wins / ties / losses | wall ratio aioi / GeneRax [95% CI] |
|---|---|---:|---:|---:|
| DL / 100 | aioi_DL_ml vs GeneRax_DL_ml | +0.0000 [+0.0000, +0.0000] | 0 / 32 / 0 | 0.469 [0.442, 0.497] |
| DL / 100 | aioi_DTLX_ml vs GeneRax_DL_ml | +0.0000 [+0.0000, +0.0000] | 0 / 32 / 0 | 0.791 [0.744, 0.845] |
| DL / 500 | aioi_DL_ml vs GeneRax_DL_ml | -0.0021 [-0.0156, +0.0094] | 1 / 30 / 1 | 0.363 [0.335, 0.396] |
| DL / 500 | aioi_DTLX_ml vs GeneRax_DL_ml | -0.0021 [-0.0156, +0.0094] | 1 / 30 / 1 | 0.496 [0.451, 0.550] |
| DTL / 100 | aioi_DTL_ml vs GeneRax_DTL_ml | +0.0049 [-0.0173, +0.0297] | 5 / 23 / 4 | 0.563 [0.510, 0.622] |
| DTL / 100 | aioi_DTLX_ml vs GeneRax_DTL_ml | +0.0055 [-0.0243, +0.0356] | 6 / 20 / 6 | 0.994 [0.898, 1.095] |
| DTL / 500 | aioi_DTL_ml vs GeneRax_DTL_ml | +0.0031 [-0.0091, +0.0151] | 1 / 28 / 3 | 0.376 [0.349, 0.405] |
| DTL / 500 | aioi_DTLX_ml vs GeneRax_DTL_ml | +0.0076 [+0.0000, +0.0169] | 0 / 29 / 3 | 0.511 [0.473, 0.550] |

RF differences are aioi minus GeneRax; negative favors aioi. Timing uses the median of three whole-command runs for each method/input, then paired log ratios across families. Both lengths are averaged within each family for the overall analysis; this avoids treating 128 inputs or 1920 runs as independent biological replicates. Intervals use 10,000 paired family bootstrap draws, seed 20261016; they are exploratory, without multiple-comparison adjustment.

Overall model_matched (64 families): RF difference **+0.0015 [-0.0055, +0.0088]**; wall ratio **0.436 [0.415, 0.458]**.
Overall DTLX (64 families): RF difference **+0.0028 [-0.0057, +0.0111]**; wall ratio **0.668 [0.634, 0.704]**.

| True process / sites | aioi DL median s | aioi DTL median s | aioi DTLX median s | GeneRax DL median s | GeneRax DTL median s |
|---|---:|---:|---:|---:|---:|
| DL / 100 | 0.140 | 0.143 | 0.198 | 0.247 | 0.255 |
| DL / 500 | 0.205 | 0.207 | 0.289 | 0.630 | 0.659 |
| DTL / 100 | 0.206 | 0.209 | 0.381 | 0.420 | 0.420 |
| DTL / 500 | 0.443 | 0.425 | 0.569 | 1.293 | 1.257 |

Conditions and limits:

- Single effective CPU worker for both tools; MPI disabled in GeneRax; OMP/BLAS/Accelerate threads fixed to one. Runs are sequential with cyclic balanced method ordering; this task performs no overlapping builds, tests, generation or verification during measurements. OS background activity and CPU-core placement are uncontrolled. Both outputs and startup are included.
- Both use maximum SPR radius 5, but candidate enumeration, scoring budgets and stopping criteria differ. aioi uses 500000 likelihood trials / 100 rounds and a joint shortlist of 24 plus other score/exploratory candidates. GeneRax uses its standard search. End-to-end achieved accuracy and runtime are compared, not equal numbers of likelihood calls.
- GeneRax 2.1.3 is unchanged, pinned at 56f3ed0fb55a6e57397d2816348b70e4c31a3890. Its official installer uses Debug with upstream -O3/assertions; MPI is disabled. The prior Release/NDEBUG SPR failure is archived separately. No GPL/AGPL implementation is copied or linked into aioi.
- DTL definitions differ: GeneRax PARENTS permits descendant recipients while aioi v0.3.0 excludes ancestors and descendants. DL has no transfer constraint difference. Raw cross-tool reconciliation/joint log likelihoods are never used to rank accuracy.
- Independent AsymmeTree 2.3.2 simulates continuous-time D/L/T (0.35 each, T=0 for DL), nonreplacement contemporaneous transfer, complete detection and JC69 sequences. Selection is 6–24 observed genes, binary, observable duplication and observable HGT in DTL; all rejections and histories are kept. Undated inference propensities are not the simulator time rates.
- Native DNA/ASRV parameter estimation is tested separately; this benchmark evaluates JC and therefore cannot establish its advantage on HKY/GTR/ASRV. No ILS, true X1, incomplete detection, AA/codon, dated likelihood, large families or other CPUs/platforms are covered. DTLX eta must not be interpreted as an ILS-rate estimate.
- Some per-family rate estimates reach a numerical boundary or have flat conditional slices. These are reported; slices hold all other parameters fixed, are not profile likelihoods, and provide no confidence intervals. Representative reconciliation/event precision-recall, checkpoint/resume and the full output contract remain pending.

Evidence: [frozen evaluation protocol](../benchmarks/results/generax-ml-heldout/evaluation-protocol.json), [raw CSV](../benchmarks/results/generax-ml-heldout/accuracy.csv), [summary](../benchmarks/results/generax-ml-heldout/summary.json), [all runs](../benchmarks/results/generax-ml-heldout/results.json), [binary/source provenance](../benchmarks/results/generax-ml-heldout/provenance.json), [independent verification](../benchmarks/results/generax-ml-heldout/verification.json), [figure](../benchmarks/results/generax-ml-heldout/accuracy.png).

Primary sources: [GeneRax paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC8312565/), [pinned GeneRax source](https://github.com/BenoitMorel/GeneRax/tree/2.1.3), [AsymmeTree](https://github.com/david-schaller/AsymmeTree). Reproduction commands are in [benchmark README](../benchmarks/generax/README.md).

This is the **first frozen ML implementation**, before the additional internal sequence start. Its model-matched aggregate RF difference is +0.00150 [-0.00551, +0.00880], so accuracy superiority was not established; its wall ratio is 0.43590 (about 2.29x faster). Independent verification passes 3840 RF comparisons and 1152 fixed-final-parameter re-evaluations, with maximum error 9.10e-13; 10 distinct same-model candidate search gaps remain. This cohort was subsequently used for development diagnostics of the extra start. Results for the changed implementation use a separately generated independent cohort in [the final report](accuracy_generax_ml_multistart.md).
