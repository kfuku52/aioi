# Shirokane Linux validation of the unrestricted SPR screen

23–24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Adopted `38059c8c` over `0dacff59` for eligible positive-length scans.**
Bounding reconciliation (R) by clade and filtering sequence likelihood
(S) with the native scorer cut median paired wall time by **56.0–61.4%**
on three full-site X1 prefixes. Every paired tree and search history
matched. Peak RSS rose by 7.80–8.13 GiB. The standalone clade S ceiling
and replay maxima remain experiments.

## Production commands · 137046916

Each synthetic family has 10,000 gene tips in 1,000 species. X1 B DNA
uses all 1,536 sites and X1 A protein all 768. Each fitted input replaces
only the starting topology and branch lengths. Substitution and
reconciliation parameters stay fixed. No optimizer state carries over.

Both native C++20 executables used CMake Release, GCC 13.2 and
[pinned CPU BEAGLE](../../dependencies.lock.json) `615c8531`. The Linux
patch contained only the seven `include/` and `src/` differences.
The resulting files were compared byte for byte with production.
The seven file hashes and the sorted 129-file production digest
`d59d23570f8e6434…` also match the [candidate receipt](clade-screen-production-20261223.json).

Each serial comparison shared one allocation on `mjobs.q`, with eight
scheduler-bound physical cores, node-local XFS scratch and `qsub -wd`
set to the study directory for that job. All hosts were shared. Component
task .1 and joint task .6 used AMD EPYC 9654. All others used Intel Xeon
6966P-C.
The [Linux receipt](clade-linux-20261224.json) records source revisions,
patch, input, plan, upload and executable hashes, CPUs and
44 archive hashes including both failed tasks. Archive hashes and
per-member inventories were verified before summarization.

| Study | Build | Array | Finished / archived | Shared files | Program SHA-256 prefix |
|---|---:|---:|---:|---:|---|
| Production A / B | 137046915 | 137046916 | 4 / 4 | 31 | `b20e1976dc03` / `4dbd554d9f60` |
| Components | 137042692 | 137042693 | 12 / 12 | 55 | `849101f7053d` |
| Joint | 137044593 | 137044594 | 10 / 12 | 55 | `f7216b4340bd` |
| Parity | 137046373 | 137046374 | 2 / 2 | 25 | `8fac2df0511e` |
| Search | 137044599 | 137044600 | 4 / 4 | 31 | `b3018fe31d87` |
| Replay | 137046776 | 137046777 | 10 / 10 | 49 | `bb2b84971faf` |

### Reproduction and timing

