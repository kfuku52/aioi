# Certified DTLX tree-transfer replay on Linux AArch64

The positive reconciliation solver factors the species tree once and reuses
it for many different right-hand sides. On Linux AArch64, repeated binary128
arithmetic in the upward and downward passes accounted for substantial wall
and process CPU time. GCC 13 Release builds can now evaluate eligible passes
with two binary64 values per quantity. The stored coefficients and inverse
pivots come from the same extended-precision factorization.

The new pass is limited to nonnegative inputs within its supported exponent
range and takes the same tree path in the same order. It accepts a result only
when its error bound fits inside one binary64 rounding interval for every
output and the independent residual check passes. Uncertain values use the
ordinary binary128 replay. The eligible path requires nearest rounding with
gradual underflow, at least 1,023 species-tree nodes and no explicit memory
plan. The two-word values reuse dead storage from the ordinary solve. Final
independent dense verification continues to run.

## 10,000-copy positive DTLX

The compact prototype was measured twice per arm on the same eight pinned
physical cores in each job. The families were the previously registered
X1 simulations with 1,000 species and 10,000 gene copies. GTR+R4 used 1,536
nucleotide columns and LG+R4 768 amino-acid columns. GTR+R4 used fixed η = 0.35 and LG+R4 fixed η = 0.45. Both
used matched search work and a 1,200-evaluation ceiling. Both pairs
returned verified partial fits with identical parameters, likelihoods,
rooted tree bytes, ordered trace and unrooted RF to the latent gene tree.

| Shirokane job | Model | Wall s | Process CPU s | Tree solve s | Peak RSS MiB | Joint log-likelihood | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135259808 | GTR+R4 | 510.19 → 314.25 | 309.36 → 197.53 | 265.72 → 65.89 | 2404.62 → 2404.81 | −7095943.667928963 | 126 |
| 135259810 | LG+R4 | 314.33 → 188.60 | 339.01 → 212.86 | 168.73 → 41.49 | 5257.28 → 5257.50 | −4387246.157616169 | 120 |

Tree solve times are cumulative timings across all solver calls. Other
activity on the allocated cores was 2.72–3.57 versus 3.30–3.59 equivalent
cores for GTR+R4 and 1.56–1.71 versus 1.95–2.66 for LG+R4. The signed
execution receipts preserve both observations per arm.

## Branch-length and substitution fitting

The installed candidate also ran a longer matched pair on the same X1 DNA
alignment. At 240,000 evaluations with branch optimization enabled, whole
wall fell from 693.17 to 408.58 seconds and process CPU fell from 742.68 to
458.30 seconds. Peak RSS was 2730.12 → 2730.25 MiB, with 0.37 → 0.35 other
equivalent cores. The joint log-likelihood was −6908240.667817233 and RF
was 128 for both fits. All model fields, tree bytes and the ordered search
trace matched. Both runs stopped at the evaluation ceiling (135261016).

## Numerical checks

A replay audit ran the binary128 solver for every result certified by the
compact path. It compared 75,930 of 76,116 attempts for GTR+R4 and 75,328
of 75,443 for LG+R4 without a bit difference. Each inference run reached the
same 120-evaluation ceiling. Two installed Simulation B runs used fixed
η = 0.05 for GTR+R4 and 0.75 for LG+R4. At the same 120-evaluation ceiling,
75,261 and 75,266 of 75,639 attempts respectively agreed bit for bit with
binary128. Both pairs reproduced the fitted tree, parameters, joint score
and RF (jobs 135262481 and 135262482). Separate balanced and ladder tests exercise
near-critical row weights, small positive inputs and a midpoint that rounds
to the nearest even binary64 value. The installed GNU AArch64 candidate
passed 78 native CTests and the targeted replay oracle. Mac Release passed
111 CTests and two focused tests under sanitizers.

[Standing five-method comparison](../five_method_comparison.md)

The signed input digests, process command lines, timings, raw outputs and
verification inventories are stored under
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
