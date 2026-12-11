# Reuse mapped-leaf observations in large positive DTLX searches

The large positive-eta search keeps deep clades in its ordinary inside
cache. Its omitted leaves can have the same observation when they map
to the same species. The backend now solves that observation once per
mapped species and rate generation. It gives each use a fresh leaf
token and retains the original join, rotation and cache order. The
numeric storage is limited to 32 MiB. Explicit memory plans use the
existing observation path.

## Isolated placement scoring

The X1 simulations have 10,000 gene copies and 1,000 species. X1 B
has 1,536 DNA columns and X1 A has 768 protein columns. The pca06
AArch64 replay scored 1,800 fixed positive-eta NNI placements on
each dataset. Both orders matched every value in the ordered
binary64 score array. One scoring worker ran on each two-core
allocation. Wall and process CPU are means across two observations
per arm. Reported RSS is the arm maximum.

| Job | Model | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135270936 | GTR+R4 | 85.73 → 80.13 | 85.72 → 80.13 | 202.31 → 220.63 |
| 135270937 | LG+R4 | 103.43 → 96.71 | 103.41 → 96.71 | 143.88 → 163.50 |

## Installed eight-core CLI

The production comparisons reached the same 1,200 evaluations
with fixed branches, substitution parameters, DTL rates and eta.
The paired likelihoods, fitted fields, conditional diagnostics,
branch-labelled trees, search traces and RF matched. Both result
archives and their member inventories were verified independently.
These are fixed-work partial endpoints.

| Job | Model | Wall s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135271436 | GTR+R4 | 200.09 → 194.69 | 141.74 → 137.64 | 2412.00 → 2431.44 | 126 |
| 135271438 | LG+R4 | 123.97 → 119.99 | 153.19 → 148.81 | 5266.25 → 5286.25 | 120 |

Other activity was 3.60 → 3.61 core equivalents on pca06 for
GTR+R4 and 0.65 → 0.60 on pca17 for LG+R4. The LG+R4 candidate
ran first. Structured solve counts fell from 182,499 to 160,250
and from 210,221 to 183,881, respectively. Native AArch64 passed
all 78 CTests in job 135271434.

The integrated macOS build passed all 111 CTests. The standing
comparison verified all 560 scientific rows and all 336 fitted
states and ordered traces. The one diagnostic field that changed
reports 72 additional accounted bytes for three backend cache
headers. Native job 135271442 verified those same 560 results,
336 fitted states and ordered traces and the corresponding
72-byte accounting change.

The installed GTR+R4 replay 135271440 also completed one full
NNI round at 19,997 evaluations with RF 126. Both arms accepted
the same move and reproduced the same fitted score, trace and tree.
Wall was 942.96 → 887.28 seconds, process CPU 971.50 → 916.32
seconds and peak RSS 2572.94 → 2592.12 MiB. Other activity was
0.73 → 0.49 core equivalents.
