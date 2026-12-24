# LG survivors in unrestricted SPR

24 December 2026 JST · 0.1.61-dev · feaf16bb · M4/M6 experiment
AIOI_SPEC v0.3.0 RQ-04, RQ-05, RQ-08–12, RQ-16–18 and RQ-20

**The candidate won all six measured LG wall pairs.** On 174,000
placements, median paired wall time fell 21.61% on both the four-zero
resume tree and the positive start. The ratios differ before rounding.
SPR midpoint time fell 47.46% and 62.95%, respectively. Both output
trees and scores matched production within each case. The single DNA
control ran 0.285066249 s longer. Keep this experimental pending Linux
measurements.

## What changes

The [patch](../../benchmarks/streamed_spr/lg_survivors.patch) starts from
[adopted intervals](interval-adoption-20261224.md). Keep the fixed 64-edge
partition. The previous [DNA hierarchy](clade-hierarchy-20261224.md)
lost time on protein, even when it dropped more moves.

* An oversized or incomplete source clade previously left its stem open.
  On LG, check **just the attachment above this clade** if both endpoints
  pass the mask. Its inside vector is the join of the cut with the unchanged
  target subtree. This is one alternative of the existing envelope. Use the
  same eligibility, reduced ascent, conditioned summed DL likelihood, copy
  correction and rounding pad. The bound says nothing about grafts below
  the stem. Smaller complete groups retain the fixed walk. Nonfinite bounds,
  binding ranks, ties, exploratory ordinals and fitted replacements stay open.
* For large filtered eight-worker LG panels, cache disjoint postorder
  subtrees of 15–63 nodes, at most 256 MiB of full projections and path
  scales. Start at 120,000 moves and reuse within the immutable workspace,
  including shorter tails. This replaces the repeated-panel cache of up to
  8 GiB on this path. Only a complete measuring pass publishes the rows.
  A changed source or model gets a new workspace.
* On another measuring pass mark both children of every suppressed parent.
  This covers the stem and the surviving sibling whose children supply its
  unprojected row. In sparse scoring blocks also mark every remaining path
  step, including ancestors retained only for propagation. When summed path
  sizes fall below half the node count, skip the interior of any wholly
  unmarked region. Only its original full row can be read above it. Restore
  its scale as well during measurement. Compute midpoints only at marked
  nodes. A dense pass assigns complete independent regions to workers before
  processing the rest in site bands. Each worker uses all adjacent sites
  per region. The ordered native products and sums stay unchanged.
* When cuts outnumber workers, dispatch the longest estimated cuts first.
  Start with path size and then multiply surviving steps by elapsed cost
  per incoming step in the preceding block. A clock reading affects work
  assignment only. Each worker owns its scratch and each cut has one writer.
  Scores return in original block and move order. Deadline polls and
  canonical cursor charging stay in place.
* Retain the [isolated-zero](clade-zero-20261224.md) endpoint mask, positive
  source and fused matrix checks, reversal and split allowances and every
  site scale test. Any unsafe site opens the cut. Failed speculation still
  falls back before readout. The existing boundary and clade gates still
  exclude CPU budgets, explicit memory plans, short funding, unsupported
  rates and models. The [saved-rate DNA path](matrix-linux-20261224.md)
  is unchanged. No fitted parameter, model, CLI field or evaluation limit
  changes.

## Release CLI

