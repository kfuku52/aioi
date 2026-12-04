# Reuse of recipient projections within a positive-eta X1 parent

The optimized undated DTLX scorer can reuse a recipient mean vector when the same live subtree operand appears in several rotations of one parent. It looks up the ordered raw join cache first and preserves all cache keys, mixture weights and solve order. Each eligible evaluation owns at most six species-row vectors and reuses their allocations across parents. The valid projection bits are cleared for each parent. An exception releases the vectors with the rest of the evaluation's temporary state.

The path requires positive eta, at least 511 species-tree nodes and 8,191 gene-tree nodes, an eligible nonroot candidate cursor, the nontriangular positive-exception aggregation path, the default inside-cache limits and the ordinary memory policy. Known-operand projections and temporary join results retain their separate lifetimes. The regular recurrence compiles without projection lookup or storage.

## Paired 10,000-copy measurements

The registered simulation has 10,000 gene copies mapped to 1,000 species and a 768-site DNA alignment. The first crossover used source baseline `fb37e5fa`, GCC 13.2 Release and the same eight Shirokane cores within each pair. The GTR+R4/DTLX runs used fixed `eta=.5`, `D=.4`, `T=.001`, `L=.2` and reached the 40-evaluation ceiling. All four arms returned the same objective, model, tree, accepted trace, solver/cache work and independent final verification.

| Arm order, job 134393651 | Process wall s | Process CPU s |
| --- | ---: | ---: |
| Baseline first | 106.53 → 94.22 | 113.23 → 101.15 |
| Candidate first | 106.92 → 95.41 | 113.65 → 102.16 |

Values run from baseline to candidate. Whole-process wall fell 11.56% and 10.77%. The peak RSS difference was between zero and 8 KiB lower. In the separately profiled pair 134393429, the recipient aggregation phase fell from 30.34 to 19.15 seconds, and paired aggregations from 815,719 to 325,984. On the integrated `bd47a706` baseline, job 134394334 reproduced the gain at 105.95 → 93.55 seconds wall and 111.66 → 100.37 seconds CPU, with a 4 KiB peak RSS reduction and exact scientific records. The timed records retain the 40-evaluation limits. Normal convergence time requires a separate comparison.

The earlier layout retained the vectors on the model and had an ordinary GTR+R4/DTL wall regression in both orders. The selected layout uses transient vectors. The common ordinary join's GCC disassembly matched after normalizing one relocated message address. The ordinary GTR+R4/DTL benchmark independently exercises the existing search path.

In the standalone GTR+R4/DTL guard (134393748), both arm orders reached 1,050,000 evaluations with exact scientific output. Whole wall was 151.19 → 125.55 seconds and 137.53 → 128.89 seconds. Background selected-core activity was lower in both candidate windows. Exclusive inside time moved by only +0.003 and +0.028 seconds. Peak RSS fell 20.08 MiB in the first pair and rose 128.62 MiB in the reverse pair. The increase appeared at the final SPR checkpoint and fell to +6.01 MiB after final verification. The two pairs support scientific compatibility. Their differing background activity and peak RSS preclude attributing a GTR speed or memory improvement to this change.

The integrated candidate-first GTR+R4/DTL guard (134394338) again matched all scientific outputs at 1,050,000 evaluations. Whole wall was 133.38 → 153.85 seconds, CPU was 449.16 → 448.46 seconds, and process peak RSS fell 17.61 MiB. Inclusive sequence elapsed time increased by 21.17 seconds with similar sequence work counts and 0.012 seconds more exclusive sequence time. The matched branch checkpoint was unchanged, and the final-accepted SPR and verification-start RSS fell 17.33 MiB. Selected-core activity was higher during the candidate window.

The integrated baseline-first guard (134394994) ran with closely matched selected-core activity. Wall was 121.43 → 119.66 seconds and CPU was 450.37 → 448.05 seconds. Exclusive inside time was 4.466 seconds in both arms. Peak RSS rose from 1,915.42 to 2,038.01 MiB and the previously seen late transient recurred. As an independent variability check, two runs of one unchanged `bd47a706` executable in job 134394164 ran the same work with peaks of 1,913.46 and 2,038.54 MiB. Its immediate verification-start RSS differed by 123.69 MiB and the post-verification gap was 1.18 MiB. This reproduces the shape and size of the transient on an unchanged binary. Absolute GTR memory and wall differences remain allocation- and run-dependent.

## Exactness controls

The profiled positive gate matched the observed count of paired recipient calls, scientific likelihood fields, independent verifier difference, cache and solve work. A native unwind fixture injected an exception after projected join 18 during a 1,368-join, 4,096-gene case and matched the retry and next candidate. [Machine-readable receipt](dtlx-parent-recipient-projections-20261205.json.gz)

The integrated macOS Release/reference build passed 111/111 CTests. All 560 independent standing fits matched the preceding scientific records, including 1,120 audited RF values. The standing suite uses JC across 112 inputs and covers the smaller-alignment regression path.

## Reproduction

Build the baseline and candidate with the same Release compiler settings and numeric libraries. Use the frozen input hashes, argument arrays and eight-core placement in the receipt. The receipt records the source and executable hashes, timing scopes, scientific comparisons and standing verification. The process RSS and wall timings are tied to the recorded allocation and co-load.
