# Combined η, small-join and SPR validation

23 December 2026 JST · aioi 0.1.60-dev · M4/M6 · RQ-06, RQ-08, RQ-09, RQ-10, RQ-11, RQ-12, RQ-17, RQ-20

**All three measured 10,000-tip passes finished sooner with identical
ordered results.** CPU rose in all three. The 502-tip protein control
was sensitive to the workspace configuration.

Control A is the supplied `7860efe3` copy with both
[parallel boundary SPR](parallel-boundary-spr-20261223.md) and
[small-join reuse](small-join-reuse-20261223.md). B adds η scheduling.
The copy has no Git metadata. Both prior production file hashes matched
their delivery records. No experimental patch was applied.
AIOI_SPEC v0.3.0 §§6, 12 and 13 govern X1, shared resources and reproducibility.

## What runs

The [adaptive screen](adaptive-root-screen-20261223.md) retains its
all-edge, free-η admission rules. Large rooted trees have 8,192–16,384
tips, 511–2,047 species nodes, eight allocated lanes, optimized positive
transfer, default caches, no MAD or memory plan, a finite incumbent,
nearest rounding, contraction below 0.8 and at least 64 trials per edge.
A CPU limit excludes the large pool. Any wall deadline disables inner
sharing, even when the screen has its required 900 seconds remaining.
Both signs of zero transfer keep the [triangular path](zero-transfer-roots-20261223.md).

Only complete masked levels after the initial grid with 2–4 columns
share lanes. Two columns use 4/4, four use 2/2/2/2. For three, the
two largest masks get three each and the other gets two. Earlier
columns win size ties. Sampling order stays fixed. Each column caller
handles its first join lane. The gatherer is the first caller, so
**eight workers include all callers**. Batches below 16 terms stay serial.
Private helpers join before return. An unavailable or short parallel
column gets one full serial retry. An incomplete screen publishes
nothing and leaves ordinary fitting available.

After a shared screen the ordered consumer runs its own profile lane,
with at most seven companions. Survivor groups, charges, cutoff, start
order and Brent fits are unchanged. Skips cost 32 plus distinct starts,
survivors 32 plus actual profile trials. The nine-knot small screen,
zero-transfer SPR and cache policies retain their previous schedules.

## Paired production passes

The [ordered driver](../../benchmarks/streamed_spr/root_buffers.cpp)
included each revision's unmodified search source and linked its own
Release core. In scratch only, set the initial sequence block to 128
patterns and call `sequence.release_workspace()` after `score_tree`,
as in the [η experiment](eta_workers-20261223.md). Both arms used the
core C++20 Release flags, including `AIOI_ORDERED_APPLE_TRANSITION=1`.
Run `pass DIR dna|aa 8 2000000 plain` in fresh serial processes with
a 300 s external timeout, no internal clock limit or profiling.
Wall and process CPU cover cursor and pool setup through ordered
collection and teardown. Process peak RSS includes initial scoring.

All 16 [fixture file hashes](spr-root-trials-20261223/inputs.sha256)
matched. X1 A protein and B DNA used 10,000 tips, 1,000 species,
all 768 LG+R4 or 1,536 GTR+R4 sites and original lengths. Detection
was one, D = T = 0.1, L = 0.2, initial η = 0.45 AA or 0.35 DNA.

| Input | Order | Wall s A/B | Change | CPU s A/B | Change | Peak MiB A/B |
|---|---|---:|---:|---:|---:|---:|
| AA warm-up | AB | 74.337 / 70.194 | -5.6% | 360.670 / 377.240 | +4.6% | 3382.8 / 3294.9 |
| AA 1 | AB | 73.207 / 68.190 | -6.9% | 356.813 / 367.465 | +3.0% | 3230.2 / 3394.7 |
| AA 2 | BA | 75.498 / 71.422 | -5.4% | 366.635 / 372.152 | +1.5% | 2969.5 / 3412.5 |
| DNA | AB | 71.596 / 62.587 | -12.6% | 370.719 / 376.571 | +1.6% | 2695.8 / 2646.9 |
| OG42 DNA | AB | 4.444 / 4.452 | +0.2% | 16.917 / 17.110 | +1.1% | 184.8 / 121.2 |
| OG42 AA 1 | BA | 4.294 / 4.810 | +12.0% | 16.570 / 18.247 | +10.1% | 286.0 / 193.7 |
| OG42 AA 2 | AB | 4.279 / 4.864 | +13.7% | 16.284 / 18.662 | +14.6% | 257.0 / 350.8 |
| OG42 AA 3 | BA | 4.595 / 4.591 | -0.1% | 17.384 / 17.458 | +0.4% | 467.9 / 192.4 |
| OG42 AA 4 | AB | 4.277 / 4.530 | +5.9% | 16.345 / 17.326 | +6.0% | 256.9 / 216.3 |

