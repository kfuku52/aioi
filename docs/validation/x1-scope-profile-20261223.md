# Distinguishing copy-tree shape from mixed-species X1 support

## What changed

The default again fits a single eta on all copies. Restricting a family
to one mapped species removes a species comparison but leaves information
about the copy tree. A three-copy triplet under pure terminal duplication
has the same likelihood for every eta. With four copies, the probability
at eta one divided by the probability at eta zero is 2 for a balanced
tree and 0.75 for a comb. Both outcomes are possible under duplication
alone.

The optional `--x-scope-profile on` diagnostic fits different eta values
for parents subtending one mapped species and parents subtending two or
more. It groups by the union of species before choosing which child
rotates. This leaves the forward normalizer intact. Mixed clades can
contain just two species or overlapping sets, and a within-species clade
need not describe a process confined to the terminal species branch.
Neither label identifies a biological mechanism.

We tested the inverse recursion against independent forward enumeration
over all 945 rooted binary trees on six labelled copies from three species
at seven rate pairs. The comparison used the summed DTL probability for
each latent tree, nonzero transfer and loss, and incomplete detection in
one species. Every forward row summed to one within 1e-12. Log likelihoods
agreed within 1e-9. Equal eta values recover the existing single-rate fit.

## How to interpret the profile

The tree, root, D/T/L, origin and observation model stay fixed. Only
the unpenalized reconciliation term is profiled. We first replay the
primary eta on the diagonal within 1e-7 log units. Separate one-dimensional
fits cover that diagonal and both axes. The two-dimensional search retains
all three incumbents, evaluates a 5 by 5 grid including endpoints, then
refines the best pair with up to eight alternating bounded maximizations.
An improvement of at most 1e-8 ends refinement. A coordinate whose five
grid scores at the fitted other coordinate differ from the retained score
by at most 1e-8 is reported as null. This numerical test cannot certify
identifiability or a global maximum. See the [JSON contract](../file_formats.md#optional-x1-scope-profile).

The diagnostic does not reoptimize roots, D/T/L or topologies, change
search acceptance, or decode two-rate histories. Using more parameters can
increase the conditional score by construction. A gain is descriptive.
There is no significance test, biological event assignment or claim of
improved RF accuracy here.

## Triphyophyllum

We replayed the [archived 0.1.57-dev fits](x1-species-20261223.md#triphyophyllum-check)
with the installed 0.1.59-dev executable. We verified input hashes and
scored the same rooted gene trees and rates with the diagnostic both on
and off. All 20 primary scores and output objects matched between modes.
Reconciliation scores reproduced the archives within 1e-7. The 40 records
and two single-species ML refits passed the run schema.

All eta estimates use the diagnostic. The last two columns subtract the
shared-rate or within-only maximum from the split score, in natural log
units. A dash marks an absent coordinate.

| OG | Tips | Species | Model | Shared | Within | Mixed | Gain over shared | Gain over within only |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| OG0000035 | 600 | 1 | GTR+R4 | 1.000 | 1.000 | — | 0.000 | 0.000 |
| OG0000035 | 600 | 1 | LG+R4 | 1.000 | 1.000 | — | 0.000 | 0.000 |
| OG0000038 | 524 | 12 | GTR+R4 | 0.756 | 0.867 | 0.243 | 1.558 | 1.247 |
| OG0000038 | 524 | 12 | LG+R4 | 1.000 | 1.000 | 0.684 | 0.029 | 1.893 |
| OG0000042 | 502 | 24 | GTR+R4 | 0.000 | 0.452 | 0.000 | 1.752 | 0.000 |
| OG0000042 | 502 | 24 | LG+R4 | 0.343 | 0.906 | 0.000 | 8.994 | 0.000 |
| OG0000043 | 493 | 3 | GTR+R4 | 1.000 | 1.000 | 1.000 | 0.000 | 2.392 |
| OG0000043 | 493 | 3 | LG+R4 | 1.000 | 1.000 | 1.000 | 0.000 | 5.351 |
| OG0000050 | 457 | 19 | GTR+R4 | 0.029 | 0.740 | 0.000 | 6.448 | 0.000 |
| OG0000050 | 457 | 19 | LG+R4 | 0.020 | 1.000 | 0.000 | 7.330 | 0.000 |
| OG0000056 | 434 | 10 | GTR+R4 | 0.176 | 1.000 | 0.000 | 6.072 | 0.000 |
| OG0000056 | 434 | 10 | LG+R4 | 1.000 | 1.000 | 1.000 | 0.000 | 4.828 |
| OG0000057 | 431 | 23 | GTR+R4 | 0.199 | 0.970 | 0.081 | 8.848 | 2.354 |
| OG0000057 | 431 | 23 | LG+R4 | 0.350 | 1.000 | 0.034 | 12.108 | 0.158 |
| OG0000065 | 407 | 10 | GTR+R4 | 1.000 | 1.000 | 0.554 | 0.143 | 1.305 |
| OG0000065 | 407 | 10 | LG+R4 | 1.000 | 1.000 | 0.000 | 2.004 | 0.000 |
| OG0000067 | 401 | 2 | GTR+R4 | 1.000 | 1.000 | 1.000 | 0.000 | 10.386 |
| OG0000067 | 401 | 2 | LG+R4 | 1.000 | 1.000 | 1.000 | 0.000 | 10.520 |
| OG0000068 | 400 | 22 | GTR+R4 | 0.134 | 0.757 | 0.108 | 3.576 | 6.122 |
| OG0000068 | 400 | 22 | LG+R4 | 0.104 | 1.000 | 0.070 | 9.028 | 2.921 |

Of 18 multi-species fits, 13 gained more than 1e-6 over shared eta and
six fitted a mixed eta of zero. In both OG0000042 fits the profile
attributed the gain entirely to within-species rotations. OG0000067
reached both upper endpoints with just two represented species.
For OG0000035 the new default reproduced the earlier
[unrestricted ML refits](x1-species-20261223.md#single-species-sensitivity)
including eta one and the same fitted scores and model parameters.
Neither conversion tracts nor true event counts are known for these OGs.

## Null and positive controls

Reproduce the registered [suite](../../benchmarks/generax/x1_scope_calibration_20261223.json)
from the repository root with a new output file.

```sh
python3 benchmarks/generax/x1_scope_calibration.py --aioi build/aioi --output x1.csv --workers 4
```

All 1,800 random cases and eight deliberate tree shapes completed.
The simulator draws ordered latent trees conditional on per-species
copy counts under undated D=0.1, T=L=0, complete detection and uniform
origin on (A,B). Within a terminal branch all ordered binary trees with
the given count have equal probability. When both species are present,
the ancestor can speciate or duplicate into two lineages that each
reach both species. The two-species controls reuse latent trees for each
pair of counts and replicate. The forward X1 simulator skips a consumed
child and recurses into its two children and their sibling.

We scored the generated rooted tree with true D/T/L, using a constant
four-base placeholder sequence per tip. Fixed eta 0.5 in the initial
evaluation keeps the diagonal feasible. We then decoded with the
re-estimated shared eta, fixed roots and 256 support draws. At zero eta
both X counts are exactly zero. Each count below refers to trees out of
200 with a gain above 1e-6 or at least one reported X. The 0.35 support
cutoff concerns a particular feature given the fitted model. It does
not control the probability of any false call in a family.

| Copies A / B | True within / mixed | Shared gain over no X | Split gain over shared | Representative X | Supported X | Within eta reported | Mean mixed eta |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 / 0 | 0 / — | 37 | 0 | 37 | 0 | 200 | — |
| 16 / 0 | 0 / — | 102 | 0 | 91 | 89 | 200 | — |
| 64 / 0 | 0 / — | 75 | 0 | 50 | 43 | 200 | — |
| 256 / 0 | 0 / — | 95 | 0 | 11 | 10 | 200 | — |
| 16 / 16 | 0 / 0 | 0 | 13 | 0 | 0 | 36 | 0.000 |
| 32 / 32 | 0 / 0 | 0 | 29 | 0 | 0 | 88 | 0.000 |
| 32 / 32 | 0.6 / 0 | 0 | 44 | 0 | 0 | 88 | 0.000 |
| 32 / 32 | 0 / 0.6 | 200 | 68 | 200 | 200 | 68 | 0.585 |
| 32 / 32 | 0.6 / 0.6 | 200 | 68 | 200 | 200 | 68 | 0.581 |

Of the 800 single-species nulls, only two gained more than two log units
over no X. The four balanced shape controls (4, 16, 64 and 256 copies)
all reached eta one. The four combs all reached zero. At 256 copies the
balanced tree gained 29.805 log units. The shape controls were chosen
deliberately and do not contribute to the random null frequencies.

With 32 copies per species and mixed eta zero, the within coordinate
was flat in 112/200 trials for both true within values. A positive
within estimate occurred in 29/200 nulls and 44/200 within-only controls.
When mixed eta was 0.6 all 400 trees had zero probability at eta zero
under the imposed absence of transfer and loss. This makes discrimination
unusually easy. These controls exclude sequence and tree-estimation error,
uncertain roots and rate fitting. They do not calibrate an operational
cutoff for real OGs. We retain the diagnostic as opt-in and keep the
primary model and reporting threshold separate from these comparisons.
