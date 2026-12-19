# Parallel LG model fitting across a subtree boundary on Arm

## Scheduling

The eight-worker fit runs four rate categories on each side of
a subtree cut in an eligible balanced protein tree. Previously
each set of four workers visited the entire tree for half of
the patterns. A single pattern layout allows the two groups to
share a transition schedule. The cut worker supplies one row
buffer to its partner in the same category. The partner waits
before evaluating the ancestors. The class order within the
root likelihood and the arithmetic within each row are unchanged.

This extends the existing x86 subtree schedule to a Linux AArch64
GCC 13 Release build with the default FP control register. The
compact pattern workspace must have at least 8,192 tips and 128
patterns, 20 states and eight requested workers. A subtree must
account for 36–64% of nodes in the initial screen. The cost model
requires the ancestor chain to take at most 2% of total work and
the estimated critical path to take less than 60%. Other shapes
keep their original two pattern bands.

## Simulations

The [run manifest](../../benchmarks/streamed_spr/subtree_fit_20261220.json)
identifies input hashes, arguments and source overlays.
B AA has 256 amino acids and X1 A AA has 768, each with 10,000
tips from 1,000 species. The fixed-root LG+R4 DTLX searches start
from the supplied topology, estimate branch lengths and fit model
parameters. The 450,000-evaluation ceiling stops each run during
the initial η = 0 search. The other limits are 4,300 seconds and
100,000 rounds. These timings cover initialization, fitting work
up to the stop, and finalization.

A denotes the original pattern bands, B the candidate. Each pair
ran sequentially on the same eight bound Neoverse-N1 cores on
Shirokane on December 20, 2026 JST with GCC 13.2 Release and
aioi 0.1.57-dev. Other cores estimates concurrent load on those
cores. Peak MiB measures each process's maximum resident set.

### Initial search

Build 136555531, 3/3 pairs verified. Binary prefixes `0a270e6c2ed26ecf` → `15665df88048ac7a`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136555532.1 | B AA | AB | 368.07 → 258.35 | 1,424.63 → 1,013.95 | 237.36 → 116.15 | 2,087.25 → 2,085.56 | 0.66 → 0.53 | -1,319,680.24927477 | 66 | 0 |
| 136555535.2 | B AA | BA | 300.66 → 237.81 | 1,416.95 → 1,007.63 | 149.14 → 94.93 | 2,087.25 → 2,085.56 | 1.15 → 0.72 | -1,319,680.24927477 | 66 | 0 |
| 136555536.3 | X1 A AA | AB | 703.18 → 676.51 | 3,058.52 → 2,394.54 | 424.45 → 414.49 | 5,553.31 → 5,557.44 | 0.28 → 0.53 | -4,229,383.14928002 | 122 | 0 |


For the verified pairs both arms returned identical trees including
branch lengths, fitted models, ordered traces and likelihoods. RF
is the unrooted split distance. Each distinct endpoint was evaluated
independently with the reference scorer. The largest absolute
difference was 4.66e-09 log units. The B replicates used opposite
execution orders. The fit took 237.36 → 116.15 s and 149.14 → 94.93 s.
Both CPU and wall time fell in both replicates. The evaluation cap
does not establish a time to convergence. Follow-up runs using the
same executable are tracked in the [ordinary ML study](ordinary-ml-10000-20261219.md).

## Verification

The Apple Release suite passed 113/113 tests with the Python
references enabled. A balanced 8,192-tip fixture with 129 sites
checks GTR+R4 and LG+R4 at one, three and eight workers, including
a zero rate, a repeated rate, ambiguous observations and a zero
edge. The Shirokane pilot passed 79/79 native tests. The fresh
[five-method run](../five_method_comparison.md) checked 560 scientific
records including 336 fitted states and ordered traces on the
Apple host. A brief concurrent single-process compilation overlapped
the latter correctness suite. The speed measurements are from
Shirokane.
