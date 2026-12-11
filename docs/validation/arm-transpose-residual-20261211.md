# Faster verification of transposed DTL solves on Linux AArch64

Unrestricted DTL SPR scoring propagates outside messages through the
species-tree solver. The transposed solve returns the same binary64 solution
from the existing binary128 elimination. To verify its residual, eligible
Linux AArch64 builds enclose each transposed equation using binary64 interval
arithmetic. The recipient coefficient still weights donors before their
incomparable sums are formed. Parent terms still use their actual directed
child couplings. The original binary128 residual is checked whenever an
interval is too wide to certify the result. The optional pass reuses the
existing work arrays and is limited to normal floating-point conditions
and species trees with at least 1,023 nodes.

## Isolated SPR scoring

Two 10,000-copy start trees were taken from Simulation B and the independent
X1 A simulation. Both had 1,000 species. Eight pinned Neoverse-N1 cores
computed all 524,288 scores in the original cursor order. The test isolates
DTL placement scoring on the supplied trees. Exact input and score digests were
verified. The baseline ran twice per tree, and every unmodified, accelerated
and dual-replay audit arm produced the same 4 MiB of raw score bytes.

| Shirokane job | Input | Baseline DTL scoring s, two repeats | Certified DTL scoring s | Baseline whole s, two repeats | Certified whole s |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135263075 | Simulation B | 104.19, 104.16 | 80.59 | 108.64, 108.61 | 85.05 |
| 135263076 | Simulation X1 A | 104.04, 104.08 | 80.63 | 108.58, 108.61 | 85.17 |

The inline audit also ran the legacy residual across those same placements.
The owner threads certified 66,498 and 66,548 residuals, respectively. Other
CPU activity on the pinned cores accounted for less than 0.03 equivalent
cores in either comparison. A separately measured symmetric-cut option
reused 57,161 and 41,631 placement scores. Its isolated timings were
102.96 and 103.98 seconds and the output digests also matched.

## Full inference at a fixed evaluation ceiling

On Simulation B, both builds ran GTR+R4 DTL with 10,000 gene copies,
768 nucleotide columns, fixed DTL rates and unrestricted SPR. The two
repetitions per build used the same eight pinned physical cores on pca32.
Both returned verified partial results at 2,000,000 evaluations during the
first SPR pass. The fitted parameters, ordered trace and tree bytes matched.

| Shirokane job | Wall s | Process CPU s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 135262503 | 853.70 → 758.23 | 4205.93 → 3476.20 | 8033.75 → 8033.75 | −2879747.748198321 | 118 |

Other activity on the allocated cores was 0.23 equivalent cores for both
controls and 0.36 for both accelerated runs. The 240,000-evaluation
numerical audit on Simulation B retained the entire fitted state and
verified 28,874 certified residuals on the owner thread (135262504).
The cold LG+R4 audit reached its wall ceiling during model fitting.
The two fitted-start GTR+R4 and LG+R4 replays with the installed candidate
are running in jobs 135263511 and 135263512.

## Verification

The native installed candidate passed 78 CTests and the independent
transposed residual test with signed, nonnegative and tight-tolerance
right-hand sides. Mac Release passed 111 CTests and the two focused
sanitizer tests. The archive contains exact input, executable, options,
CPU-placement and output hashes under
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.

[Standing five-method comparison](../five_method_comparison.md)
