# Certified DTLX recipient means on Linux AArch64

The optimized reconciler computes two transfer-recipient means together
for the children of a gene-tree join. The GCC 13 Linux AArch64 Release
path uses two binary64 components to sum disjoint, nonnegative species
subtrees and checks the result against conservative bounds for the
original binary128 computation. The bounds cover both the exception
cutoff and the final rounding interval. Any inconclusive lane repeats
the original calculation for the pair. The path uses the existing
scratch arrays and applies to 63–8,191 species-tree nodes under the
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

## Species trees with 32 or more tips

The same certificates can cover the smaller species trees that
already use the disjoint-subtree fallback for small recipient
sums. Both the paired and the single-operand paths now start
at 63 species-tree nodes. The certificate keeps the original
cutoff, checks the final rounding interval and repeats the
original binary128 path when a result is inconclusive.

The GTR+R4 and LG+R4 DTLX simulations each ran in opposite
arm orders on two Shirokane nodes.
Both builds in every pair used identical pinned eight-core
allocations and stopped after 250,000 evaluations. Fitted
parameters, scores, trees with branch lengths, ordered traces
and paired RF zero matched. The archived outputs passed an
independent inventory and scientific-state check.

| Job | Model and arm order | Whole wall s | Process CPU s | Recipient aggregation s | GNU peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135278158 | GTR+R4, baseline first | 156.74 → 132.49 | 113.80 → 102.09 | 30.47 → 9.21 | 277.19 → 277.75 | 32 |
| 135278587 | GTR+R4, candidate first | 82.56 → 71.12 | 115.25 → 104.26 | 16.61 → 5.12 | 277.19 → 277.88 | 32 |
| 135278588 | LG+R4, baseline first | 280.62 → 262.85 | 238.02 → 228.96 | 24.02 → 7.62 | 433.12 → 433.12 | 44 |
| 135278159 | LG+R4, candidate first | 685.46 → 615.91 | 240.10 → 230.85 | 58.27 → 18.05 | 433.00 → 432.94 | 44 |

Other activity in table order was 3.88 → 3.88, 1.02 → 1.80,
3.54 → 3.43 and 6.15 → 6.05 core equivalents. Joint objectives
were −118,533.82252246197 and −77,913.20646055616. The
installed GTR and LG candidates certified 269,963 of 279,751
and 213,402 of 221,728 paired projections, and 1,721 of
1,744 and 1,798 of 1,838 single projections.

In job 135278160, a separate 32,768-evaluation GTR+R4 audit
recomputed all 12,576 certified pairs and 1,757 certified
single projections in binary128. Both mean vectors and the
exception counts matched in every audit. The integrated
AArch64 build (135278578) passed all 78 native tests.

### GTR+R4 ordinary stop

Shirokane job 135278161 ran the 253-copy GTR+R4 simulation
to its usual stopping criterion on eight pinned cores on pca22.
The candidate ran first. Both arms stopped after 67 rounds and
4,003,831 evaluations and returned joint log likelihood
−118,486.93821305798, RF 18, identical trees with branch
lengths and byte-identical search traces.

| Metric | Baseline | Certificate from 63 nodes |
| --- | ---: | ---: |
| Whole wall s | 1104.23 | 864.73 |
| Process CPU s | 2526.20 | 1921.34 |
| Accumulated recipient aggregation s | 752.39 | 179.07 |
| GNU peak RSS MiB | 459.88 | 457.62 |
| Other busy core equivalents | 0.33 | 0.30 |

An independent audit checked both archives and verified the
scores, fitted rates, substitution matrix and diagnostics.
The rate-cache peak accounting field fell by 3,946 bytes.

The same native executable verified all 560 standing
five-method fits and 336 exact paired aioi results and
ordered traces in job 135278704. An earlier attempt (135278586)
stopped during setup when it loaded an x86 Python wheel on
AArch64. The reported comparison uses the AArch64 wheels and
includes the five methods over the complete registered cohort.

### LG+R4 ordinary stop

Shirokane job 135278865 repeated the comparison on the 253-copy
protein simulation on eight pinned pca32 cores. Both arms stopped
after 82 rounds and 4,163,725 evaluations. They returned joint log
likelihood −77,830.27646983821, RF 18 and identical branch-labelled
trees and ordered search traces. The verified fitted states and
diagnostics matched apart from a 6,232-byte reduction in the
rate-cache peak accounting field.

| Metric | Baseline | Certificate from 63 nodes |
| --- | ---: | ---: |
| Whole wall s | 2066.45 | 1806.81 |
| Process CPU s | 4390.78 | 3704.95 |
| Accumulated recipient aggregation s | 836.95 | 200.35 |
| GNU peak RSS MiB | 616.81 | 616.75 |
| Other busy core equivalents | 1.08 | 1.58 |

[Standing five-method comparison](../five_method_comparison.md)

## Single-operand projection on 24-species trees

The AArch64 binary64 certificate now covers single-operand recipient
means from 47 species-tree nodes. For 47–62 nodes, the independent
binary128 path sums exceptional recipient terms individually. The
certificate bounds rounding for that nonnegative sum and retains its
row and term counts. It uses the original binary128 calculation when
the certificate is inconclusive.

Triphyophyllum OG0000042 has 502 gene copies from the 24-species
analysis and alignments of 1,503 nucleotide or 501 amino-acid columns.
Both repeats per build used eight pinned Shirokane cores, fixed eta
0.2, fitted substitution parameters and branches, and stopped at
160,000 counted evaluations. The joint and sequence likelihoods,
fitted parameters, branch-labelled trees, RF to the start and ordered
traces matched.

| Model | Job | RF | Baseline wall s | Candidate wall s | Recipient aggregation s | Max RSS baseline → candidate MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135369320.1 | 16 | 55.51–55.74 | 52.76–52.77 | 18.32–18.52 → 11.38–11.42 | 424.12 → 428.12 |
| LG+R4 | 135369320.2 | 312 | 247.27–250.38 | 241.23–241.65 | 45.55–45.68 → 29.69–29.98 | 661.06 → 661.25 |

Process CPU fell from 96.15–96.33 to 89.48–89.64 seconds in DNA and
from 411.66–415.84 to 396.61–398.26 seconds in protein. The protein
rate-cache accounting peak increased from 4,155,922 to 4,162,322 bytes.
The separate binary128 audits reproduced all 93,308 certified DNA
vectors and all 184,876 certified protein vectors, including exceptional
row and term counts (135369321.1 and .2). The native build passed 78
tests (135369318). Mac Release passed 111 reference-enabled tests and
verified all 560 standing outcomes. The native standing comparison
(135370764) also verified all 560 outcomes and reproduced 336 fitted
states and ordered traces.
