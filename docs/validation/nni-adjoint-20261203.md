# Alternate rooted NNI scoring at 10,000 tips

A DTL prototype reuses each node’s outside likelihood to score rooted NNI moves. In four single paired runs on two simulated families, this cut the full-command time to identical fixed-evaluation endpoints by 13.5–27.6% compared with a prototype that recomputes the changed ancestor path. All eight runs included tree search, stopped at their evaluation ceiling and returned verified partial results. Each entered the first search round and none finished it. [Input and binary hashes, accepted traces, scores, and individual timings](nni-adjoint-20261203.json.gz)

| Family | Model | Evaluations | Candidate topologies | Wall s, path → outside | CPU s, path → outside | Peak MiB, path → outside | RF to generating tree |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | GTR+R4 | 710,000 | 20,010 | 171.19 → 145.81 | 299 → 268 | 2,577 → 2,699 | 100 |
| A | LG+R4 | 640,000 | 20,005 | 701.72 → 508.18 | 1,028 → 1,018 | 3,304 → 3,428 | 188 |
| C | GTR+R4 | 633,500 | 19,111 | 319.19 → 276.03 | 290 → 274 | 2,451 → 2,398 | 74 |
| C | LG+R4 | 640,000 | 20,011 | 762.09 → 589.37 | 1,237 → 1,249 | 3,562 → 4,169 | 218 |

Each alignment had 10,000 gene copies from 1,000 species and either 768 DNA sites or 256 protein sites. Both executables used eight requested threads on a shared M2 Max. The tree with branch lengths, fitted parameters, native likelihoods, reconciliation state, accepted search trace and all reported work counts matched within each pair. The starting RF distances were 106 for A and 114 for C. RF therefore increased on both protein endpoints even as the joint objective improved. Wall times on other hardware and accuracy at convergence require separate measurements.

## Likelihood calculation and verification

For fixed DTL parameters and zero virtual-NNI rate, the visible-event probabilities for two child likelihood vectors form a bilinear function. The species operator solves a linear system to turn these event probabilities into a parent likelihood. The prototype propagates outside weights through the transpose of the same system. It can then score each new child pairing by combining the changed subtree with its sibling and taking a dot product with the unchanged outside weights. Each transposed solve checks its residual against the original equations. Numerical scaling, the origin prior, ascertainment and the gene-copy multiplicity correction are included.

Against an explicit dense solve, the transposed solver’s maximum scaled component error was 2.89 × 10⁻¹⁵ in 42,336 comparisons. The maximum forward/transpose inner-product discrepancy was 2.21 × 10⁻¹⁵ across 720 solves. On empirical and simulated gene trees, 191,968 NNI scores compared with ancestor-path scoring differed by at most 4.69 × 10⁻¹¹, and 2,912 independent dense checks differed by at most 1.51 × 10⁻¹¹. Every worker count tested for the same inputs gave an identical score stream.

Sixteen paired standalone timings scanned all 19,996 candidate NNIs. Median speedup of reconciliation scoring was 7.31×, ranging from 4.77× to 14.97×. Median peak process memory rose from about 170 to 267 MiB in this operator experiment. Sequence scoring, fitting, root search and final verification are included in the full-command table above.

A second implementation using reusable scratch storage reduced median operator peak RSS by less than 1% and took 3% longer. Copying subtrees with identical ordered sisters gave a median 1.09× screening speedup across 16 pairs, with five slower pairs and a median CPU improvement of about 1%. These variants remain experimental. [Complete numerical and resource measurements](nni-adjoint-20261203.json.gz)