Use the supplied sanitized inputs and the four argument arrays in
`linux.json` under `cli_plan_examples`, as in the
[Linux setup](clade-linux-20261224.md#reproduction-and-timing).
Verify SHA-256 before extracting regular files in an empty directory
with Python 3.12 tarfile data filtering. Use that directory as cwd.
Write `aa.json` and `dna.json` there as in the setup. Replace argv[0],
the three output paths and the evaluation cap only. Each prefix N has
cap N + 19,997. Keep the full supplied FreeRate parameters, labels,
complete detection, fixed root and parameters, T = η = 0, 8 threads,
one round, radius 0, branch optimization and batching off and 2,400 s
wall limit. LG has D/L 2.20077/1.564 and DNA 1.84687/1.1681.

R uses `resume-large-x1-a-aa` with four isolated zeros, P uses
`large-x1-a-aa` with positive lengths and D uses `large-x1-b-dna`.
These are fixed input trees, each with 10,000 tips and 1,000 species.
LG has 768 distinct patterns and DNA 1,536. The unrestricted stream contains
399,516,058 placements on R, 399,513,858 on P and 399,513,396 on D.
Time one process at a time
from before fork to wait4 with monotonic_ns. CPU is child user plus
system, peak is Darwin ru_maxrss in bytes. SPR is inclusive
`spr_midpoint_scoring` from the timing JSON. No core binding.
A is production and B is the patch. Exclude the initial BA warm-up
for each repeated case. Single controls give no stable speed estimate.

| Case N · order | Wall s A / B | CPU s A / B | SPR s A / B | Peak bytes A / B |
|---|---:|---:|---:|---:|
| R 174,000 BA warm | 27.242745291 / 23.290729625 | 49.379823 / 36.559459 | 13.167873667 / 5.0770655 | 7293272064 / 7295188992 |
| R 174,000 AB | 22.911188125 / 20.639502917 | 49.33507 / 37.906344 | 9.185842375 / 4.826455625 | 7293140992 / 7295680512 |
| R 174,000 BA | 26.880162333 / 21.072261875 | 48.476041 / 37.532486 | 9.695188542 / 5.262973292 | 7293632512 / 7297171456 |
| R 174,000 AB | 28.270556792 / 17.947618125 | 50.075744 / 37.189388 | 13.169938959 / 4.378217917 | 7292420096 / 7296466944 |
| P 174,000 BA warm | 20.612745125 / 18.279282042 | 45.935493 / 33.57854 | 7.52156875 / 3.075990291 | 7291584512 / 7290552320 |
| P 174,000 AB | 19.093952333 / 16.345497875 | 44.742805 / 32.933469 | 6.691636625 / 3.010699959 | 7291961344 / 7291224064 |
| P 174,000 BA | 17.132247875 / 12.35856475 | 46.44718 / 32.882848 | 7.256951 / 2.231300208 | 7292190720 / 7290404864 |
| P 174,000 AB | 16.737031959 / 13.119872417 | 45.700907 / 33.728896 | 5.875537208 / 2.176839917 | 7290896384 / 7292485632 |
| D 174,000 AB | 6.334428417 / 6.619494666 | 15.103124 / 14.930607 | 1.637218041 / 1.690000708 | 3396911104 / 3307208704 |
| R 660,003 BA | 33.705527917 / 20.313600667 | 88.932206 / 49.079694 | 21.992522125 / 8.436455834 | 9047195648 / 7430815744 |
| R 149,999 AB | 32.742121834 / 34.965050833 | 89.371465 / 90.226079 | 21.571629042 / 22.987549791 | 7125352448 / 7116308480 |

Median of the three within-pair B/A ratios, with negative changes indicating savings.

| Case | Wall B/A | Wall change | CPU change | SPR change | Wall wins |
|---|---:|---:|---:|---:|---:|
| R | 0.78393 | -21.61% | -23.17% | -47.46% | 3/3 |
| P | 0.78388 | -21.61% | -26.39% | -62.95% | 3/3 |

RF is raw rooted / unrooted split difference on identical leaf labels.

| Case · N | A / B drops | Joint | Sequence | Reconciliation | RF to truth | RF to start | Tree / trace SHA-256 prefixes |
|---|---:|---:|---:|---:|---:|---:|---|
| R 174,000 | 168,866 / 173,771 | -4221994.839689287 | -4196960.858045846 | -25033.981643441202 | 10 / 8 | 2 / 2 | `431221180a87` / `ffaae7a90ca0` |
| P 174,000 | 169,190 / 173,888 | -4368839.401830725 | -4343776.212014248 | -25063.189816477836 | 120 / 120 | 2 / 2 | `8b3100197ba8` / `9d4213b69378` |
| D 174,000 | 169,397 / 169,397 | -6977936.505329123 | -6952927.2789873155 | -25009.22634180715 | 126 / 126 | 2 / 2 | `2372a79786d9` / `6a96e5a39b64` |
| R 660,003 | 640,538 / 659,176 | -4221994.839689287 | -4196960.858045846 | -25033.981643441202 | 10 / 8 | 2 / 2 | `431221180a87` / `2b1b00c36325` |
| R 149,999 | 0 / 0 | -4221994.839689287 | -4196960.858045846 | -25033.981643441202 | 10 / 8 | 2 / 2 | `431221180a87` / `0e82ca08eec8` |

All 22 CLI invocations (13:10–13:18 JST) gave the intended partial
result, exit 6 and `max-evaluations`. No unexpected failure, timeout or
missing row. Each charged one initial score, 19,996 NNI and N SPR moves.
The cursor generated N + 1 SPR moves. All accepted one NNI and zero SPR.
Within case and cap, model, scores, search fields and warnings agreed.
Newick and search JSONL matched byte for byte. A/B rooted and unrooted RF
were zero. Compute RF by symmetric difference of nontrivial descendant
label sets and of their canonical unrooted splits. Each output tree
also matched its supplied Linux tree hash. Compare that receipt only
as a cross-platform check. Its budget and hardware differ.

The three-panel R control saved 13.391927250 s with peak RSS
9,047,195,648 / 7,430,815,744 bytes. The 149,999-position R control
stayed outside the gate and was 2.222928999 s slower on B. On D both
arms dropped 169,397. These one-off controls illustrate timing noise.
Each run emitted the same 1,005 expected notices covering heuristic
search, histories, shortlists, assumed detection, the 1,000 species
at ρ = 1 and unused species branch lengths.

## Cost and correctness

Diagnostic builds of the first-panel algorithm counted actual midpoint
site joins after each scoring barrier. Ancestor-only projections are excluded. Instrumentation was separate from timed binaries.

| 174,000 moves × 768 | A joins | B joins | Saved | A / B final survivors |
|---|---:|---:|---:|---:|
| R | 8,592,112 | 5,010,608 | 41.68% | 5,134 / 229 |
| P | 10,717,904 | 7,352,152 | 31.40% | 4,810 / 112 |

Each first pass selected 486 disjoint regions. On block 96 the replay
walk visited 1,336 and 1,154 of 19,999 source nodes on R and P.
For a diagnostic replay, at each joined scoring barrier sum
`width` for every remaining `step` with `cut.minimum[step.node] != INFINITY`.
Read the prepared source count from the sparse order in the last block.
The counts describe avoided 20-state arithmetic. Every legal position
still counts against the evaluation budget.

### Component trials

Replay the first 174,000 SPR moves directly on each original input tree.
Use the fixed initial joint floor with no ranking or NNI. Run
`"$S/lg" "$dir" 174000 fixed` or `stem` as below. Time grouping plus
filtering only, excluding the initial score, enumeration, workspace
construction and downstream reconciliation. Seconds are rounded to
nine decimals. Exclude the reverse-order warm-up. Time table order,
reverse, then table order. Compare each round with fixed 64.

| Case | Variant | Kept | Group + filter s, warm / 1 / 2 / 3 | Change from fixed |
|---|---|---:|---:|---:|
| R | fixed 64 | 5,134 | 11.283420624 / 10.941435125 / 8.934838208 / 5.6045825 | +0.00% |
| R | fixed 255 | 1,636 | 8.387412376 / 7.386326458 / 11.165391499 / 10.702436291 | +24.96% |
| R | stems | 229 | 6.293615208 / 6.432769415 / 8.036728375 / 9.888048959 | -10.05% |
| R | stems + queue | 229 | 6.533933457 / 9.013101917 / 7.854291915 / 9.3018335 | -12.09% |
| R | stems + cache | 229 | 3.299531207 / 5.238268292 / 5.437706834 / 6.836617791 | -39.14% |
| R | stems + both | 229 | 2.908225583 / 3.736673541 / 7.011327833 / 4.804212125 | -21.53% |
| R | all with dense split | 229 | 2.365347376 / 6.014287292 / 4.779829375 / 3.058139709 | -45.44% |
| P | fixed 64 | 4,810 | 6.484092958 / 6.447584125 / 6.012274791 / 5.309429459 | +0.00% |
| P | fixed 255 | 1,234 | 6.140736291 / 6.506928208 / 6.649930458 / 5.674837668 | +6.88% |
| P | stems | 112 | 6.397098167 / 5.657351917 / 6.184307083 / 4.791149667 | -9.76% |
| P | stems + queue | 112 | 7.803030125 / 6.969486749 / 5.044964334 / 5.987571791 | +8.09% |
| P | stems + cache | 112 | 4.034987792 / 3.068339291 / 2.78857075 / 2.711944374 | -52.41% |
| P | stems + both | 112 | 4.295813833 / 2.856118125 / 3.252081416 / 2.854133584 | -46.24% |
| P | all with dense split | 112 | 2.8713145 / 1.991025708 / 1.795714124 / 2.586286417 | -69.12% |

All 56 runs returned zero violations. The wider partition left 1,636
and 1,234 survivors but cost 24.96% and 6.88% more than fixed 64.
Stems alone saved 10.05% and 9.76% on R and P. Adding just the cache
and sparse preparation to stems saved another 30.86% and 45.76%.
Adding the dense subtree split to the cache plus queue saved 31.83%
and 30.29%. These changes are within-round median ratios and do not add.

**Scheduling was mixed.** Adding the queue to stems saved 2.27% on R
and cost 23.19% on P. With the cache, it saved 28.67% on R but cost
5.24% on P. Timings vary widely even within one arm. Keep the queue
as a separate comparison in Linux testing. Only the full combination
has repeated end-to-end CLI evidence here.

Use the [driver](../../benchmarks/streamed_spr/lg_survivors.cpp) and patched
headers. Compile the indicated `spr_likelihood.cpp` with its Release
compile command and link its object before the core archive. Fixed and
stems use the production sequence file. Fixed 255 changes only the
`n>64` grouping limit to 255 in the driver's scratch `spr_clade.hpp`,
retaining both endpoint checks. All other arms use stem mode. For
queue alone disable `prepare_regions()` at its call. For cache alone
disable the schedule initialization and `upper_order` initialization.
For both disable only `upper_order` initialization. The last row uses
the intact patch. These controls affect work selection only.

### Ranked replay

Audit mode computes the ordinary selected midpoint and summed reconciliation
for **every** move. Seed the three 8/4/4 heaps from the first 1,024 moves,
freeze the cutoffs and protect these positions plus an exploratory and two
stored-fit ordinals. Compare retained midpoint bits, test rejected entries
against all three ranks and the incumbent and independently stable-sort
the full oracle. Interrupt a panel, retry and repeat with every 97th floor
open. Fits here test protection only. They do not change lengths.

| Case | Audited | Marked edges / affected moves | New finite stem checks | Retained |
|---|---:|---:|---:|---:|
| R | 174,000 | 18 / 157 | 4,883 | 1,265 |
| P | 174,000 | 0 / 0 | 4,676 | 1,302 |
| Synthetic | 150,000 | 3 / 30 | 2,281 | 1,350 |

Zero violations. The synthetic case uses 8,192 tips, 512 species, 129
patterns, ambiguity and an isolated zero. It rejects adjacent zeros,
a rate above 100 and funding of 149,999. A separate 2 × 10⁻⁹ edge
passes the input gate but the positive matrix guard restores a finite
ordinary midpoint even with floor zero. Default, audit and off modes
of `AIOI_TEST_ARM_PROTEIN_SPR` passed, as did ASan + UBSan.


## Reproduction and verification

Use private scratch S for builds, outputs, TMPDIR and the module cache.
A and B below denote clean source copies before and after patching.
Use CMake 3.31.8, AppleClang 21.0.0.21000334 on shared macOS 27.0.1
arm64, C++20 Release, CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412
as BG and Python 3.12.16 as PY with the supplied development modules.
A and B CLI SHA-256 prefixes were `7577914bab34` and `f8d11b61005a`.
Native AVX20 was off. Source review found that the guarded GCC 13 AVX
graft loop already uses contiguous four-double loads and preserves
state order. No AVX code or speed claim is inferred from the Arm trial.

```sh
cd "$B"
patch -p1 -F0 < benchmarks/streamed_spr/lg_survivors.patch
cmake -S . -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" -j4 --output-on-failure
cmake --install "$R" --prefix "$S/install"
c++ -std=c++20 -O3 -DNDEBUG -Iinclude -Isrc/search -Isrc/sequence \
  benchmarks/streamed_spr/lg_survivors.cpp "$R/libaioi_core.a" \
  -L"$R/lib" -Wl,-rpath,"$R/lib" -lhmsbeagle -pthread -o "$S/lg"
"$S/lg" --self-test
"$S/lg" "$X/resume-large-x1-a-aa" 174000 audit
"$S/lg" "$X/large-x1-a-aa" 174000 audit
```

Use a separate build for A with the same Release flags and no patch.
X is the extracted input directory. For the additional configurations
follow the [adoption commands](interval-adoption-20261224.md#reproduction-and-checks)
with the same three sanitizer targets. The test definitions are unchanged.

| CTest | Passed | Elapsed s |
|---|---:|---:|
| A native, serial | 86/86 | 227.36 |
| B native | 86/86 | 92.20 |
| B with references | 106/106 | 104.13 |
| B with development targets | 91/91 | 181.34 |
| B with both | 116/116 | 143.26 |
| B ASan + UBSan, selected | 3/3 | 485.32 |

The checks overlapped other verification work and are excluded from timing.
All completed with zero failed CTests. The sanitizer build also emitted 102
compiler warnings. Each of the four standalone sequence object builds
emitted the existing `levels` shadow warning.

The initial install failed because the scratch source omitted
`THIRD_PARTY_NOTICES`. Copying that file from the supplied tree, reinstalling
and running the installed version contract in scratch succeeded. Release
A and B each emitted 102 compiler warnings with identical messages.
The version and MSC contracts emitted CMP0054 developer warnings. The
Python GNU time collector subtest is Linux-only. No test filter was
added to the Release runs.

A first scheduling and cache pilot read the selected span after grouping
had consumed it. Instrumentation showed no activation. The patch decides
at panel entry. That pilot and all instrumented runs are excluded from
the timed comparison. The isolated stem trial alone had 229 and 112
survivors on R and P.

The interval, high-rate and hierarchy Release self-tests passed.
Interval and hierarchy also passed under both sanitizers. On the saved
X1 B DNA state run `spr_interval "$X/large-x1-b-dna" "$STATE" ml audit 0 2`
and repeat with `399205778 1`. The audits checked 641,024 and 321,024
moves, dropped 638,669 and 244,930, retained 6 and 3 protected positions
and reported zero violations. The top rate remained 5197.900692518969.
The local starting joint was −6648076.6960514681 versus the supplied
Linux −6648076.696051472. D/L remained 1.8469665432908/1.168193297651436.

Patch application with zero fuzz, independent hunk reconstruction and
reversal matched all four files. All 21 preserved bundle digests matched.
Use the [production digest recipe](ordinary-root-dispatch-20261223.md#build-and-provenance)
for the 130-file inventories.

| SHA-256 item | Value |
|---|---|
| A source | `5857c7e3aedcfaf78a767a9dd69a9848bca7b38841c7484010c1fce003afaa3c` |
| B source | `5e5f4049602b7714b87e79f84b51e90241bb569644baad9ff881371bc631450f` |
| Patch | `9483965d217a4e8291a7c9a7a21617e14f9911f6c8a7b2075c8d5cfeae2c4f71` |
| inputs.tar.gz | `32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8` |
| linux.json | `d08d36db23b7f044990496736f9d4ad3c99ac6d55e0535465e8f97d8df9d0330` |
| previous.state | `edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b` |
| comparison.json | `6b730589b997c63f896a86a15d694ffacd77d5c353cce78ed6525248dd073910` |

### Limits

These are partial fixed-parameter searches on a shared host. The few pairs
measure neither convergence nor the full roughly 400 million placements.
No conclusion about Linux GCC 13 AVX, fitted-parameter trajectories or
overall accuracy follows. Integration, Linux tests, implementation status
and the standing five-method run on the integrated binary remain with the
parent. Production and the specification bundle are unchanged.
