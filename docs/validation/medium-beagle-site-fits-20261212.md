# Eight-way pruning during individual FreeRate fit evaluations

The 0.1.57-dev DTLX profile on 253 simulated tips spent 101.6 s
(GTR+R4) and 109.4 s (LG+R4) in sequence parameter fitting on Shirokane.
Line searches and the final bounded scalar fits accounted for 62.3 s
and 84.2 s of those times. Other phases overlap across workers. These
times locate work in the published build. The performance tests below
are separate, local runs.

## Implementation

A single trial can split BEAGLE pruning over eight contiguous site
ranges. Each range receives the full ordered list of pruning operations,
and writes its own partials and scale factors. Root scaling and
likelihood accumulation still run in their original order. Gradient
evaluations retain the existing independent trial workspaces. They
never launch nested site teams.

The new path requires an ordered AppleClang 21 arm64 build and the
tested synchronous double CPU implementation. It applies to a rooted,
flat-scale GTR+R4 or LG+R4 fit requesting eight threads with 400–499
tips, at least 256 patterns and at least two million tip × pattern ×
state entries. An explicit memory or CPU budget, a nonstandard
floating-point environment or unavailable worker resources keeps the
serial pruning path. Existing fixed-tree band, class and topology
algorithms retain their own eligibility rules.

## How the size limit was chosen

We tested two separate changes. On the 253-copy simulations, extending
branch-profile workers to Apple silicon increased mean wall time from
11.07 to 12.16 s for DNA and 15.47 to 15.75 s for protein. We dropped
that change.

The first model-fit prototype reduced the 253-tip mean wall from 8.31
to 7.35 s (DNA) and 16.66 to 15.42 s (protein). The broader integrated
trial then took 7.81 → 8.01 s and 8.23 → 11.51 s for DNA in opposite
orders. Protein took 17.30 → 15.95 s and 23.27 → 18.39 s. Host load
varied substantially during the repeat, including one 29.59 s protein
baseline. The final policy keeps both 253-tip workloads on their
existing path. The cutoffs are conservative estimates based on the
tested sizes.

On real OG0000068 (400 tips), the first prototype took 23.13 → 22.04 s
for GTR+R4 and 36.92 → 31.46 s for LG+R4. Reversing the order with the
broader integrated trial gave 14.94 → 12.33 s and 38.46 → 32.03 s.
The first LG prototype raised peak RSS from 1,704 to 2,642 MiB.
Those screening measurements are kept separate from the final build.

## Final implementation on empirical data

The baseline was f6cb57e9. The final comparison used CMake Release,
AppleClang 21, the same BEAGLE CPU libraries and eight requested
threads on a Mac with an Apple M2 Max. Each DTLX run used the same
Triphyophyllum input, initial tree, fitted rates and η, all roots,
screened sequence seed, and radius-four adaptive SPR. We used a
45,000-evaluation ceiling and a 950 s safety limit. These are
fixed-work comparisons. No run here estimates the time to convergence.

OG0000068 used two runs per binary in ABBA order for DNA and BAAB for
protein, with A denoting the baseline. OG0000043 was held out until
the eligibility rule was fixed. Its single pair per model used
opposite orders. Times are means in seconds, and RSS is the largest
process peak in each arm, in MiB. The arrows run from baseline to
candidate. Host scheduling was uncontrolled. Single-pair results
are descriptive.

| OG | Tips | Model | Sites / patterns | Evaluations | Wall s | Time saved | Fit s | CPU s | Peak MiB | Joint lnL | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| OG0000068 | 400 | GTR+R4 | 1389 / 1315 | 45,000 | 16.760 → 14.315 | 14.6% | 10.78 → 8.55 | 30.735 → 37.800 | 1424.3 → 1589.6 | -76876.755026 | 4 |
| OG0000068 | 400 | LG+R4 | 463 / 462 | 44,999 | 38.800 → 31.265 | 19.4% | 18.55 → 11.18 | 58.00 → 65.62 | 2605.6 → 1924.7 | -44742.812272 | 78 |
| OG0000043 | 493 | GTR+R4 | 1569 / 1565 | 44,999 | 20.46 → 18.52 | 9.5% | 7.98 → 6.06 | 33.04 → 37.35 | 1498.2 → 1740.9 | -114013.629893 | 2 |
| OG0000043 | 493 | LG+R4 | 523 / 523 | 44,999 | 77.09 → 66.80 | 13.3% | 24.91 → 13.90 | 102.92 → 111.64 | 2523.1 → 2512.4 | -65570.234281 | 8 |

Whole-command CPU increased by 8.5–23.0% across these four conditions.
Peak RSS increased on both DNA inputs. The comparison favors lower
wall time for threaded runs. The data do not establish a reduction in
CPU cost, memory use, or time to an ordinary stop. All four endpoints
still had η = 0 at the evaluation ceiling.

Every paired branch-labelled tree and search trace matched byte for
byte. The sequence and reconciliation components, fitted model, Q
matrix, diagnostics and counts also matched. RF between paired trees
was zero. RF to the starting tree measures movement on these empirical
inputs. Neither OG has a known true tree.

The final Release build passed 111/111 reference-enabled CTests.
The installed executable passed the [five-method check](../five_method_comparison.md).
All 560 rows matched the prior scientific results. The CLI measurements use a separate cohort.

[Commands, executable and input digests, run order, timings and validation](medium-beagle-site-fits-20261212.json)
