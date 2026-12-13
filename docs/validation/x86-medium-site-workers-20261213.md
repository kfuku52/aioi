# Medium FreeRate fits and branch verification on eight x86-64 cores

The Linux GCC 13 Release build can now split scalar model trials and
branch verification over eight ranges of sites. This extends the
[ARM implementation](arm-medium-site-workers-20261213.md) to synchronous
scalar DNA and AVX20 protein BEAGLE on supported x86-64 builds. The
limits on work per trial, thread count, budgets and ordered arithmetic
are unchanged. Pattern workers handle independent partials. Scale
accumulation and root reduction retain their original order.

The [Shirokane records](x86-medium-site-workers-20261213.json) include
input, executable, patch, tree and trace hashes, arguments and individual
measurements. Each comparison shared eight pinned physical cores with
GCC 13.2, double CPU BEAGLE and seed 0. DTLX ML ran with automatic η,
all roots, a screened start and adaptive radius-four SPR staging.
Protein used SPR batching. Wall and process CPU seconds are means,
peak MiB is the largest per-process GNU time RSS, and other busy
cores estimate competing CPU activity. RF is unrooted distance to
truth on simulations and to the starting tree on empirical inputs.

## Single-model trials

Build 135447635 applied the ARM and x86 fit changes over `1f14109e`.
The ARM code in `aed760e0` is inactive on these Xeons. All 14 paired
comparisons matched on fitted parameters, objective components, labelled
tree, diagnostics and ordered trace. Pairwise RF was zero.

### Ordinary stops on 253 simulated gene copies

One pair per model ran to two small unrestricted SPR rounds, below
6,800 s and a trillion evaluations. DNA used 3,999,221 evaluations
with joint objective −118486.93821461417. Protein used 4,164,375
with −77830.2756472904. Fit time fell from 102.41 to 62.62 s on DNA
and 125.92 to 109.22 s on protein. Both candidates saw lighter
competing load, so the size of the full-run gain remains uncertain.
At 253 tips the second change below cannot activate.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other busy cores | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135447644.0 | 253 | GTR+R4 | 326.90 → 285.27 | 12.7% | 693.9 → 707.2 | 447.8 → 448.1 | 2.7 → 2.3 | 18 |
| 135447646.0 | 253 | LG+R4 | 637.97 → 602.39 | 5.6% | 1,272.9 → 1,313.1 | 605.4 → 610.2 | 2.5 → 2.1 | 18 |

### Empirical inputs at a 45,000-evaluation ceiling

Each input ran baseline, candidate, candidate, baseline. The two
pairs cover both orders on one host. All searches stopped at the
evaluation budget with 44,999 or 45,000 calls and a 300 s wall
ceiling. Each pair consumed identical evaluations. Both orders were
faster on every input, at the cost of 1.9–23.2% more mean CPU time.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other busy cores | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135447637.11 | 400 | GTR+R4 | 21.22 → 18.96 | 10.7% | 41.1 → 50.7 | 955.9 → 956.9 | 1.4 → 1.4 | 4 |
| 135447637.12 | 400 | LG+R4 | 38.90 → 29.71 | 23.6% | 61.6 → 66.9 | 1,568.9 → 1,570.8 | 1.7 → 1.6 | 78 |
| 135447639.7 | 401 | GTR+R4 | 39.19 → 28.41 | 27.5% | 78.2 → 79.7 | 1,086.3 → 1,086.4 | 2.8 → 2.0 | 6 |
| 135447639.8 | 401 | LG+R4 | 49.68 → 38.16 | 23.2% | 78.9 → 83.5 | 1,698.2 → 1,698.5 | 0.8 → 0.6 | 84 |
| 135447642.17 | 493 | GTR+R4 | 26.05 → 21.54 | 17.3% | 47.7 → 49.0 | 1,386.0 → 1,386.0 | 1.9 → 2.0 | 2 |
| 135447642.18 | 493 | LG+R4 | 77.65 → 71.28 | 8.2% | 111.4 → 133.2 | 2,180.0 → 2,181.4 | 2.3 → 2.2 | 8 |