On this shared host without affinity, each measured arm ran alone
among this task's benchmarks and tests. Changes use paired ratios.
X1 AA had one excluded warm-up and two measured pairs in opposite
orders. Each DNA input had one pair.

Protein median wall fell from 74.353 to 69.806 s (−6.1% paired).
CPU rose 2.2% and peak RSS rose 10.0%. Median time from setup to the
first profile, including screening, fell from 64.662 to 57.769 s.
Collection after that profile rose from 9.624 to 11.971 s. Running
one lane synchronously can reduce overlap. Extra helper launches and
private workspaces can cost CPU and memory. The clocks cannot separate
those effects from host load or variation in the unchanged initial grid.

The 10,000-tip warm-up ran 21:06:53–21:10:35 JST and the three measured
pairs ran 21:15:37–21:23:02. DNA saved 12.6% wall at 1.6% more CPU in
its single order. The earlier mask counts imply allocations of 2/3/3
then 3/3/2 for DNA, 2/2/2/2 then 4/4 for AA. Simultaneous utilization
was not measured. No internal probes or size overrides were used.

For every process, an independent parser recomputed finite objectives,
checked ordinals, completion, charges, skip counts and replayed strict
improvements above 1e−8 from the initial score. Byte comparison covered
every 17-digit [ordered row](ordinary-root-dispatch-20261223.md#audit),
including all components and η. All edges came from the pool. The
59,991 measured large row pairs agreed exactly, as did the warm-up.
The original one-log-unit screen remains empirical. Unevaluated
10,000-tip fits were not exhaustively rescored.

| Input | Workers | Skips / rows | Charges | Edge | Fitted η | Joint |
|---|---:|---:|---:|---:|---:|---:|
| X1 A AA | 8 | 19,988 / 19,997 | 739,970 | 2 | 0.53291591253345316 | −4390034.9317069519 |
| X1 B DNA | 8 | 19,986 / 19,997 | 739,977 | 2 | 0.47348309067933569 | −7098533.8728000289 |
| OG42 DNA | 4 | 2 / 1,001 | 23,687 | 424 | 0.30174950721713978 | −168839.40995186684 |
| OG42 AA | 4 | 0 / 1,001 | 23,499 | 424 | 0.30175019858529772 | −83201.259336604082 |

| Ordered rows | SHA-256 in both arms |
|---|---|
| X1 A AA | `f2b9c817807a465bd996b9ee0489bc4d4a0fbf61e605d2b85a14d547e5f8ac59` |
| X1 B DNA | `88e035c1c904ab1c0ccb3662f289a32f58ea531072f43e3f3749121cbf1ea78f` |
| OG42 DNA | `39cc291f01f17755dbbb9b234a7e1e40229c05a69a3bfcc8b55e89fc03c94fa0` |
| OG42 AA | `23892c4e495ed2b31ac5ae23cfad71404e4adafbb28068d70d4dae4c479b9f7b` |

### Controls outside the dispatch

The 502-tip, 24-species floored OG0000042 controls (1,503 DNA or 501 AA
sites) ran 21:23:02–21:24:04. DNA was nearly flat. The first AA slowdown
prompted three more alternating pairs. Across all four, paired wall rose
9.0% and CPU 8.1%, mostly after the first result. These scans used four
workers and nine knots with no refinement.

Repeating AA with the original `root_buffers.cpp` and its normal unblocked
workspace (21:24:41–21:25:23, one excluded AB warm-up, then BA/AB/BA/AB)
gave −0.01% paired wall, +0.16% CPU and −4.9% peak RSS. Median A/B
wall was 4.034/4.047 s, CPU 15.600/15.688 s and peak 478.6/455.8 MiB.
The slowdown did not repeat in that configuration. As in the
[earlier controls](small-root-followup-20261223.md), the cause remains open.
All 10,010 small row pairs matched, including the warm-up. All 28 root
processes completed within the limit without missing or partial results.

The unchanged [SPR driver](../../benchmarks/streamed_spr/boundary_profile.cpp)
ran `DIR dna 319000 8 512 180` on X1 B in AB then BA order under a
180 s wall limit (21:23:21–21:24:13, interleaved with the small checks). Both pairs
matched the earlier topology, lengths, components, trace and stop hash
`ff9573eb2b42a1652d3b8b7524ef7c8dd837cc116dfbdd766fde5b14f857a8e7`.
Each used eight workers, charged exactly 338,997 evaluations and accepted
one NNI. A/B wall was 3.645/3.778 then 4.117/3.800 s and CPU was
15.959/16.971 then 17.890/16.775 s. The timing difference reversed.
The self-test accepted an SPR at 26,512 evaluations on both revisions
with equal four- and eight-worker fingerprints.

## Earlier Linux evidence

The [Shirokane trials](spr-root-trials-20261223/README.md) used separate
probes on `9faf7367`. All [10 η pairs](spr-root-trials-20261223/eta-pairs.csv)
improved, with median paired wall reductions of 12.7% overall and 43.5%
in refinement. Pass CPU rose 0.2%. All 3,220,989 sampled scores, masks,
199,970 ordered rows and winners agreed. Only T = 0.1 had both orders
per alphabet. The 22 zero-transfer SPR pairs matched 6,542,000 placements.
Early NNI commitment changed outcomes and the replay cache showed
little benefit. Neither change is included.

The separate [production reuse recheck](reuse-linux-20261223.csv)
compared `undated.cpp` SHA-256 prefix `1ca3ee91dbe818fe` with `9faf7367`
on Shirokane jobs 137033915.1–2, December 23 JST. Linux GCC 13.2 Release,
shared Xeon 6966P-C, eight physical cores assigned, four active.
[Plain root passes](root_buffers-20261223.md) used `root_buffers.cpp`
with `DIR dna|aa 8 2000000 plain` on both floored OG0000042 inputs
(502 tips, 24 species), 2,000,000 trials, no internal time cap and
a 300 s task command limit. GNU time measured process peak RSS.

| Input | Median wall s A/B | Paired wall change | Paired CPU change | Median peak MiB A/B | Charges / skips |
|---|---:|---:|---:|---:|---:|
| DNA | 6.546 / 6.197 | −5.5% | −5.8% | 243 / 243 | 23,687 / 2 |
| AA | 6.368 / 6.048 | −4.9% | −6.0% | 363 / 363 | 23,499 / 0 |

Here A/B denote that earlier baseline and production reuse. All 24 fresh
processes succeeded with exact ordered tables. Excluding pair 0 per
input leaves five alternating pairs each, 10,010 matched rows. All ten
saved wall and CPU time. Peak RSS rose in three. Percentages use median
paired ratios. These results isolate reuse from the earlier raw-buffer
experiment and the current combined build.

## Combined checks

Release passed 116/116 CTests (91 native, 25 reference) in 58.21 s,
including inside reuse, directional roots, streaming roots, SPR boundary
and reconciliation, allocation failures and independent X1 checks.
All 21 original v0.3.0 manifest entries matched. The installed version
contract passed. Reinstalling over the same prefix emitted duplicate
rpath diagnostics. A fresh prefix installed cleanly, passed the contract
and reproduced the measured executable and both BEAGLE libraries byte
for byte.

The expanded [inside reuse test](../../tests/unit/inside_reuse_tests.cpp)
checks 1–5 columns, a 1/1/2 mask tie, caller participation, active CPU
and wall limits, retry and a second failure, signed zero, actual four-way
joins on 8,191 edges against a full serial column, unselected NaNs and
memory-plan exclusion. The 133-edge adaptive case matches the independent
fixed-grid decisions, ordered seeds and 1,874 physical scores, with
scalar checks of every omission.

Only the Release configuration was built. Sanitizers and a
combined Linux run remain for follow-up. These fixed-tree and bounded
SPR measurements cannot establish full-search ML speed or convergence.

## Standing comparison

The installed Release and GeneRax 2.1.3 ran 21:10:49–21:13:49 JST
(179.83 s), session `20261223T211049-4adf7e94`. All **560/560**
distinct keys were freshly measured. Missing, unavailable, failed,
partial, timeout, late, output or cache error, resource fallback,
import and reuse counts were each 0/560.

| Method | Success | RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1818 | 11.268 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1871 | 11.317 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2550 | 7.585 | 12.38 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2371 | 7.708 | 12.38 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5860 | 9.540 | 14.86 | 42,007–272,374 |

All five methods ran once per input in cyclic order on 104 inside-reuse
cases (32 pure X1, 64 DTLX, eight MSC) and eight archived DL cases.
Normalized unrooted RF, wall and peak RSS means average within family,
then equally across 20 families. All five RF means match the previous
ordinary run to four decimals.

The [standing protocol](../../benchmarks/generax/README.md) uses identical
JC DNA inputs and NJ starts per case, seed 0, D = 0.1, L = 0.2, T = 0.1
(zero in DL), nominal SPR radius five, one worker and a 60 s wall ceiling.
GeneRax used native stopping with history reconstruction off. aioi disabled
root support and allowed 100 rounds, K = 24 and 500,000 evaluations,
including 29 reserved. Actual times and counts differ. This suite tests
ordinary inference independently of the eight-worker measurements.

[Verification](combined-eta-workers-20261223.json) ran 21:13:52–21:14:16 JST
(23.77 s). It checked all 560 inventories, commands and RSS records,
224 GeneRax rate contracts, 336 native schemas, budgets and traces,
1,120 independent RF distances and all five family means.

## Reproduction and identities

Shared Apple M2 Max, macOS 27.0.1 arm64, no affinity, AppleClang 21.0.0,
CMake 3.31.8, BEAGLE `615c85312953c7febffc0d79b213d060e5302412`, Python
3.12.16 for development only. One Release build tree retained the
control core and drivers before rebuilding. As in the
[SPR replay](parallel-boundary-spr-20261223.md), use byte-identical
`fair_compare.py`, `conditions_metrics.py` and `trees.py` under
`$S/runner/benchmarks/generax`, with the
`$S/runner/benchmarks/results/generax-ml-heldout` link to the suite's archived
DL directory for relocation. All 112 inputs passed hash validation.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
cmake -S . -B "$S/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$S/build" -j4
cmake --install "$S/build"
ctest --test-dir "$S/build" -j4 --output-on-failure
"$PY" -B "$S/runner/benchmarks/generax/fair_compare.py" --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B benchmarks/generax/fair_compare_verify.py --directory "$S/standing" \
  --cache "$S/cache" --output docs/validation/combined-eta-workers-20261223.json
```

Source digests follow the [ordinary dispatch recipe](ordinary-root-dispatch-20261223.md#build-and-provenance).

| Artifact | SHA-256 |
|---|---|
| A sources | `b9cebc0d3a05f6f6b8b281e1fe0be3d5b0f8353781d3db375dfb3b845734ef18` |
| B sources | `126561e3d7d18bec927a54473fb7ec01f1969547dc5e82e48f421cb6e95aeb5e` |
| Root driver | `a9df770daa871624f5b94e2d1964c8f0f38061b21d6b1c101711e9595cf6d3c7` |
| A driver | `acddc6c47513e6b202ee9070620db16e12cc7655b4e0b8b59635522692537647` |
| B driver | `dca33fbb9a601b177f1f4f28fe9c5b66e0477e4eb70789ef9836ed698c9478fd` |
| Installed aioi | `49487130888b64dbdf00e500b676032e1bd0ef124f3dd0e76e57523857d446cb` |
| GeneRax | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| fair-current-relocated-suite.json | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Runner | `44d3303fa70d8978b842285ae211caa26e5323103646763e68260c739a1ca049` |
| Verifier | `51e12106471c12f3f0ef39c9e1b4936501a5622c09dceb4f123a7cb72cf14453` |
| Protocol | `7c1beb69f78e0c6766fb57d6794f9d1b843c062f9096de307545662f360230e1` |
| Results | `bbe385c13ff5c6bf294cee8548d12951d075db6465a38fe983f79585ec7e2c52` |
| Summary | `f70ffaf7c789047e3a5367343a99ab4bc90e69d143b4030c53831bcdabb7950a` |
| Verification | `49023fe1ca6c2e9907cff02c75fb8c1cfe8ab4aa3629fe10bae039ce7d158cd9` |
| Linux reuse CSV | `cb36d1a1c5b2c7cafab313544b93bf94c91da7a2180d28a908dc665da22b70d6` |
