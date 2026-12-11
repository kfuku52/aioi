# Parallel protein branch updates on Linux AArch64

When a fitted branch changes, Aioi rebuilds the affected inside
rows from the bottom of the tree toward the root. Eligible GCC 13
Linux AArch64 Release builds split each non-cherry row across
contiguous site intervals using the existing ordered pruning
kernel and persistent branch workers. A worker computes a repeated
pattern locally when its representative is in another interval.
Two-tip rows keep the original one-hot shortcut. The wider
frontier is accepted only when the existing bounded observation
workspace can hold the needed rows. It excludes explicit memory plans.

## Measurements on Shirokane

Kew 4.0 locus 4471 is a real 10,000-tip alignment with 472 amino-acid
columns. Simulation X1 A has 10,000 gene copies and 768 amino-acid
columns. The Kew runs used sequence-only LG+R4. X1 A used LG+R4
DTLX, fixed positive η and ML fitting of the sequence model and
branch lengths. Each pair shared physical cores, inputs, seed and
evaluation ceiling. The fitted parameters, score components, tree
bytes and ordered search traces matched. The true Kew topology is
unknown. All arms in each Kew comparison had RF 0 between their
final trees.

| Job | Input and comparison | Evaluations | Wall s | Native row preparation s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135263434 | Kew, inline serial → narrow sliced prototype | 120,000 | 203.98 → 146.57 | 179.86 → 122.54 | 3495.44 → 3496.00 |
| 135265260 | Kew, narrow → wide prototype, eight assigned cores | 120,000 | 147.13 → 52.80 | 122.92 → 28.57 | 3496.00 → 3496.22 |
| 135265261 | Kew, narrow → wide prototype, 16 assigned cores | 120,000 | 146.33 → 51.42 | 122.27 → 27.45 | 3496.00 → 3496.19 |
| 135263433 | X1 A, inline serial → narrow sliced prototype | 239,999 | 786.51 → 453.27 | 396.57 → 61.18 | 5530.91 → 5531.38 |
| 135266064 | Kew, serial → installed kernel, two repeats per arm | 120,000 | 203.26 → 56.63 | 179.48 → 32.66 | 3495.50 → 3496.19 |
| 135266065 | X1 A, serial → installed kernel, two repeats per arm | 239,999 | 655.70 → 323.93 | 395.82 → 63.19 | 5530.94 → 5531.31 |
| 135266066 | Simulation B protein, serial row prep → installed kernel | 120,000 | 106.26 → 54.20 | 71.23 → 19.03 | 2069.25 → 2069.69 |

The prototype remained limited to eight branch workers on the
16-core allocation. The minimum of two rows by itself showed
no repeatable speedup on Kew. Reusing the existing ordered
pruning kernel reproduced the narrow prototype on Kew and on X1 A
(135265262 and 135265097). The X1 A comparisons retained joint
log-likelihood −4269888.597625514 and unrooted RF 122 to the
latent gene tree. All runs stopped at the stated evaluation
ceilings during initialization.

The installed eight-core trials retained Kew sequence log-likelihood
−588317.1123596103 and Simulation B joint log-likelihood
−1345416.1931307493. Simulation B kept RF 120 to its generating
tree. Mean process CPU times were 203.11 → 186.30 seconds for
Kew and 701.58 → 668.01 seconds for X1 A. Simulation B used
128.25 → 129.03 process CPU seconds. The X1 A installed fit kept
joint log-likelihood −4269888.597625514 and RF 122. The native
standing comparison (135266067) matched all 560 scientific rows
and all 336 paired fitted aioi results and traces.

An initial integration build left the fast path disabled because
Shirokane adds an include directory to the compiler flags. The
build now accepts include paths while retaining the tested standard
Release floating-point options. The original measurements are
kept as control records. The corrected installed build passed
78 native CTests and the targeted tree-transfer replay. Mac had
111 reference CTests and completed the standing comparison.

## Sixteen-worker branch updates

The eligible protein branch path can use up to 16 workers. It
still uses a minimum of 24 site patterns per worker. Both arms
in each comparison ran on the same 16 physical cores. The first
two rows average two repeats, with maximum RSS per arm. The
installed check is one independent pair.

| Job | Input | Evaluations | Wall s | Native row preparation s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135266886 | Kew 4.0 locus 4471 | 120,000 | 49.53 → 41.74 | 25.75 → 17.77 | 186.71 → 213.13 | 3496.12 → 3496.69 |
| 135266887 | Simulation X1 A, DTLX | 239,999 | 306.95 → 287.74 | 56.89 → 39.53 | 648.58 → 698.77 | 5531.31 → 5531.81 |
| 135267407 | Kew 4.0 locus 4471, installed check | 120,000 | 49.71 → 40.66 | 25.90 → 17.21 | 187.99 → 212.68 | 3496.19 → 3496.69 |

The wider workspace preserved the same fitted parameters, likelihood
components, rooted tree bytes and search trace. X1 A retained RF 122
to its generating tree. The Kew tree comparison had paired RF zero.
The reported wall improvements came with higher total process CPU time.
The installed AArch64 build passed 78 CTests. The native standing
regression in job 135267408 matched all 560 scientific rows, including
336 exact paired fits, diagnostic records and search traces.

[Standing five-method comparison](../five_method_comparison.md)
