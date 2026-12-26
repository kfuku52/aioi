# Zero-rate LG+R4 recovery on gapped SPR prefixes

27 December 2026 JST · aioi 0.1.65-dev · [Mac audit](weekend-recovery-20261227.json) · [Linux receipt](weekend-recovery-20261227-linux.json) · [Five methods](../five_method_comparison.md)

**Linux recovery used less wall time, CPU and peak RSS in 14/14 measured
zero-rate pairs.** All 48 processes returned verified partials. Scores,
trees, ordered traces and RF matched within every task, including warm-ups.
The two positive-rate controls gave mixed timings. The only change in the
count of dominated placements was one additional rejection on long Mosaic.

The supplied `9eaf5e97` source has the same 133-file production digest as
[415c5962](weekend-integrated-20261227.md). The Linux baseline label
`09b36360` denotes that production code. The [handoff](handoff-linux-20261225.md)
and [completed endpoints](handoff-endpoints-20261226.md) retain their
historical 0.1.62-dev labels. This study uses simulations only. No empirical
orthogroup or complete ML search entered the recovery comparison.

## Linux paired evidence

Shirokane build 137366248 and array 137366249 used GCC 13.2
Release and CPU BEAGLE on shared Xeon 6966P-C hosts, eight bound physical
cores and eight threads. Tasks started 01:52:41–02:00:44 JST on
27 December. A is production (`674f543d149e`), B adds only
[recovery](../../benchmarks/streamed_spr/zero_class_recovery.patch)
(`44306dfdf5cf`). The [prior guard](zero-class-guard-20261227.md) was
a separate experiment. All hashes here are SHA-256 or prefixes.

