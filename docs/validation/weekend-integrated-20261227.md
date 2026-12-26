# Integrated Mac validation of aioi 0.1.65-dev

26–27 December 2026 JST · `415c5962` · [Audit JSON](weekend-integrated-20261227.json) · [Five methods](../five_method_comparison.md)

**Both previously failing 10,000-tip LG+R4 scores passed at the original
10⁻⁷ nat tolerance.** The largest absolute discrepancy was 9.31 × 10⁻⁹.
The 408-tip search kept every split but changed branch lengths and used
221 more evaluations. The separate JC regression reproduced all 560 tree
hashes. None of these comparisons establishes a general speedup.

## What ran

The supplied source combines positive-transfer SPR and LG path reuse
(`87af3d32`) with stable LG/WAG transitions (`415c5962`). CMake and the
executables identify **0.1.65-dev**. The built and installed CLIs report
schema 0.1.0 and spec 0.3.0. The CLI says `commit=unversioned`. Revision names are supplied
labels. The current predecessor label for [weekend-first](weekend-first-20261226.md)
is `b0b74600`. The [Linux handoff](handoff-linux-20261225.md) and its
[six completed endpoints](handoff-endpoints-20261226.md) describe earlier
0.1.62-dev snapshots. No Linux results enter these measurements.

The checks cover M1/M4/M6 and parts of M7 under
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13 and 15–16,
RQ-04–06, 08–12, 14, 16–18 and 20–21. The 133 production files hashed to
`e498a29173e88318027ce8f3b7522b3d069eef147378673c299c3246ea2b071f` before and after validation.
All 21 preserved bundle files matched their manifest.

The shared Apple M2 Max has 12 cores and 64 GiB RAM. I used macOS 27.3.1
arm64, SDK 27.3, AppleClang 21, C++20, CMake/CTest 3.31.8 and CPU BEAGLE
4.1.0 pre-release at `615c85312953c7febffc0d79b213d060e5302412`.
Development checks used Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1,
DendroPy 5.0.8 and jsonschema 4.26.0.

| CTest configuration | Passed / selected | Real s |
| --- | ---: | ---: |
| Release, references off | 91/91 | 201.48 |
| Release, references on | 116/116 | 258.84 |
| Release, large workspace repeat | 1/1 | 64.57 |
| Debug, focused ASan/UBSan | 38/38 | 1486.62 |
| Ordered Release, focused ASan/UBSan | 2/2 | 18.47 |

All 248 CTest executions passed. None failed, timed out or skipped
at CTest level. One GNU time collector subtest skipped on macOS.
The 25 reference tests included 4,280 X1 topology and parameter checks.
Local checks overlapped before the timed comparison. Their durations
serve only to document test execution.

* Each of the four builds emitted 100 compiler warnings, including
  51 signedness conversions and 23 shadowed declarations. The two full
  suites each emitted CMP0054 developer warnings in the version and
  unknown MSC contracts. The installed version contract repeated one.
* Both complete Release builds included benchmarks. All 54 compared
  objects for the core, CLI, AA, edge and SPR boundary tests matched.
  Raw binaries differed. The new installation passed version, CPU
  resources, CLI and analysis contracts. Its executable links BEAGLE via
  `@rpath` plus system libraries.
* Release and Debug passed 25,959 AA, 36,240 exact edge, 511 sequence
  branch, 92,630 inside reuse and 6,120 signed SPR checks each. The
  candidate sequence counts were 2,072,343 and 1,964,397 respectively.
  Each exercised 1,131 cache allocation recoveries and 60,000 SPR
  midpoints. The boundary tests include medium admission at 399, 400,
  999 and 1,000 tips, interrupted work, allocation failure and retry.
* Debug ASan/UBSan omits ordinary Apple ordered dispatch. An additional
  instrumented Release build explicitly enabled it for AA, exact edges
  and a separate 8,192-tip driver. Both `wide_lg_stream` and
  `transfer_lg` passed. No sanitizer diagnostics appeared. Debug selected
  38 of 91 native tests. Its SPR boundary, inside reuse and large
  workspace checks took 550.38, 793.48 and 911.54 s. The receipt names those outside the filter.
  No fresh TSan, leak, x86 or isolated compiler-free deployment check
  was performed. The historical Linux TSan allocator failure remains
  outside this Mac result.
* Ten build/install DTLX budget probes returned feasible partials
  (exit 6) at 200 evaluations with 74 warning occurrences. Default,
  0.975, 0.7 and off used 150 + 50. The 10⁻¹⁵ fraction forced a handoff
  at 1 + 17 + 182. Selected fields and wall records matched the handoff
  after excluding elapsed time and raw output digests.