## Additional branch verification workers

Build 135488350 used the exact fit-only executable above as baseline.
The integrated likelihood source matches the measured candidate byte
for byte. Its build-specific tests required eight workers for both
eligible 401-tip fixtures. The portable tests now take the AVX20
build option into account. The 400- and 493-tip families used the
same paired design and evaluation ceiling. Across all eight pairs the
fitted states, diagnostics, likelihoods, labelled trees and ordered
traces were identical, with RF zero. Branch time at 493 tips fell
from 8.89 to 6.19 s for DNA and 17.57 to 9.71 s for protein.
Mean CPU rose 2.3–5.1%. Competing load varied, especially on the
493-tip protein input. The two experiments used different allocations.
Their percentage savings cannot be added. Integrated empirical
ordinary-stop checks were submitted separately.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other busy cores | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135488352.11 | 400 | GTR+R4 | 19.79 → 18.94 | 4.3% | 52.5 → 53.9 | 958.7 → 956.0 | 2.1 → 1.3 | 4 |
| 135488352.12 | 400 | LG+R4 | 32.16 → 29.23 | 9.1% | 68.5 → 70.1 | 1,574.7 → 1,573.7 | 1.9 → 2.2 | 78 |
| 135488353.17 | 493 | GTR+R4 | 23.33 → 21.32 | 8.6% | 53.3 → 55.1 | 1,386.0 → 1,387.5 | 1.6 → 1.8 | 2 |
| 135488353.18 | 493 | LG+R4 | 49.15 → 41.19 | 16.2% | 97.3 → 102.3 | 2,177.5 → 2,176.1 | 1.6 → 1.0 | 8 |

## Follow-up on earlier commits

These results extend [the previous measurements](arm-medium-site-workers-20261213.md)
and are independent of the new x86 change.

* ARM build 135447605 for `aed760e0` used the same short-search
  design at 401 and 493 tips. The two 253-tip pairs had ordinary stops
  under a 21,600 s limit. Both reached RF 18 to truth. CPU increased
  2.7% on DNA and 1.0% on protein at ordinary stops.
* On x86-64, job 135400924.18 tested deferred branch partials in
  `04d431c6` on one 493-tip protein pair. Both reached ordinary stops
  in 15,644,109 evaluations with joint objective −62241.57886692813,
  below 21,600 s.

All 11 additional pairs matched on labelled trees, fitted diagnostics,
objective components and ordered traces. Pairwise RF was zero.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other busy cores | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135447610.7 | 401 | GTR+R4 | 202.76 → 135.67 | 33.1% | 142.6 → 164.6 | 1,091.2 → 1,091.9 | 5.4 → 5.2 | 6 |
| 135447610.8 | 401 | LG+R4 | 228.69 → 146.11 | 36.1% | 203.3 → 223.8 | 1,705.8 → 1,706.4 | 3.4 → 3.4 | 84 |
| 135447612.17 | 493 | GTR+R4 | 45.52 → 35.55 | 21.9% | 85.1 → 102.3 | 1,391.6 → 1,392.2 | 1.0 → 0.5 | 2 |
| 135447612.18 | 493 | LG+R4 | 263.99 → 178.95 | 32.2% | 214.3 → 230.9 | 2,234.3 → 2,235.1 | 3.6 → 3.5 | 8 |
| 135447615.0 | 253 | GTR+R4 | 1,369.82 → 1,195.98 | 12.7% | 1,708.0 → 1,753.7 | 459.0 → 464.9 | 3.4 → 3.3 | 18 |
| 135447616.0 | 253 | LG+R4 | 1,468.53 → 1,378.15 | 6.2% | 3,308.7 → 3,341.5 | 613.7 → 613.9 | 0.5 → 0.4 | 18 |
| 135400924.18 | 493 | LG+R4 | 4,659.92 → 4,289.65 | 7.9% | 8,566.0 → 8,177.5 | 2,302.8 → 2,302.6 | 2.4 → 2.5 | 740 |
