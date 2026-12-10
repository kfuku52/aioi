# Recipient-mean reuse in medium positive-η searches

The native positive-η scoring path can retain 256 recent recipient
vectors on eligible species trees with 63–510 nodes. The table
uses immutable inside-row tokens and accounts for storage within
the inside-cache byte allowance. Two misses use the paired recipient
pass. A single miss uses the ordinary one-row pass, and equal
tokens can share a vector. The independent likelihood verifier
continues to score its own recipient vectors.

The Shirokane prototype comparisons use 253-copy Simulation inputs
with 125 species. The GTR+R4 alignment has 768 columns and the
LG+R4 alignment has 256. Each pair ran on the same eight pinned
physical cores. Both arms reached the seven-round ceiling and
agreed exactly on the fitted model, rooted tree with branch
lengths, trace, likelihood and RF.

| Model | Job | Evaluations | Wall s | Process CPU s | Peak RSS MiB | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135226972 | 873,238 | 171.48 → 149.59 | 541.67 → 466.90 | 455.68 → 459.12 | 24 |
| LG+R4 | 135226977 | 801,736 | 143.13 → 131.69 | 410.14 → 349.81 | 550.11 → 557.62 | 38 |

The DNA pair ran baseline first and the protein pair ran candidate
first. Other activity was 1.83 → 1.45 and 1.48 → 1.66 equivalent
pinned cores, respectively. Recipient-vector computations fell
from 54.63 to 19.66 million on DNA and from 54.92 to 19.62
million on protein. Recorded recipient time across workers fell
from 135.96 to 73.76 seconds and from 112.78 to 48.94 seconds.

The integrated implementation reserves optional table storage
before choosing the cached path. A 65-copy, 32-species regression
compares multiple roots and η values with both an independent
scorer and a cache-constrained optimized scorer. It checks exact
agreement with the latter and fewer recipient computations.

The integrated executable reproduced both seven-round endpoints
on eight physical Xeon 6966P-C cores. Candidate-first DNA and
baseline-first protein pairs had greater other-core activity in
the candidate arms (1.50 → 2.27 and 1.99 → 2.45, respectively).

| Model | Job | Wall s | Process CPU s | Peak RSS MiB | Recipient time across workers s |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135230860 | 125.17 → 116.88 | 392.73 → 332.80 | 447.21 → 453.96 | 113.75 → 53.37 |
| LG+R4 | 135230865 | 147.75 → 133.74 | 416.97 → 353.86 | 549.71 → 556.79 | 115.59 → 50.18 |

The same integrated implementation also reached ordinary stopping
on both simulations on eight pinned EPYC 9654 cores. Both arms
matched exactly on fitted models, rooted trees with lengths, all
ordered search steps, evaluation counts and RF to truth. The DNA
pair ran baseline first and the protein pair ran candidate first.
Other pinned activity was 1.24 → 1.53 and 1.42 → 1.34 equivalent
cores, respectively.

| Model | Job | Evaluations | Wall s | Process CPU s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135229272 | 4,115,932 | 725.19 → 682.34 | 2649.80 → 2373.38 | 470.34 → 476.27 | −118486.93821461417 | 18 |
| LG+R4 | 135229277 | 4,317,117 | 995.37 → 970.73 | 3534.10 → 3301.61 | 573.96 → 579.50 | −77830.2756472904 | 18 |

Matched search ceilings of 340 seconds for GTR+R4 and 450 seconds
for LG+R4 returned verified partial results in jobs 135232265 and
135232267. The two arms returned identical scores, models and
trees in each pair. Work increased from 2,766,915 to 2,828,635
evaluations for GTR+R4 and from 2,706,716 to 2,823,452 for LG+R4.
RF to truth was 18 and 30, respectively. Whole time, including
verification, was 341.76 → 341.74 and 452.43 → 452.41 seconds.

The integrated build passed 111 Mac Release/reference tests, 78
GNU tests and both focused Mac sanitizer tests. Verified Mac and
GNU standing runs matched all scientific outputs, including
every fitted aioi state.
[Standing comparison](../five_method_comparison.md)

The signed commands, input and executable digests, CPU placement,
phase measurements and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
