# Recurrent copying on a fixed rooted gene tree

RQ-04, RQ-06, RQ-11, RQ-17. For undated constant DNA DTLX,
`--conversion-profile recurrent` reports a conditional diagnostic.
`--conversion-search recurrent` selects by adding the same log marginal
ratio to ordinary joint likelihood. Both are optional. Use
`--conversion-mean-length` and `--conversion-distance` to set the mean
uncensored duration and residual distance (defaults 100 columns and 0.01).

Before the first column the process is in background. For L columns, a
background state starts a tract with probability 1 − 2^(−1/L) before
emitting the next column. This assigns prior mass 1/2 to no tract if
any pair is eligible. Choose uniformly among available scopes, then
uniformly among their directed pairs. Reuse the same terminal conditional
copy and ancestral midpoint graft emissions as the single-tract profiles.
An active tract continues with probability 1 − 1/mean_length. Otherwise
emit one background column before another start is possible. Sum over
final states without charging for an exit after column L. Tracts cannot
overlap. A new tract can use a different pair.

Forward log sums carry conditional expected start counts. Viterbi
backtracking reports one path with one-based inclusive coordinates.
Pair states persist across column blocks. Memory for forward states
scales with the number of directed pairs. There is no pair cap.
No eligible pair returns an explicit status and zero selection correction.
X remains a reconciliation event. C changes the sequence term and only
affects X indirectly through tree selection. Neither the number of
tracts nor an ancestral opportunity proves historical gene conversion.

## December 23 controls

Run `python3 benchmarks/generax/recurrent_conversion.py --aioi /path/to/aioi --directory new-dir`.
The [suite](../../benchmarks/generax/recurrent_conversion_20261223.json)
uses the six-tip JC genealogy and 384 columns from the ancestral controls.
Each replicate shares a background across four conditions. A localized
path requires the right number of tracts, correct donor and recipient
clades and at least 40 of 80 planted columns per tract.

| Planted | Runs | Mean posterior count | Exact MAP count | Localized paths |
|---|---:|---:|---:|---:|
| None | 200 | 0.116 | 200 | 200 |
| Terminal | 200 | 1.094 | 200 | 200 |
| Ancestral | 200 | 1.090 | 193 | 192 |
| Both | 200 | 2.068 | 193 | 192 |

Independent pruning and exhaustive hidden path enumeration on eight
columns, four terminal and two ancestral pairs agreed to 1e-9 for
JC, GTR+G4+I and GTR+R4 on log evidence, expected starts and no-C
probability. With no callable overlap the evidence ratio is one.

## Triphyophyllum DNA

Evaluated the [prior four-candidate NNI winners](conversion-search-20261223.md)
with the archived GTR+R4 and DTLX parameters and default tract settings.
All three run documents passed schema validation. Counts refer to inferred
intervals in one MAP path. These are fixed-tree fits without known truth.

| OG | Tips | Columns | Terminal MAP | Ancestral MAP | Mean tracts | log ratio to no C |
|---|---:|---:|---:|---:|---:|---:|
| OG0000035 | 600 | 1752 | 6 | 0 | 7.617 | 573.14 |
| OG0000042 | 502 | 1503 | 5 | 3 | 8.997 | 356.22 |
| OG0000065 | 407 | 1803 | 6 | 4 | 10.451 | 205.76 |

OG0000035 has only one represented species, so there are no internal
species clades eligible for the ancestral process. The undated midpoint
criterion does not establish temporal coexistence. Misalignment and
substitution heterogeneity can also produce strong local signals.
