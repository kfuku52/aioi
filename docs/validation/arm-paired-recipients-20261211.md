# Certified DTLX recipient means on Linux AArch64

The optimized reconciler computes two transfer-recipient means together
for the children of a gene-tree join. The GCC 13 Linux AArch64 Release
path uses two binary64 components to sum disjoint, nonnegative species
subtrees and checks the result against conservative bounds for the
original binary128 computation. The bounds cover both the exception
cutoff and the final rounding interval. Any inconclusive lane repeats
the original calculation for the pair. The path uses the existing
scratch arrays and applies to 1,023–8,191 species-tree nodes under the
default floating-point environment and outside explicit RAM plans.

## Shirokane fixed-work comparison

The independent X1 B DNA (1,536 nucleotide columns) and X1 A protein
(768 amino-acid columns) simulations have 10,000 gene copies each.
Each job used the same eight pinned Neoverse-N1 cores for both arms,
and compared likelihoods, fitted parameters, ordered search traces,
tree bytes and independently computed RF. The baseline already used
the certified positive tree-transfer solves and grouped verification.

| Job | DTLX model | Evaluations | Wall s | Process CPU s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135263428 | GTR+R4, fixed, two repeats | 1,200 | 147.66 → 120.76 | 195.08 → 167.90 | 2412.31 → 2412.16 | −7095943.667928963 | 126 |
| 135263431 | LG+R4, fixed, two repeats | 1,200 | 160.83 → 132.15 | 210.22 → 181.66 | 5264.09 → 5263.84 | −4387246.157616169 | 120 |
| 135264319 | GTR+R4, fitted branches and model | 240,000 | 413.06 → 276.68 | 458.72 → 323.62 | 2730.19 → 2730.25 | −6908240.667817233 | 128 |
| 135264320 | LG+R4, fitted branches and model | 239,999 | 794.66 → 660.39 | 839.94 → 702.85 | 5530.94 → 5530.88 | −4269888.597625514 | 122 |

The short GTR+R4 repetitions were 148.59 and 146.72 seconds for the
baseline and 120.61 and 120.90 seconds for the candidate. The LG+R4
repetitions were 160.73 and 160.93, and 132.11 and 132.18 seconds.
Mean recipient-aggregation time went from 66.81 to 40.62 seconds
and from 72.24 to 44.26 seconds, respectively. In the fitted DNA run,
aggregation went from 202.49 to 67.41 seconds with 394,955 of 401,460
paired calls certified. Other activity on the pinned cores accounted
for 0.13 and 0.28 equivalent cores in the fitted DNA pair. In the
fitted protein pair, recipient time fell from 203.18 to 67.31 seconds
with 396,030 certified pairs. Other CPU activity was 2.73 versus 1.95
equivalent cores. The lower process CPU time and shorter recipient
phase agree with the direction of the elapsed-time result.

These are verified partial fits at equal evaluation ceilings.
Both fitted runs stopped during initialization with zero completed
topology rounds. The AArch64 five-method suite (135264553) matched all
558 completed rows and 334 fitted aioi results and traces. The same
two DTLX cases timed out in both arms at the common 60-second ceiling.

## Numerical and regression checks

Separate runs repeated the original calculation for every certified
pair and checked both binary64 mean vectors and exception counts.
The DNA and protein audits checked 54,608 of 55,269 and 54,679 of
55,227 attempts, respectively (jobs 135263430 and 135263432).
Both audits also reproduced the fitted state at 120 evaluations.
The installed native build passed 78 CTests and a focused dual-replay
oracle test. The Mac build passed 111 CTests and the focused paired
recipient sanitizer test. Signed benchmark receipts preserve the
inputs, executables, CPU placement and per-run output inventories.

[Standing five-method comparison](../five_method_comparison.md)
