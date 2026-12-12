# Eight site workers for medium FreeRate fits on Linux AArch64

The ordered GCC 13 Release build now partitions individual model trials
over contiguous site ranges on the synchronous double CPU backend. An
eligible scalar GTR+R4 or LG+R4 trial needs eight requested workers,
250–499 tips, at least 256 patterns and at least a million
node × pattern × state entries. Batched gradients retain their own
workspaces. Branch verification also requires at least 400 tips, two
million tip × pattern × state entries and five dirty operations.
Both paths leave scale accumulation and the final root fold in the
owner's original order. Explicit CPU or memory budgets, blocked patterns
and unsupported floating-point environments exclude this optimization.
The Apple thresholds are unchanged.

## Fixed evaluation count

Shirokane build 135447605 compared `1f14109e` and the integrated source
and test changes on Neoverse-N1, GCC 13.2. Each input used eight pinned
cores in a single allocation, in baseline, candidate, candidate, baseline
order. The CLI ran DTLX ML with automatic η, all roots, seed 0,
screened sequence initialization and adaptive radius-four SPR staging.
All eight runs stopped at 45,000 evaluations within the 300 s ceiling.
These are partial searches on empirical OG0000068. They do not measure
time to convergence.

| Task | Model | Sites / patterns | Mean wall s | Saved | Mean process CPU s | Max RSS MiB | Other busy cores |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135447607.11 | GTR+R4 | 1,389 / 1,315 | 72.44 → 54.08 | 25.3% | 78.8 → 95.1 | 956.6 → 957.6 | 3.6 → 3.8 |
| 135447607.12 | LG+R4 | 463 / 462 | 148.25 → 98.98 | 33.2% | 138.0 → 151.2 | 1,596.4 → 1,597.0 | 3.5 → 3.6 |

The candidate finished sooner in both orders for both models. Mean
model fitting fell from 51.19 to 33.37 s on DNA and from 84.36 to
46.65 s on protein. Branch time fell from 12.28 to 11.43 s and from
37.97 to 24.89 s respectively. The elapsed time savings cost 20.8%
and 9.6% more process CPU time. Peak RSS is the largest GNU time
measurement. Competing CPU activity on the assigned cores is estimated.
The repeats share a host within each model.

All four matched pairs had identical likelihood components, fitted
diagnostics, branch-labelled trees and ordered traces. The joint ML
objectives were −76876.76566609959 and −44742.76010164358. Unrooted RF
within pairs was zero. RF to the initial tree was 4 and 78 respectively.
The 401- and 493-tip checks and 253-tip ordinary stops were still queued.
The [earlier prototype](linux-medium-freerate-20261213.md) has independent
results on additional inputs.

## Separate x86-64 ordinary stop

Task 135400924.17 tested deferred branch partials in `04d431c6` against
`830cf5c0` on eight Xeon 6966P-C cores. For OG0000043, 493 tips and
1,569 DNA sites under GTR+R4, both searches stopped after two small
unrestricted SPR rounds and 95,769,735 evaluations. The 21,600 s and
trillion-evaluation limits did not bind. Wall time fell from 13,856.37
to 9,503.14 s (31.4%), CPU from 22,130 to 16,854 s and peak RSS from
1,519.8 to 1,519.3 MiB. Both averaged 3.1 other busy cores. The single
pair matched on fitted parameters, traces, labelled trees, joint ML
(−102057.761635871) and RF to start (824). The protein pair was pending.
This change predates the ARM work.

The [measurement records](arm-medium-site-workers-20261213.json) include
the input, patch, executable and output hashes, arguments and individual
timings. Neither experiment changes the published-version comparison.