Use the [input hashes](spr-root-trials-20261223/inputs.sha256) for
`large-x1-b-dna`, `large-x1-a-aa` and their `resume-` counterparts.
Run the receipt's exact `cli_plan_examples` argument vector for each case
under GNU time, changing only the executable and output paths per run.
A is baseline `runtime/plain` and B is candidate `runtime/probe`.
Use the corresponding X1
`big-fixed` [model arguments](../../benchmarks/streamed_spr/large_freerate_20261219.json)
including all FreeRate values, DNA frequencies and exchangeabilities.
Override the evaluation cap and DTL file as in the receipt. The files
use the [search driver's rates](../../benchmarks/streamed_spr/clade_search.cpp).

| Model | File | JSON contents |
|---|---|---|
| GTR+R4 | `dna.json` | `{"duplication":1.84687,"transfer":0,"loss":1.1681}` |
| LG+R4 | `aa.json` | `{"duplication":2.20077,"transfer":0,"loss":1.564}` |

Use `infer` with fixed root and parameters, DTLX with T = η = 0,
positive loss, seed 0, eight threads and default eight slots. Disable
branch optimization, root support, traceback, staging and both batching
options. Request one round of unrestricted SPR (`--spr-radius 0`),
`--max-evaluations 680000` and `--max-wall-seconds 2400`.
All runs reached the evaluation cap first.

Exclude the initial BA warm-up per active case, then measure AB, BA, AB.
Tables give arm medians in seconds and the median of within-pair wall
ratios B/A. Saving is 100 × (1 − median ratio). RSS is the maximum
measured process peak per arm in GiB. Fitted AA had four zero edges.
Its sole BA control stayed inactive. The last row gives single observations
only, with no estimate of speedup.

| Task and input | Pairs | Wall A / B | B/A | Saving | CPU A / B | Peak RSS A / B | B skips / 660,003 |
|---|---:|---:|---:|---:|---:|---:|---:|
| .1 DNA | 3 | 26.27 / 10.14 | 0.3860 | 61.4% | 104.18 / 32.68 | 2.656 / 10.461 | 642,524 |
| .2 Fitted DNA | 3 | 34.15 / 15.31 | 0.4396 | 56.0% | 103.44 / 45.47 | 2.657 / 10.456 | 642,654 |
| .3 AA | 3 | 89.47 / 35.25 | 0.3870 | 61.3% | 338.35 / 99.35 | 6.199 / 14.324 | 641,795 |
| .4 Fitted AA | 1 control | 89.40 / 89.01 | — | — | 362.53 / 363.92 | 6.193 / 6.196 | 0 |

A skipped no placements. B reduced both wall and CPU time in 9/9
measured pairs, avoiding full scoring for over 97% of placements in each.
A starts four R workers alongside four S workers. On screened panels
B allows up to eight S workers. The main thread scores R for survivors.
Repeated large panels can activate the
[existing projection cache](../../src/sequence/spr_likelihood.cpp) of
up to 8 GiB. RSS includes other allocations. These measurements cannot
isolate individual costs. Outside activity varied even on bound cores.
For fitted DNA, median `other_core_s` was 128.39 / 52.12 for A / B.

### Scientific results

The archive audit verified **26/26** intentional exits with code 6,
`budget_exhausted` and `max-evaluations`, including warm-ups and control.
Each arm charged 1 initial score + 19,996 NNI + 660,003 SPR = 680,000.
The cursor attempted one additional SPR without charging a score.
Objectives, both components, stop counts and SHA-256 hashes of the tree
and search history agreed across arms and repeats. Each row gives the
common values. RF is raw unrooted Robinson–Foulds distance independently
recalculated with DendroPy 5.0.8 during archive verification.

| Task | Joint A = B | Sequence S | Log of summed reconciliation R | Accepted total / SPR | RF to truth / input / other arm | Tree / history SHA-256 prefixes |
|---|---:|---:|---:|---:|---:|---|
| .1 | -6977936.505329127 | -6952927.27898732 | -25009.22634180715 | 1 / 0 | 126 / 2 / 0 | `2372a79786d94458` / `84afae80da660a9c` |
| .2 | -6726911.683588284 | -6701928.905905959 | -24982.77768232489 | 0 / 0 | 4 / 0 / 0 | `4f63430e60ccc58d` / `c3424a130f1be62c` |
| .3 | -4368839.401830726 | -4343776.212014249 | -25063.189816477832 | 1 / 0 | 120 / 2 / 0 | `8b3100197ba8deae` / `fbd5eb136683d9b8` |
| .4 | -4221994.839689288 | -4196960.858045847 | -25033.981643441202 | 1 / 0 | 8 / 2 / 0 | `431221180a879c0a` / `dab5b0bd9c289491` |

The receipt retains one result per case and individual timing records.
It supports independent checks of score sums, RF fields, skips and ratios.
Recomputing splits or hashing raw outputs requires the archived trees
and histories.

## Pre-adoption studies

These Linux studies used production sources from `0dacff59` plus the
linked benchmark drivers. Use the original `clade_rec.hpp` from
`0a726047` and apply [clade_search.patch](../../benchmarks/streamed_spr/clade_search.patch)
only to historical main for the search probe. The linked reports describe
the drivers and separate Mac evidence. All numbers below come from Linux.

### Component ceilings and strict joint verification

The [R](clade_rec-20261223.md) and [S](clade_seq-20261223.md) controls
in `137042693` share task suffixes with the [joint](clade_joint-20261223.md)
array `137044594`. OG is floored OG0000042 with 502 tips.
Each component visited ten X1 windows of 90,001 placements and two
complete OG streams of 977,772. Each reported **zero violations in
2,694,228 grouped comparisons out of 2,855,554 positions**. Minimum
reported slack was 2.042270353e−9 for R and 474.454342 for S.
On starting AA, S setup alone cost 17.39 s against 27.69 s for exact
scoring. The standalone S ceiling also leaves substantial slack.

The joint driver ranks inherited placements on an immutable source.
Each window starts fresh with an exact seed of 4,096, independent of
earlier ordinals. The oracle scores every placement. Base scores both
components, group combines the two standalone ceilings, filter uses exact
R then native S filtering, and hybrid applies group before filter.
For an unprotected clade, its R ceiling must fall more than 10⁻⁶ below
the R cutoff, its S ceiling more than 10⁻⁵ below the S cutoff and their
sum more than 10⁻⁵ below both incumbent and joint cutoff.
Group and hybrid dropped the same groups. Extra S drops are hybrid
only. A dash means verification stopped in base.

| Task | Case | Offset | Component compared per arm | Joint window | Strict | Group drops | Extra S drops | Winner |
|---|---|---:|---:|---:|---|---:|---:|---|
| .1 | DNA start | 0 | 87,618 | 319,000 | Pass | 305,055 | 9,764 | Incumbent |
| .2 | DNA fitted | 0 | 87,621 | 319,000 | Pass | 292,173 | 22,663 | Incumbent |
| .3 | DNA middle | 199,710,000 | 87,618 | 90,001 | Pass | 0 | 61,331 | Incumbent |
| .4 | DNA late | 399,390,000 | 87,655 | 90,001 | Pass | 80,859 | 5,027 | Incumbent |
| .5 | DNA contender | 20,900,000 | 87,638 | 90,001 | Pass | 3 | 79,189 | Incumbent |
| .6 | DNA OG | 0 | 909,261 | 977,772 | Pass | 116,556 | 851,369 | 403885 |
| .7 | AA start | 0 | 87,500 | 319,000 | Fail | — | — | — |
| .8 | AA fitted | 0 | 87,499 | 319,000 | Pass | 304,550 | 10,323 | Incumbent |
| .9 | AA middle | 199,710,000 | 87,507 | 90,001 | Pass | 57 | 83,613 | Incumbent |
| .10 | AA late | 399,390,000 | 87,537 | 90,001 | Pass | 4,545 | 80,111 | Incumbent |
| .11 | AA contender | 229,260,000 | 87,513 | 90,001 | Pass | 895 | 83,927 | Incumbent |
| .12 | AA OG | 0 | 909,261 | 977,772 | Fail | — | — | — |

**10/12 passed strictly.** Across those ten, group and hybrid each
matched 2,474,778/2,474,778 positions with identical ranking digests
within cases. Both had finite bounds for 2,365,885 positions and omitted
1,104,693 by group. Hybrid filtered another 1,287,317.
**137044594.7** failed raw R bit equality
at zero-based AA ordinal **288144** and **137044594.12** at AA ordinal **369394**.
Both failures occurred in unscreened base before any clade rejection.

### Parity diagnostics · 137046374

The separate [parity driver](clade_parity-20261223.md) ran the original
verification and tracked raw drift without replacing live scores. Entries
show raw differences / live R comparisons, excluding group drops.
Every arm with a nonzero numerator remains a strict failure.

| AA case | Base | Group | Filter | Hybrid | Maximum absolute ΔR | Winner and joint score |
|---|---:|---:|---:|---:|---:|---|
| .1 Start | 2 / 319,000 | 0 / 14,355 | 0 / 319,000 | 0 / 14,355 | 3.637978807091713e−12 | Incumbent, -4378039.9670601441 |
| .2 OG | 3 / 977,772 | 6 / 759,933 | 6 / 977,772 | 4 / 759,933 | 4.5474735088646412e−13 | 404757, -82926.212649087116 |

Group and hybrid omitted 304,645 placements on starting AA and 217,839
on OG. Hybrid filtered another 10,165 and 752,188, respectively.
There were 21 differences in 4,142,120 comparisons across four arms,
counting repeated ordinals. Strict parity held for 3/8 case-arm pairs.
**All 8/8 passed the scientific checks.** Only unflagged, unretained,
finite raw R drift of at most 1 ULP and strictly below 10⁻¹⁰ in absolute
value qualified, including comparisons against cold, uncached and dense
controls. Corrections and computed S stayed bit-exact. Ordered endpoints,
retained scores, rechecks, 8/4/4 joint/S/R prefixes, stable ties,
exploration, improvements, winner and trace had to match exactly.
Raw and rechecked R, S and joint scores had to stay at or below their
upper bounds with zero tolerance, including higher alternative R values.
Drops had to clear the strict rank gates and applicable sequence floors
under both R values.
There were zero bound violations or false drops. The Linux summary
does not establish a unique cause for the rounding drift.

### Search probe · 137044600

[Search](clade_search-20261223.md) compared the original 4+4 schedule
with clade R plus native S, including NNI and fixed-branch SPR.
The diagnostic ranked pass forced compact heaps. All eight mode results
stopped at `max-evaluations` with matching paired digests covering scores,
tree, trace, counts and applicable ranks. Independent shadow scoring
checked all 1,859,137 recorded drops, including 927,732 ranked drops.
No false drop was found. Search and shared replay timings each use three
measured pairs per active row after warm-up. The receipt omits exact
X1 timing window lengths for these probes.

| Task and input | Joint base / trial s | Trial/base | Joint drops checked | Ranked base / trial s | Trial/base | Ranked drops checked |
|---|---:|---:|---:|---:|---:|---:|
| .1 DNA | 13.035 / 5.272 | 0.3886 | 310,567 | 13.371 / 7.786 | 0.5946 | 309,414 |
| .2 Fitted DNA | 13.517 / 5.821 | 0.4341 | 310,631 | 13.663 / 8.667 | 0.6643 | 309,413 |
| .3 AA | 46.959 / 16.633 | 0.3542 | 310,207 | 48.419 / 26.568 | 0.5753 | 308,905 |
| .4 Fitted AA control | — | — | 0 | — | — | 0 |

### Replay experiment · 137046777

All **10/10** tasks were archived. The standalone
[clade_replay.cpp](../../benchmarks/streamed_spr/clade_replay.cpp)
driver (`22279205`) integrated clade R and native S on the earlier base.
The [replay protocol](clade_replay-20261223.md) times **two passes**.
The fresh arm rebuilds the screen twice. The cached arm includes the
cost of recording group maxima on pass one for possible reuse on pass
two. Paired digests of scores, ranks, traces and winning trees matched.
All 18 measured pairs favored caching with identical inputs. OG reached
stream end, while X1 stopped at the requested count.

| Task and shared input | Fresh s | Cached s | Cached/fresh | Saving | Replay group drops |
|---|---:|---:|---:|---:|---:|
| .1 DNA start | 19.026 | 18.404 | 0.9673 | 3.27% | 166,072 |
| .2 DNA middle | 23.967 | 22.944 | 0.9612 | 3.88% | 97,790 |
| .3 DNA OG | 13.442 | 11.173 | 0.8793 | 12.07% | 889,087 |
| .6 AA start | 62.329 | 59.805 | 0.9219 | 7.81% | 165,826 |
| .7 AA middle | 64.443 | 58.295 | 0.9111 | 8.89% | 153,636 |
| .8 AA OG | 19.140 | 14.892 | 0.8082 | 19.18% | 893,631 |

Verification tasks .4 and .9 used fitted DNA and AA windows of 20,003
positions per pass. Tasks .5 and .10 used OG DNA and AA windows of
12,289 each. Five scenarios × two arms × two passes × 64,584 positions
gave **1,291,680 position checks with zero violations**. Cached rows
account for 645,840 charges and 416,320 audited drops over both passes.
No shadow rank loss was recorded in these 20 rows.

| Pass-two change | Stored groups | R hits | S hits | Group drops | Cached drops audited |
|---|---:|---:|---:|---:|---:|
| None | 1,578 | 1,578 | 1,578 | 34,984 | 83,474 |
| D/L to 0.25/0.15 | 1,578 | 0 | 1,578 | 28,741 | 83,385 |
| R4 rates 0.7/0.9/1.1/1.3, weights 0.1/0.4/0.4/0.1 | 1,578 | 1,578 | 0 | 0 | 83,002 |
| Both parameter changes | 1,578 | 0 | 0 | 0 | 83,005 |
| New stored branch fit | 1,578 | 0 | 0 | 0 | 83,454 |

A changed R model allowed S reuse with fresh R bounds. Changed S
prevented whole-group skips. The stored-tree control changed one stem
and invalidated both components. It simulated a refinement. These runs
give no evidence of how often real ML fits permit reuse.

## Implementation decision and limits

Keep the [production gates and regressions](clade-screen-production-20261223.md).
Admission requires an immutable unrestricted rooted binary scan,
8,192–10,000 tips, at least 150,000 funded placements, full-pattern
FreeRate R4 DNA or LG (at least 128 LG patterns), eight workers,
default caches and no explicit CPU or memory budget. Require the
optimized triangular undated solver with inside reuse, 511–2,047 species
nodes, D and L positive, T = η = 0, complete detection, unit exposures,
uniform origin including the stem and at-least-one conditioning.
Local, filtered, learning, MAD, local MSC and root-η profiling passes
stay outside the screen.

[Numeric guards](../../src/search/spr_clade.hpp) include nearest rounding,
gradual underflow, positive non-root lengths ≤ 10, slowest half-edge
distance ≥ 10⁻¹⁰, weights and frequencies in [10⁻⁵, 1], rates in
[10⁻⁴, 100] and absolute generator entries in [10⁻⁸, 100].
Missing lengths use 0.1. Uncertain groups receive no finite floor.
A nonfinite survivor discards the speculative panel and ordinary scoring
resumes at the canonical proposal.

Rebuild the R bound each generation. Complete eligible clades of up to 64 edges
bound **summed** histories with copy and ascertainment corrections.
The native filter uses the bound only to reject placements. Survivors
retain the original S + R objective and ordinary rechecks. Finite ranked
cutoffs must protect all three heaps, ties, fitted and exploratory
ordinals. Only the canonical cursor charges evaluations, including skips.
Production uses neither the standalone clade S ceiling nor the replay cache.

Each production command sampled only the first 660,003 placements of
roughly 400 million. Full scans, end-to-end ML performance and convergence
remain unverified. A binding wall limit can change the prefix.
The [five-method control](clade-screen-production-20261223.md#standing-five-method-comparison)
is separate. Next, measure full scans and memory under real refits,
count valid replay opportunities and investigate strict raw R reproducibility.