## Independent LG+R4 fit checks

Mosaic and Skew each have 1,000 species, 10,000 tips, gaps and
768 distinct patterns in 768 columns. Signed errors are independent
sequence log likelihood minus fitted score in nats. The scratch control
keeps the current version and reverses only the protein transition work
in the linked likelihood object. It reproduced the interim 18-charge
scores and fitted model digests.

| Start | Transition code | Evaluations | Fitted score | Uniformization | Stable eigensystem |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | Earlier | 18 | -5356821.611314591 | -1.5311e-06 | -1.5395e-06 |
| Mosaic | Final | 18 | -5356821.611313473 | +9.3132e-09 | +1.8626e-09 |
| Mosaic | Final | 24 | -5356814.486007738 | +9.3132e-10 | -7.4506e-09 |
| Skew | Earlier | 18 | -5274510.506159201 | -1.2051e-06 | -1.2126e-06 |
| Skew | Final | 18 | -5274510.506160405 | -9.3132e-10 | -8.3819e-09 |
| Skew | Final | 24 | -5268623.313784810 | +9.3132e-10 | -6.5193e-09 |

The control failed both methods on both inputs (audit process exit 1).
These errors reproduce the original misses to the reported precision.
The earlier [interim evidence](weekend-first-20261226.md#freerate-fit-limits)
also showed that scoring with production matrices could hide these
errors. The [correction](protein-transition-speed-adoption-20261226.md)
reduces cancellation in rare transitions, restoring identity and the
linear term explicitly for small arguments. The full model hash at 18
evaluations changed on Mosaic and stayed the same on Skew.

All eight fit processes exited 0 with **incomplete fits at their caps**.
The six production fits include two 18-charge repeats. Only CPU and wall
time differed on repeat. Fresh BEAGLE verification shared transition code
and differed by at most 1.87 × 10⁻⁹ nat. Both independent methods passed
all four production states without changing the tolerance.

## SPR and edge evidence

### Wide LG and positive transfer

On X1-A, I replaced zero-based occurrences 126, 1,029 and 6,154 of
`:0.075` with zero on a scratch tree. The production scorer processed
all 768 patterns with eight workers. Across independent ranking and
shared activity, **24,116 survivors matched bitwise** and **2,195,884
drops were strict** even after moving each ordinary score one double
toward zero. Both masks matched for all three panels and the replay.
No incident move or tie was lost. This counts 2,220,000 decisions,
including 8,818 ties and 1,442 incident positions. The shared path also
matched all 1,024 open seed scores.
The three 320,000-move panels matched the interim survivor, drop and
early rejection counts on both paths. The 150,000-move replay kept
2,949 instead of 2,952 per path and rejected 275 more targets early.
This run retained the last panel’s floors before reopening. The interim
receipt lacks per-move floors, so identical replay thresholds cannot
be established. Every decision was checked against its actual floor.

A second check used the gapped **start trees** and 160,000 positions
per pass. The [deep endpoint study](layered-lg-panels-20261226.md#gappy-endpoint-oracle)
used different trees. Its four failed precision checks out of seven
remain historical results. This run did not retest those endpoint states.

| Start and class parameters | Outcome |
| --- | --- |
| Mosaic, fixed X1-A | 6,858 bitwise survivors, 313,142 strict drops and 3,392 reopened |
| Skew, fitted at 18 | 6,858 bitwise survivors, 313,142 strict drops and 3,392 reopened |
| Skew, fixed X1-A | All 320,000 scores matched bitwise. No early rejection or reopening |
| Mosaic, fitted at 18 | The first rate was zero. The projection guard declined screening |

**Two activity assertions failed.** The Mosaic driver expected admission
and aborted (134). A negative control verified refusal and 160,000
bitwise matches on ordinary fallback. The fixed Skew driver aborted
(134) after the first inactive pass. Deferring the same activity check
until after both passes kept the failure visible (exit 1). The fitted
Skew run exercised rejection. Score agreement alone cannot demonstrate
that screening saved work.

### Installed X1-A controls

The three fixed DTLX cases use 10,000 tips in 1,000 species, 768 sites
and patterns, η = 0 and one unrestricted round. Each valid process
returned a feasible partial at 1,619,997 evaluations (exit 6), with
1,005 warnings including 1,000 detection notices. J adds the sequence
log likelihood and the log of summed reconciliation likelihood with
zero prior. RF is raw unrooted split difference to truth and to start.

| Start | D / T / L | J | RF truth / start | Early LG targets |
| --- | --- | ---: | ---: | ---: |
| Original | 2.20077 / 0 / 1.564 | −4368839.401830745 | 120 / 2 | 1,561,463 |
| Three zero edges | 2.20077 / 0 / 1.564 | −4369269.389088420 | 120 / 2 | 1,560,573 |
| Original | 0.1 / 0.01 / 0.2 | −4380627.891935913 | 120 / 2 | 1,540,380 |

All eight feasible returns passed schema, stdout and diagnostics checks. Both
independent sequence checks agreed within 2.80 × 10⁻⁹ nat on all three
returned trees. Maximum absolute final reconciliation difference was
3.50 × 10⁻¹⁰ against 10⁻⁶. At T = 0 both tree hashes, models, ledgers and
all 78 counters matched weekend-first. J changed by −1.956 × 10⁻⁸ each.

The first harness incorrectly expected zero early targets at T = 0.01
from the earlier transition-only comparison. The [current search](../../src/search/nni.cpp)
also enables the separate large positive-transfer screen with positive
extinction. The original output passed independent checks. A repeat produced two more
valid partials before an output prefix collision stopped the third launch
(exit 2). The CLI protected the first outputs and all hashes remained
intact. A fresh three-case repeat reproduced the tree, raw trace, model,
scores, ledger and early target count in each case. Only two counters
varied at positive transfer, consistent with dynamic worker assignment.
Tree solves went from 48,425 to 49,799 and recipient calls from 74,035
to 75,409. Across nine launches there were eight partials and one input
error. No launch went missing or timed out.

### Medium gapped LG+R4

The synthetic ML control used 408 tips, 24 species, 503 sites and 503
patterns with fixed η = 0.4. All three runs ended at seven rounds
(exit 6) with 28 warnings each, empty stderr and zero final reconciliation
difference. Both production runs agreed on scores, model, tree, trace
and all counters. Independent SciPy pruning checked the sequence term.

| Build | Evaluations | Early LG targets | J | Independent error |
| --- | ---: | ---: | ---: | ---: |
| Earlier transition object | 857,577 | 94,455 | −59818.082719294005 | −1.317 × 10⁻⁹ |
| Installed and native, each | 857,798 | 94,695 | −59818.08271993657 | −2.910 × 10⁻¹¹ |

The control reproduced the [joint adoption](transfer-graft-work-adoption-20261226.md)
tree and trace prefixes. Switching transition code changed J by
−6.43 × 10⁻⁷ and changed 512 of 814 branch lengths, at most
7.74 × 10⁻⁸. Removing lengths made the Newick strings identical.
DendroPy gave zero rooted and unrooted RF. The J change compares
different fitted states. It is separate from the 10⁻⁷ fixed-state test.

## Frozen five-method comparison

The installed 0.1.65-dev CLI and optimized GeneRax 2.1.3 ran on
**26 December 2026 23:56:03.127–23:59:26.853 JST**. The runner took 203.73 s.
The [0.1.62-dev receipt](handoff-final-20261225.json)
records 25 December 2026 22:10:59.913–22:14:05.815 JST. The frozen regression covers
20 families and 112 inputs, with 104 inside-reuse cases and eight
prefixes from the first four registered DL families. Inputs have 6–20
genes, 8 or 16 species, 100 or 500 JC DNA sites and 14–499 distinct
columns. All inference input and truth hashes matched.

All five methods ran on every input, rotating the order by one place
per dataset. One serial cycle used one worker, no warm-up, identical
NJ starts with lengths, species trees and mappings, seed 0, nominal
SPR radius five and a common 60 s external process ceiling. Initial
D/L were 0.1/0.2 and T was 0.1 when enabled. GeneRax used its own
stopping criteria with post-search reconciliation disabled. aioi used
all roots, support off, 100 rounds, K = 24, 499,971 search evaluations,
up to 28 diagnostics and one final verification. No internal wall
limit or timed η handoff applied. Actual time and work could differ.

**All 560/560 fresh fits succeeded before the deadline.** Common and
all-success sets each covered 112/112 inputs. Every method returned
112/112. Missing, unavailable, failed, partial, timed out, late,
censored, cache error, output error, resource fallback, imported
and reused counts were each 0/560. All 336 aioi searches stopped on
`no-improving-tested-move`. This stop cannot certify a global optimum.

| Method | Prior → current wall s | Change | Prior → current CPU s | Prior → current mean peak RSS MiB | Longest fit s |
| --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 0.1876 → 0.2067 | +10.2% | 0.1632 → 0.1774 | 11.048 → 11.064 | 0.735 |
| GeneRax DTL | 0.1946 → 0.2173 | +11.7% | 0.1691 → 0.1874 | 11.101 → 11.119 | 0.763 |
| aioi DL | 0.2623 → 0.2850 | +8.6% | 0.2452 → 0.2589 | 7.492 → 7.587 | 1.951 |
| aioi DTL | 0.2463 → 0.2650 | +7.6% | 0.2294 → 0.2404 | 7.745 → 7.811 | 1.711 |
| aioi DTLX | 0.6072 → 0.6587 | +8.5% | 0.5884 → 0.6176 | 9.764 → 9.758 | 2.779 |

Mean times and peak RSS average inputs within family, then give each
family equal weight. Wall changes use the 25 December means as denominators.
Median one-minute load was 22.95 (range 19.12–29.80) against 6.59
previously. Mean wall time rose 10.2% and 11.7% for unchanged GeneRax
and 7.6–8.6% for aioi. One shared-host cycle cannot isolate a software
effect. No matched-time trajectory is available.
The [comparison tables](../five_method_comparison.md) give evaluation
ranges, RSS maxima and normalized unrooted RF by method and regime.
Raw likelihoods across tools or reconciliation models are unsuitable
for measuring accuracy.

The independent verifier ran on 26 December 2026 23:59:30.383–23:59:58.070
JST and exited 0 after 27.69 s. It checked all 560 cache inventories,
commands and peak RSS values. It also verified 224 GeneRax model and rate
contracts, 336 aioi schemas, budgets and traces, 1,120 rooted and
unrooted RF distances and five family means. The receipt audit on
27 December, 00:00:03–00:00:06 JST, reproduced each regime’s means. All 336 aioi
objective sums and stdout records matched. The maximum absolute final
reconciliation difference was 2.13 × 10⁻¹⁴. The runs had
5,626 aioi warning occurrences, including 3,936 species detection notices.
η reached its upper bound on eight DTLX-generated and two MSC inputs.
Mean absolute η error was 0.17164 over 104 inputs
from 16 families with known truth. MSC has no η truth. All 224 GeneRax
runs reported a build without MPI.

Paired by input and method, all 560 tree hashes, rooted and unrooted
RF values, quartet errors and root indicators matched. All 336 aioi
model records, sequence and reconciliation scores, objectives, stops
and evaluation counts matched. The raw trace digest differed across
5,210 records. Replacing only `0.1.65-dev` with `0.1.62-dev`
in memory recovered the prior aggregate digest.
224/560 execution keys matched, all GeneRax. Every fit ran again.
The suite is unchanged. The protocol records the new installed binary,
its libraries and resolved locations. The CPU plugin digest changed
while the BEAGLE core library digest stayed the same.

| Item | SHA-256 |
| --- | --- |
| Frozen suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Prior protocol | `3e348f6481f08808db51a1fe1240ae0a5421ec6612139d83a50c8f132a4ba9d8` |
| Current protocol | `f6eff352bccae4bd9fef92730820b0b8c18d25132a33af688eeaf2136c81a5df` |
| Installed aioi | `d17515a50f37caa9c8bff4893a145e5faa25cda17357f421c6809ab070701d3e` |
| GeneRax | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |

## Reproduction

1. Use new private scratch outside the source copy. Follow the
   [Release, installation and contract commands](main-delivery-062-20261225.md#hashes-and-reproduction)
   with `--parallel 4`, expected version `0.1.65-dev`, the pinned offline
   BEAGLE source and benchmarks on. Use separate Release trees with
   references off and on. Specify Python only for the latter. Install
   from that tree. Put the supplied development packages on PYTHONPATH
   in the order `dtlx-python`, `python`. Keep assertions enabled and
   disable user packages and bytecode writes. A quoting error in the
   first scratch logger led to a fresh configure before building.
2. Run both entire CTest suites with four jobs, 1,500 s per test,
   `--no-tests=error --output-on-failure`, JUnit output and both output
   limits set to 100000000. Repeat `large_native_workspace_correctness`
   with `AIOI_FIT_REUSE=1`. Use the same recipe's Debug flags
   `-g0 -O1`, both sanitizer halt options and `macos_debug.filter`
   from the receipt for the focused run (2,100 s per test).
   For the additional [ordered panel check](layered-lg-panels-20261226.md#additional-checks)
   use Release, sanitizers on, `-O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1`
   on the core and driver, then run `aa_correctness`,
   `edge_exact_regression` and the two-group driver. The ten boundary
   commands use the same five fractions on both executables as the
   installation recipe.
3. Before opening `inputs.tar.gz`, require SHA-256
   `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
   Reject absolute paths, traversal, duplicate destinations, links,
   unlisted files and special members. Use Python tarfile's data filter
   in a new directory. Verify every file against the [Linux inventory](handoff-linux-20261225.json).
   All 30 file hashes and the ordered digest matched. The hour plan
   hash also matched and serves only as provenance.
4. Compile the [fit probe](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
   with C++20, `-O3 -DNDEBUG`, project headers, Release `libaioi_core.a`
   and BEAGLE with the build library rpath. Set OpenMP and OpenBLAS to
   one thread. Use the [published independent script](protein-transition-speed-20261226.md#independent-fixed-tree-checks)
   verbatim on Mosaic and Skew with `alignment.fa start.nwk aa LIMIT 8 classes`
   at 18 and 24 evaluations. Repeat 18. The script handles gaps as
   all residues, scales every site and category, compensates log scales
   and sums sites with `math.fsum`. Use Poisson terms 0–24 with μt < 1
   and separately NumPy `eigh` with `expm1`.
5. To isolate the transition change, work on a scratch copy of
   `src/sequence/likelihood.cpp` alone. A direct reversal missed the
   interim hash. The next attempt rejected four hunks, and a third
   misplaced context-free insertions. Discard those copies. Reverse
   `sparse_conflict_rescue` first, then `protein_transition_speed` by
   exact new-side hunk coordinates from the end, checking all removed
   bytes. A zero-length range inserts after its numbered line.
   This recovered the [FreeRate hash](freerate-sweep-work-adoption-20261226.md).
   Reverse `freerate_sweep_work` to verify the interim hash. Apply
   FreeRate and sparse rescue forward with zero fuzz. Save this
   likelihood source (`49ce0564e04c…`). Applying the protein patch
   forward restored the supplied bytes. Compile the saved source with
   Release core flags, the sequence include directory and ordered Apple
   definition. Link that object before the Release archive for the CLI
   and fit probe. This extra compilation emitted 34 warnings.
6. Use the [wide scorer recipe](weekend-first-20261226.md#zero-edges-and-later-panels)
   with the fixed X1-A input reader. Generate 960,000 ordered moves,
   score each 320,000-move panel without screening and enable
   `enable_lg_certificates()` on fresh ranked and shared workspaces.
   For each panel start at its maximum minus 10⁻⁵. Use zero for incident
   ranked edges and an open floor for incident shared edges. For other
   zero-based panel positions use an open floor every 1,021st, exact
   tie every 251st, then the next double toward zero every 257th, in
   that order. Keep the last 150,000 floors and reopen every 97th
   starting at zero for replay. Check retained values by bits, strict
   drops, seeds, protected positions and agreement of the two masks.
   For gapped starts use the [two-pass driver](layered-lg-panels-20261226.md#additional-checks)
   on `start.nwk` with the rates and weights identified above.
7. Replay `funded_prefix_checks.cases.*.installed.argv` with separate
   output directories, resolved data paths and each recorded
   `dtl_parameters` object. Use `zero.nwk` only for LG0. Repeat in fresh
   directories. For independent rescoring use the same two pruners with
   ungapped residues, returned tree, reported Q, frequencies, rates
   and weights. Use the [aa408 generator and command](mid-spr-ranking-20261226.md#reproduction)
   with fixed η = 0.4, LG+R4, batching on, eight workers and 10¹²
   evaluations. Compare the reported sequence term with
   [independent SciPy pruning](../../benchmarks/generax/edge_speed_aa_verify.py).
8. Finish all builds and correctness checks before the
   [unchanged runner and verifier commands](main-delivery-062-20261225.md#hashes-and-reproduction).
   Use `fair-current-relocated-suite.json`, a fresh cache and output
   directory, `--no-import`, the installed CLI and optimized GeneRax
   2.1.3. Copy and compare the three runner files byte for byte and
   link only the two read-only cohort directories. Local execution
   permission allowed the unchanged CPU query after sandbox denial.
   Use the clean environment in that recipe. Sample one-minute load
   every five seconds. After timing, run `fair_compare_verify.py`
   with the supplied Python dependencies. Compare by dataset and method
   at repetition zero, reconstruct the previous aggregate hashes and
   use prior execution keys for file and model comparisons. Preserve
   raw traces and separately substitute only the verified version
   field in memory.

The audit contains all fit rows, statuses, counters, test names, hashes
and comparison fields. The comparison update preserves all 748,824 prior
bytes. Linux comparisons and implementation status belong to the
integrating workflow.