Each simulated gapped family has 10,000 genes in 1,000 species and 768 distinct
AA columns. Starts have raw unrooted RF 602 and 626 to truth. All calls
fixed the model, D/T/L from the corresponding [six-hour return](weekend-handoff-20261226.md#six-hour-production-searches), η = 0,
root and branches. One unrestricted SPR round used seed 0, staging
and both batches off, no root support or traceback, and 3,600 s internal
and 4,050 s external limits. The evaluation cap stopped every run.

* **Zero** uses the incomplete 18-evaluation Mosaic fit on both starts,
  with its first category exactly zero. The long cap extends the same scan.
* **Equal** tests the two held-out synthetic case settings on those starts.
  The two vectors coincide in the receipt. Both use rates (0, 0.25, 1, 2.75)
  with four equal weights of 0.25.
* **Deep** uses each late tree and its own four strictly positive rates
  and weights. RF to start uses the original simulated start throughout.

GNU time recorded wall through exit, user plus system CPU and peak KiB.
The first pair in parentheses is the warm-up. A and B ran sequentially
in the order shown. Cells give arm medians A / B, with savings calculated
as 100 × (1 − median of paired B/A). Wins count shorter B wall times.
The single measured pairs for long and Deep give no estimate of variation.

| Task | Order | Wall s | Saved | CPU s | Saved | Peak KiB | Saved | Wins |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic · Zero 1,139,997 | (AB) BA AB BA | 66.50 / 40.42 | 38.94% | 195.01 / 98.64 | 49.42% | 20,145,520 / 12,127,464 | 39.80% | 3/3 |
| Skew · Zero 1,139,997 | (BA) AB BA AB | 68.75 / 40.26 | 41.54% | 201.96 / 98.39 | 51.37% | 20,108,724 / 12,116,336 | 39.74% | 3/3 |
| Mosaic · Zero 6,419,997 | (AB) BA | 261.44 / 121.49 | 53.53% | 903.23 / 320.63 | 64.50% | 20,148,932 / 12,164,204 | 39.63% | 1/1 |
| Skew · Zero 6,419,997 | (BA) AB | 227.85 / 89.94 | 60.53% | 775.20 / 214.41 | 72.34% | 20,113,660 / 12,118,368 | 39.75% | 1/1 |
| Mosaic · Deep 2,581,000 | (AB) BA | 78.12 / 77.40 | 0.92% | 168.37 / 167.12 | 0.74% | 11,990,324 / 11,986,356 | 0.03% | 1/1 |
| Skew · Deep 2,581,000 | (BA) AB | 88.59 / 88.82 | -0.26% | 184.85 / 187.62 | -1.50% | 11,905,152 / 11,903,112 | 0.02% | 0/1 |
| Mosaic · Equal 1,139,997 | (BA) AB BA AB | 69.82 / 45.66 | 34.60% | 205.88 / 100.47 | 51.20% | 20,143,900 / 12,130,256 | 39.79% | 3/3 |
| Skew · Equal 1,139,997 | (AB) BA AB BA | 71.15 / 42.31 | 40.03% | 206.09 / 100.60 | 50.95% | 20,107,400 / 12,114,660 | 39.75% | 3/3 |

**8/8 tasks, 24/24 pairs, 48/48 exit 6**, including eight warm-up pairs.
Missing, failed, timed out and normal exits were each 0/48. The receipt's two
difference lists are empty for every task. Local checks matched the order,
commands apart from executable and output names, work, tree and trace
hashes, model, scores, search and reconciliation digests, rates and
both RF values within each task. All 24 resource summaries reproduced.
The maximum absolute final reconciliation difference was 9.095 × 10⁻¹¹
against 10⁻⁶. These checks use the supplied records. The raw
Linux output archives were outside this audit.

J is log sequence likelihood plus log summed reconciliation likelihood,
with zero prior. RF is the symmetric difference of nontrivial unrooted
splits to truth / original start. Early targets overlap dominated positions.
Each run accepted one move, an NNI except for Deep Skew, which accepted
one SPR. Matched A / B counts appear once.

| Task | J in both arms | RF | Early A / B | Dominated A / B | Reused scale blocks A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic · Zero 1,139,997 | -5383887.860527972 | 600 / 2 | 0 / 855,121 | 1,119,960 | 0 / 576 |
| Skew · Zero 1,139,997 | -5308705.637242486 | 624 / 2 | 0 / 753,422 | 1,119,960 | 0 / 576 |
| Mosaic · Zero 6,419,997 | -5383887.860527972 | 600 / 2 | 0 / 4,226,776 | 6,399,506 / 6,399,507 | 0 / 3,744 |
| Skew · Zero 6,419,997 | -5308705.637242486 | 624 / 2 | 0 / 4,782,385 | 6,399,669 | 0 / 3,744 |
| Mosaic · Deep 2,581,000 | -4247386.085968534 | 190 / 760 | 2,278,817 | 2,555,143 | 0 |
| Skew · Deep 2,581,000 | -4184095.368713436 | 446 / 954 | 2,306,260 | 2,551,904 | 0 |
| Mosaic · Equal 1,139,997 | -5386597.634385343 | 600 / 2 | 0 / 855,794 | 1,119,960 | 0 / 576 |
| Skew · Equal 1,139,997 | -5310567.7520054765 | 624 / 2 | 0 / 753,584 | 1,119,961 | 0 / 576 |

After 19,997 setup and NNI charges, short, long and Deep runs fund
1,120,000, 6,400,000 and 2,561,003 SPR positions respectively. Three cursor visits
per position plus one account for `spr_candidates`. Readout charges
dominated runs in full. A changed count does not buy extra proposals.
Deep bypassed the new path and kept the old counters. B took 0.23 s
longer and 2.77 s more CPU on Deep Skew. Shared load and one measured
pair per positive control leave small overheads unresolved.

## The additional Mosaic rejection

Both Linux orders at 6,419,997 charges report
`spr_dominated_bounds` **6,399,506 → 6,399,507**. This is a net change
from 494 to 493 survivors. A conservative ceiling can retain a losing
move. Exact invariant mass tightens the ceiling when masks conflict.
Admitting the transfer screen also enables target penalties and changes
which blocks can establish a strict loss. A failed scale check by itself
cannot reject a placement. The counters alone cannot identify the move,
the first effective bound or any offsetting changes.

**Mac diagnostic replay.** For the same long Mosaic commands I captured
all 40 panels of 160,000 positions in scratch. Move order and the bits of
every original floor agreed. Exactly one status differed, at zero-based
position 6,357,003 (cut 173, target 1275). A fresh ordinary midpoint gave
−5356813.130322928, identical to A and **6.78978094 nats below**
the floor of −5356806.340541988. Even advancing that score one double
toward positive infinity leaves a strict loss. All 493 common survivors
matched by bits. A kept 12 below-floor scores and B kept 11.

Both Mac outputs passed schema checks and matched the Linux J, tree
and raw trace hashes. The B early count differed between Mac (4,220,510)
and Linux (4,226,776). Architecture-specific kernels can affect when
a bound fires. The replay verifies the Mac difference only. No Linux
placement log was available and common drops were not rescored individually.

To repeat the diagnostic, link a scratch observer at `filter_panel` in
`src/search/nni.cpp` with the Release flags and core, first with the
saved original likelihood object and then with the adopted one. Before
moving the filter result, record the pruned and target IDs, supplied
double floor and optional score in order. Compare B against A and use
a fresh eight-worker scorer to call `score_selected` on each
difference with the same current tree, patterns and substitution.
Run the receipt's long Mosaic commands with D/T/L from `records[0].rates`,
omitting η from the parameter file. An initial scratch compile used a
narrower ID type and failed. After switching to NodeId the first A
observer aborted on self-comparison. The completed runs used new output
directories and enabled comparison only on B. Neither run supplies timing.

## Admission and numerical safety

The [error analysis](zero-class-recovery-20261227.md#why-the-guard-can-recover-placements)
applies only to the wide LG+R4 transfer screen. The undated nontriangular
stream needs default inside reuse, at least 511 extinction entries,
η = 0, positive biological extinction, a finite incumbent, compact or
no ranking and at least one million charges remaining. The scorer requires
full patterns, a binary tree, radius zero, eight workers, 8,192–10,000
tips and 128–8,192 patterns within the padded 128 MiB hint limit.
Shared activity, prior certificates or site caching exclude admission.
Root η profiling, local MSC, MAD, explicit memory plans and CPU limits
exclude the path. Region reuse starts at 120,000 targets. The 64 MiB
penalty limit and wall cancellation remain active.

Only an exact zero rate with verified identity transitions qualifies.
Full and half matrices, including the fused sibling, must pass the guard.
Zero-length edges use identity. The intersection of all tip masks is
independent of placement. Its actual mass enters the ceiling and penalty
denominator with no penalty of its own. The ordinary midpoint still uses
all four classes. A tiny positive rate gets no identity exemption.

For stored stem peak of frexp power e, the guard credits
`b = clamp(254 + e, 0, 128)` bits. For ceiling W and path product bound P,
it requires `log W > (log₂ P − 190 − b) log 2`. The cap preserves the
allowance for earlier two-factor products. The proof bounds additive
error by 2^(−320−b) P against a retained contribution above
2^(−289−b) P. It relies on the existing rounding, gradual underflow,
matrix, reversal, split and summation checks. A failed whole-cut test
permits checking actual paths with the changed projections. A single
uncertified site protects that target across all blocks. A zero stem paired with a zero target stays open. An invalid ceiling or missing interior scales on sparse
replay keeps uncertain work open. The optional 256 MiB scale cache falls
back to block scratch. Cancellation restores changed slots. No threshold,
model, ranking, verification tolerance or likelihood definition changed.

## Mac checks

The shared 12-core Apple M2 Max had 64 GiB RAM and ran macOS 27.3.1
arm64. Builds used SDK 27.3, AppleClang 21, C++20, CMake/CTest 3.31.8
and CPU
BEAGLE 4.1.0 pre-release at `615c85312953c7febffc0d79b213d060e5302412`.
Development checks used Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1,
DendroPy 5.0.8 and jsonschema 4.26.0.

| Configuration | Passed / selected | CTest s |
| --- | ---: | ---: |
| Release native | 91/91 | 156.65 |
| Release with all 25 references | 116/116 | 181.51 |
| Release large workspace with fit reuse | 1/1 | 41.78 |
| Debug focused ASan/UBSan | 19/19 | 569.82 |

All **227 CTest executions** passed without CTest skips, failures or
timeouts. Local checks overlapped. One Linux GNU time integration subtest
skipped on macOS. Each build emitted 100 compiler warnings, including
51 signedness and 23 shadow warnings. Both full suites emitted CMP0054
developer warnings for the version and MSC contracts. The installed
version check repeated one. No sanitizer diagnostics appeared. Debug
coverage excludes Release-only ordered Apple dispatch.

The two Release SPR objects matched by bytes. The 8,192-tip boundary
regression compares 120,000 ordinary placements per model with filtered
passes and changed floors. It checks constant and ambiguous masks,
repeated patterns, identity conflicts, a positive 10⁻¹⁵ rate, protected
and recovered targets, denied storage, cancellation, retry and rank
prefixes. The full reference suite includes 4,280 X1 checks. Installed
version, resources, CLI and analysis contracts passed. The ten build
and install deadline probes returned expected evaluation-limited
partials with 74 warning occurrences and matched the prior selected
fields. The built and installed CLIs both reported 0.1.65-dev,
`commit=unversioned`, schema 0.1.0 and spec 0.3.0.

The [earlier Mac experiment](zero-class-recovery-20261227.md#matched-mac-prefixes)
reported 44.11% and 43.08% paired wall savings at 1,139,997 charges.
Those measurements are separate from the Linux pairs and this Mac
correctness replay.

## Mac five-method regression

The installed CLI and optimized GeneRax 2.1.3 ran on 27 December
02:26:12.269–02:29:53.958 JST, followed by independent verification.
The JC DNA regression covers 112 inputs from 20 simulated families,
6–20 genes, 8 or 16 species and 100 or 500 sites. Its alphabet, scale,
worker count and radius five exclude the wide protein path.

The common 60 s external ceiling per process permits unequal time and work.
One thread, seed 0, common NJ starts with lengths, species trees and
mappings, D/L = 0.1/0.2, T = 0.1 when enabled and nominal SPR radius
five were shared. GeneRax optimized reconciliation rates and omitted
post-search traceback. aioi used all roots, support off, K = 24,
100 rounds and 500,000 total trials (499,971 search, up to 28 diagnostics
and one final verification). No internal wall deadline or η handoff
applied. GeneRax has no comparable evaluation counter.

All 560 fits were fresh under `--no-import`. Each method succeeded on
112/112 inputs. Common and all-success sets both cover 112/112.
Missing, unavailable, failed, partial, timeout, late, censored, cache
error, output error, resource fallback, imported and reused counts
were each 0/560. The longest fit took 3.247 s.
All 336 aioi searches stopped on `no-improving-tested-move`.

| Method | Success | Wall s, prior → new | Wall change | CPU s, prior → new | Peak RSS MiB, prior → new | Mean nRF | aioi evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.207 → 0.244 | +17.9% | 0.177 → 0.193 | 11.06 → 11.07 | 0.129993 | — |
| GeneRax DTL | 112/112 | 0.217 → 0.259 | +19.0% | 0.187 → 0.202 | 11.12 → 11.12 | 0.098071 | — |
| aioi DL | 112/112 | 0.285 → 0.323 | +13.4% | 0.259 → 0.273 | 7.59 → 7.61 | 0.133551 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.265 → 0.281 | +6.0% | 0.240 → 0.251 | 7.81 → 7.82 | 0.104577 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.659 → 0.714 | +8.3% | 0.618 → 0.638 | 9.76 → 9.76 | 0.086614 | 42,007–272,374 |

Means weight families equally after averaging their observations.
nRF divides unrooted RF by 2 × (genes − 3).
The [regime table](../five_method_comparison.md) gives the four
strata. Prior times are from 26 December 23:56:03.127–23:59:26.853 JST
on the same shared host. This single serial cycle had no warm-up.
Mean wall time rose by 6.0–19.0% across all methods, including the unchanged
GeneRax executable. Median one-minute load rose from 22.95 to 25.61.
One cycle cannot isolate the cause. There is no matched-time trajectory
or common likelihood evaluation count.

Against [415c5962](weekend-integrated-20261227.json), all 560 tree
hashes and accuracy records matched. All 336 aioi models, raw traces,
sequence and reconciliation scores, objectives, stops and evaluation
counts matched. All 224 GeneRax keys matched. All 336 aioi keys changed.
The independent verifier confirmed 560 cache inventories, commands
and peak RSS values, 1,120 RF distances, 224 GeneRax model and rate
contracts, 336 native schema, budget and trace checks and all five
family means.

The runner took 221.69 s and verification
30.47 s. The 224 non-MPI notices and
5,626 aioi warnings matched prior totals, including 3,936 species
notices and ten upper-bound η warnings. The maximum absolute final
reconciliation discrepancy was 2.13e-14.
The sandbox blocked CPU identification. The host query and unmodified
runner used authorized local execution.

| SHA-256 | Digest |
| --- | --- |
| Frozen suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Installed aioi | `f352ec2d1ba6450dbf73a65880e396448a42915711c9c215a937dd38240adc4e` |
| Protocol | `2dacec1624f720ba23c5cbaa6a9bbb465bafa7066b5954bc67b427453fc51b8b` |
| Prior protocol | `f6eff352bccae4bd9fef92730820b0b8c18d25132a33af688eeaf2136c81a5df` |

The suite and all inference and truth hashes matched. The protocol
includes the installed binary, libraries, paths, host and analysis.
The aioi executable and CPU plugin hashes changed. The BEAGLE core
and GeneRax executable hashes matched.
Only portable names and hashes appear in the audit.

## Reproduction and provenance

1. In the supplied copy apply the standalone patch **once** with
   `/usr/bin/patch -p1 -F0 < benchmarks/streamed_spr/zero_class_recovery.patch`.
   All 29 hunks applied without offsets or fuzz. Compare both resulting
   files with `supplement.files` in the Linux receipt. The standalone
   digest begins `0c1d796b9943`. Concatenating labeled unified diffs in
   relative path order as in the [Linux recipe](refine-linux-20261225.md#build-and-run)
   reproduces `48b7318da1db`. All 21 specification manifest entries matched. The new 133-file digest is
   `6374d8b1cbd3bfd4ce96a7e9ff0b259a628e93f1d21d9dbc9ddcb71419ab5cd3`.
2. Use the [integrated build recipe](weekend-integrated-20261227.md#reproduction)
   for the two Release trees, installation and Debug build. Use this
   audit’s `macos_debug.filter` for the focused run. Build in three separate empty
   scratch directories with benchmarks on and four jobs. Enable references
   only in the Release tree used for the fresh install. Use four CTest
   jobs, full JUnit capture, both output limits 100000000, 1,500 s per
   Release test and 2,100 s for Debug. Use Debug `-g0 -O1`, sanitizers on,
   ASan and UBSan halt on error and UBSan stack traces. Run the installed
   contracts and ten fraction probes from the [delivery recipe](main-delivery-062-20261225.md#hashes-and-reproduction)
   with expected version 0.1.65-dev.
3. Before opening the archive verify
   `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
   Extract only the 30 listed regular files into empty scratch with the
   Python tar data filter after rejecting links, absolute paths, traversal,
   duplicates and unexpected names. All 30 hashes, ordered inventory,
   six dimensions, pattern counts and start RFs matched the handoff.
   The hour plan (`cefd6b746b40`) is provenance only. Use truth only
   for assessment. The two AA D/T/L files reconstructed from the records
   matched `replay`. Use the `duplication`, `transfer` and `loss` fields in
   that order with Python `json.dumps` defaults and one LF.
4. For Linux follow the [paired procedure](weekend-integrated-linux-20261227.md#reproduction)
   using `runs["zcheck/rec27"].finished` and the exact `first_commands`
   in record order. Use each task's `order`, changing the output index
   for repeats. Deep requires the archived six-hour trees with their
   recorded hashes. The Linux receipt was copied unchanged after checking
   `40b1d6391df48f05b541383947b385106431410475b4891d7dc23019eda839e6`.
5. After the local checks, follow the delivery recipe's clean-environment
   runner and separate verifier. Copy and compare the three runner files in
   scratch, link only the two frozen cohorts and use
   `fair-current-relocated-suite.json`, the freshly installed executable,
   optimized GeneRax 2.1.3, empty output and cache paths and `--no-import`.
   The Mac audit records full hashes, 29 fields per fit, version and
   warning checks, load samples and prior comparisons.

**Erratum.** The [protein transition report](protein-transition-speed-adoption-20261226.md)
now records 0.1.65-dev in both corrected references. The supplied check
of source `89289708` and 20/20 trace versions in job 137345293 confirms
the version. `stable/aa64` is the suite label.
