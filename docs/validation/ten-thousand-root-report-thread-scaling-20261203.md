# One and eight workers in a 10,000-tip conditional-root report

On a supplied fixed tree, increasing the new executable from one worker to eight reduced elapsed time by 3–4 seconds. The dense-solver improvements contributed most of the reduction relative to the earlier executable. All eight processes returned the same 19,997 root records, scores, entropy and weights. At each thread count, both programs performed the same counted work. [All eight processes, source executable hashes, timings and root-output checks](ten-thousand-root-report-thread-scaling-20261203.json.gz)

Each Shirokane block allocated eight distinct physical cores on one node. The four runs within that block used the same affinity mask and changed the requested thread count. The two blocks reverse the order. The 10,000 gene copies map to 1,000 species, with 768 nucleotide sites and GTR+R4/DTL. The command was `infer` with fixed rooting and branch lengths, a one-evaluation cap and conditional-root output. Exit 6 is the expected cap return. This measures verification and the complete root report before any topology proposal.

| Block | Solver | 1 thread wall s | 8 threads wall s | 8-thread speedup | 1 / 8 threads CPU s |
|---|---|---:|---:|---:|---:|
| 1 | Earlier dense verifier | 213.24 | 183.34 | 1.163× | 212.03 / 206.98 |
| 1 | Ordered AVX-512 forward verifier | 46.96 | 42.97 | 1.093× | 46.58 / 46.45 |
| 2 | Earlier dense verifier | 213.21 | 187.73 | 1.136× | 212.01 / 212.15 |
| 2 | Ordered AVX-512 forward verifier | 46.99 | 43.80 | 1.073× | 46.73 / 47.49 |

On the first block the current eight-thread run spent 18.5 seconds of exclusive instrumented time in backward substitution, 9.6 seconds in forward substitution and 6.3 seconds checking residuals. Total process CPU time was 46.45 seconds over 42.97 elapsed seconds. These figures apply to the fixed-topology report and do not estimate parallel efficiency during SPR search.
