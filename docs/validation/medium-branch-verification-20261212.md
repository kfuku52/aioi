# Eight-way BEAGLE verification of branch lengths

After [deferring strict ancestors](flat-branch-defer-20261212.md),
the first 493-tip LG+R4 trial spent 9.80 s of 12.94 s of branch
optimization verifying proposed lengths. This change gives each of
eight workers the same ordered set of BEAGLE partial updates on a
disjoint contiguous pattern range. Scale accumulation, the root sum
and the acceptance threshold keep their existing order and precision.

The code uses the same synchronous CPU implementations and size gate
as the [medium model fit](medium-beagle-site-fits-20261212.md) on
Apple silicon. It requires eight requested threads, 400–499 tips, at
least 256 patterns and two million tip × pattern × state entries, four
FreeRate categories, four or twenty states and at least five partial
updates. The path excludes candidate views, pattern blocking, explicit
CPU or memory budgets and nonstandard floating-point settings. The
team is shared with eligible model fits. Its use during verification
is counted as branch work.

## Timing

Each pair used the same empirical alignment, start, species tree,
mapping, DTLX search and 45,000-evaluation ceiling as the preceding
experiment. We compared a fresh run of the preceding binary
(`04d431c6`) to the candidate, twice per binary in opposite orders.
The Mac had an Apple M2 Max and ran AppleClang 21 Release binaries
with the same BEAGLE libraries. Processes ran sequentially without CPU
pinning. The registered Triphyophyllum families were OG0000043 (493
tips) and OG0000068 (400 tips).

The table gives means in seconds and the highest process peak RSS
for each binary. Verification time is included in branch time. RF
measures distance from the initial tree. The paired RF was zero.
All 16 runs reached the evaluation ceiling with 44,999 or 45,000
evaluations and identical counts per condition. The 950 s wall limit
did not bind.

| Tips | Model | Wall s | Saved | CPU s | Peak MiB | Branch s | Verification s | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 493 | GTR+R4 | 12.29 → 11.14 | 9.4% | 30.77 → 32.70 | 1,610 → 1,559 | 4.23 → 3.06 | 2.38 → 1.25 | 2 |
| 493 | LG+R4 | 36.80 → 30.41 | 17.4% | 80.08 → 85.79 | 3,284 → 3,306 | 13.01 → 6.27 | 9.89 → 3.14 | 8 |
| 400 | GTR+R4 | 10.40 → 10.09 | 3.0% | 32.30 → 33.14 | 1,709 → 1,566 | 2.24 → 1.91 | 0.91 → 0.60 | 4 |
| 400 | LG+R4 | 21.77 → 18.67 | 14.2% | 54.76 → 57.62 | 2,415 → 2,066 | 7.65 → 4.57 | 4.80 → 1.74 | 78 |

Wall time decreased in both orders for all four conditions. Mean CPU
time rose by 2.6–7.1%. Maximum peak RSS rose by 22 MiB on 493-tip LG+R4
and fell on the other three inputs. Comparing the parent from the
earlier experiment to this build gives 63.37 → 30.41 s on 493-tip
LG+R4. Those endpoints were measured in separate series with a common
intermediate binary.

The [raw measurements and fingerprints](medium-branch-verification-20261212.json)
use the same normalization as the preceding experiment. Partial and
matrix counts on BEAGLE were unchanged. Both builds emitted the same
branch-labelled tree and search trace byte for byte in every condition.
The normalized CLI outputs, fitted rates, ML objectives and RF values
also matched the parent of the preceding experiment on these inputs.

The installed Mac binary passed all 560 [standing comparisons](../five_method_comparison.md).
The Release build passed 111 reference-enabled CTests. The branch test
now exercises uneven pattern ranges at 401 tips for both alphabets and
compares results after switching between four and eight workers. A
separate instrumented run confirmed eight active verification workers
for both models on this machine. The smaller benefit on 400-tip DNA
is based on two pairs. These timings measure a fixed evaluation ceiling
on Apple silicon. Linux experiments and ordinary stopping need separate
measurements.
