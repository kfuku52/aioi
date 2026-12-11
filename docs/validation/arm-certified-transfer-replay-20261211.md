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
gradual underflow, at least 31 species-tree nodes and no explicit memory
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

The installed candidate ran both X1 alignments with branch optimization
and substitution fitting enabled. Both pairs stopped at the evaluation
ceiling during initialization, with zero completed topology rounds. The
same fitted parameters, branch lengths, rooted tree bytes and ordered
trace were returned by both builds in each pair.

| Shirokane job | Model | Evaluations | Wall s | Process CPU s | Peak RSS MiB | Other equivalent pinned cores | Joint log-likelihood | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135261016 | GTR+R4 | 240,000 | 693.17 → 408.58 | 742.68 → 458.30 | 2730.12 → 2730.25 | 0.37 → 0.35 | −6908240.667817233 | 128 |
| 135261017 | LG+R4 | 239,999 | 1069.95 → 798.28 | 1116.73 → 844.49 | 5530.88 → 5530.88 | 0.36 → 0.13 | −4269888.597625514 | 122 |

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
## Equal search time on Simulation X1 B

The eight-core GTR+R4 DTLX recheck (135265830) gave each arm
1,800 seconds of search time and allowed 900 additional seconds
for verification and reporting. Both returned the same verified
tree, joint log-likelihood −6666558.332374763 and unrooted RF 126.
The candidate evaluated 1,158,561 states against 1,145,201 for the
reference at the same search ceiling. The traces reflect the
different stopping points.

| Resource or stage | Reference | Candidate |
| --- | ---: | ---: |
| Process wall, s | 2360.21 | 2158.40 |
| Process CPU, s | 3108.26 | 2870.32 |
| Parameter diagnostics, s | 505.71 | 307.79 |
| Peak RSS, MiB | 2924.19 | 2926.50 |

Other processes used about 2.79 and 2.60 equivalent pinned cores,
respectively. The earlier 300-second postsearch safeguard killed the
reference while its diagnostics were still running (135263586).

## Certified replay on smaller species trees

The fast solver also covers 31–1,022 species-tree nodes. Its rounding
interval, independent residual check and binary128 replay are unchanged.
Two eight-core AArch64 LG+R4/DTLX comparisons used the same
Triphyophyllum species tree, fixed eta 0.35 and 1,200 evaluations,
with two runs per arm in opposite orders. All fitted parameters,
sequence and reconciliation scores, diagnostics, branch-labelled trees
and traces matched.

| Job | Empirical orthogroup | Gene tips | Tree solve s | Whole elapsed s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135270958.2 | OG0000042 | 502 | 4.36 → 0.70 | 47.35 → 44.45 | 86.14 → 84.10 | 1331.56 → 1331.56 |
| 135270959.10 | OG0000057 | 431 | 5.93 → 0.95 | 40.97 → 35.86 | 68.16 → 62.86 | 1361.12 → 1361.12 |

Means are over both observations per arm. Peak RSS is the arm
maximum. Each candidate run certified all 151,618 or 212,563
structured solves in its respective pair. The 2,048-tip simulation
audit 135270957 compared every accepted solve with the binary128
replay. All 69,742 certified results matched bit for bit out of
69,775 attempts. In the 500-tip GTR+R4 negative control both builds
already qualified on 1,000 species and produced the same certified
solve counts. Its elapsed times differed by roughly one second.

The installed GNU AArch64 build 135271950 passed all 78 native CTests
and a separate binary128 audit of the strengthened 16-, 24- and
512-species balanced and ladder tests. The integrated macOS build
passed 111 CTests and verified the 560 exact standing execution
keys. Native job 135271346 verified 560 scientific results, the
336 fitted states and their ordered traces. The memory accounting
field increased in 91 fits by 1,632 to 2,696 bytes. Remaining
diagnostic fields matched.

The corresponding GTR+R4 holdouts reached 1,200 evaluations in
23.94 → 22.12 seconds for OG0000042 (135275750.1) and
20.64 → 16.72 seconds for OG0000057 (135275751.9), averaging
two observations per arm. Peak RSS changed by at most 0.06 MiB.
Fitted scores, trees, traces and all 19 diagnostics matched.
Competing activity was about 0.05 core equivalents or less.

The 253-tip LG+R4 pair (135271344) reached the ordinary stop
after two low-gain unrestricted SPR rounds on eight pinned
AArch64 cores. Whole wall fell from 3654.62 to 2051.82 seconds
and process CPU from 8688.65 to 4373.57 seconds. Peak RSS was
616.94 → 615.50 MiB. Both runs charged 4,163,725 evaluations
and returned the same rooted tree with branch lengths, ordered
trace, joint log likelihood of −77,830.27646983821 and RF 18
to simulation truth. The diagnostic likelihood slices matched. Reported
peak rate-cache accounting increased by 6,048 bytes for the
new scratch space. Averaged competing activity was 0.89 → 0.74
core equivalents. The native archive and every member passed
digest checks.

The GTR+R4 counterpart (135271342) also reached the ordinary stop
at 4,003,831 evaluations per arm. Whole wall was 5383.29 →
1992.54 seconds, process CPU was 6571.20 → 2552.99 seconds and
peak RSS was 459.44 → 455.25 MiB. Both returned RF 18 and exactly
the same rooted tree, branch lengths, ordered trace and joint
log likelihood of −118,486.93821305798. The only difference in
parameter diagnostics was 6,048 bytes of reported peak rate-cache
accounting. Competing activity was 4.03 → 3.46 core equivalents.
All output inventory digests were checked independently.
