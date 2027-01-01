## 1 January 2027 JST · aioi 0.1.79-dev

M4/M6 maintenance for parts of RQ-05–06, RQ-08–12, RQ-14, RQ-17
and RQ-20–21. The individual comparisons below use successive
baselines. Their percentages cannot be added.

- [Undated DTL](../tests/unit/dtlx_solve_performance.md) reuses
  solver storage and avoids repeated work on transfer rows.
  [Leaf elimination and normalization](validation/transfer-leaves-20270101.md)
  then reduced CPU time by about 22% each on a fixed root profile and
  a rate fit. The leaf shortcut is specific to Apple arm64.
  The dense oracle and archived solver check the residuals and
  restoration after failed solves.
- On eligible Apple arm64 builds,
  [GTR+R4](validation/dna-fit-20270101.md) and
  [LG+R4](validation/lg-fit-20270101.md) reuse observations within
  unchanged subtrees. Each fit still computes its own numerical
  rows and preserves CPU scale order and root arithmetic.
  [Parallel trial owners](validation/parallel-flat-trials-20270101.md)
  can share the read-only layout through 499 tips if each trial
  prunes serially. With 256 tips and eight requested threads the
  45,000-evaluation GTR and LG searches took 51.45% and 8.1%
  less wall time, respectively.
- The CPU backend uses [ordered protein tiles](validation/neon-protein-tiles-20270101.md)
  on NEON and [dense DNA pairs](validation/dense-dna-neon-20270101.md)
  on eligible Apple Clang 21 builds. In 128-tip two-round searches
  the respective wall times fell by 14.6% and 4.7%.
  [Grouped log-scale additions](validation/grouped-log-scales-20270101.md)
  saved 1.55% on the GTR search. The [Darwin build](validation/apple-arithmetic-20270101.md)
  now targets the x86 contraction option to x86 slices.
- Small [protein branch sweeps](validation/short-protein-branches-20270101.md)
  can defer unused ancestors. [Compact observations and outside
  messages](validation/flat-branch-memory-20270101.md) reduced
  median process peak RSS by 58% for GTR and 60% for LG in the
  128-tip comparisons against `b1531132`. These capped searches
  used no explicit CPU or memory budget.
- [Ordered outside messages](validation/flat-outside-20270101.md)
  then cut elapsed time by 7.27% (GTR) and 3.46% (LG).
  Median peak RSS rose on that step, including 9.0% for GTR.
  At each of two optimization levels, 1,679 profiles agreed
  with the previous version byte for byte.

### End-to-end comparison with 0.1.78-dev

On the M2 Max, [paired single-thread runs](validation/release-079-20270101.md)
of 32-tip DTLX ML searches reached the same normal stop. GTR+R4 fell
from 14.62 to 9.19 s (−37.15%) and LG+R4 from 38.45 to 22.07 s
(−42.60%). Peak RSS fell 48.42% and 48.98%, respectively. At 128 tips
the two-round searches took 47.03% and 48.22% less wall time and
63.09% and 54.43% less peak RSS. These latter runs exhausted their
round budget. Scores, trees, reconciliation, model exports, ordered
search records and evaluation counts agreed across the two versions.
These results apply to the tested generated inputs and build.

With gaps and ambiguous observations at 128 tips, GTR and LG took
39.97% and 45.52% less time to reach the same two-round limit.
The paired JC controls showed smaller changes. Family-mean wall
time fell 2.21–3.16% across the three native methods, with peak RSS
up 1.88% for DL and 1.46% for DTL and down 0.91% for DTLX.

### Validation on the delivery build

The Release build at `9f68072f` passed all 138 CTests including the
reference tests. The installed executable reported 0.1.79-dev.
A separate arm64 Debug build with `-O1 -g`, ASan and UBSan passed
16 focused tests covering the CPU kernels, sequence and reconciliation
workspaces, allocation failure, rollback, optimization and bounds.
The sanitizer build excludes the Release-only Apple paths. The SIMD-on
universal Release build passed all 107 native tests on arm64. Both the
executable and the CPU plugin contained arm64 and x86_64 slices.
The x86_64 slice was built but has no runtime result here.

The installed binary replayed saved fits from 0.1.76-dev and 0.1.78-dev,
including partial-fit permission and checksum refusal checks. The latter
used a copy of `support_previous.cmake` with just its input version
assertion changed. The [five-method comparison](five_method_comparison.md)
ran all 560 fits from scratch. Objectives, tree digests, η fields and
accuracy metrics agreed with the 0.1.78-dev run in all 560 cases.

## 31 December 2026 JST · aioi 0.1.78-dev

M4/M6 maintenance.

### SPR sanitizer failures

The [safety job at `f25ea759`](https://github.com/kfuku52/aioi/actions/runs/52873060635/job/163683015200)
failed `spr_boundary` and `spr_dtl_neighborhood` with the same ASan SEGV.
These changes cover tests and one x86 kernel, with no change to scores.

- GCC 15.2 at `-O1` with ASan stored the eight `dot_512` lanes with an
  aligned 64-byte instruction in a 32-byte aligned sanitizer frame.
  `f18e2ac2` reads the lanes directly. A separate check under an emulated
  AVX-512 CPU reproduced the SEGV with the previous header. With the new
  header, 1,048 dot products matched a scalar oracle bit for bit. The
  other three AVX-512 kernels in `ordered_avx.hpp` passed with both.
- `spr_boundary` had also reached its 4,200 s limit at `38e43dda`. It ran
  every section in one process. CTest now registers 12 independent
  `spr_boundary_*` tests from the same executable. All checks and the
  limit per test are unchanged. Sections never run concurrently, and the
  executable rejects a section count that differs from its own table.
  Without arguments it still runs every section.
- On Mac arm64 with Apple Clang 21, all 12 sections passed in Release and
  under ASan/UBSan with the safety job's optimization flags. Sanitizer
  wall times summed to about 5,200 s, so one process would have exceeded
  the limit. The longest were `many_core_lg` (2,044 s), `profiled_x1`
  (1,043 s) and `kernels` (856 s), measured on a loaded machine.
  `kernels`, `profiled_x1` and `activated_screen` used about one core and
  no longer reserve both CTest slots.
- `spr_dtl_neighborhood` passed in Release and under ASan/UBSan on the
  same Mac. Neither complete test has run on AVX-512 hardware since the
  fix. The next safety job on `main` must confirm both.

### Delivery checks

This version also publishes the 31 December SPR, X1 and FreeRate search
changes. See the [ordered DTLX fits](validation/ordered-dtlx-fits-20261231.md)
for their large-tree timings through `927aff86`.

- On Mac arm64 with Apple Clang 21, all 138 Release tests passed with
  benchmarks and the reference suite enabled.
- The 12 further ASan/UBSan tests covering the changed kernels, graft,
  tree-transfer, sequence and root code passed on the same Mac.
  `large_native_workspace_correctness` grew from 722 s to 1,017 s. It took
  622 s in the last safety job, so it should stay below the 1,500 s limit.
- The [five-method comparison](five_method_comparison.md) matched the
  0.1.76-dev trees, scores and accuracy on all 560 fits.

## 31 December 2026 JST · aioi 0.1.77-dev

M4/M6 maintenance for parts of RQ-05–07, RQ-10–12, RQ-14, RQ-17 and
RQ-20–21. At `38e43dda`, the [safety job](https://github.com/kfuku52/aioi/actions/runs/52751481542/job/163269276558)
failed four checks that also failed locally on Ubuntu 26.04 arm64 with
GCC 15.2 and ASan/UBSan. The separate `spr_boundary` timeout after
4,200 s remains outside this change.

- Instrumentation made startup RSS larger and variable. The
  [budget fixtures](memory_budget.md) account for that cost before the
  tests run. They retain the native limits, verify refusal reasons and
  measure CLI peaks through exit. Oversized inputs for negative tests
  must exceed the calculated allowance even on a cold start. The link
  fault test now loads the CLI's dynamic ASan runtime first on Linux.
  No production memory limits, CI flags, test selection or timeouts changed.
- The version bump exposed a reader that accepted checksummed fits only
  from the running version. The [support reader](dtlx_support.md) now
  verifies the same checksums for both 0.1.76-dev and 0.1.77-dev.
  A cross-build check used real 0.1.76-dev plain, gzip, budget-exhausted
  and interrupted records. Partial fits required `--allow-partial`.
  Damaged checksums and changed input bytes were rejected without output.
- Installed CLI replay preserved the event and loss reports, sampling
  allocations and ordered state hash for all 112 archived 0.1.76-dev
  DTLX fits, four gzip GTR+R4 cases and a legacy 0.1.75-dev gzip case.
  The five-method comparison was not rerun. This patch changes tests
  and saved-version validation only, with no changes to inference,
  optimization or performance.
- On Mac arm64 with Apple Clang 21, Release passed 102/102 with
  benchmarks enabled (245.64 s) and 127/127 with the reference suite
  also enabled (253.24 s). ASan/UBSan passed 5/5 (138.98 s).
- The same five checks passed on Linux arm64 with the safety job's
  sanitizer settings, including leak detection. These were
  `memory_budget_correctness`, `memory_budget_contract`,
  `link_publication`, `support_contract` and `gzip_contract`.
  GCC 13.3 on Ubuntu 24.04 took 1,232.03 s and GCC 15.2 on Ubuntu
  26.04 took 355.71 s. Both ran concurrently. Two further consecutive
  runs of each test on GCC 15.2 passed (455.69 s combined).
  For the long-label tree, both ordinary and budgeted support requested
  216 KiB in allocations of at least 64 KiB. The expanded-key control
  exceeded the 80 MiB cap in all three sanitizer builds.

## 30 December 2026 JST · aioi 0.1.76-dev

M4/M6, parts of RQ-05–07, RQ-10–12, RQ-14, RQ-17 and RQ-20–21.
[DTLX sampling and recovery](dtlx_support.md) covers explicit event and
empty-boundary support with RAM budgets for constant undated fits,
verified `support --run` replay from plain or gzip records, and the
[representative S/H/G correspondence table](file_formats.md).
The table labels X1-only clades, directed transfers and empty sides.
Sampling estimates are separate from the representative history.

- Final Release checks passed on Apple Clang 21 arm64 with 96/96 native
  tests in 228.94 s and 127/127 with reference tests and benchmark
  targets enabled in 339.19 s. A separate local Ubuntu 24.04 arm64
  container with GCC 13.3 passed 90/90 native tests in 554.50 s and
  installed the CLI. The reference suite caught a change to validation
  order. Fixed-parameter initial model transfer again exits 3 for inline
  and file arguments. The ordinary native suite now checks both forms.
- Linux fork and exec tests exposed inherited parent RSS in `ru_maxrss`.
  Budget checks, progress and run records now use the current image's
  `VmHWM` where available. A launcher with 256 MiB of touched memory
  started the installed CLI with a 128 MiB replay budget. Both projections
  and sampling allocations matched direct invocation. The 1 MiB retry
  was refused. The 40 MiB test still detects a child's own 48 MiB peak
  after the child unmaps its pages.
- The installed binary reproduced actual 0.1.75-dev GTR+R4 results for
  fixed and mixed support roots. Ordinary, 512 MiB and replayed `dtx`
  reports agreed at seed 19 and 256 draws. Scores, rates, ordered state
  and tree matched. A zero-draw fit also reproduced both reports on replay.
  Changed input bytes or a changed rate failed with exit 2. A 1 MiB
  replay failed with exit 5. None published a support file.
- In three small fixed-root examples, direct, 256 MiB and replayed
  sampling agreed over 128 draws. The X1 rotation left one H-only and
  one G-only clade, with no D or T. T2 votes were 79 for A → C and 45
  for C → A. With loss rate zero and detection 0.1 for B, all 128 draws
  had an empty B side. The table kept that boundary separate from loss.
- The [five-method control](five_method_comparison.md) completed 560/560
  fresh fits. Tree hashes, objectives, η and metrics matched 0.1.75-dev.
  All 112 DTLX fits replayed with identical reports and root allocations.

A separate Mac memory check used 50 species, two copies per species,
100 DNA sites and balanced binary trees. Each copy group followed the
species topology. The two sequences per species repeated TGCA and TGCC
25 times. Branch lengths were 0.1. The command used `evaluate`, JC, crown
origin, fixed D/T/L of 0.1/0.1/0.2, η = 0.1, root diagnostics off and
fixed-root `dtx` sampling with seed 19 and 256 draws. Replay read the
budgeted warmup's run. All ordered state digests and both reports agreed.
An initial four repeats had variable wall times. A second run used one
warmup per path and 24 rotating repeats on the same machine. Medians
include process startup and file output. RSS is from `/usr/bin/time -l`.

| Path | Wall ms | Peak RSS MiB |
| --- | ---: | ---: |
| 0.1.75-dev, ordinary | 106.84 | 8.609 |
| 0.1.76-dev, ordinary | 112.40 | 8.625 |
| 0.1.76-dev, 512 MiB | 113.33 | 7.938 |
| 0.1.76-dev, 512 MiB replay | 103.17 | 7.281 |

Ordinary evaluation took 5.2% longer than 0.1.75-dev on this small
case. Budgeting added 0.8% over the new ordinary path. Its warmup
support estimate of 83.66 MiB included the safety reserve. Replay still
verifies the fit and samples histories. This fixed evaluation cannot
estimate the time saved by skipping optimization.

Reuse a completed fit first. A monitored SIGINT or SIGTERM can save a
verified incumbent for explicit partial replay or a new search. Exact
optimizer resume, SIGKILL recovery and large-scale performance targets
remain open. The [memory policy](memory_budget.md) uses conservative
admission and process peak checks. It does not enforce an OS cap.
Replay needs the original input bytes at the recorded paths and a
compatible ordered state. Sampling allows up to 65,536 draws and 2,048
species nodes.

## 30 December 2026 JST · aioi 0.1.75-dev

M4/M6, parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20. The push
candidate has the source, tests and CPU kernels of `7f3a6a00`.
The version is now 0.1.75-dev. The changes since `1e727af1` cover
DTL message reuse, SPR candidate generation and work distribution,
DNA and protein projections, scale storage and memory checks.

- Mac Apple Clang 21 Release passed 121/121 CTests with reference
  tests enabled in 214.00 s. The installed CLI completed the README
  DTLX example with plain inputs and with all five inputs compressed
  and gzip outputs enabled. Both produced joint log likelihood
  −128.49391125524843, the same tree, model, reconciliation state
  and search trace.
- The [five-method control](five_method_comparison.md) used the
  installed 0.1.75-dev binary. All 560 fresh fits agreed with the
  0.1.74-dev decoded-input control on tree hashes, objectives, η
  and accuracy. Shirokane x86 GCC 13.2 Release passed 92/92 on the
  same code before the version change (job 137602775).
- [Ten real orthogroups](validation/triphy-first-round-20261230.md)
  and [two complex 10k histories](validation/combined-10k-paths-20261230.md)
  used capped runs. The [real-data normal stops](validation/triphy-normal-checkpoint-20261230.md)
  and [X1 normal stops](validation/normal-x1-replay-20261230.md)
  are separate comparisons using earlier builds. Their timings
  cannot be combined into an end-to-end estimate for this version.
- [GCC arm64 sanitizer rechecks](validation/dtl-gap-portability-20261230.md)
  on an earlier development snapshot remain separate from Release
  results. A further experimental DNA scaling change was excluded
  after its first Mac panel used 6.00% more total elapsed time and
  2.28% more CPU over ten capped fits per arm. All ten pairs matched
  on scores and trees. Other tests ran concurrently.

## 30 December 2026 JST · Four-rate DNA products on Arm · 0.1.74-dev

[NEON DNA SPR products](validation/arm-dna-products-20261230.md)
reuse two independent maximum reductions. M4/M6, parts of RQ-05–06,
RQ-08–12 and RQ-20. In 20 real pairs CPU improved throughout and
fell 2.71% in total. Wall fell 2.20% overall. All scores, trees and
searches agreed. Mac 121/121, Shirokane 92/92, two Arm sanitizer
drivers and 560 fresh comparison fits passed.

## 30 December 2026 JST · Matched normal searches · 0.1.74-dev

[Triphyophyllum, 18/20 complete](validation/triphy-normal-checkpoint-20261230.md)
at 10:47 JST. M4/M6, parts of RQ-06, RQ-08–12 and RQ-14.
Intermediate build `6e3e1c90` changed total elapsed by -26.24%
on DNA (-1.21% without OG35) and -3.49% on protein.
Scores, output trees and histories matched throughout. One DNA
trace differed only in evaluation counters.

## 30 December 2026 JST · Positive-transfer 10k follow-up · 0.1.74-dev

[Two histories in both orders](validation/combined-10k-paths-20261230.md)
on eight Shirokane cores. M4/M6, parts of RQ-05–06, RQ-08–12, RQ-14
and RQ-20. From `37cce969` to `e8abc275`, wall fell 4.95% for a
GTR+R4 round and 24.29% for the LG+R4 prefix. All eight pairs
matched. LG peak RSS rose from 13.77 to 26.51 GiB.

## 30 December 2026 JST · First round on ten real families · 0.1.74-dev

[Ten Triphyophyllum OGs](validation/triphy-first-round-20261230.md)
on Shirokane, eight cores, all roots. M4/M6, parts of RQ-05–06,
RQ-08–12, RQ-14 and RQ-20. Relative to `1e727af1`, integrated
`bc087ffd` reduced total wall time by 9.64% on DNA and 10.32%
on protein. All 20 pairs reached the round cap with the same
scores, trees and traces. Peak memory was nearly unchanged.
The separate Apple DNA check found 3.53% less sequence time.

## 30 December 2026 JST · Four-site AVX scaling · 0.1.74-dev

[Normalize four DNA sites together](validation/avx-site-normalization-20261230.md)
in the pinned CPU4 backend. M4/M6, parts of RQ-05–06, RQ-08–12 and
RQ-20. Direct CPU fell 18.2–18.5%. In the ten-OG repeat, exclusive
sequence time fell 4.01%, CPU fell 0.82% and total elapsed rose
1.33% despite faster wall time in 14/20 pairs. All 28 real pairs
including the pilot matched. Mac 121/121, Shirokane 92/92 and
560/560 fresh comparison fits passed.

## 30 December 2026 JST · Full X1 fits with event output · 0.1.74-dev

[Both 10k X1 families](validation/normal-x1-replay-20261230.md) reached
ordinary stops in both orders with equal objectives, histories and
trees. M4/M6, parts of RQ-06, RQ-08–12 and RQ-14. Intermediate build
`6ae00bf7` used 6.48% less wall time on DNA and 10.74% less on
protein. CPU reductions were only 0.22% and 1.02%. Early sampling
left the plugin unverified. Traceback took 1.22–1.49 s.

## 30 December 2026 JST · Paired LG ancestor projections · 0.1.74-dev

[Share matrix loads at unscored ancestors](validation/paired-protein-ancestors-20261230.md)
on the ordered AVX-512 protein path. M4/M6, parts of RQ-05–06,
RQ-08–12 and RQ-20. On four 10k LG+R4 pairs, elapsed fell 2.57%,
CPU 2.25% and SPR midpoint time 6.48%. Both AB runs improved and
both BA runs slowed. All scores and trees agreed. Mac 121/121,
Shirokane 92/92 and all 560 fresh comparison fits passed.

## 30 December 2026 JST · DNA identity pairs on NEON · 0.1.74-dev

[Reuse one or two identity projections](validation/dna-identity-neon-20261230.md)
on CPU4. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
With one identity, direct CPU fell 32–37%. Exclusive sequence
time fell 2.74% and 5.27% on two four-family panels. Total wall
time was mixed (+2.13%, −0.88%). All paired scores and trees
agreed. Mac 121/121, both Mac sanitizer checks, both Linux arm64
kernel checks and 560 fresh comparison fits passed.

## 30 December 2026 JST · DNA identity pairs on AVX · 0.1.74-dev

[Bypass exact identity projections](validation/dna-identity-pairs-20261230.md)
for DNA partial pairs with a fallback for invalid values and
flush-to-zero. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
Direct CPU fell 17–19% with one identity and 39% with two.
Eight matched GTR+R4 OG pairs had identical results. Elapsed
fell 4.38%, CPU 0.34%. Mac 121/121, Shirokane 92/92 and 560
fresh five-method fits passed.

## 30 December 2026 JST · One identity protein edge · 0.1.74-dev

[Skip a single identity projection](validation/single-identity-protein-20261230.md)
in NEON and AVX20 two-child updates with an exact guard. M4/M6,
parts of RQ-05–06, RQ-08–12 and RQ-20. All 12 Triphyophyllum
LG+R4 search pairs matched on scores and trees. Total elapsed
fell 3.80% on Shirokane and 8.45% on the Mac. Mac 121/121,
Shirokane 92/92, two sanitizer regressions and all 560 fresh
five-method fits passed.

## 30 December 2026 JST · Scale storage boundary tests · 0.1.74-dev

[Extended the scale tests](validation/subtree-scale-storage-20261230.md#larger-alignments-and-dispatch-boundaries)
to 499–1,000 tips, alignments up to 1,793 columns and an in-memory
999-tip ladder. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
All 12,280 additional paired scores agreed, including repeats.
The existing Newick nesting limit of 512 rejected the ladder
before scoring in both builds.

## 30 December 2026 JST · Independent protein scale maxima · 0.1.74-dev

[Reduce four category maxima independently](validation/protein-site-maxima-20261230.md)
on NEON and AVX. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
The direct 20-state test reduced wall time 14.73% on Apple and
15.18% on Xeon. All 12 real OG search pairs matched. Elapsed
time varied across hosts. Mac 121/121, Shirokane 92/92, three
sanitizer checks and 560 fresh five-method fits passed.

## 30 December 2026 JST · Reuse subtree scale storage · 0.1.74-dev

[Write subtree scales in place](validation/subtree-scale-storage-20261230.md)
on stable non-fixed protein layouts and avoid redundant DNA copies
between probes. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
The 500–999 tip protein path requests n scale buffers in place of
2n − 1. All 15,336 paired scores and 24 real OG search pairs
agreed. Direct DNA CPU fell 6.76%. Whole-run results varied by
platform and family. Mac 121/121, Shirokane 92/92 and all 560
fresh five-method fits passed.

## 30 December 2026 JST · SPR sanitizer follow-up · 0.1.74-dev

[Three boundary reruns](validation/dtl-gap-portability-20261230.md)
finished after the original 4,200 s CTest timeouts. Linux Clang
and two Mac development builds passed directly in 5,441, 4,881
and 5,082 s with ASan and UBSan. The separate GCC arm64 runs
remain unresolved. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.

## 30 December 2026 JST · Ordered x86 protein projections · 0.1.74-dev

[Use wider projections and split product reductions](validation/wide-protein-spr-20261230.md)
on the ordered GCC 13 build. M4/M6, parts of RQ-05–06, RQ-08–12
and RQ-20. On four 10k LG+R4 prefixes the combined code reduced
elapsed 5.77%, CPU 6.20% and midpoint scoring 8.64%. Width alone
reduced elapsed 8.40% in another comparison. Smaller OG results
were mixed. Scores, trees and search records agreed in all 20
paired searches. Mac 121/121, Shirokane 92/92 and all 560 fresh
five-method checks passed.

## 30 December 2026 JST · Transposed residual traversal · 0.1.74-dev

[Check child equations before leaving their parent](validation/dtl-early-residual-20261230.md)
without changing either tolerance. M4/M6, parts of RQ-05–06,
RQ-08–12, RQ-14 and RQ-20. All 798,978,972 Linux and 67,108,864 Mac
ordered comparisons matched bitwise. Linux stream elapsed fell
5.05% and CPU fell 4.10%. Mac stream CPU fell 2.71%. Mac 121/121,
Shirokane 92/92, two sanitizer tests and 560/560 fresh controls passed.

## 30 December 2026 JST · Transfer graft adjoints · 0.1.74-dev

[Extend bounded rejoin and verify x86 adjoints](validation/dtl-adjoint-20261230.md)
for positive-transfer SPR. M4/M6, parts of RQ-05–06, RQ-08–12, RQ-14
and RQ-20. Two full Linux score-stream comparisons reduced elapsed
time by 18.72% and a further 12.46% on separate baselines. Maximum
absolute differences were 8.731e-11 and 7.276e-12. Exclusive search
time fell in all eight paired 10k runs. Overall GTR+R4 elapsed fell
2.54% and LG+R4 elapsed rose 6.60%. All capped scores, search traces
and trees agreed. Each build passed 121/121 Mac, 92/92 Shirokane
and 560/560 fresh controls. Two Mac sanitizer tests also passed.

## 30 December 2026 JST · Published build to shared DTL paths · 0.1.74-dev

[Eight paired Shirokane runs](validation/published-10k-20261230.md)
compare 1e727af1 with the compiled sources of 37cce969. M4/M6, parts of
RQ-05–06, RQ-08–12, RQ-14 and RQ-20. GTR+R4 wall fell 72.07% for
one round and LG+R4 wall fell 66.58% for 84,021,000 evaluations.
All pairs agreed in scores, trees and search traces. Peak RSS rose
from 11.27 to 11.90 GiB and 7.32 to 13.78 GiB respectively.
The fixed-root and zero-η fits stopped at the caps, with traceback off.

## 30 December 2026 JST · Zero-length protein tips · 0.1.74-dev

[Project just the observed parent state](validation/lg-identity-tips-20261230.md)
at eligible identity tips. M4/M6, parts of RQ-05–06, RQ-08–12 and RQ-20.
The isolated Mac plugin saved 59–77% elapsed when eligible. Both
fallback controls were slower. On three real OGs Shirokane elapsed
fell 6.43% with 0.86% less CPU. Mac elapsed rose 11.92% then fell
0.26% in a repeat. No consistent whole-fit Mac gain. All 18 paired
first rounds matched scores, trees and traces. Mac 121/121, Linux
92/92, two sanitizer tests and 560/560 fresh controls passed.

## 30 December 2026 JST · Arm protein products · 0.1.74-dev

[Split the maximum reduction and reuse an exact scale](validation/arm-protein-products-20261230.md)
for four-category protein SPR sites on Arm. M4/M6, parts of RQ-05–06,
RQ-08–12 and RQ-20. On the 10,000-tip fixed scorer the first
comparison had flat wall time and lower CPU. A repeat saved 13.01%
wall and 11.87% CPU. All decisions matched. Six first-round OG pairs
matched scores and trees with mixed timing. CTest passed 121/121 on
Mac and 92/92 on the cumulative x86 build. All 560 fresh controls passed.

## 30 December 2026 JST · Linux workspace admission · 0.1.74-dev

[Check available group memory](validation/workspace-headroom-20261230.md)
before funding a large optional LG bank or parallel rescue. M4/M6,
parts of RQ-08–12 and RQ-20. Under a 128 MiB container limit,
the estimate fell from 425 to 125 MiB. A tighter address limit
also took precedence. Live cgroup v2 was verified. Nonstandard
mounts and hidden ancestors remain limitations. Mac 121/121,
Shirokane 92/92 and fresh five-method fits 560/560 passed.

## 30 December 2026 JST · Large LG source blocks · 0.1.74-dev

[Keep full and midpoint projections together](validation/lg-full-source-20261230.md)
on repeated eight-worker LG+R4 transfer refills when the request
fits the workspace estimate. M4/M6, parts of RQ-05–06, RQ-08–12,
RQ-14 and RQ-20. The guarded build reduced elapsed time by 13.28%
and CPU by 17.05% across two Mosaic and two Skew pairs at 84,021,000
evaluations. All four matched likelihoods, trees and search traces.
Peak RSS rose from 13.78 to 26.51 GiB. Unfunded requests retain
the smaller bank. Mac and Shirokane Release CTests passed 121/121
and 92/92 respectively. All 560 fresh five-method controls passed.

## 30 December 2026 JST · Identity partials beside protein tips · 0.1.74-dev

[Reuse a partial row at exact identity](validation/lg-identity-partials-20261230.md)
in the double-precision NEON and AVX20 tip kernels. M4/M6, parts of
RQ-05–06, RQ-08–12 and RQ-20. All 12 one-round LG+R4 DTLX pairs
matched likelihoods, trees and traces. Wall fell 8.97% on Shirokane
and 19.91% on Mac, largely on OG0000035. The two other OGs had
small Linux wall regressions. CTest passed 121/121 on Mac and
92/92 on Shirokane. All 560 fresh five-method controls passed.

## 30 December 2026 JST · Zero-length branch trials · 0.1.74-dev

[Use side products directly at zero](validation/zero-branch-endpoint-20261230.md)
for eligible packed four-rate trials. M4/M6, parts of RQ-05–06,
RQ-08–12 and RQ-20. All 48 local endpoint pairs improved. Four
10,000-tip search pairs matched scores, trees and traces at one
million evaluations. GTR+R4 elapsed time fell 4.61%. LG+R4 used the
same CPU time with 1.88% more elapsed time. Normal termination was
outside this test. Release CTests passed 121/121 on Mac and 92/92
on Shirokane before the extra tiny-mixture cases. The registered
comparison passed 560/560 fresh fits.

## 30 December 2026 JST · DTL work near a cut · 0.1.74-dev

[Split the expensive targets near the cut and share the pruned path](validation/dtl-cut-scheduling-20261230.md)
with coefficient rows in traversal order. M4/M6, parts of RQ-05–06,
RQ-08–12, RQ-14 and RQ-20. The two stages each matched all 798,978,972
Linux placement scores and passed Mac 121/121, Shirokane 92/92 and
560/560 fresh five-method fits. In eight pairs with unchanged trees,
likelihoods and traces, exclusive search fell about 20%. Overall
elapsed time fell 7.19% on the GTR+R4 first round and 1.86% in the
LG+R4 prefix where CPU rose 0.27%. The runs used a fixed root and η.
A [separate combined comparison](validation/dtl-cut-scheduling-20261230.md#combined-effect-of-the-dtl-changes)
against the DTL implementation before target weighting found 48.16%
lower GTR+R4 wall and 12.39% lower LG+R4 wall. All eight paired
searches agreed on scientific results and had lower CPU time.

## 30 December 2026 JST · Ordered AVX-512 DTL sums · 0.1.74-dev

[Keep eight DTL sums in one AVX-512 register](validation/dtl-ordered-avx512-20261230.md)
on supported builds and CPUs. All 798,978,972 Linux placement
scores matched bitwise. In four first-round GTR+R4 pairs and
four LG+R4 prefixes, elapsed time fell 4.26% and 3.13% respectively.
All trees, likelihoods and traces matched. The Mac used the generic
path and showed no gain in the short test.
This checks parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20 at M4/M6.
Release CTests passed 121/121 on Mac and 92/92 on Shirokane.
All 560 fresh five-method control fits matched the reference records.

## 30 December 2026 JST · DTL outside messages · 0.1.74-dev

[Reuse outside weights below an unchanged DTL subtree](validation/dtl-outside-rejoin-20261230.md)
after a componentwise check at 1e-12. In 798,978,972 Linux scores
the maximum absolute difference was 3.638e-12. All eight capped pairs
preserved trees, likelihoods and traces. Total GTR+R4 wall fell
8.29% and CPU 9.37%. LG+R4 exclusive search fell 16.22%, though
only one of four LG prefixes ran faster overall.
This checks parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20 at M4/M6.
Release CTests passed 121/121 on Mac and 92/92 on Shirokane.
All 560 fresh five-method control fits matched the reference records.

## 30 December 2026 JST · SPR lookahead cursor · 0.1.74-dev

[Deliver up to 256 cut and target pairs together](validation/spr-screen-endpoints-20261230.md)
in the large DTL sequence screen. This covers parts of RQ-05–06,
RQ-08–12, RQ-14 and RQ-20 at M4/M6. Mac 121/121, Shirokane 92/92
and 560/560 five-method fits passed. Eight paired 10k scans preserved
scores, trees, RF and trace. Candidate generation time fell 55% in
GTR+R4 and 53% in LG+R4. Overall wall fell 4.31% and 4.85% respectively.
LG CPU varied by host. These are capped scans with fixed root and η.

## 30 December 2026 JST · Repeated LG transfer panels · 0.1.74-dev

[Reuse path scales and omit inactive source intervals](validation/lg-inactive-source-20261230.md)
when the saved root is published and the subtree contains no live edge.
M1/M4/M6, parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20. The two
stages each passed Mac 121/121, Shirokane 92/92 and 560/560 fresh
five-method controls. In four paired 10k LG+R4 prefixes the combined
change saved 23.03% elapsed and 16.94% CPU at 0.113 GiB higher peak RSS.
All 24 Linux and eight Mac fits reached their evaluation budgets with
paired scores and trees unchanged. Convergence was outside these runs.

## 30 December 2026 JST · DTL reference coverage · 0.1.74-dev

[Sharing the unused coefficient allowance](validation/dtl-coverage-20261230.md)
cut total time 6.37% in four GTR+R4 first-round pairs and 3.47%
in four LG+R4 prefix pairs at 10k tips. Peak RSS grew by at most
0.011 GiB across the model maxima. All eight pairs retained the
scores, tree and trace. The largest absolute difference across
798,978,972 raw Linux scores was 3.64e-12.
This checks parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20 at M4/M6.
Release CTests passed 121/121 on Mac and 92/92 on Shirokane.
All 560 fresh five-method control fits matched the reference records.

## 30 December 2026 JST · Larger DTL refills · 0.1.74-dev

[Wide DTL refills](validation/dtl-refill-size-20261230.md) reduced
time by 21.42% for four 10k GTR+R4 first-round pairs. LG+R4 prefix
time rose 2.43% despite 27.34% lower exclusive search time. All eight
pairs matched in scores, trees and traces. All 798,978,972 Linux
DTL scores were identical. These runs stop at fixed work limits.
This checks parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20 at M4/M6.
Release CTests passed 121/121 on Mac and 92/92 on Shirokane.
All 560 fresh five-method control fits matched the reference records.

## 30 December 2026 JST · DTL target coefficients · 0.1.74-dev

[Reusing target coefficients](validation/dtl-weighted-targets-20261230.md)
reduced wall time by 8.24% across four positive-transfer 10k DNA
round pairs and by 3.24% across four protein prefix pairs. Peak RSS
rose about 0.30 GiB. Of 798,978,972 Linux DTL scores, the largest
absolute difference was 7.28e-12. Final results and traces matched
for all eight pairs. These runs have explicit work limits.
This checks parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20 at M4/M6.
Release CTests passed 121/121 on Mac and 92/92 on Shirokane.
All 560 fresh five-method control fits matched the reference records.

## 30 December 2026 JST · DTL gap buffer portability · 0.1.74-dev

[Explicit aggregate construction](validation/dtl-gap-portability-20261230.md)
fixes the Clang 18 and libstdc++ 13 build of the M4/M6 SPR path.
The integrated snapshot passed four targeted Linux sanitizer checks,
121/121 Mac Release tests and 560/560 fresh five-method fits.
The longer Linux boundary test was pending. This covers parts of
RQ-05–06, RQ-08–12 and RQ-20.

## 30 December 2026 JST · Identity projection through normal stop · 0.1.74-dev

All [eight DTLX runs](validation/identity-dna-20261229.md#normal-stopping-on-the-four-ogs)
stopped normally on four real GTR+R4 inputs. Each pair matched in
scores, tree, event counts and trace. Wall time fell 3.38% and CPU
2.12% in aggregate. Two pairs ran faster. OG38 took 6.19% longer.
This extends the M1/M4/M6 checks of RQ-08–12, RQ-14 and RQ-20.

## 30 December 2026 JST · Direct LG tip projections · 0.1.74-dev

The [observed-tip comparison](validation/lg-tip-writes-20261230.md)
covers M1/M4/M6 and parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20.
Four 10k Linux pairs saved 3.08% CPU and 1.99% wall time through
84,021,000 evaluations. Trees, scores and traces matched. Mac retains
two-lane additions after scalar code regressed. Mac Release passed
121/121 CTests after restoring an omitted fixture in a private export.
Linux passed 92/92, the [five-method comparison](five_method_comparison.md)
560/560.

## 30 December 2026 JST · Reuse neutral single DNA SPR scores · 0.1.74-dev

The [zero-edge checks](validation/neutral-spr-20261230.md) cover M4/M6
and parts of RQ-08–12, RQ-14 and RQ-20. The normal OG35 search
used 52.78% less wall time and saved 11,745,918 ordinary calls.
All eight capped and three finished normal pairs agreed in tree
and scores. OG35 charged 66 fewer evaluations at normal stop.
One normal pair was still running. Mac passed 121/121 CTests,
Linux 92/92 and the focused Mac sanitizer test passed. All
[560 fresh fits](five_method_comparison.md) matched their controls.

## 30 December 2026 JST · Unrestricted binary SPR runs · 0.1.74-dev

The [two complete move streams](validation/binary-spr-runs-20261230.md) cover
M4/M6 and parts of RQ-08–12, RQ-14 and RQ-20. All 798,979,654
ordered endpoints matched scalar traversal. Bulk emission CPU time
fell 67.08% on Linux and 34.01% on Mac. This measures the cursor
alone. Mac passed 121/121 CTests and Linux 92/92. The
[five-method control](five_method_comparison.md) passed 560/560.

## 30 December 2026 JST · One complete LG+R4 round with retained source rows · 0.1.74-dev

The [four paired 10k runs](validation/lg-source-bank-20261230.md#complete-unrestricted-rounds)
cover M1/M4/M6 and parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20.
The eight fixed-root fits reached their one-round stop with
identical scores, trees, RF and traces within each pair. Total wall
time fell 28.61% and CPU time 28.87%. Peak RSS rose from 7.634 to
13.438 GiB. Both trees ran in both orders.

## 30 December 2026 JST · DTL preparation across skipped SPR views · 0.1.74-dev

The [nonconsecutive SPR comparison](validation/dtl-gap-frontier-20261230.md)
covers M4/M6 and parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
Across 16 paired searches on four real OGs, DTL inside preparation
took 19.14% less elapsed time. Total wall time fell 6.37% on DNA
and rose 1.79% on protein. Scores, trees and traces matched through
the two seven-round starts in all pairs. Mac passed 121/121 CTests,
Linux 92/92, the targeted Mac sanitizer check 1/1 and the
[five-method comparison](five_method_comparison.md) 560/560 fresh fits.

## 30 December 2026 JST · Reuse target sources within one DTL cut · 0.1.74-dev

The [source reuse checks](validation/dtl-source-rows-20261230.md) cover
M4/M6 and parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20. Reusing
unchanged target rows saved 3.89% of Linux CPU and 4.31% of Mac
CPU for the complete streams. All 798,978,972 scores agreed on each
platform. The eight search pairs matched on likelihoods, trees,
RF and trace. The elapsed differences were small and varied by run.
Mac passed 121/121 CTests, Linux 92/92, the focused sanitizer test
1/1 and the [five-method suite](five_method_comparison.md) 560/560
fresh fits.

## 30 December 2026 JST · Route repeated DTL placements by slot · 0.1.74-dev

The [duplicate routing checks](validation/dtl-slot-routing-20261230.md)
cover M4/M6 and parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20. Both
Linux and Mac matched all 798,978,972 streamed DTL scores. CPU time
for the stream fell 4.10% and 1.32% respectively. On eight 10k
search pairs the fitted results matched. Total wall time fell 1.13%
for one GTR+R4 round and 0.30% for the LG+R4 prefix. Search CPU time
rose slightly. Mac passed 121/121 CTests, Linux 92/92, a targeted Mac
sanitizer test 1/1 and the [five-method suite](five_method_comparison.md)
560/560 fresh fits.

## 30 December 2026 JST · Complete rounds with LG source views · 0.1.74-dev

The [one-round comparison](validation/lg-source-views-20261230.md#complete-unrestricted-rounds)
for M1/M4/M6, RQ-04–06, RQ-08–12, RQ-14 and RQ-20 covered both
10k LG+R4 trees. Elapsed time fell 16.74% and CPU time fell 17.48%.
Both pairs matched on likelihoods, branches, tree, trace and RF. All
four fits reached the one-round stop with fixed root and η.

## 30 December 2026 JST · Whole rounds with raw dot reuse · 0.1.74-dev

The [Linux replays](validation/graft-dots-20261229.md#linux-score-stream)
for M4/M6, RQ-05–06, RQ-08–12, RQ-14 and RQ-20 matched all
798,978,972 DTL scores. Raw scoring took 22.84% less elapsed time.
All eight 10k pairs matched on scores, trees and traces. Over one
complete fixed-root round, GTR+R4 took 15.10% less elapsed time
and LG+R4 took 1.09% less, with two slower Skew protein pairs.

## 30 December 2026 JST · SPR batching at normal stops · 0.1.74-dev

The [20 real OG comparisons](validation/normal-search-timing-20261229.md#effect-of-spr-batching-on-real-ogs)
cover M4/M6 and parts of RQ-08–12 and RQ-14. One unbatched LG+R4
fit timed out after 30,000 s. Batching reduced elapsed time in all
19 complete pairs, with lower final joint log likelihood in 11/19
and different trees in 19/19. This comparison changes no defaults.

## 30 December 2026 JST · Read saved LG projections in place · 0.1.74-dev

The [direct read checks](validation/lg-source-views-20261230.md) cover
M1/M4/M6 and parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20. Four
eight-core Shirokane pairs on two 10k LG+R4 trees took 16.46% less
elapsed time and 16.90% less CPU at 84,021,000 evaluations. All
paired scores, trees, RF and search traces matched. Mac passed
121/121 CTests, Shirokane 92/92 and the [five-method suite](five_method_comparison.md)
560/560 fresh fits. These measurements cover the start of one round.

## 30 December 2026 JST · Verify cached DNA branches in parallel · 0.1.74-dev

The [GTR+R4 checks](validation/cached-dna-branches-20261229.md) cover
M1/M4/M6 and parts of RQ-08–12, RQ-14 and RQ-20. In three eligible
eight-core Shirokane pairs with normal stopping, checking branch moves
took 63.46% less elapsed time. Total wall fell 9.05%, with two wins
and a 0.74% increase on OG35. At 18 rounds, elapsed time rose 1.36%
across the six eligible pairs. All twelve pairs including the control
agreed on trees, scores and search traces. Mac passed 121/121 CTests,
Shirokane 92/92 and the [five-method suite](five_method_comparison.md)
560/560 fresh fits. The Ubuntu arm64 sanitizer check covers fallback.

## 30 December 2026 JST · Reuse DTL workers within an SPR scan · 0.1.74-dev

The [repeated DTL refill tests](validation/dtl-worker-reuse-20261230.md)
cover M4/M6 and parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
The Mac and Linux controls each matched all 798,978,972 binary64
scores. Elapsed time increased on the shared Mac and decreased by
2.35% on eight pinned AMD cores on Shirokane. In the separate
eight-core paired searches, GTR+R4 took 6.07% less elapsed time for
one full unrestricted round and LG+R4 took 3.97% less to 84,021,000
evaluations. All eight pairs agreed on trees, scores, RF and traces.
Mac passed 121/121 CTests and the two focused sanitizer checks. Linux
passed 92/92 CTests. The [five-method suite](five_method_comparison.md)
passed all 560 fresh fits.

## 30 December 2026 JST · Internal LG source projections · 0.1.74-dev

[Reuse of internal projections](validation/lg-source-bank-20261230.md)
covers M1/M4/M6 and parts of RQ-04–06, RQ-08–12, RQ-14 and RQ-20.
On eight Shirokane cores, four paired 10k LG+R4 prefixes used 22.16%
less wall time and 23.78% less CPU. Peak RSS rose from 7.545 to
13.348 GiB. Explicit memory plans and CPU limits skip this cache.
Each run stopped at 84,021,000 evaluations. All paired results matched
on scores, RF, trees and search traces. Mac passed 121/121 CTests,
Shirokane 92/92 and the [five-method control](five_method_comparison.md)
560/560. Additional arm64 Linux sanitizer runs timed out twice on
`spr_boundary` and `spr_stream_correctness` without a diagnostic.

## 30 December 2026 JST · 10k cursor search checks · 0.1.74-dev

The [eight-worker cursor comparison](validation/spr-cursor-rollback-20261230.md#paired-10k-searches)
extends M4/M6 checks for RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
Four complete GTR+R4 first rounds took 10.01% less total elapsed time
with rollback. The four LG+R4 prefixes took 3.01% longer despite
a drop in exclusive search time. All 16 runs were partial as planned
and all eight pairs matched on scores, trees, RF and search traces.

## 30 December 2026 JST · Normal stops with partitioned log scaling · 0.1.74-dev

The [full Triphyophyllum comparison](validation/partition-log-scaling-20261229.md#normal-stopping-on-ten-real-orthogroups)
extends the M1/M4/M6 checks for RQ-08–12, RQ-14 and RQ-20. All 40
all-root DTLX fits stopped normally. Results matched exactly in each
of the 20 pairs. CPU time fell in every pair, by 6.86% overall.
Elapsed time fell 0.99% across ten DNA cases and 3.86% across ten
protein cases. The [10k endpoint report](validation/deferred-dtl-moves-20261230.md#effect-on-10k-searches)
now identifies the three pairs that ran on EPYC alongside five on Xeon.

## 30 December 2026 JST · Deferred SPR search timings · 0.1.74-dev

The [eight paired 10k searches](validation/deferred-dtl-moves-20261230.md#effect-on-10k-searches)
extend the M4/M6 checks for RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
On Shirokane, generating endpoints in bulk saved 12.96% elapsed and
5.59% CPU across four GTR+R4 pairs completing one unrestricted round.
Four LG+R4 pairs stopped at 84,021,000 evaluations and saved 3.07%
elapsed with little CPU change. All 16 runs were partial as planned.
The tree, RF, scores and search trace agreed within each pair.

## 30 December 2026 JST · Private SPR cursor rollback · 0.1.74-dev

The [deferred SPR stream](validation/spr-cursor-rollback-20261230.md)
can retry a warm block by restoring its cursor and undoing adjacent
clade insertions. This covers M4/M6 and parts of RQ-05–06, RQ-08–12,
RQ-14 and RQ-20. Four late 10k DTL pairs on Shirokane used 9.25%
less wall time and 2.85% less CPU in aggregate. All four improved.
Mac agreed on all 798,978,972 scores and retired 5.48% fewer
instructions. The original Release build passed 121/121 CTests on
Mac and the isolated Linux build passed 92/92. The neighborhood
ASan/UBSan test and 560/560 fresh [five-method fits](five_method_comparison.md)
passed. Search-level tests were still running.

## 30 December 2026 JST · Exact DNA identity projections · 0.1.74-dev

The CPU-4State-Double [compact DNA kernel](validation/identity-dna-20261229.md)
can skip a projection through an exact identity matrix. This covers
M1/M4/M6 and parts of RQ-08–12, RQ-14 and RQ-20. Seven of eight
Shirokane OG pairs finished sooner at the same round limit.
Total elapsed time fell 2.17% and CPU fell 2.30%. All eight pairs
agreed on trees, likelihoods and search traces. Mac instructions
fell 14.54–29.59% on OG35 but wall time was mixed. Release checks
passed 121/121 on Mac, 92/92 on Shirokane and 560/560 in the
[five-method control](five_method_comparison.md). All three focused
ASan/UBSan tests passed. Normal-stop comparisons remain separate.

The deferred SPR endpoint change in `f6834174` also passed the
Ubuntu arm64 ASan/UBSan neighborhood test.

## 30 December 2026 JST · Deferred SPR endpoints · 0.1.74-dev

The [positive-transfer stream](validation/deferred-dtl-moves-20261230.md)
can enumerate private endpoints without materializing every candidate
tree. This covers M4/M6, RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
Ordered score digests agreed over 798,978,972 values. Whole-stream
instructions fell 10.88% while wall rose 40.22% on a busy Mac.
In late ABBA slices CPU fell 7.42% and wall fell 9.90%, with signs
depending on order for wall time. Two Release builds each passed
121/121 CTests and 560/560 fresh [five-method fits](five_method_comparison.md).
Shirokane passed 92/92 CTests. Linux late slices on the same eight
cores took less wall and CPU time in all four pairs (−12.62% and
−5.50% in total). The full analysis speedup remains unmeasured.

## 29 December 2026 JST · Full LG+R4 SPR round · 0.1.74-dev

The follow-up to `84a3fa9b` covers M4/M6 and RQ-08–12, RQ-14
and RQ-20. Shirokane [complete first rounds](validation/lg-cut-balance-20261229.md#complete-first-spr-round)
on two 10k simulations took 24.41% less wall time in aggregate.
All four pairs were faster, with 3.96% more CPU in total and
unchanged scores, trees and traces. The eight fits reached the
one-round limit. This does not establish convergence time.

## 29 December 2026 JST · Repeated graft dot products · 0.1.74-dev

[Repeated ordered cut IDs](validation/graft-dots-20261229.md) can
reuse a raw dot when the target's normalized outside row and inside
row are both unchanged. This covers M4/M6 and parts of RQ-05–06,
RQ-08–12, RQ-14 and RQ-20. On two 10k Mac score streams all
798,978,972 values matched. Elapsed time fell 22.17% and CPU fell
36.87%. The standalone scorer's maximum RSS rose from 489 to 827 MiB.
The optional table is limited to 384 MiB and disabled for explicit
memory plans. Release CTests passed 121/121 on Mac and 92/92 on
Shirokane, with targeted ASan/UBSan coverage and 560/560 fresh
[five-method fits](five_method_comparison.md). Full Linux round
comparisons were in progress.

## 29 December 2026 JST · Reusing DTL vectors · 0.1.74-dev

The [positive-transfer SPR change](validation/graft-vectors-20261229.md)
covers M4/M6 and parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20.
It reduces copying and allocation while retaining the ordered dot
product and path scale. On two 10k trees, all 798,978,972 streamed
Mac scores matched. Late-slice time fell by 10.72% on Mac and 7.89%
on Shirokane. The 32,021,000-evaluation Linux prefixes had unchanged
results with mixed total wall (DNA −1.23%, AA +2.96%). All 16 fits
were partial. CTests passed 121/121 on Mac and 92/92 on Shirokane.
Ubuntu arm64 ASan/UBSan passed 2/2 targeted tests and the
[five-method control](five_method_comparison.md) matched on 560/560
fresh fits.

## 29 December 2026 JST · Partitioned log scaling · 0.1.74-dev

The [BEAGLE scaling revision](validation/partition-log-scaling-20261229.md)
covers M1/M4/M6 and parts of RQ-08–12, RQ-14 and RQ-20. The four-category
SIMD scaler now handles eligible site partitions on CPU. Release CTests
passed 121/121 on Mac and 92/92 on Shirokane, plus 1/1 targeted Ubuntu
arm64 ASan/UBSan kernel test. The [five-method suite](five_method_comparison.md)
completed 560/560 fresh fits with unchanged accuracy. At five rounds
per search, the eight-core Shirokane OG pairs had identical trees and
scientific results. Total elapsed time fell 5.82% for DNA and 4.66%
for protein. One protein run was slower. Normal stopping is a separate
comparison.

## 29 December 2026 JST · Reproducible Linux controls · 0.1.74-dev

Two development tests failed on the [previous Linux CI run](https://github.com/kfuku52/aioi/actions/runs/52469948391).
This test-only change covers M4/M6 and parts of RQ-06, RQ-07, RQ-10–12
and RQ-14. The CLI, decoder, model and runtime memory limits are unchanged.

- The X1 mixed-lock fixture admits two tied rotations. GCC and AppleClang
  chose different consumed source clades. The test now decodes the actual
  choice independently using the leaf-set digests and checks the lock.
  Deterministic pairs exercise a changed source with equal counts,
  unchanged blocks, gains, losses, multiplicities and target changes.
- The gzip test measures startup RSS on a tiny input to retain enough
  headroom for instrumented builds. It keeps the original 128 and
  256 MiB floors, checks the decoded size and requires early refusals
  at the specific input and stage. In the Linux sanitizer run RSS was
  187,834,368 bytes and the test used 243 and 372 MiB. The same binary
  rejected the small example at 128 MiB as before.

On Ubuntu 24.04 arm64 with GCC 13.3 and ASan/UBSan at `-O1`, a
three-test reproduction on the original runtime went from 1/3 to 3/3
(`x1_within_trial`, `gzip_streams`, `gzip_contract`). The integrated
Release builds passed 121/121 on AppleClang 21, including references,
and 92/92 on Shirokane GCC 13.2 x86-64 with benchmarks enabled
(job 137589564). The Mac CLI matched the preceding five-method binary
byte for byte. Hosted GitHub Actions has yet to run on these commits.

## 29 December 2026 JST · Eight-worker SPR load balancing · 0.1.74-dev

The [LG+R4 trial](validation/lg-cut-balance-20261229.md) covers M4/M6
and parts of RQ-08–12, RQ-14 and RQ-20. Eight workers can split an
unusually long surviving cut on a screened positive-transfer panel.
The Mac Release build passed 121/121 CTests and the Shirokane build
passed 86/86 native tests. The [five-method control](five_method_comparison.md)
completed 560/560 fresh fits with unchanged accuracy records. Across
four paired Shirokane runs at 32,021,000 evaluations, elapsed time fell
19.52% and CPU rose 1.03%. All returned trees and scores matched within
pairs. These were fixed-root partial searches. The shorter Mac control
showed no overall speed gain. Convergence time remains unmeasured here.

## 29 December 2026 JST · Decoded input budget · 0.1.74-dev

This [gzip and memory revision](validation/gzip-memory-20261229.md)
covers M0/M6 and parts of RQ-02, RQ-03, RQ-07, RQ-10–12 and RQ-14.
With `--memory-limit`, the CLI checks one cumulative allowance as it
reads the decoded inputs, including optional files and concatenated
gzip members. It still hashes physical input bytes in that pass. The
standalone C++ preflight counts regular gzip files in bounded space
and defers nonregular streams. The subsequent workspace plan and RSS
checks continue to apply. This is a soft process budget.

The Release build on Apple M2 Max used AppleClang 21, CMake 3.31.8,
pinned CPU BEAGLE and system zlib 1.2.12. All 121 CTests passed with
benchmarks and reference tests enabled. Five relevant tests also passed
with AddressSanitizer and UndefinedBehaviorSanitizer. Independent
checks covered compressed and mixed inputs, FIFOs, corruption, history
restoration and the 384 MiB decoded run ceiling. All 560 fresh fits in
the [standing comparison](five_method_comparison.md) matched the prior
objectives, output tree hashes, η and accuracy metrics.

## 29 December 2026 JST · Native gzip file I/O · 0.1.72-dev

The [gzip options](guide.md#read-and-write-gzip-files) extend M0/M6
(RQ-02, RQ-03, RQ-07, RQ-10–12 and RQ-14). The native CLI links system
zlib. A lowercase `.gz` selects compressed input, including saved runs.
`--gzip` compresses prefix data files. Explicit model, timing and
progress paths use their own suffix. Streams to the terminal, lock
records and the history completion marker remain plain. Input and
output digests cover stored bytes. The restoration provenance also
includes the absolute saved-run path. Use a fresh prefix to switch
compression. See the [file contract](file_formats.md) and
[recovery instructions](output_recovery.md).

Release checks on an Apple M2 Max used AppleClang 21, CMake 3.31.8,
system zlib 1.2.12 and the pinned CPU BEAGLE subset. All 121 CTests
passed with benchmarks and reference tests enabled. Native tests covered interrupted writes
and rollback. The installed CLI passed the guide example with mixed
inputs, three-alphabet validation, concatenated members, overwrite
protection and independent decoding with Python gzip and the system
gzip utility.
Fourteen damaged inputs were rejected with exit 2. A 385 MiB decoded
run exceeded the 384 MiB limit and returned exit 5 without publication.

The new compressed and previous plain runs agreed on the objective,
tree and model export for GTR+R4 and LG+R4 DTLX inference on the
example inputs. Fixed-tree evaluations on Triphyophyllum OG0000035
(600 tips, 1,752 DNA or 584 amino acid columns) agreed with the
archived plain runs on scores, trees, support and all 233 and 236
representative X blocks respectively. Restoration of the saved
10,000-tip X1-A run 137575126.1 B preserved all 2,249 X blocks.
The four history files totaled 24,325,345 decoded and 6,364,829
compressed bytes, excluding the marker. No changes to search,
optimization or likelihood calculations were involved.

The initial memory estimate uses on-disk sizes and can underestimate
decoded input space. The saved-run limit applies to decoded bytes.
The small DNA example reproduced a pre-existing FreeRate export
outside the ML start bounds. Both plain and compressed imports reject
those values identically. A valid GTR+R4 start and the LG+R4 export
were accepted. No change to model parameter bounds was made.

## 29 December 2026 JST · Within-species X1 selection · 0.1.72-dev

The [conditional experiment](validation/within-selection-20261229.md)
covers M4/M6, RQ-06, RQ-11 and RQ-17. At `7dd17f9c`, the development
target `aioi_x1_within_trial` compares shared η with within-species η
fixed at zero. Both models retain the saved mixed η. Internal
traceback and independent replay now accept either pair of rates.
Standard inference, its output schema and the installed commands keep
the shared rate. There is no new default filter.

The two candidate histories tied on D, T1, T2 and empty boundaries
in all 570 states with a within-species call. A strict cost test with
mixed clade assignments protected removed 958 of 1,850 within-species
calls in 20 plant fits and all 739 correct calls on 400 one-species
positives. The study includes 2,947 saved states, five at 10,000 tips.
It tests fixed trees and rates. There is no new topology search
accuracy claim or calibrated threshold.

Release checks on Apple M2 Max used AppleClang 21, CMake 3.31.8 and
the pinned CPU BEAGLE build. All 119 CTests including the optional
reference suite passed. After the benchmark-only solver and assignment
changes, all five relevant CTests passed again. The installed aioi
binary remained byte-identical. The [fresh five-method comparison](five_method_comparison.md)
completed 560/560 fits with unchanged fitted results and tree digests.

## 29 December 2026 JST · 10,000-tip event histories · 0.1.72-dev

The [traceback and restoration checks](validation/history-10k-20261229.md)
cover M4/M6, RQ-06, RQ-11 and RQ-17. At `20223369`, constant undated
history reconstruction retains one channel choice and the scores per
observed state. It recovers the selected hidden joins on demand. Saved
states use a fresh batched summed-likelihood check before independent
history replay. The likelihood used in optimization is unchanged.

On a shared M2 Max all 12 saved DTLX records from four 10,000-tip,
1,000-species simulations produced verified histories in 3.18–33.30 s
with 655.9–876.7 MiB peak RSS. Two inputs reached fit budgets and one
was a fixed-tree evaluation. The previous version exited with code 5
on the X1-A post-restart control. Five paired inline tests across DL,
DLX, DTL and DTLX preserved scores, searches and trees. Restoring each
traced file reproduced its embedded events and X blocks. Larger state
spaces still face explicit limits. Two of five real OG inputs differed
by one or two X blocks between Linux output and Mac restoration with
both the old and new Mac builds.

Mac Release passed 93/93 native tests. All 25 development reference
tests passed in a Python 3.12 environment with `reference/requirements-ci.txt`
after initial environments lacked jsonschema or NumPy. The [five-method
suite](five_method_comparison.md) passed all 560 fresh fits. Shirokane
Release passed 84/84 tests and all four restorations in job `137576646`.
Those counts matched the Mac on the same inputs. In X1-A the platforms
assigned 194 within-species X blocks differently. Four archived X1-B
all-root searches from `137575671` stopped normally in 2,004–2,259 s
on earlier builds. The Mac restored their histories in 3.18–3.53 s
with identical event tables. This isolates restoration time from search.

## 29 December 2026 JST · Large SPR panels, rescue and FreeRate · 0.1.71-dev

[Validation and limitations](validation/spr-paths-rescue-20261229.md)
cover parts of M4/M6 (RQ-04–06, 08–12, 14, 16–18, 20). The LG+R4
transfer panel reuses measured projections on the same changed path
at `a24fedc2`. Across four 10,000-tip capped ML pairs on Shirokane,
wall fell 1.53% and CPU fell 1.65%. Two pairs took longer. All eight
results were partial and each pair matched on tree, trace, RF and scores.

At `4c66de80`, eligible final NNI and SPR branch sweeps use private
teams with ordered reduction and a serial fallback. A 1,024-tip LG+R4
control saved 31.6% on NNI and 19.5% on SPR with about twice the peak RAM.
Short DNA timing was mixed. Mac Release passed 93/93 tests and Shirokane
Release passed 84/84 with benchmark targets disabled. The [fresh JC
comparison](five_method_comparison.md) passed 560/560 fits. These results
do not establish a speedup to normal termination on large all-root fits.

On Shirokane the [fitted 10,000-tip NNI comparisons](validation/spr-paths-rescue-20261229.md#fitted-x1-starts)
finished normally in both orders on both inputs. GTR+R4 wall fell
29.26% and LG+R4 wall fell 23.06%. Mutual RF was zero in all four
pairs and the traces matched. Peak RSS rose to 7.49 and 15.87 GiB.
The first four of twenty real all-root comparisons matched on scores,
trees and event counts. None invoked the new terminal branch teams.

`9fc6e302` extends the opt-in restart on fixed-η, fixed-root LG+R4 NNI
fits. Two verified evaluations moved the 10,000-tip X1-A fit past
the six-round control by round five. Only the accelerated fit stopped
normally. Both had RF 14. `b4ed5c34` extends selected SPR panels to
16, 32 and 64 requested workers. In two capped LG+R4 controls the Mac
saved 54–57% at 16 requested threads with branches fixed. Short GTR+R4
controls showed no clear benefit. Physical scaling remains unmeasured.
The integrated Release passed 93/93 Mac tests, 84/84 Shirokane tests
and 560/560 fresh JC fits. The original spec bundle is unchanged.

## 29 December 2026 JST · Native LG+R4 SPR rechecks · 0.1.71-dev

The [paired ML results and regression controls](validation/lg-ml-panels-20261229.md)
cover parts of M4/M6 for LG+R4 (RQ-08), large CPU searches (RQ-09,
RQ-10), tree and budget reporting (RQ-11, RQ-14) and native builds,
tests and installation (RQ-12, RQ-20). Native Release CTest passed 93/93
at each of `38a673bf`, `8ee86c89` and the merged `79d2c88c`.
At `79d2c88c`, the Mac Debug build with ASan/UBSan and `-O1` passed
the targeted `spr_boundary` CTest (1/1) in 1235.55 s.

At `8ee86c89`, an exact conflict on zero-length edges can save a full
sequence recheck without changing the joint charge. The direct regression
skipped 12/12 certified rechecks and kept 12/12 protected and 12/12
ambiguous-model rechecks. The two installed 0.1.70-dev builds optimized
branches on two 10,000-tip simulations with fixed roots and η = 0.
All four pairs agreed on scores, trees and RF. Full sequence calls fell
from 226,992 to 86,116 and total wall time from 2461.14 to 1706.76 s
(30.65%) on the shared M2 Max. All 8/8 runs were partial at 32,021,000
evaluations (exit 6). Convergence remains unmeasured.

## 27 December 2026 JST · FreeRate restart and LG+R4 screening · 0.1.65-dev

M4/M6 checks cover [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) RQ-05, RQ-06 and
RQ-08 (models), RQ-09 and RQ-10 (large CPU runs), RQ-11 and RQ-14
(search results and CLI), RQ-16 and RQ-17 (joint scoring) and RQ-12
and RQ-20 (native builds).
See the [paired results and limits](validation/continued-improvements-20261227.md).

* **`a8defb4b`** adds [`--freerate-restart`](validation/r4-restart-20261227.md)
  for eligible undated DTLX ML fits with branch optimization and GTR+R4
  or LG+R4. It is off by default. At most one full trial counts against
  the evaluation budget. Acceptance requires a finite joint objective
  gain above 1e-8. On the two 10,000-tip X1 simulations, enabling it
  raised the score and took longer. Raw unrooted RF to truth rose from
  4 to 6 on DNA and fell from 16 to 14 on protein. Of 20 Triphyophyllum
  pairs, 18 finished normally on both arms and 17 of those agreed on
  topology. Truth is unknown. Two DNA pairs reached the round cap.
* **`54aaa39e`** integrates [LG+R4 identity screening](validation/lg-identity-adoption-20261227.md).
  Exact conflicts on zero-length paths and two finite bounds can rule
  out placements against a fixed incumbent with positive rates. Uncertain
  placements retain ordinary scoring. Refits, rankings and replay are
  outside this screen. On Shirokane, all 18 pairs matched on scores,
  tree, RF, model, trace and charged work. All 36 runs stopped at budget
  (exit 6). At 32,021,000 evaluations, median wall time fell from
  772.130 to 321.115 s on Mosaic and 740.830 to 223.025 s on Skew.
  These fixed-branch results cannot predict full ML search time.
* **Separate experiments.** The native ML results for
  [`lg_native_conflicts.patch`](validation/lg-native-conflicts-20261227.md)
  apply only to that benchmark patch on `a8defb4b`. Its effect on time
  to normal termination remains unmeasured. Both
  [NNI before global SPR](validation/nni-before-global-20261227.md) and
  [its gain threshold](validation/nni-priority-20261227.md) remain
  experimental. Production search defaults are unchanged.

Both revisions passed native C++20 Release CTest with pinned BEAGLE and
reference tests off on Mac arm64, **88/88** in 250.47 s at `a8defb4b`
and **88/88** in 690.86 s at `54aaa39e`. Linux GCC 13.2 passed **84/84**
for each. Each [five-method run](five_method_comparison.md) returned
560/560 fresh successes with matching model results, trees and accuracy
across builds. JC DNA exercises neither LG nor R4. Concurrent load varied
too much for a speed comparison between builds.

## 27 December 2026 JST · Ten empirical Triphyophyllum orthogroups · 0.1.65-dev

[Shirokane report](validation/medium27.md) · 26–27 December JST · M4/M6 · [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) RQ-05–06, RQ-08–12 and RQ-16–17

* GCC 13.2 Release with CPU BEAGLE compared 0.1.62-dev (`47e77e3e`) with 0.1.65-dev (`415c5962`) on 400–600 tips before the separate recovery update. Of 20 DTLX pairs, 18 stopped normally. Median paired wall savings were 11.15% on DNA (8/8 faster) and 5.75% on protein (7/10 faster). OG38 DNA returned two round-limited partials. OG35 DNA timed out and its retry was pending at 02:51:14 JST.
* All nine completed DNA pairs matched on tree, J and normalized trace. Protein splits differed in 6/10 pairs and in 4/10 after zero-edge contraction. Single pairs on shared hosts and unknown truth limit speed and accuracy claims. Across all 38 runs in the 19 finished pairs, each species tree had 24 tips. The verified `species` field counts distinct mapped species, including 1 for OG35 protein and 22 for OG68 DNA and protein.
* Verified all three supplied hashes, 19 CSV pairs against JSON and nine array summaries. [Existing tests at 415c5962](validation/weekend-integrated-20261227.md#what-ran) passed 91/91 native and 116/116 reference-enabled Release CTests on macOS. No new builds, CTests or benchmarks ran for this report.

## 27 December 2026 JST · LG+R4 zero-rate SPR recovery · 0.1.65-dev

M4/M6 and selected M7 checks under [AIOI_SPEC 0.3.0](../AIOI_SPEC.md)
§§7–8, 12–13 and 15–16 cover RQ-04–06, 08–12, 14, 16–18 and 20–21.
The [validation report](validation/weekend-recovery-20261227.md) and [audit JSON](validation/weekend-recovery-20261227.json) record commands, hashes,
warnings and limits.

* Applied the standalone recovery patch once to `9eaf5e97`. Both source
  and boundary tests match the Linux trial. The wide transfer screen
  accounts for exact invariant mass and checks uncertain paths per
  placement. Uncertified targets retain ordinary scoring. Model, CLI,
  tolerance, budgets and contender verification are unchanged.
* **Linux** recorded 8/8 paired tasks and 48/48 verified partials with
  zero missing, failed or timed out. Recovery was faster in all 14
  measured zero-rate pairs. Wall savings by task were 34.60–60.53% on gapped 10,000-tip simulations.
  Two positive controls were mixed. J, tree, trace and RF matched
  within every task. Long Mosaic rejected one extra placement. A separate
  [Mac replay](validation/weekend-recovery-20261227.md#the-additional-mosaic-rejection)
  found one new drop 6.78978 nats below its floor and 493 bit-identical
  common survivors. Linux has aggregate counts only. These are fixed
  prefixes with no empirical orthogroups or full searches.
* **Mac** passed 91/91 native and 116/116 reference-enabled Release
  CTests with benchmarks, 1/1 reuse repeat and 19/19 focused Debug
  ASan/UBSan tests. Fresh installation contracts passed. One Linux-only
  subtest skipped on macOS. Each build emitted 100 warnings. Both full
  suites logged CMP0054 warnings. No sanitizer diagnostics appeared.
* [Five methods](five_method_comparison.md) passed 112/112 per method,
  560 fresh successes with zero missing, failed, partial, timed out
  or reused. All tree hashes matched the prior run. The external 60 s
  ceiling allows unequal work and time. JC DNA never enters this screen.
* The [protein report](validation/protein-transition-speed-adoption-20261226.md)
  now records 0.1.65-dev for the `stable/aa64` trial.

## December 27, 2026 JST — Linux DTLX on 10,000 tips · 0.1.65-dev

M1/M4/M6 and selected M7 checks · [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) · RQ-04–06, RQ-08–12, RQ-14, RQ-16–18, RQ-20–21

**[X1-B GTR+R4](validation/weekend-integrated-linux-20261227.md#normal-ml-searches)
finished normally in both orders with median paired savings of 42.59%
wall and 54.83% CPU.** The comparison spans `9ca24a28` (current
`47e77e3e`, 0.1.62-dev) to `415c5962` (0.1.65-dev) on eight bound
cores on shared Shirokane hosts. Wall fell from 3,226.54 to 1,865.15 s
with the baseline first and 2,921.71 to 1,665.78 s with the candidate
first. Each search ran 17 rounds
and 2,415,356,086 evaluations to J = -6647158.920293257 and raw unrooted
RF 4 to truth. Tree, model, rates, search and scores matched. Removing
only `software_version` matched the ordered traces.

The [joint SPR changes](validation/transfer-graft-work-adoption-20261226.md)
in `87af3d32` saved 10.82% wall and 15.85% CPU on two normal X1-A LG+R4
pairs against `45cd6978`, before [stable protein transitions](validation/protein-transition-speed-adoption-20261226.md).
The [fixed replays](validation/weekend-integrated-linux-20261227.md#positive-transfer-replays)
preserved RF. In the full version comparison two late LG scores fell by
about 1.3 × 10⁻⁷ nat with the correction. [Separate late checks](validation/zero-class-guard-20261227.md#matched-late-returns)
passed 12/12 at 10⁻⁷. The [standalone zero-rate guard](validation/weekend-integrated-linux-20261227.md#zero-rate-stress-test)
remains unadopted. It helped Mosaic but raised CPU by 85.81% and
124.99% on the two Skew stress prefixes.

The [receipt](validation/weekend-integrated-linux-20261227.json) records
52 of 54 paired tasks complete with 84 measured and 24 warm-up pairs.
The 216 verified processes yielded 16 normal results and 200 partials
with no missing runs, inference failures or external timeouts. Four
pre-launch archive failures were retried in full. [Still open at 01:16:47 JST](validation/weekend-integrated-linux-20261227.md#coverage-and-open-runs)
were both Overall X1-A pairs and four separate six-hour searches on
the pre-correction integration. Prefix results cannot predict those outcomes.
The [source check](validation/weekend-integrated-linux-20261227.md#source-check)
matched all 18 changed files despite a different local Overall diff hash.

[Installed Mac checks](validation/weekend-integrated-20261227.md#what-ran)
on `415c5962` passed 91/91 native and 116/116 reference-enabled Release
CTests, a workspace repeat and 38/38 Debug plus 2/2 ordered Release
ASan/UBSan checks. No CTest failed, skipped or timed out. One Linux
subtest skipped on macOS. See [verification and earlier failures](validation/weekend-integrated-linux-20261227.md#verification-and-scope).
The [five-method comparison](five_method_comparison.md) completed
560/560 fresh JC fits, 112 each for GeneRax DL and DTL and aioi DL,
DTL and DTLX under a 60 s ceiling with no missing, failed, partial or
timed-out fits. These small cases provide no large-case speed ranking.

## December 26, 2026 JST — Paired SPR searches on 10,000 tips · 0.1.65-dev checks

M1/M4/M6 and M7 build checks · [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) · RQ-04–06, RQ-08–12, RQ-14, RQ-16–18, RQ-20–21

**[All 13 normal ML pairs](validation/weekend-spr-20261226.md#normal-ml-stops)
preserved J, raw unrooted RF, trees, traces, models, rates and search
results.** X1-B DNA finished at J = -6647158.920293257 and RF 4 to truth.
X1-A LG finished at J = -4208431.180388484 and RF 16. In Linux array
`137298548`, [DNA reuse](validation/dna-rescore-work-adoption-20261226.md)
(`f0c99fb1`) plus [integrated LG screening](validation/lg-rescore-integrated-adoption-20261226.md)
(`d3125649`) saved 37.08% wall and 51.04% CPU on DNA and 69.05% wall
and 74.35% CPU on LG against `47e77e3e`. Each used one pair on a shared
host, AMD for DNA and Intel for LG. LG peak RSS fell 52.42%.

[Late LG subtree reuse](validation/late-lg-clades-adoption-20261226.md)
(`dd9c01bd`) saved a median paired 19.89% wall and 17.42% CPU in two
opposite-order LG pairs against `d3125649`. These pairs do not measure
the total change from the pre-series build. [Round replay](validation/spr-round-replay-20261226.md)
lost both normal DNA wall pairs and was not adopted.

The [report](validation/weekend-spr-20261226.md) and [unchanged receipt](validation/weekend-spr-20261226.json)
account for all **54 historical 0.1.62-dev tasks**. Across 47 completed
tasks, 160 processes returned feasible outputs, including 26 normal ML
and two normal fixed exits plus 132 partials. Four tasks failed before
inference and three infeasible starts were cancelled. None went missing
or timed out externally. All 78 equal-work pairs matched, including
11 warm-ups. The two matched wall ceilings yielded unequal work with
equal J and RF. The six fixed-work LG endpoint pairs with a 500M cap
stopped at one round with 400,413,889 charges per arm.

**[Fresh local Release checks](validation/weekend-spr-20261226.md#local-release-checks)
on `3c809607` (0.1.65-dev)** passed 86/86 native and 106/106
reference-enabled CTests on macOS arm64, plus 91/91 and 116/116 with
benchmark checks on. All four builds emitted 100 compiler warnings each.
No CTest failed, timed out or skipped. One Linux-only GNU time subtest
skipped in each reference suite. The [standalone LG trial](validation/lg-rescore-work-20261226.md#outstanding-reference-checks)
had two missing-import failures in four references. Both affected checks
passed during integration and in the fresh reference suites.

The [interim 0.1.62-dev audit](validation/weekend-first-20261226.md#freerate-fit-limits)
found independent LG+R4 errors above 10⁻⁷ nat on Mosaic and Skew AA.
The [experimental correction](validation/protein-transition-speed-20261226.md)
passed those cases. See the [0.1.63-dev integration](validation/sparse-conflict-rescue-adoption-20261226.md#local-verification)
and [0.1.64-dev checks](validation/weekend-handoff-20261226.md#local-release-checks).
Fresh full-size independent checks, Linux results and the
[five-method comparison](five_method_comparison.md) for later production
code remain separate. The interim 560/560 JC fits do not establish
large-case speed or convergence.

## December 26, 2026 JST — Verified DTLX handoff · 0.1.64-dev checks

M1/M4/M6 and M7 build checks · [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) · RQ-04–06, RQ-08–12, RQ-14, RQ-16–18, RQ-20–21

**The [short rate pass](validation/verified-handoff-refine-20261226.md)
adopted as [`3c1b7249`](validation/verified-handoff-refine-adoption-20261226.md)
improved returned J in 28/28 primary matched Linux pairs.** With the same
pre-refinement η profile, the median gain was 4.74208 nats. Unrooted
splits and raw RF to truth matched within each of those pairs. Median
paired wall and CPU costs rose 1.23% and 2.50%. The [retest on `dd9c01bd`](validation/weekend-handoff-20261226.md#retest-on-the-newer-baseline)
gained J in 8/8 matched pairs. Among four 1,500 s searches J improved
in three and RF improved in one, tied in two and worsened in one.

The [Linux report](validation/weekend-handoff-20261226.md) and
[receipt](validation/weekend-handoff-20261226.json) cover **132/132
historical 0.1.62-dev executions** on four 10,000-tip simulations.
All returned partial results at the wall limit (exit 6), including
16 warm-up pairs. None failed, went missing or timed out externally.
In job 137297034 and the reversed one-hour pairs, the first arm led
before refinement and at return in 8/8. B won four. The
[six-hour runs](validation/weekend-handoff-20261226.md#six-hour-production-searches)
used `d3125649` without refinement and retained η = 0 in 4/4. Convergence
and an end-to-end speed gain remain unproven.

**[Fresh 0.1.64-dev Release checks](validation/weekend-handoff-20261226.md#local-release-checks)
at `fc6e34d2`** passed 86/86 native and 106/106 reference-enabled
CTests on macOS arm64, plus 91/91 and 116/116 with benchmark checks
enabled. All four builds emitted 100 compiler warnings each. No CTest
failed, timed out or skipped. One Linux-only GNU time subtest skipped
in each reference suite.

The [interim 0.1.62-dev checks](validation/weekend-first-20261226.md#freerate-fit-limits)
found independent LG errors above 10⁻⁷ nat on Mosaic and Skew AA.
The [experimental correction](validation/protein-transition-speed-20261226.md)
passed those cases. Production verification remains separate. See the
[integration checks](validation/sparse-conflict-rescue-adoption-20261226.md#local-verification)
and [five-method comparison](five_method_comparison.md). The 560/560
interim JC regression predates this adoption. Current Linux and
five-method results require separate evidence.

## December 26, 2026 JST — FreeRate sweep adoption and Linux controls · 0.1.63-dev

M1/M4/M6 and M7 build checks · [AIOI_SPEC 0.3.0](../AIOI_SPEC.md) · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20–21

**FreeRate sweep work landed in `1b476938`.** The [adoption decision](validation/freerate-sweep-work-adoption-20261226.md#matched-linux-prefixes)
used [tasks 1–6 of Shirokane array `137310324`](validation/weekend-fit-20261226.md#freerate-sweeps).
At 1.2 million evaluations the patch preserved scientific outputs and
reduced fit time and CPU in 18/18 measured pairs and wall time in 17/18.
At 8 million, CPU fell in 4/4 pairs and wall time in 3/4.
Skew DNA took 3.56% longer.
Standalone [branch verification](validation/branch-verify-bands-20261226.md),
[edge preparation](validation/repeated-native-edge-20261226.md) and
[positive-transfer solves](validation/positive-transfer-kernel-20261226.md)
had mixed process results and were not adopted.

The [Linux report](validation/weekend-fit-20261226.md) and [receipt](validation/weekend-fit-20261226.json)
cover **316/316 historical 0.1.62-dev executions** on six 10,000-tip inputs.
All returned partial results at the evaluation limit (exit 6). None failed,
went missing or timed out. Trees, traces, scores, search summaries, models,
rates and raw unrooted RF to truth matched in 116 measured and 42 warm-up
pairs. The fitted replays had a ceiling of 1,800 s and used 43.49–67.06 s
each. The solver controls at 8.5 million evaluations started from
the original trees. Convergence and equal-time accuracy remain open.

**Fresh [0.1.63-dev Release checks](validation/weekend-fit-20261226.md#local-release-checks) at `2a97bb3e`** on macOS arm64 passed
86/86 native and 106/106 reference-enabled CTests, then 91/91 and
116/116 with benchmark tests enabled. Each build emitted 100 compiler
warnings. No CTest failed or skipped. One Linux-only GNU time subtest
skipped per reference suite.

Mosaic and Skew AA exceeded the independent
10⁻⁷ nat tolerance in the [interim LG checks](validation/weekend-first-20261226.md#freerate-fit-limits).
The [experimental correction](validation/protein-transition-speed-20261226.md)
passed both cases. A production fix remains unverified.
See the [integration checks](validation/sparse-conflict-rescue-adoption-20261226.md#local-verification)
and [five-method comparison](five_method_comparison.md). The interim
560/560 JC regression predates this adoption. Final 0.1.63-dev Linux and
five-method results require separate evidence.

## December 26, 2026 JST — Linux DTLX endpoints · 0.1.62-dev

**6/6 independent 10,000-tip searches finished normally** on
`free-rate-small-continuous-gain`, including the three pending X1-A runs.
None failed, went missing, returned partial results or timed out.
Base `50fe0158`, pre-sync `two` and production `0e412dae` matched on trees,
traces, scores, fitted rates and search results. X1-B DNA returned
J = −6647158.920293 and raw unrooted RF to truth = 4. X1-A AA returned
J = −4208431.180388 and RF = 16. All six final reconciliation differences
were zero.

Production had the shortest DNA wall time and `two` the shortest AA time.
These single runs on different hosts had no internal wall limit or timed
η handoff. The [endpoint addendum](validation/handoff-endpoints-20261226.md)
and [receipt](validation/handoff-endpoints-20261226.json) update the M1/M4/M6
evidence. The [integrated verification](validation/handoff-final-20261225.md)
and [five-method comparison](five_method_comparison.md) remain separate.

## December 25, 2026 JST — Linux handoff verification · 0e412dae · 0.1.62-dev

M1/M4/M6 · [AIOI_SPEC v0.3.0](../AIOI_SPEC.md) · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20

**Production preserved the fixed-work results on all six 10,000-tip inputs.**
Against `50fe0158` at 2.4 million evaluations, CPU fell in 6/6 pairs
and wall in 4/6. At the same one-hour ceiling J improved, tied or fell
on 4/1/1 and raw unrooted RF to truth improved, tied or worsened on
3/1/2. Only production X1-B DNA finished normally in that comparison.
The [Linux report](validation/handoff-linux-20261225.md) and
[receipt](validation/handoff-linux-20261225.json) cover 108 measured
fixed-work pairs and 23 warm pairs with matching scientific results, two separate
scheduler timeouts and all 16 wall pairs including the flagged normal exit.

The [wide SPR trial](validation/wide-spr-certificates-20261225.md)
in `d835a181` cut median paired wall time by 51.28% on high-rate DNA
and 74.69% on LG for one full fixed round. The
[positive-transfer η profiler](validation/transfer-handoff-eta-20261225.md)
with [worker synchronization](validation/handoff-worker-sync-20261225.md)
in `45e68769` saved 53.28–66.41% on the short positive-transfer replays.
Production `0e412dae` also includes [FreeRate fit reuse](validation/fitted-model-work-20261225.md).
The [early joint fit](validation/dtlx-fitted-handoff-20261225.md)
remains experimental. It gained J on matched DNA starts but lost J and
worsened RF in 3/4 live pairs. No CLI or schema change.

At 23:22:18 JST, all three independent X1-B DNA searches without an
internal wall limit had finished normally with J = −6647158.920293
and RF = 4. All three X1-A AA searches remained in progress.
Their final scores, RF and stops await verified outputs. The Linux GCC TSan control failed allocator
initialization before the workload.

**Local macOS arm64 Release** builds passed 86/86 default and 91/91
expanded native CTests. Reference-enabled runs passed 93/106 and
102/116 (both exit 8). The default run had 13 import failures and
the expanded run had 14. Both lacked `jsonschema` and `scipy`. No CTest
was skipped. One GNU time subtest skipped per reference run. See the
[failure list and rerun settings](validation/handoff-linux-20261225.md#local-release-checks).
All 21 preserved specification files matched. The separate
[handoff verification](validation/handoff-final-20261225.md) and
[five-method comparison](five_method_comparison.md) record the installed
build and 560/560 completed JC DNA fits without timed handoffs.

## December 25, 2026 JST — Main delivery · c9875f02 · 0.1.62-dev

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.

**Eligible DTLX ML searches now default to `0.975`.** The
[default change](validation/default-boundary-20261225.md) applies to
`infer` with an explicit finite `--max-wall-seconds`, automatic X rate,
root η profiling, conversion search off and at least 200 search trials
left after guide work. A numeric `--dtlx-boundary-wall-fraction` overrides
the default. Use `off` for the previous schedule. The older entries below
describe their original versions. The [handoff study](validation/dtlx-boundary-share-adoption-20261225.md)
documents partial η updates and seed-stop diagnostics. In the
[earlier Linux study](validation/refine-linux-20261225.md), RF improved,
tied or worsened on 2/2/2 cases at 3,600 s.

[Local verification](validation/main-delivery-062-20261225.md) on macOS
arm64 passed **116/116 Release CTests** (91 native and 25 references)
in 122.05 s and **91/91 Debug native CTests** with ASan and UBSan in
991.63 s. CTest skipped no tests. One Linux-only GNU time subtest skipped on macOS.
All 21 bundle files matched the unchanged manifest. The installed version,
CLI and analysis contracts passed. Both Release binaries targeted 58.5 s
with the default or explicit `0.975` and 42 s with `0.7`. The `off` runs
omitted the deadline. Forcing `1e-15` completed the η profile. All ten
200-evaluation checks ended at the expected global stop, exit 6.

The [five-method comparison](five_method_comparison.md) and
[verified receipt](validation/main-delivery-062-20261225.json) cover
**560/560 fresh fits**. Each method completed 112/112. Family-weighted
mean normalized unrooted RF was 0.1300 for GeneRax DL, 0.0981 for
GeneRax DTL, 0.1336 for aioi DL, 0.1046 for aioi DTL and 0.0866 for
aioi DTLX. Each native objective equalled the sum of sequence and
reconciliation log likelihoods. All 560 final tree hashes and RF results matched the prior Release.
Missing, unavailable, failed, partial, timed out, late, censored, output
error, cache error, resource fallback, imported and reused rows each
numbered 0/560. The runner enforced 60 s externally. None of the 112 DTLX
commands set an internal wall budget, so these fits did not activate
the new default. Actual work and consumed time differed. One repetition
on a shared host cannot establish a speed change. Linux, leak detection,
handoff benefits and 10,000-tip convergence remain outside this check.

## December 25, 2026 JST — Linux DTLX search and η handoff · 0.1.61-dev

M1/M4/M6 · AIOI_SPEC v0.3.0 · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20.
Snapshot `02519205` · baseline `08c625a9` · measured `6d9153ef` · final `32e48f84`.

The [Linux report](validation/refine-linux-20261225.md) and
[receipt](validation/refine-linux-20261225.json) cover **102 tasks and
222 processes** on eight pinned physical Xeon cores on Shirokane
with GCC 13.2 Release.
Two simulated 10,000-tip families each have 1,000 species and gapped alignments
of 1,536 DNA sites (GTR+R4) and 768 residues (LG+R4). All 88 measured
fixed-work pairs and two warm-up pairs matched scores, work, rates,
models, ordered traces, trees with lengths and RF. All 222 returned
feasible budget stops (exit 6) with
absolute verification differences below 10⁻⁶. No missing runs, failures
or unexpected stops. These stops do not establish convergence.

[LG midpoint reuse](validation/lg-midpoint-reuse-adoption-20261225.md)
and [DNA fitting and branch updates](validation/dna-fit-branch-adoption-20261225.md)
reduced wall and CPU in 12/12 `verifyall` pairs at 2.4 million evaluations.
Median paired wall savings were 18.19–26.60% on DNA and 12.63–12.88% on AA.
`verifydeep` won 4/4 at 11.2 million DNA and 8.8 million AA evaluations,
saving 12.10–13.58% and 24.19–25.63% respectively. Shared load varied.
Deep results have one pair per case. Peak RSS rose on AA. The
[Release guard](validation/ordered-release-include-20261225.md) admits
the exact inherited include under GCC 13 with AVX20. The mixed
[edge trial](validation/dna-edge-ordered-20261225.md) was not adopted.

Keep [`--dtlx-boundary-wall-fraction`](validation/dtlx-boundary-share-adoption-20261225.md)
experimental and off by default. It changes scheduling only. The 42
schedule runs added two X1 controls. At 1,200 s both 0.4 and 0.7
lowered joint log likelihood J and worsened RF on all four complex
cases. At 0.96 three profiles were interrupted.
At 3,600 s `0.975` triggered five handoffs. All five profiles finished.
Main search began in each case but completed no joint fits.
X1-B DNA entered main naturally and finished two fits. Across six cases
J improved in four, tied in one and fell in one. Raw RF to truth improved
in two, tied in two and worsened in two. Mosaic AA gained 98.509 in J
but RF rose from 138 to 142. Skew DNA lost 18.468 and RF rose from 240
to 244. One run per policy, unequal work and timing effects limit
interpretation. Peak RSS reached 11.522 GiB.

[Initial checks](validation/refine-checks-20261225.md) exposed a
[pre-existing AppleClang O1 mismatch](validation/refine-o1-20261225.md).
The [dispatch fix](validation/refine-o1-fix-20261225.md) restored 3/3
workspace controls. Linux `o1check` confirmed byte-identical integrated
CLI and likelihood object. [Final macOS Release](validation/refine-final-20261225.md)
passed 91/91 native, 116/116 including references twice, 8/8 selected
ASan/UBSan CTests and the hierarchy self-test. One Linux-only Python
subtest skipped per reference pass.

The [first JC comparison](validation/refine-checks-20261225.md#standing-five-method-comparison)
and the [final refresh](validation/refine-final-20261225.md) each verified
**560/560 fresh fits**. All five methods finished 112/112 inputs each.
[GeneRax DL](validation/refine-final-20261225.md#standing-five-method-comparison),
[GeneRax DTL](validation/refine-final-20261225.md#standing-five-method-comparison),
[aioi DL](validation/refine-final-20261225.md#standing-five-method-comparison),
[aioi DTL](validation/refine-final-20261225.md#standing-five-method-comparison)
and [aioi DTLX](validation/refine-final-20261225.md#standing-five-method-comparison)
had zero missing, failed, partial, timed out or reused fits. The 60 s ceiling
allowed unequal work and time. The 6–20-gene JC suite provides no GeneRax
comparison at 10,000 tips.

## December 25, 2026 JST — Complex 10,000-tip Linux searches · 0.1.61-dev

M1/M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
Integrated `fc6f4930` in snapshot `7b814102`, baseline `07568a43`.

The [Linux study](validation/complex-linux-20261225.md) and
[receipt](validation/complex-linux-20261225.json) cover 16 controls and
50 paired tasks on two synthetic families, each with DNA and AA.
Four tasks ran after a patch formatting failure and rebuild. The changes
combine compact FreeRate fitting, branch packing, LG outside updates
and candidate root rescoring. On eight shared Xeon cores the integrated
CLI won **10/12** pairs at 2.4 million evaluations. Median paired wall
savings were 1.97–6.09% for GTR+R4 and 23.59–25.52% for LG+R4.
All 64 ML pairs including warm-ups matched scores, models, trees with
lengths, traces, work and verification.

The one-hour runs used different nodes, one per arm at T > 0 and η = 0.
Time to the last common round fell 10.44–20.45%. All hit the ceiling.
Joint log likelihood rose in all four cases but skew AA RF worsened
from 296 to 300. Separately, [mapped clade replay](validation/complex-repeat-adoption-20261225.md)
saved 84.88–88.54% on full fixed-tree η profiles at T = 0. All 40 profile
pairs matched ordered rows and charges. Arbitrary warm cache histories
and ML convergence remain unverified.

[macOS Release checks](validation/complex-checks-20261225.md) passed
91/91 native and 116/116 with references. ASan/UBSan passed 8/8 selected
CTests and the hierarchy self-test. One Linux-only Python subtest skipped.
The [small JC regression](validation/complex-checks-20261225.md#standing-five-method-comparison)
verified **560/560 fresh fits**, 112/112 each for GeneRax DL, GeneRax DTL,
aioi DL, aioi DTL and aioi DTLX. None were reused, missing, failed, partial
or timed out. The shared 60 s ceiling allowed unequal work and consumed
time. These 6–20-gene fits do not measure 10,000-tip speed.

## December 25, 2026 JST — Final Linux ML results · 0.1.61-dev

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
Production `07568a43`, main through `f9221473`.

The [Linux report](validation/scale-step-linux-20261225.md) closes the
four pending 10,000-tip LG jobs and adds eight explicit on/off runs. **27/27**
ordinary searches finished below all caps, separate from the earlier
306/306 specialist processes. Full LG peaks were 14.996–15.065 GiB.
Default off reproduced the original scores, trees, traces and work on
4/4 inputs. Across the two 10,000-tip inputs, summed wall fell from
57,163.47 to 33,358.85 s and CPU from 248,976.75 to 152,675.06 s.
One run per arm on shared nodes limits timing conclusions.

Keep [`--freerate-scale-step`](validation/freerate-scale-option-20261224.md)
experimental and off by default. Enabling it raised joint log likelihood
by 9,873.48 on LG and 22,988.84 on GTR. RF to truth improved from 16 to
14 on LG and worsened from 4 to 6 on GTR. Both real OG0000042 trees
matched their baselines.

[Release checks](validation/scale-step-checks-20261224.md) passed 91/91
native, 116/116 with references and 4/4 selected ASan/UBSan CTests.
One Linux-only Python subtest skipped on macOS. The separate
[five-method JC comparison](five_method_comparison.md) completed
560/560 fresh fits with the option inactive.

## December 24, 2026 JST — Linux ML and SPR results · 0.1.61-dev

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
Production `6d795836`, main through `cf85ef18`. All 130 production
files match the verified Release digest.

At 16:54:55 JST the [Linux report](validation/interval-linux-20261224.md)
records **306/306** specialist processes passed and **15/19** ordinary
ML jobs finished on Shirokane, GCC 13.2.0 C++20 CMake Release with
pinned CPU BEAGLE and eight bound cores. The four remaining 10,000-tip
LG jobs were running, none queued or timed out. Record their final
times, peak RSS, scores, RF and stops separately.

**X1 B DNA finished in 4995.45 s, down 46.08% from 9264.45 s** on
different shared Xeon 6966P-C nodes, one run each. Peak RSS was
11.547 versus 11.521 GiB. Both reached J −6647158.920293257, RF 4
to truth and 2,415,356,086 evaluations with identical trees and traces.
The eight additional same-node OG confirmations within the 306 reproduced
both 502-tip endpoints. Paired wall changes were −0.28% DNA and −1.22% LG.

* [Guarded DNA intervals](validation/interval-adoption-20261224.md)
  (`feaf16bb`) saved 39.27% on the long fixed prefix and 10.24% in
  ranked search. The LG control was 3.42% slower. Both refit deltas
  remain experimental.
* [LG survivor screening](validation/lg-survivors-adoption-20261224.md)
  (`4d5dec01`) saved 47.44–47.65% on fixed LG prefixes and 8.50–12.00%
  in ranked search. Fixed peak RSS fell from about 14.32 to 6.64 GiB.
* [Root and η sharing](validation/root-eta-adoption-20261224.md)
  (`6d795836`) saved 26.87% DNA and 25.90% LG on positive-transfer
  root passes. Zero-transfer controls were mixed. Prefix and pass
  savings do not establish full ML speedups.
* Keep the [FreeRate scale trial](validation/freerate-scale-20261224.md)
  experimental. X1 B gained 22,988.84 joint log units but truth RF
  worsened to 6. The [unmodified R4 crosscheck](validation/freerate-scale-crosscheck-20261224.md)
  left a 0.390-unit gap after matching scale and two branch sweeps under
  the trial model. No new rate cap is justified.

[Release verification](validation/interval-checks-20261224.md) passed
116/116 reference-enabled and 91/91 native macOS CTests. One Linux-only
collector subtest was skipped. Each adoption passed 3/3 selected
ASan/UBSan tests. The [five-method comparison](five_method_comparison.md)
completed 560/560 fresh fits, 112 each for GeneRax DL/DTL and aioi
DL/DTL/DTLX. Zero missing, failed, partial, timed out or reused.
The 60 s ceiling allowed unequal time and work.

## December 24, 2026 JST — High-rate DNA screening · 0.1.61-dev

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
Production `a75a1723`, main through `82e0e996`. All 130 production files
match the verified Release digest.

**Keep the [matrix guard](validation/high-rate-clade-20261224.md).**
Above rate 100, eligible unrestricted SPR on positive-length DNA checks
the actual transition matrices and site scales before pruning. The
existing R4, eight-worker, T = η = 0 and funding gates still apply.
Scoring, fitting and budget rules are unchanged.

The [Linux comparison](validation/matrix-linux-20261224.md) covers
159/159 planned commands across 14 tasks on GCC 13.2 C++20 CMake Release,
pinned CPU BEAGLE and eight bound cores. At 10,000 tips in 1,000 species,
production pruned 642,654/660,003 fixed SPR placements on both high-rate
DNA cases. Against `fd56e5bf`, paired CLI wall time fell 56.23% on the
saved fit and 59.58% on mix. Branch-enabled ranked search time fell
46.87% and 22.72%, with SPR savings of 71.91% and 62.10%. Peak RSS rose
about 8 GiB. Paired scores and trees matched, with RF zero. These were
deliberately limited prefixes.

* Keep [projection reuse](validation/saturated-projection-20261224.md)
  and write avoidance experimental. All three Linux arms matched on
  321,024 ordered midpoints. Write avoidance won 16/24 wall pairs with
  small savings, mixed CPU results and a slower ranked mix arm median.
* Keep the [FreeRate model](validation/freerate-profile-20261224.md)
  without a new rate cap. The Linux trace crossed 100 in the first
  joint refit after round 5 and reached 5197.900693 by round 9. It
  stopped by design during round 11. All 14 fixed NNI searches finished.
  On restoring the fitted model and original lengths, all seven
  original-start endpoints reached the same tree at RF 14 to truth.

[Release verification](validation/matrix-checks-20261224.md) passed
116/116 reference-enabled, 91/91 native and 3/3 ASan/UBSan CTests plus
both self-tests. macOS skipped one Linux-only collector subtest.
The [five-method comparison](five_method_comparison.md) completed
560/560 fresh fits using the installed Release, 112 each for GeneRax
DL/DTL and aioi DL/DTL/DTLX. Zero missing, failed, partial, timed out
or reused. The 60 s ceiling allowed unequal work and time.

The separate live DNA runs 137073942.1 and 137080598.1 showed A/B
duration ratios of 6.8137× in the first unrestricted SPR overlap and
5.4244× in candidate rescoring. Both remained open on different shared
hosts. Full ML latency, final RF and convergence remain unverified.

## December 24, 2026 — Clade SPR follow-up · 0.1.61-dev

M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
All 130 production source and build files at `afacfb18` match the
verified `8bce7815` digest. No version change.

[Stages 1 and 2 on Shirokane](validation/clade-linux-next-20261224.md)
support two defaults for eligible unrestricted SPR with T = η = 0,
8,192–10,000 tips, full-pattern R4, eight workers, default caches and
at least 150,000 funded placements.

* `541df2cb` protects [isolated zero endpoints](validation/clade-zero-20261224.md).
  Adjacent or root-boundary zeros disable screening. Fitted LG paired
  wall time fell 64.12% and 58.15% on separate allocations with about
  8.13 GiB extra peak RSS. Fitted DNA took 10.43% longer.
* `8bce7815` adopts [hierarchical grouping](validation/clade-integrate-20261224.md)
  only for full 320,000-placement compact ranked DNA panels on positive
  trees. Other eligible panels retain fixed groups. Fitted DNA SPR time
  fell 15.11% and search time fell 2.92%.

Stage 3 forced replays remain benchmark-only experiments on reduced sites.
[`clade_fit*`](validation/clade-fit-reuse-20261224.md) uses fixed grouping
against frozen `866a596f`. Both DNA ML passes together cost 0.12% more.
[`clade_rank*`](validation/clade-rank-reuse-20261224.md) tests the integrated
hierarchy at `8bce7815`. Both passes took 2.50% less time with unchanged
reconciliation rates and 2.51% more with changed rates.

Stage 4 keeps positive transfer and X1 experimental. The
[isolated study](validation/clade-positive-20261224.md) and
[Linux replication](validation/clade-positive-linux-20261224.md) each
verified 260,088 drops in 303,429 fixed placements with zero violations.
The existing post-R filter was faster in all nine timed cases.

[Release verification](validation/clade-followup-checks-20261224.md)
passed 116/116 CTests with references, 91/91 without, 3/3 ASan/UBSan
tests and the instrumented hierarchy self-test. macOS skipped one
Linux-only collector subtest. The [five-method comparison](five_method_comparison.md)
completed 560/560 fresh one-worker fits, 112 each for GeneRax DL/DTL
and aioi DL/DTL/DTLX, with zero missing, failed, partial or timed-out fits.

Evidence at 10,000 tips covers partial scans only. Full-search speed,
convergence and earlier raw protein discrepancies remain open. At
08:51 JST two separate eight-core all-root ML jobs were running against
`68b7f30b`, LG 137073330 with `541df2cb` and DNA 137073942 with
`8bce7815`. Both are excluded here. Their 47 h wall ceilings allow
early stopping and imply neither matched consumed time nor equal work.

## December 24, 2026 — Shirokane clade SPR adoption · 0.1.61-dev

M4/M6, RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20.
The [Linux comparison](validation/clade-linux-20261224.md) and
[receipt](validation/clade-linux-20261224.json) resolve the full-site
prefix question below. Adopted `38059c8c` over `0dacff59` for eligible
positive-length scans using clade R and the native S filter. GCC 13.2
Release on eight cores cut median paired command time by 61.4% on DNA,
56.0% on fitted DNA and 61.3% on AA. Peak RSS rose 7.80–8.13 GiB.
Fitted AA stayed inactive. All 26 commands stopped as planned at 680,000
evaluations with identical paired scores, trees and histories and
unrooted RF zero between arms.

Earlier joint verification passed 10/12 strictly. Two unscreened AA
failures remain recorded despite exact ranks and traces in separate
diagnostics with at most 1 ULP of raw R drift. Standalone clade S and
replay maxima remain experimental. Full large scans, ML performance,
reuse after fitting and strict raw R reproducibility remain open.

## December 24, 2026 — Clade SPR screen · 0.1.61-dev candidate

M4/M6, RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20. The
[unrestricted SPR candidate](validation/clade-screen-production-20261223.md)
combines a conditioned DL clade bound with the native sequence filter.
Admission requires positive branches, complete detection, D and L positive,
T = η = 0, full-pattern R4, 8,192–10,000 tips, eight workers, default
caches and at least 150,000 funded moves. Short and zero-edge scans keep
their existing paths. No CLI or version change.

On 10,000 tips and 174,000 SPR placements, median paired wall time fell
47.6% for DNA, 58.0% for AA and 58.8% for previously fitted DNA. All
paired results matched exactly with both RF distances zero. Fitted AA
had four zero edges. Longer DNA screening used more memory and ranked
timings were inconclusive. These are reduced-site prefixes on macOS.
Full neighborhoods, full-site speed and Linux validation remain open.

Release passed 116/116 CTests with references, 91/91 without references and the
installed version contract. Targeted ASan/UBSan passed 2/2 plus the
standalone bound checks. The [fresh five-method comparison](five_method_comparison.md)
passed 560/560 fits. The [receipt](validation/clade-screen-production-20261223.json)
covers 560 inventories and 1,120 independent RF checks.

## December 23 — 0.1.61-dev local delivery checks

RQ-12, RQ-20, RQ-21. Only the CMake project version changed on the
supplied main snapshot `b016f894` (13 commits beyond `196bed8d`).
On macOS arm64, Release passed 116/116 CTests in 85.21 s (91 native,
25 reference) and the installed version contract. Debug passed 91/91
native tests with ASan and UBSan in 562.42 s. Both builds included
benchmark targets. All 21 specification files matched the manifest.
Linux and leak checks remain for CI.

The [five-method comparison](five_method_comparison.md) completed 560/560
fresh fits. The [delivery audit](validation/main-delivery-061-20261223.json)
verified all 560 inventories and 1,120 RF distances. All 336 aioi runs
and traces reported `0.1.61-dev`. All five RF means matched the prior
ordinary comparison to four decimals.

## December 23 — Full-site Linux root passes · 0.1.60-dev

M4/M6, RQ-06, RQ-08, RQ-09, RQ-10, RQ-11, RQ-12, RQ-17, RQ-20.
The [Shirokane results](validation/combined-linux-20261223.md) supersede
the Linux availability note below only for fixed-tree root passes on
`22b58826` versus `9faf7367` without an internal deadline. All 32 processes
succeeded. The 14 measured pairs matched on 89,998 ordered rows. Median
paired wall time fell 17.3% for 10,000-tip DNA and 11.8% for AA, and
5.9% and 3.9% for the 502-tip controls. Full ML speed remains unverified.

## December 23 — Combined adaptive η, small-join reuse and SPR · 0.1.60-dev

M4/M6, RQ-06, RQ-08, RQ-09, RQ-10, RQ-11, RQ-12, RQ-17, RQ-20. The supplied `7860efe3` copy
includes [small-join reuse](validation/small-join-reuse-20261223.md)
and [parallel boundary SPR](validation/parallel-boundary-spr-20261223.md).
[Adaptive η](validation/adaptive-root-screen-20261223.md) now shares
eight lanes, callers included, across 2–4 masked refinement columns
on eligible large positive-transfer all-edge scans without CPU or wall
limits. The ordered caller runs one survivor lane after sharing. A
missing parallel column gets one serial retry before screen fallback.
The [η experiment](validation/eta_workers-20261223.md) records the earlier split tests.

[Combined validation](validation/combined-eta-workers-20261223.md)
matched 59,991 measured 10,000-tip row pairs, including winners and
charges. Protein pass wall fell 6.1% across two orders, with 2.2% more
CPU and 10.0% higher peak RSS. One DNA pair saved 12.6% wall at 1.6%
more CPU. Both 502-tip controls and the 319,000-move SPR prefix matched.
Blocked small AA was 9.0% slower over four pairs. The original driver
showed −0.01% paired wall over four repeats. The cause remains open.
The [Shirokane trials](validation/spr-root-trials-20261223/README.md)
and [production reuse recheck](validation/reuse-linux-20261223.csv)
are earlier measurements. Combined Linux and end-to-end ML gains
remain unverified.

Release passed 116/116 CTests (91 native, 25 reference), the installed
version contract and all 21 spec hashes. The
[five-method comparison](five_method_comparison.md) completed 560/560
fresh fits with all five RF means unchanged to four decimals.
[Independent verification](validation/combined-eta-workers-20261223.json)
covered all 560 inventories and 1,120 RF distances.

## December 23 — Eight-worker unrestricted SPR at zero transfer

RQ-06, RQ-08–12, RQ-17, RQ-20. On the supplied `9faf7367` snapshot
(0.1.60-dev), eligible large R4 scans at T = η = 0 and L > 0 now share
eight workers between sequence and reconciliation. Compact replay uses
the refreshed model and stops lookahead before each fitted placement.
The search retains ordered charging, shortlist selection, contender
rechecks and sequential commit. A wall cap allows sharing. CPU limits,
memory plans or changed cache limits keep the previous schedule.

[Integrated validation](validation/parallel-boundary-spr-20261223.md)
on 10,000-tip, 319,000-move prefixes found median paired wall reductions
of 32.0% for DNA and 26.6% for AA with identical results. CPU rose
18.4% and 5.6% and private workers used more memory. Full-site Linux
timings and end-to-end ML speed remain unmeasured.

Release passed 91/91 native CTests and 116/116 with references and
benchmarks, the installed version contract, both focused sanitizer
suites and all 21 spec hashes. The [standing comparison](five_method_comparison.md)
verified 560/560 fresh successes with all five RF means unchanged to
four decimals.

## December 23 — Adaptive eta grid for large ordered DTLX roots

RQ-06, RQ-09, RQ-11, RQ-17, RQ-20. On the supplied `196bed8d` snapshot
(0.1.60-dev), eligible positive-transfer scans start with nine of the
32 knots and bisect unresolved intervals for selected roots. The timing
counter records actual scores. Eligibility, the 32 logical grid trials
per root, ordered consumption, Brent and scalar fallback are unchanged.

[Validation](validation/adaptive-root-screen-20261223.md) passed 115/115
Release CTests with benchmarks and references enabled, the installed
version contract, targeted ASan/UBSan checks and all 21 spec hashes.
The [five-method comparison](five_method_comparison.md) verified 560/560
fresh successes with unchanged RF means to four decimals.

With a temporary lower size threshold for paired timings, median root
pass wall time fell 41.1% on 768-tip DNA and 52.5% on 384-tip protein.
All 9,192 ordered row comparisons matched. Median DNA peak RSS rose
5.3%. The normal 8,192-tip check covered screening and the first edge.
Full 10,000-tip timings and end-to-end ML speed remain unverified here.

## December 23 — 0.1.60-dev local delivery checks

The supplied source was `88523752` and pre-push main was `f2401722`.
On macOS arm64, Release passed 115/115 CTests (90 native and 25 reference)
and the installed version contract. Debug passed 90/90 with ASan and UBSan.
Both builds included benchmark targets. All 21 specification files
matched the preserved manifest. Linux checks, including leak
detection, remain for CI. AppleClang on this Mac lacks LeakSanitizer.

The [five-method comparison](five_method_comparison.md) verified 560/560
fresh fits, 1,120 RF distances and all five family means. Each RF mean
matched the prior result to four decimals.
[Local delivery record](validation/main-delivery-060-20261223.json)

## December 23 — Six recurrent length trials on the full 502-tip family

RQ-04, RQ-06, RQ-11, RQ-17, RQ-20. [Matched GTR+R4 measurements](validation/xc-branch-502-20261223.md)
on Triphyophyllum OG0000042 gave 1.450× median paired end-to-end
speedup for 02fd8728 over da99e8cb and 1.474× over the estimated
six-trial interval. All three timed pairs and one warm-up pair stopped
as planned at 1,008 evaluations (exit 6). Scores, trees, moves, traces
and MAP tracts matched. No branch updates were committed. Peak RSS
was higher for the candidate after search. Shared load and one family
limit interpretation. Full sweeps and convergence remain unmeasured.

Release install and reference-enabled CTest passed 105/105. The
eight-background X/C replay matched 128/128 scientific rows, including
common endpoint scores. Measurement only. The previous five-method
audit covers this native change.

## December 23 — Faster recurrent DNA branch fitting

RQ-04, RQ-06, RQ-11, RQ-17, RQ-20. Recurrent conversion now reuses
identical column emissions and recipient paths. Each branch sweep keeps
a fixed opportunity set, recomputes all length-dependent likelihoods
and leaves MAP and moment calculations to full profiles. Search order,
budgets, defaults and reporting are unchanged.

[Paired Release measurements](validation/xc-speed-20261223.md) on
OG0000042 gave median paired speedups of 3.23× for guided eight-tip
GTR+R4 branch fitting and 1.27× for fixed 502-tip evaluation. All 16
timed processes succeeded. Scores, trees, traces and MAP records
matched the previous installation exactly. The fit used 2,688 branch
trials. Full-family branch optimization and generalization beyond this
family remain unmeasured.

AppleClang Release passed native CTest 85/85, with two targeted
sanitizer tests passing and 1,400 synthetic control rows matching.
The [fresh five-method check](five_method_comparison.md) verified
560/560 ordinary runs, no reuse or incomplete outcomes and all five
previous RF means to four decimals. The project copy lacked the
packaging license copy. The scratch install used the hash-verified
license from the pinned BEAGLE source.

## December 23 — Ancestral conversion after copy loss

RQ-04, RQ-06, RQ-11, RQ-17. Optional expanded eligibility includes
shared ancestral states from one representative DTLX history. The
midpoint calculation supports single survivors. A changed opportunity
set is rescored after fitting rates, with rollback on failure to
improve or exhaustion of the evaluation allowance. Coexistence times
and uncertainty over pair eligibility remain unresolved.

[Validation](validation/conversion-extensions-20261223.md) covers
2,400 local search controls, 192 rate fits and 600 survivor profiles.
On the 502-tip family, guided SPR4 gained 20.059 recurrent joint log
units in two moves. The ordinary joint decreased 14.790 and the true
tree is unknown. Three single-round SPR runs hit the intended limit.
The K=8 continuation and endpoint checks stopped normally. The new
features remain opt-in. AppleClang Release passed native CTest 85/85
and reference-enabled CTest 105/105. Both builds also passed the
expanded CLI contract. [Five-method regression](five_method_comparison.md)
verified 560/560 runs with identical scientific records.

## December 23 — Conversion search with conditional rate refitting

RQ-06, RQ-11, RQ-17. Opt-in ML estimation of D/T/L and eta alternates
with guided conversion moves and optional branch sweeps. Substitution
parameters stay fixed. [Paired driver](../benchmarks/generax/conversion_extensions.py)
completed 192/192 fits (12 backgrounds × four conditions × four settings).
All recovered the reference rooted topology. Rate refitting with branches
on gained 2.899 log units on average in this favorable no-X control.
Release conversion and CLI tests passed, including a partial rate fit.

## December 23 — Direct NNI rescoring at recurrent conversion endpoints

RQ-06, RQ-11, RQ-17. Optional endpoint moves supplement both NNI
and SPR shortlists. Release build, conversion_correctness and dlx_contract
passed. In 200 paired six-tip cases per setting (50 independent
backgrounds), all 2,400 fixed-length fits terminated normally. With
the mask guide already active, additional endpoint moves won 0 times.
No default change. [Suite](../benchmarks/generax/conversion_extensions_20261223.json)

## December 23 — X count calibration and power

RQ-04, RQ-06, RQ-17. [Independent training, matched controls and
limitations](validation/x1-hierarchy-20261223.md). Across 1,200 six-copy
families, learning the new mixture reduced the mean count in the null
group from 0.376 to 0.172 compared with shared root averaging. Correct
calls changed from 183 to 182 of 592 and false calls from 87 to 86.
Single-species power remained poor even at known generating parameters
in 900 additional controls. We retain experimental status. The
10,000-copy check covers one represented species and fixed-tree
evaluation only.

## December 23 — Family-level X mixture and count uncertainty

RQ-04, RQ-06, RQ-17. Added an optional discrete family mixture with
clade-specific X probabilities and either constant undated DL/DTL
or single-species beta-splitting. The marked recursion computes
P(X > 0) and E[X] across all roots. Conditional sampling reports count
quantiles and supported features. [Forward enumeration](../benchmarks/generax/x1_posterior_check.py)
matched all 840 checks within 1e-8. Maximum sampled error was 0.01325
at 8,192 draws. The AppleClang Release builds using CMake 3.31.8 passed
85/85 native and 105/105 reference-enabled tests. [Standing five-method
results](five_method_comparison.md) passed 560/560, including 336 fresh
aioi runs with unchanged diagnostics and traces. Three archived GTR+R4
fits retained identical scores, output trees and histories with the
report enabled. The prior examples have limited detection power and
remain opt-in. No change to topology selection or default event calls.

## December 23 — Continuous single-species split profile

RQ-04, RQ-06, RQ-17. The optional beta profile computes normalized
labelled split probabilities including virtual joins. Release build
and dlx_contract passed. [Forward enumeration](../benchmarks/generax/x1_beta_check.py)
over 945 latent six-copy trees matched 105 unrooted topologies
under two rootings and 56 parameter pairs within 1e-9. Among 300
32-copy nulls and 300 eta=0.4 controls, 2 and 5 respectively gained
more than two log units over eta zero. The archived OG0000035 NNI
input gave beta −0.642, eta 1 and a gain of 1.782. The two parameters
can be weakly identified. This is a diagnostic only.

## December 23 — Matched recurrent search validation

RQ-04, RQ-06, RQ-11, RQ-17. [Paired tests and empirical endpoints](validation/recurrent-search-20261223.md)
on the same installed binary completed 6,400 normal comparisons and
2,400 fixed-length shortlist searches, plus 2,400 deliberate one-round
checks. All nine eight-tip GTR+R4 fits stopped normally. Three full
Triphyophyllum OGs reached local fixed-length NNI stops, one after
a verified restart at the wall ceiling. Representative and root-averaged
X did not change in the full OGs. A common score improved on one.
No full-scale branch or SPR convergence claim is made.

## December 23 — Branch fitting and guide selection for C-aware rooted SPR and NNI

RQ-04, RQ-06, RQ-11, RQ-17. Implemented full-data branch sweeps,
shortlist union and budgeted rooted SPR in the fixed-parameter
conversion search. [Validation](validation/recurrent-search-20261223.md)
includes 800 one-round guide comparisons to exhaustive NNI. The guide
recovered all 45 first-move misses. No default was changed. A complete
tract evaluation per trial is expensive and some sweeps converge slowly.

AppleClang Release with CMake 3.31.8 and BUILD_TESTING=ON passed
85/85 native tests with AIOI_ENABLE_REFERENCE_TESTS=OFF and 105/105
in the separate ON build. dlx_contract also passed in both builds
after adding the missed-candidate fixture. The installed binary reproduced
the earlier 600 shape and 800 recurrent profile controls exactly.
The [five-method comparison](five_method_comparison.md) passed 560/560
with verified inventories, unchanged scientific records, 336 fresh
aioi runs and 224 exact GeneRax reuses.

## December 23 — Recurrent terminal and ancestral copy tracts

RQ-04, RQ-06, RQ-11, RQ-17. Added [recurrent C](validation/recurrent-conversion-20261223.md)
as an optional diagnostic and rooted selection score. Native Release
passed conversion_correctness, x1_scope_correctness and dlx_contract.
All 800 controls and three archived DNA evaluations completed. Tracts
are nonoverlapping and share one latent state per column. Neither C
parameters nor dates are inferred.

## December 23 — Conditional single-species duplication backgrounds

RQ-04, RQ-06, RQ-17. [Three normalized split models](validation/copy-background-20261223.md)
share the marked X1 recursion. The native Release build passed
conversion_correctness, x1_scope_correctness and dlx_contract. Six-tip
enumeration, 600 generated 32-copy trees and one archived 600-copy
fit completed. The optional diagnostic can undercount true X events.

## December 23 — Batched terminal tracts and ordinary-winner restarts

RQ-04, RQ-06, RQ-11, RQ-17. Added eight-donor interval evaluation,
conversion progress counters, [paired restarts and empirical results](validation/conversion-search-20261223.md).
All 7,200 restarts reached normal stops. The six Triphyophyllum fits
matched the single-donor implementation in trees, scores and rounds.
No C-attributable change in tree or X count was observed for those OGs.
The three wider final checks also stopped without improvement. The
kernel accelerated in local measurements. Whole-run timings were noisy.

AppleClang Release, CMake 3.31.8, BUILD_TESTING=ON. Native CTest passed
85/85 with AIOI_ENABLE_REFERENCE_TESTS=OFF. The separate ON build passed
105/105. The last multi-batch unit case was also exercised in the native
build. Root calibration, the 800 tract controls and 2,400 paired search
runs reproduced their pre-batching CSVs byte for byte. The [standing
comparison](five_method_comparison.md) verified 560/560, including
336 new aioi runs. This experimental mode remains opt-in and fixes
substitution, reconciliation and branch parameters during NNI.

## December 23 — Conversion-aware selection during rooted NNI

RQ-04, RQ-06, RQ-11, RQ-17. Added optional fixed-parameter DNA
DTLX tree selection under a terminal and ancestral tract mixture.
[All 2,400 paired searches](validation/conversion-search-20261223.md)
reached a non-improving round. The largest gains were in rooted RF.
Only shortlisted NNIs receive C scores. SPR, parameter optimization
and dated conversion remain outside this experiment.

The native Release build passed 85/85 CTests. The reference build
passed 105/105 before adding overflow and search CLI assertions.
The [five-method comparison](five_method_comparison.md) verified all
560 runs. All 336 fresh ordinary aioi fits and traces matched the
previous binary. The empirical stopping comparison is separate.

## December 23 — Inherited DNA tracts

RQ-04, RQ-06 and RQ-17. Implemented optional undated ancestral C on
species-LCA-compatible internal edges. [Model, controls and limits](validation/ancestral-conversion-20261223.md).
Native Release conversion_correctness and dlx_contract passed. Both
directions matched independently grafted trees for three DNA models,
and 800 paired inputs completed. This profile fixes the gene tree and
uses a midpoint assumption. No time inference is implemented.

## December 23 — Root averaging for X1

RQ-04, RQ-06, RQ-17. Added an optional marked inside pass and
[root and eta averaging checks](validation/root-mixture-20261223.md).
Release native build passed x1_scope_correctness, conversion_correctness
and dlx_contract. All 630 enumeration checks passed. Count error fell
for single-species controls, with weaker results for some multi-species
families. The option leaves primary inference unchanged.

## December 23 — Terminal conversion during tree selection

Development-only validation of RQ-04, RQ-06, RQ-11 and RQ-17 at
9adb3270. The [six-copy comparison](validation/conversion-tree-20261223.md)
combined native shared-eta scores for all 945 rooted trees with an
independently checked zero/one-tract DNA mixture. Each of two panels
comprised 4,800 alignments. Repetition reproduced all four result and
summary CSVs byte for byte. Mean X and RF fell for long tracts in the
pooled multi-species controls. Root selection still favored eta one
for every six-copy single-species unrooted topology. Both objectives
selected the same local winner in each of three empirical OGs.

The native build and default estimators are unchanged. The C profile
only models terminal copying. The experiment does not implement
ancestral conversion or full joint parameter fitting. The
[standing comparison](five_method_comparison.md) revalidated all
560 exact-key cached runs.

## December 23 — Conditional NNI and single-tract DNA experiments

RQ-04, RQ-06, RQ-11 and RQ-17. The original shared-eta X1 estimator,
same-species eligibility and history semantics remain in force.
The optional nni mode of the scope profile compares two complete
rooted NNI sweeps with fixed lengths and frozen parameter points.
The conversion profile compares the original DNA sequence likelihood
against one terminal tract and a full-copy alternative. It sums over
same-species ordered pairs and marginalizes interval locations in the
tract model. This experimental extension sits outside the base X1
specification. It conditions on constant undated DNA DTLX and cannot
estimate historical or multiple conversions, change the fitted tree
or label X events as conversions.

AppleClang Release passed 85/85 native CTests and 115/115 CTests with
reference and benchmark targets enabled. The new independent test
enumerated all intervals and ordered pairs under three DNA models
and verified both NNI scores. The [profile study](validation/terminal-conversion-20261223.md)
covered 1,600 paired NNI comparisons, 1,000 conversion controls and
20 archived fits. All 69 real-panel and sensitivity records validated
against the run schema. Split eta did not improve average RF accuracy.
All 336 fresh estimates and ordered traces matched 2c96b5e0 in the
[verified 560-run comparison](five_method_comparison.md).

## December 23 — Copy-tree eta and an optional two-rate diagnostic

RQ-04, RQ-06, RQ-11 and RQ-17, with T-P01 through T-P04 and T-P06
coverage. This supersedes the one-species ML restriction in 1819cae9.
DLX and DTLX again fit eta for one represented species. The copy-scope
counts remain. A warning explains why positive eta can reflect shape.
`--x-scope-profile on` profiles within-species and mixed-species eta on
the returned rooted tree with fixed D/T/L. It supports constant undated
DLX and DTLX without an explicit memory cap. It leaves tree search and
event decoding on the shared model. The optimizer is heuristic.

AppleClang Release passed 84/84 native and 114/114 reference-enabled
and benchmark CTests. The two extended X1 tests also passed separately
in each build. Independent forward enumeration agreed on 945 six-copy
trees at seven rate pairs. All 42 real-data JSON outputs validated.
The [fixed-tree study](validation/x1-scope-profile-20261223.md) covered
20 archived fits and 1,808 simulation and shape controls. It found
supported X features in 89/200 pure duplication nulls with 16 copies.
There is no calibrated conversion test or two-rate tree search.
The [standing comparison](five_method_comparison.md) verified all
560 runs and matched 336 multi-species aioi fits and traces.

## December 23 — Species representation in X1 event counts

RQ-04, RQ-06, RQ-11 and RQ-17, with T-P03, T-P04 and T-P11 coverage.
In 1819cae9, automatic DLX and DTLX ML held eta at zero for a family mapping to
one species. `--x-rate auto-copy` retains unrestricted copy-tree fitting.
The representative, event calls and sampled means distinguish four X1
contexts, and counts separate T1, T2 and empty observation boundaries.
The independent zero-transfer replay checks the triangular spectral
radius directly. The normalized X1 kernel and saved states are unchanged.

AppleClang Release passed 83/83 native CTests and 113/113 tests with
reference and benchmark targets enabled. The installed executable
restored all 20 archived [Triphyophyllum fits](validation/x1-species-20261223.md).
The new constraint lowered the single-species fixed-tree joint log likelihood
by 17.17 for DNA and 79.60 for protein. No biological truth or whole-search
gain was inferred. The [standing comparison](five_method_comparison.md)
verified 560/560 runs and matched all 336 multi-species aioi fits and traces.

## December 23 — Zero-transfer DTLX root profiles

For M4 large-tree FreeRate searches, an eligible eight-worker run
can now profile roots when the fitted transfer rate reaches zero.
Under full detection with zero loss, one pass over the root cursor
also identifies impossible roots across the entire X1 mixture.
The ordinary optimizer handles surviving roots. The code preserves
the original candidate order and charges the distinct initial trials
for each impossible root.

AppleClang Release passed 113/113 reference-enabled CTests.
Both Shirokane GCC 13.2.0 Release builds passed 79/79 native tests.
The [standing comparison](five_method_comparison.md) verified 560/560
records. The [10,000-tip validation](validation/zero-transfer-roots-20261223.md)
covers two fitted trees and the pending four-input end-to-end comparison.
The magnitude of any improvement in time to a normal stop remains open.

## aioi 0.1.59-dev delivery

The tested source was `66543129` and pre-push GitHub main was
`b4babeb4`. Mac Release passed 113 reference-enabled
tests and Linux arm64 GCC 13.3 Release passed 84 native tests.
The Mac Debug build passed 88 tests with AddressSanitizer and
UndefinedBehaviorSanitizer. Both installed Release builds passed
the version contract. All 21 original
specification files matched the preserved manifest. The standing
comparison verified 560 outcomes, 1,120 independent RF distances
and 336 fitted-state and ordered-trace pairs.
[Delivery verification](validation/main-delivery-059-20261220.json) · [Five-method comparison](five_method_comparison.md)

## December 20 — DTLX search starts

DTLX ML accepts `--positive-start-tree fitted` for the optional positive
η restart. The fitted tree improved joint log likelihood on the 253-tip
GTR+R4 and LG+R4 simulations. A fixed-root counterexample favored the
input tree, which remains the default. Under a wall ceiling, screened
sequence starts now test the incumbent η when the alternate is infeasible
at zero transfer and loss. Only a verified profile gain can give the
main search priority. Existing evaluation and likelihood checks apply.

In a [180 s replay of a 10,000-tip GTR+R4 boundary](validation/dtlx-restarts-20261220.md),
joint log likelihood improved by 3.52318 while truth RF increased from
22 to 32. All four runs reached the wall ceiling. End-to-end speed and
convergence on this input remain unmeasured for the new policy.

Release built and passed 113/113 CTests with reference tests and the
installed version contract. The [standing comparison](five_method_comparison.md)
verified 560/560 rows including all 336 fresh aioi traces against the
parent. The separate Shirokane restart pilot passed 79/79 native tests.
All 18 Shirokane runs stopped normally. Of seven pairs that restarted,
fitted starts improved five scores. The median within-pair reduction in
wall time was 19.1%. Two DNA inputs favored the original tree, with a
20.80302 log-unit advantage on OG0000042.

## December 20 — Verified branch and FreeRate extensions

[Fixed-root DTLX pilots and sensitivity checks](validation/free-rate-line-20261220.md)
motivated extra alternating fits and a checked line search after large
adaptive SPR stalls. On the 10,000-tip GTR+R4 simulation the pilot
improved fitted joint log likelihood by 1.3100 over an earlier normal
stop, while RF to truth rose from 52 to 58. All three lost true
splits had fitted length zero. With shared coefficients and refitted
branches the new topology led by about 0.55. One alignment column
contributed about 0.77 to this difference. LG+R4 matched the two-fit
control exactly. Host and load differences limit timing comparisons.

Mac Release passed 113/113 reference-enabled tests and the installed
version contract. The [five-method comparison](five_method_comparison.md)
verified 560 outcomes and 336 unchanged fitted states and traces.
The integrated code passed targeted line and budget tests. Full
10,000-tip integrated search times remain unmeasured.

## December 20 — Ordered DTLX profiles across 19,997 root placements

On eight bound Shirokane cores, the 10,000-tip GTR+R4 and LG+R4
root passes finished in 154.43 and 262.76 process seconds, with
4.47 and 7.19 GiB peak RSS. The shared η envelope retained 11 and
9 of 19,997 roots for individual optimization. All retained profiles
matched the scalar parent on the Mac. The fixed-η cache across six
nearby topologies reduced total table time by 19.2% and 12.9%
with exact scores. Individual timings varied. Full ML jobs are
reported separately in the [measurement record](validation/ordered-dtlx-roots-20261220.md).

Release passed 113/113 Mac CTests with references, the installed
version contract and the [560-row comparison](five_method_comparison.md).
The Shirokane inference snapshot passed 79/79 native tests before
a local working-memory accounting update.

## aioi 0.1.58-dev delivery

The tested source was `4f95b820` and pre-push GitHub main was
`06a478a1`. Mac Release passed 113 reference-enabled
tests and Shirokane GCC Release passed 84 native tests.
The Mac Debug build passed 88 tests with AddressSanitizer and
UndefinedBehaviorSanitizer. Both installed Release builds passed
the version contract. All 21 original
specification files matched the preserved manifest. The standing
comparison verified 560 outcomes, 1,120 independent RF distances
and 336 fitted-state and ordered-trace pairs.
[Delivery verification](validation/main-delivery-058-20261220.json) · [Five-method comparison](five_method_comparison.md)

## December 20 — Resolve exact zero-edge cases before SPR sequence pruning

The [paired DTLX searches](validation/zero-edge-panels-20261220.md)
on eight Neoverse-N1 cores reduced wall time for the 600-tip
OG0000035 from 2,395.84 to 2,237.80 s on DNA and 3,362.88 to
2,862.36 s on protein. Three other normal-stop pairs changed by
under 0.7%. All five preserved the tree with lengths, likelihoods,
fits, traces and evaluation count. Pairwise RF was zero. The
sixth comparison and the additional bounded panel are itemized
separately.

The Linux pilot passed 79/79 native tests. The integrated Apple
Release build passed 113/113 with the references. The [five-method
comparison](five_method_comparison.md) checked 560 new searches
and 336 fitted models and ordered traces.

## December 20 — Share FreeRate NNI work from 250 tips

The [253-copy follow-up](validation/nni-250-20261220.md)
reached normal stops in all eight searches. For the two GTR+R4
and two LG+R4 order pairs on eight Arm cores, median wall and
CPU ratios were 1.014× and 1.008×. Peak RSS varied by up to
14 MiB. Likelihoods, branches, models and traces agreed, with RF
zero between arms. All four pairs represent one simulated family.

The pilot passed 79/79 native tests. Apple Release passed 113/113
tests including both sides of the new threshold. The
[five-method comparison](five_method_comparison.md) verified the
560 records and 336 fitted states with traces.

## December 20 — Arm checks for DTLX graft vectors

[Four radius-four comparisons](validation/graft-vector-peaks-20261220.md)
on 10,000 tips with fixed lengths and rates on eight Neoverse-N1
cores measured median wall ratios of 1.050× for graft scoring
and 1.013× overall. The median CPU ratio was 1.017×. Each run
covered one complete local pass. Each pair had identical scores,
models, trees with lengths, evaluation counts and traces, with
RF zero. There was one timing pair per input.

The Linux AArch64 build passed 79 native tests. A separate Apple
vector check matched all 523,341 scalar results. Apple Release
passed 113/113 tests with the references and nonfinite-RHS cases.
The [five-method comparison](five_method_comparison.md) matched
560 records and 336 fitted states and traces.

## December 20 — Four-row DNA projections for compact Arm fits

On eight Neoverse-N1 workers the [GTR+R4 initial-search comparison](validation/dna-row-fit-20261220.md)
reduced CPU time in all eight pairs and elapsed time in seven,
with median ratios of 1.037× and 1.022× respectively.
One replicate slowed by 30.92 s. The two 10,000-tip simulations
used a 450,000-evaluation cap. Both kernels agreed on likelihood,
tree, traces and fitted parameters, with RF zero between arms.

Apple Release passed 113/113 reference-enabled tests. The Arm
pilot passed 79/79 native tests. The [five-method comparison](five_method_comparison.md)
verified 560 fresh records and 336 fitted models and traces.

## December 20 — Ordered Arm projections on medium LG SPR scans

The [eight-core LG+R4 tests](validation/medium-lg-spr-20261220.md)
on Shirokane reduced elapsed time in all eight verified pairs
out of ten at two million evaluations. Median ratios were
1.217× overall, 1.417× for CPU time and 1.779× for midpoint
scoring. The 524-tip family took 1,046.48 s after 1,232.30 s
and the 401-tip family took 433.82 s after 557.34 s. Likelihoods,
branch lengths, models and traces matched and pairwise RF was
zero. Peak RSS increased by 260 MiB for OG0000057. Longer runs
use separate measurements through the usual stopping rule.

The Linux AArch64 pilot passed 79/79 native tests with projection
checks. Apple Release passed 113/113 reference-enabled tests. The
[five-method comparison](five_method_comparison.md) verified all
560 records and 336 fitted models with ordered traces.

## December 20 — Parallel cold rate trials for large undated DTLX fits

Partition disjoint postorder intervals over up to eight solvers
during uncached positive-transfer rate trials. On Shirokane,
[four matched pairs](validation/parallel-rate-20261220.md)
of 10,000-tip, six-round NNI searches took 23–24% less wall time
for GTR+R4 and 16–17% less for LG+R4. Both tests fixed η, root
and branch lengths. Four additional evaluation-limited pairs
checked the unchanged pre-fit path. All eight pairs agreed on
fitted models, likelihoods, trees, traces and evaluations with
between-arm RF zero. CPU time was similar.

Apple Release passed 113/113 reference-enabled tests including
η = 0 and η = 0.3 with one and eight workers. The Linux pilots
passed 79/79 native tests. The [five-method comparison](five_method_comparison.md)
verified 560 fresh records including 336 fitted states and traces.

## December 20 — A balanced subtree cut for eight-worker LG fits on Arm

The ordered Linux AArch64 fit can divide a balanced tree between
two sets of four rate-category workers. The initial
[10,000-tip LG+R4 search](validation/subtree-fit-20261220.md)
took 368.07 → 258.35 s and 300.66 → 237.81 s on simulation B with
reversed order. Both runs used 450,000 evaluations. Fitted models,
trees with lengths, traces and likelihoods agreed, with RF zero
between arms. Time to normal stopping is measured separately.

Apple Release passed 113/113 reference-enabled tests, including
the new 8,192-tip check. The Linux pilot passed 79/79 native tests.
The [five-method comparison](five_method_comparison.md) verified
560 fresh records and 336 fitted models and traces.

## December 20 — Paired Arm LG projections from 500 tips

Extend the compact LG+R4 projection kernel to subtree-scale fits
on Linux AArch64. In [two real protein families](validation/medium-lg-fit-20261220.md)
with 502 and 524 tips the fit took 118.03 → 52.54 s and
261.77 → 120.97 s. Whole time fell 8.1% and 11.7% at two
million evaluations. Trees with lengths, ordered traces, fitted
parameters and likelihoods were identical, with between-arm RF zero.
The measurement covers partial searches on eight Neoverse-N1 cores.
The integrated normal-stop check is recorded separately.

Apple Release passed 113/113 reference-enabled tests. The Linux pilot
passed 79/79 native tests. The [five-method comparison](five_method_comparison.md)
verified 560 fresh scientific records and 336 fitted states and traces.

## December 20 — Reuse NNI scores in medium adaptive SPR searches

The full-pattern NNI pass now covers 400–499 tips for eligible
GTR+R4 and LG+R4 searches. It recomputes selected NNIs in the
ordinary order when resolving mixed SPR and NNI shortlist ties.
A 400-tip test compares serial and four-worker results.

All eight [paired searches](validation/medium-nni-shortlist-20261220.md)
on real plant alignments matched scores, parameters, trees, branch
lengths and ordered traces at two million evaluations. Wall time
fell by 7–18% (median 10.9%), CPU by 2–8%. One protein pair needed
209 MiB more peak RSS. The first prototype changed the DNA tree
for OG0000067 by RF 18 and was excluded. A separate full-search
test covers all seven eligible families.

Apple Release passed 113/113 tests and the Shirokane builds passed
79/79 native tests. The [five-method comparison](five_method_comparison.md)
matched 560 scientific records and 336 fitted states and traces.

## December 20 — Pair protein projections during initial model fitting

For large full-pattern LG+R4 fits on Linux Arm the native evaluator
projects two child rows together, reusing each matrix coefficient.
At an unambiguous tip it selects the observed transition column.
Ambiguous tips retain the full sum. Existing workspace limits apply.

In the [10,000-tip comparison](validation/arm-protein-fit-20261220.md)
the fitting step took 37–38% less time on 256 amino acids and 48% less
on 768. Wall time through the 450,000-evaluation stop fell by 24–32%.
These are startup measurements. All twelve pairs including the shorter
controls matched on likelihoods, parameters, trees and ordered traces.

Both Shirokane experiments passed 79/79 native tests. Apple Release
passed 113/113 tests including the references. The independent
[five-method comparison](five_method_comparison.md) matched all
560 scientific records and 336 fitted states and traces.

## December 20 — Share local DTLX cuts across workers

When one worker finishes a radius-four cut, it can request the next
cut in a bounded window. The serial cursor reads the completed scores
in its original order. The [one-round comparisons](validation/local-cut-workers-20261220.md)
used eight Shirokane cores on 10,000 tips. Four of four pairs ran
faster in wall time (1.10–1.51×). CPU consumption changed by −0.2%
to +1.3% and peak RSS increased by at most 14.2 MiB. All likelihood
components, parameters, trees and traces matched. A separate test
of sparse temporary storage gave mixed results and was excluded.

Apple Release passed 113/113 tests including direct two-lane score
checks. The [five-method comparison](five_method_comparison.md)
matched all 560 scientific records and 336 fitted states and traces.

## December 20 — Reduce local DTLX solves near the SPR radius

The positive-η factored scorer skips the far side of the boundary
while preserving the bypass terms used by neighboring rotations.
It combines weighted sources before solving their common linear
system. The [eight matched pairs](validation/local-rotation-sources-20261220.md)
on 10,000 tips retained likelihoods, branch lengths, traces and splits.
The two steps reduced CPU time by 2.4–4.0% and 4.2–7.4% respectively.
Wall time improved in all eight pairs, including one gain of just
0.33 s. Each run stopped at one complete radius-four round with
parameters and lengths fixed.

Both native candidates passed 79/79 tests. The Apple Release build
passed 113/113 tests, including additional ordinary scorer comparisons
at η near one. The [five-method comparison](five_method_comparison.md)
matched 560 scientific records and 336 fitted states and traces.

## December 20 — Reuse scoring code for a second unrestricted pass

After a flat parameter update the compact SPR ranking can use the
same screening algorithms with freshly prepared model state. The NNI
prefix can also use cached scores computed under that model. Proposals
whose own branches have been refined still use their saved trees. The
[controlled replay](validation/streamed-rescoring-20261220.md) covered
19,996 NNI and 1,600,007 SPR positions twice on 10,000 tips.
Across four partial pairs the diagnostic ran 14.1–15.7× faster on
DNA and 4.76–4.93× faster on protein. All saved candidate identities,
rank order, final trees, parameters and traces matched. The largest
NNI score difference was below 2.8e-9. Full default-stop ML searches
are separate measurements.

Apple Release passed 113/113 tests, including a flat-fit regression
against explicit trees under interrupted and complete searches. The
[five-method comparison](five_method_comparison.md) matched all 560
scientific records and 336 fitted states and traces.

## December 20 — Cache outside messages on complete sparse scans

A sparse cut can start below the root when an unrestricted neighborhood
fits the remaining evaluation allowance. On protein alignments the
shared 8 GiB projection allowance can also hold midpoint rows. An
explicit memory limit still disables this cache. In [ten normal-stop
pairs](validation/sparse-outside-20261220.md) with fixed parameters
and 10,000 tips, outside messages reduced the unbatched protein run
from 3,166 to 2,420 s in a repeat. Adding midpoint rows to the batched
protein run reduced wall time from 532 to 418 s at an extra 3,163 MiB.
All paired scores, trees and traces matched, including four shorter
probes whose wall times were mixed.

Apple Release passed 113/113 tests, including cached DNA and protein
scores against the uncached evaluator. The [five-method comparison](five_method_comparison.md)
matched all 560 scientific records and 336 fitted states and traces.

## December 20 — Share outside weights in radius-four X1 reconciliation

Eligible eight-worker positive-η scans reuse the outside weights above
a local cut, including both ways a rotation can bypass its top ancestor.
Cuts keep their local targets. This removed 1,996–2,626 unavailable
scores per 60,004 SPR proposals in the final [four comparisons](validation/local-x1-grafts-20261220.md)
and reduced wall time by 27–50%. All 16 development pairs on 10,000
tips reached the same 80,000-evaluation ceiling with identical scores,
trees, fitted states and trace. The intermediate local workspace used
up to 882 MiB more than the ordinary worker pool. The partial runs do
not establish speed to convergence.

Apple Release passed 113/113 tests with direct radius-four comparisons
at positive η, including a ladder and η = 1. The [five-method
comparison](five_method_comparison.md) matched 560 scientific records
and 336 fitted states and traces.

## December 20 — Sum site bounds across 16 ARM targets

Large cached SPR panels can now use byte reductions and 16-target
NEON lookups for conditional bounds. Rounding down and clipping
can only loosen a bound. The [combined comparison](validation/arm-target-bounds-20261220.md)
after sparse column allocation cut wall time by 5–12% in four
10,000-tip one-round pairs. Scores, lengths, topology, fitted state,
evaluation counts and trace matched in all 16 pairs across the
component, alternative and combined tests. The alternative logarithm
table was dropped.

Apple Release passed 113/113 tests including a partially filled
target group. Diagnostic runs agreed on all 49 retained positions
for both alphabets. The [five-method comparison](five_method_comparison.md)
matched 560 scientific records and 336 fitted states and traces.

## December 20 — Reuse single-state reconciliation in NNI scans

With zero transfer and loss, complete detection and fixed positive η
during a scan, eligible large NNIs now use the same species-LCA
calculation as SPR. In [six 10,000-tip pairs](validation/single-state-nni-20261220.md)
with fixed branch lengths and model parameters, NNI searches took
56–64% less time at identical scores, trees, fitted states and
traces. With unrestricted SPR and NNI batching, the ratios were
1.13× in DNA and 1.01× in protein. These are topology searches with
fixed parameters. The test does not measure full ML speed.

Apple Release passed 113/113 tests, including full comparisons for
η = 0, 0.2 and 1 after changes of cursor and skipped rotations. The
[five-method comparison](five_method_comparison.md) matched 560
scientific records and 336 fitted states and traces.

## December 20 — Skip discarded SPR midpoints and compact block sums

An edge needed only to reach a viable descendant now propagates
the outside message without a midpoint score. Reordered panels
allocate columns for active targets only. In the
[eight paired one-round runs](validation/sparse-ranked-sums-20261220.md)
on 10,000 tips, CPU time fell in 8/8 and wall time in 6/8.
The second change reduced peak RSS by 109–179 MiB.
One protein run took 4.4% longer than its control. The fits, trees
with lengths, scores, traces and evaluation counts were unchanged.

Apple Release passed 113/113 tests including a sparse survivor
panel. The [five-method comparison](five_method_comparison.md)
matched 560 scientific records and 336 fitted states and traces.

## December 20 — Use ordered ARM outside messages on large FreeRate trees

Eligible eight-worker Linux ARM branch sweeps can propagate fixed
rows and reuse repeated internal LG projections. Ambiguous tips
keep the full leaf projection. The [four Shirokane pairs](validation/arm-branch-rows-20261220.md)
reduced outside time by 36–41% and one-round wall time by 5–9%.
All scores, fitted states, trees with lengths, traces and evaluation
counts matched. These 10,000-tip runs had fixed substitution and
DTLX parameters with branch optimization enabled.

Apple Release passed 113/113 tests, including serial and eight-worker
branch fits at 4,096 tips in both alphabets. Shirokane build
136545281 passed 79/79 native tests. The [five-method comparison](five_method_comparison.md)
matched all 560 scientific records and 336 fitted states and traces.

## December 20 — Reuse finite reconciliation scores during ranked SPR scans

Large ranked SPR scans with zero transfer and loss and complete
detection can evaluate overlapping placements with a single species
state per clade. Finite scores guide the sequence bound and can be
reused by surviving placements. Sequence-only and exploratory
nominees remain eligible.

On [10,000 tips](validation/ranked-lossless-reconciliation-20261220.md),
median wall ratios were 1.186× for scoring survivors and
1.031× for moving the score ahead of the bound. These were
successive one-round trials with fixed parameters and branch fitting.
All eight pairs retained the same scores, trees, lengths, fits, traces
and counts. Local reconciliation checks differed by at most
7.28 × 10⁻¹² in log likelihood, with unchanged finite support.

Apple Release passed 113/113 tests, including skipped-cursor checks.
The [five-method comparison](five_method_comparison.md) matched 560
scientific records and 336 fitted states and traces.

## December 20 — Compare individual SPRs before grouping fixed NNIs

Fixed FreeRate inference with branch optimization off can opt into
NNI grouping with SPR. The search completes the SPR neighborhood
and tries a group only when an individual NNI wins. Single moves
remain the default.

In [two 10,000-tip DTLX searches](validation/fixed-spr-nni-groups-20261220.md)
with fixed parameters, roots and branches and zero transfer and
loss, wall time fell from 99.64 to 53.33 s on DNA and from 3,344.43
to 670.29 s on protein. Both pairs reached normal termination with
identical trees, branch lengths, scores and fitted states. Traces
differed. Two alternatives reduced protein log likelihood by 0.159.
Separate radius-four runs with positive transfer and loss had no
verified pairs out of four at this checkpoint.

Apple Release passed 113/113 tests including the opt-in, default
and single-scan checks. The [five-method comparison](five_method_comparison.md)
matched all 560 scientific records and 336 fitted states and traces.

## December 20 — Screen medium SPR panels while retaining near ties

Unrestricted η = 0 scans from 400 tips can use the SPR sequence
ceiling while keeping exploration positions and near ties for
shortlist rechecks. Eligible eight-worker scans can order the
blocks to resolve more decisions earlier.

In [four real OGs under both alphabets](validation/midsize-spr-bounds-20261220.md)
screening rejected 36,542,068 placements across eight normally
stopped ML DTLX pairs with a gain threshold of one.
Wall time improved in 7/8 cases, with a median speed ratio
of 1.057×. The median CPU ratio was 1.188×.
Ordering improved seven of eight two-million-evaluation
prefixes. A separate conditional-bound trial remains experimental.
All 24 pairs agreed on scores, fits, trees, lengths, traces and
evaluation counts.

Apple Release passed 113/113 tests including retention of final
ties during streaming. The [five-method comparison](five_method_comparison.md)
matched all 560 scientific records and 336 fitted states and traces.

## December 20 — Use up to eight workers on more FreeRate SPR scans

For unrestricted scans at 400–499 tips without a memory limit,
use up to eight cut workers when requested. The protein path also
uses a wider site block.

[Shirokane trials](validation/midsize-spr-workers-20261220.md)
compare four real orthogroups under GTR+R4 and LG+R4 with ML
DTLX and a gain threshold of one. In 8/8 verified pairs, the new worker policy finished sooner. Wall-time
ratios ranged from 1.038× to 1.459× with a median of
1.180×. The median process CPU ratio was
1.018×.
Each pair stopped normally with matching scores, fitted states,
trees including branch lengths, traces and evaluation counts.

Apple Release passed 113/113 tests, including comparisons across
the 399/400-tip boundary. The [five-method comparison](five_method_comparison.md)
reproduced 560 scientific records and the 336 aioi fits and traces.

## December 20 — Larger ranked SPR panels and earlier DNA rejection

At 8,192 tips or more, searches with at least eight workers can
process more ranked placements in one panel. DNA tests a partial
target bound every 64 patterns. Neither change reduces the
evaluation budget or removes exploratory positions.

In [paired 10,000-tip trials](validation/wider-ranked-spr-panels-20261220.md)
a full round ran 1.30–1.41× faster on DNA and 1.18–1.20× faster
on protein. Peak RSS rose by up to 158 MiB. All four pairs and
eight prefix checks matched on tree, lengths, scores, fitted model,
trace and evaluations. Local score audits preserved the 49 retained
entries on both inputs under two rate settings.

Apple Release passed 113/113 tests including the reference suite.
The [five-method comparison](five_method_comparison.md) matched
560 scientific records and the 336 aioi fitted states and traces.

## December 20 — Advance screened SPR candidates in runs

The ranked lossless search can append disjoint endpoints in runs.
The scoring cursor can advance over a run of rejected moves while
preserving charges to the evaluation budget and the order of
exploratory positions. Both operations stop at panel boundaries.

In [four paired 10,000-tip comparisons](validation/streamed-spr-runs-20261220.md)
one full SPR round ran 1.23–1.47× faster. All four pairs and eight
shorter checks matched on RF, branch lengths, model parameters,
scores, ordered trace and evaluation count. One partial DNA scan
was slower with the replay change alone.

Apple Release passed 113/113 tests, including the reference suite
and direct comparisons of single steps, skips and appends. The
[five-method comparison](five_method_comparison.md) repeated all
560 scientific records and all 336 aioi fitted states and traces.

## December 20 — Bound SPR scores using two neighboring clades

A parallel unrestricted SPR scan with at least 8,192 tips and a full
projection cache can tighten the stem bound using minimum midpoint
state probabilities. It retains the existing scoring path for changed
contexts and unavailable bounds.

All 3,200,006 placement decisions agreed with full-site rescoring on
the [two 10,000-tip prefixes](validation/conditional-spr-bounds-20261220.md).
In 11/12 verified one-round comparisons, each target-state bound
(1.17–1.38×), first neighboring clade (1.73–2.44×) and second
clade (1.11–1.30×) was measured against its immediate predecessor.
Every pair agreed on the evaluation count, scores, RF, fitted tree
with lengths, model and trace. These are partial searches. Job 136532084.3 still awaited a verified pair.

Apple Release passed all 113 tests including references and a
mixed-rate 8,192-tip screen. The
[five-method comparison](five_method_comparison.md) reproduced 560
scientific records and all 336 aioi fitted states and ordered traces.

## December 20 — Opt-in NNI grouping with fixed FreeRate parameters

Fixed-parameter, fixed-branch inference with NNI moves now accepts
`--nni-batching on`. Single moves remain the default here. Four
[10,000-tip simulations](validation/fixed-nni-batches-20261220.md)
ran 2.82–7.15× faster with grouping. Narrowing direct rechecks in
the grouped pass gave another 1.007–1.405× in four separate pairs.
All eight pairs stopped normally and matched final trees including
lengths, objective components and RF. Grouping changed the path to
the result. An early-group SPR trial lost 0.159141 log units on
protein despite RF zero, so this version excludes fixed SPR.

Apple Release passed 113/113 tests including references, with
explicit on, off and default CLI coverage. The
[five-method refresh](five_method_comparison.md) matched all 560
scientific records and all 336 aioi fitted states and ordered traces.

## December 20 — Reuse the measured cost of a shared NNI table

Positive-η NNI passes can omit a serial timing pilot when a previous
full table finished with enough time left to repeat the work twice.
Single-move fixed NNIs narrow direct rechecks around the best score.
In the [10,000-tip comparisons](validation/fixed-nni-checks-20261220.md)
the pilot change reduced wall time by 9–13% on all four simulations.
Narrower rechecks alone also helped in the two verified DNA pairs.
The two protein comparisons of that step were still in progress.
These were fixed NNI searches. All six verified pairs matched trees
including lengths, scores, model, ordered trace and evaluation count.

Apple Release passed 113/113 tests including references and an
exhaustive NNI check on 4,096 tips. The
[560 fresh five-method runs](five_method_comparison.md) agreed
with prior records, including all 336 aioi fitted states and traces.

## December 20 — Order SPR blocks by expected separation

A parallel unrestricted scan can visit more informative site blocks
first. It reassembles surviving scores in their original order.
The [10,000-tip checks](validation/ordered-spr-blocks-20261220.md)
covered 3,200,006 placements against all-site scoring. All four
paired full first rounds that isolated ordering gave the same scores,
trees, fitted states, evaluations and traces. The wall ratios were
1.16–1.18× on DNA and 1.23–1.32× on protein. The separate compaction
and combined comparisons were still incomplete at the initial check.

Apple Release passed 113/113 tests including references. A clean
rebuild produced the same installed executable and passed the
candidate test again. All [560 fresh runs](five_method_comparison.md)
matched the scientific records, including 336 exact aioi model and
ordered trace comparisons.

## December 20 — Sequence cutoffs for ranked lossless SPR

Unrestricted FreeRate passes can skip an impossible reconciliation
after the sequence bound also excludes the move from the shortlist.
The [10,000-tip checks](validation/sequence-only-spr-ranks-20261220.md)
compared 6,400,012 positions with unfiltered all-site scoring. All
retained records matched. On Shirokane the positive-η DNA first
round took 1,684 s versus 7,313 s, with identical scores, tree,
model and trace. This is one verified pair out of four at the
initial check. The other pairs were still running.

Apple Release passed 113/113 tests including references. The
[560 fresh five-method runs](five_method_comparison.md) matched
the reference records, including 336 exact aioi models and traces.

## December 19 — Repeated mapped subtrees in positive-η NNI and SPR

Mapped sister subtrees can share reconciliation work during an exchange
or a regraft. Each candidate keeps its own sequence score. In the
[Shirokane comparison](validation/mapped-x1-exchanges-20261219.md),
10,000-tip NNI searches were 1.02–1.16× faster to normal stopping
on four fixed-parameter inputs. Six additional SPR prefixes were
faster with one unusually slow control. All ten pairs retained
the tree, likelihoods, fitted state and trace (RF 0). All 39,992
direct NNI checks agreed within 4 × 10⁻¹¹ with the same maxima.

Apple Release passed 113/113 tests with references, and all
[560 fresh five-method runs](five_method_comparison.md) passed.
The NNI and SPR results use distinct prototype pairs. They do
not estimate the speedup of a full ML search.

## December 19 — Mapped SPR cuts at zero η

At zero η the DTL scorer can reuse placements under child reversals
and remap targets within the remaining clade. On Shirokane, the
[six fixed-parameter pairs](validation/zero-eta-mapped-cuts-20261219.md)
ran 1.03–1.17× faster. One of two initial ML prefixes took 6.3%
longer. All four 5.02M-evaluation ML repeats were 1.04–1.09× faster.
The twelve pairs agreed in likelihoods, models, traces and trees
(RF 0). All were partial searches.

Both Shirokane builds passed 79/79 native tests. Apple Release passed
113/113 tests including references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — Sequence rechecks on zero-length SPR components

Ambiguity masks and unchanged zero-length components let eligible
FreeRate searches avoid redundant sequence evaluations. On Shirokane,
the [paired DTLX study](validation/zero-length-spr-20261219.md) reached
normal stopping on 25/29 pairs with equal likelihoods, models and
trees (RF 0). OG0000035 on x86 was 3.65× faster on DNA and 4.91× on
protein. Effects varied across inputs. 3 of the 16 completed
Arm pairs were slower. The x86 OG0000042 DNA trace changed two
evaluation counters by four.

Both Shirokane builds passed 79/79 native tests. Apple Release passed
113/113 tests including references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — Sequence bounds for positive-η SPR

Eligible factored DTLX scans can stop scoring sites once a placement
misses every relevant threshold. All six integrated 10k-tip
[paired prefixes](validation/positive-eta-spr-filter-20261219.md)
were faster by 1.16–1.55×. Peak RSS increased by 2,016–8,134 MiB.
All ten pairs including the initial study matched in likelihoods,
traces, models and final tree (RF 0). These were partial searches.
A forced ranking check verified all 1,600,006 positions and reproduced
both sets of 49 records.

The two Shirokane builds passed 79/79 native tests each. Apple Release
passed 113/113 tests including references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — Parallel positive-η NNI reconciliation

A large positive-η scan can reuse outside weights across NNI exchanges
and process independent subtrees on up to eight workers. On Shirokane
the first table gave 1.39–1.91× and parallel preparation another
1.05–1.11× across [twelve capped pairs](validation/parallel-x1-nni-20261219.md).
Both tables agreed at all 39,992 positions checked directly. Error
against fresh evaluations was at most 3.64 × 10⁻¹¹. Search scores,
traces, fitted models and trees matched (RF 0).

Both candidate builds passed 79/79 native tests. Apple Release passed
113/113 tests including references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — LG+R4 radius-four searches on ARM

Large radius-four passes can use the ARM protein projections with
16-pattern blocks, selective tip midpoints and up to 8,192 cuts per
batch. In [six capped pairs](validation/local-arm-lg-20261219.md)
the speed ratios were 1.20–1.39× on fixed B, 4.69–4.70× on fixed
X1 A and 3.21–3.37× for B with ML parameters. All scores, trees,
branch lengths and traces matched (RF 0). The ML runs used about
854 MiB more peak RSS.

Both Shirokane candidates passed 79/79 native tests. Apple Release
passed 113/113 tests with references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — Equivalent mapped cuts in positive-η SPR

A factored positive-η workspace can reuse all target scores if both
the removed clade and residual subtree match after species mapping,
even with reversed child order. In [twelve capped pairs](validation/mapped-spr-cuts-20261219.md)
the extra reuse alone gave 1.26–1.39×. Together with terminal reuse
and the ARM solve changes the ratio was 2.20–3.40×. All trees, scores,
models and traces matched (RF 0).

Shirokane passed 79/79 native tests on both candidate builds.
Release on Apple passed 113/113 tests including references and all
[560 fresh five-method runs](five_method_comparison.md).

## December 19 — Residual-checked ARM solves for placement scores

Large factored placement scores on eligible Linux AArch64 builds can
try a binary64 solution before falling back to extended precision.
At η = 0 the speed ratios were 1.90–3.25× for fixed parameters and
1.09–1.13× for ML. At positive η the transposed trial gave 1.33–1.67×
and the forward trial another 1.13–1.27×. In [26 capped pairs](validation/arm-graft-solve-20261219.md)
all scores, traces and fitted trees matched (RF 0). The best positions
were unchanged in four direct score comparisons.

Shirokane builds passed 79/79 native tests. Apple Release passed
113/113 tests with references. Its [560 fresh five-method runs](five_method_comparison.md)
exercise the portable path.

## December 19 — Direct terminal scores in positive-η SPR

The factored X1 scorer reuses a cut's inside row across targets of
the same species and omits the projection below a leaf. In
[six paired comparisons](validation/x1-terminal-targets-20261219.md)
at 820,000 evaluations, wall time fell by 7.9–13.4% with up to
236.8 MiB more peak RSS. All trees, scores, models and
ordered traces matched (RF 0). The partial scans held the substitution
and DTLX parameters fixed.

The corrected ARM build passed 79/79 native tests, the integrated
Apple Release build passed 113/113 with references, and the
[five-method comparison](five_method_comparison.md) verified 560
fresh runs.

## December 19 — Factored reconciliation for positive η and transfer

Large unrestricted DTLX scans can use the factored species solver
and reuse joins and adjoints on a cut. In
[paired Shirokane tests](validation/factored-x1-spr-20261219.md),
factored scoring gave 10.10–11.64× at 80,000 evaluations. Reuse then
reduced wall time by 15.6–26.3% at 820,000. All 12 matched pairs
kept the same tree, scores, branch lengths and trace (RF 0).
One additional control hit its wall cap and is reported separately.
These are fixed-parameter, partial searches on simulations.

The ARM builds passed 79/79 native tests. The integrated M2 Max
Release build passed 113/113 including reference tests and all
560 fresh [five-method runs](five_method_comparison.md).

## December 19 — One-state reconciliation in sparse SPR scans

With zero transfer and loss, complete detection and zero extinction,
a surviving candidate needs at most one species state per clade.
[Four Shirokane pairs](validation/lossless-single-state-20261219.md)
on 10,000 tips matched in both scores, trace, branch lengths and tree
(RF 0) after 64,020,000 evaluations. The paired speed ratios were 1.33–1.45× for DNA and 1.16–1.17× for protein.
The six sampled windows agreed on support and best placement, with
an absolute log-likelihood difference of at most 7.28 × 10⁻¹².

The ARM candidate passed 79/79 native tests. The integrated Release
build on Apple M2 Max passed 113/113 tests including the references.
The [five-method comparison](five_method_comparison.md) verified
560 fresh runs.

## December 19 — Skipping runs of incompatible SPR placements

An unrestricted binary cursor can traverse runs of impossible moves
without constructing or polling for each tree. It retains the same
NNI duplicates policy and evaluation charges. On 10,000 tips,
[four Shirokane pairs](validation/sparse-spr-cursor-20261219.md)
matched at 64.02 million evaluations, including the ordered traces,
component scores, lengths and topology (RF 0). The paired speed ratios were 2.35–2.39× for DNA and 1.70–1.80× for protein.
The fixed DTLX endpoints have no transfer or loss.

The ARM build passed 79/79 native tests. The integrated Release
build on Apple M2 Max passed 113/113 tests with reference checks.
All 560 fresh [five-method runs](five_method_comparison.md) were verified.

## December 19 — Fixed FreeRate models with fitted branches

Large fixed-model FreeRate scans can use sequence batches with branch
optimization enabled. In four [paired Shirokane checks](validation/fixed-freerate-branches-20261219.md)
on 10,000 tips, scores, branch lengths, fitted state and trace matched
and RF was 0. Wall speed ratios were 16.03–17.33× for DNA and 40.92–41.30× for protein.
The 500,000-evaluation endpoints used zero transfer and loss. These
were partial searches with fixed substitution and DTLX parameters.

The candidate passed 79/79 native ARM tests. The integrated Apple
M2 Max Release build passed 113/113 with reference tests. The
[five-method comparison](five_method_comparison.md) verified all
560 fresh runs.

## December 19 — Sparse SPR site projections

Large sparse unrestricted scans can retain up to 8 GiB of fixed-tree
projections and compute midpoint rows on demand. See the
[method and paired checks](validation/sparse-projections-20261219.md).
At 64.02 million evaluations, eight Shirokane ARM cores reduced wall
time by 31.8–34.4% on Simulation B DNA and 50.0–50.3% on protein.
The four pairs had identical model parameters, scores, traces and
trees (RF 0). Peak RSS reached 7,789 MiB. All runs reached the
evaluation limit under fixed DTLX with zero transfer and loss.

The ARM candidate passed 79/79 native tests. The integrated Release
build passed 113/113 with reference tests on Apple M2 Max and all
560 fresh [five-method runs](five_method_comparison.md) were verified.

## December 19 — Larger sparse SPR batches

Sparse, unranked SPR scans on at least 8,192 tips can reuse the
same preparation across up to 128 cuts with surviving placements.
Four Shirokane pairs at 16.02 million evaluations retained identical
scores, trees and search traces. The integrated Release build repeated
both datasets on Apple M2 Max. See the
[workload and limits](validation/sparse-spr-panels-20261219.md).
These 2.40–3.41× wall speedups apply to fixed-model DTLX with positive
η, zero transfer and zero loss. The longer stopping checks are pending.

Release tests with references passed 113/113 locally and the ARM
candidate passed 79/79 native tests. All 560 fresh runs in the
[five-method comparison](five_method_comparison.md) were verified.

## December 19 — Large DTL sequence bounds

Unrestricted batched SPR at η = 0 can now reject a placement by its
remaining sequence bound after computing its DTL score. The full
recheck range, separate ranks and exploratory positions remain protected.
See the [conditions and measurements](validation/spr-large-bounds-20261219.md).

On eight Shirokane ARM cores, six fixed 10,000-tip comparisons at
1.62 million evaluations saved 6.8–20.9% wall time. Peak RSS reached
14,740 MiB. Two shorter ML comparisons did not trigger the change.
All eight had identical fitted values, ordered traces and trees (RF 0).
These were evaluation-limited scans. Longer ML checks are pending.

The integrated Release build with reference tests passed 113/113
on Apple M2 Max and the fresh
[five-method comparison](five_method_comparison.md) verified 560/560.
The separate ARM build passed 79/79 native tests.

## December 19 — Defer SPR trees on sparse lossless passes

An unranked scan with complete detection, zero transfer and zero loss
can eliminate distant attachments using species ancestors. It builds
only the remaining candidate trees on demand. The
[paired study](validation/sparse-lossless-spr-20261219.md) matched
trees, RF, likelihoods and search traces at 1,620,000 evaluations.
On eight Shirokane ARM cores, GTR+R4 was 2.10–2.18 times faster
and LG+R4 was 2.34–2.35 times faster. All four pairs used fixed
parameters. These measurements do not establish ML convergence.

The Release builds passed 113/113 AppleClang tests with Python
references and 79/79 GCC native tests. The
[five-method comparison](five_method_comparison.md) verified 560
fresh runs.

## December 19 — Reuse DTL scores for sister tips

Large batched SPR scans can now reuse a reconciliation score when
either the cut or the target changes between two sister tips mapped
to the same species. Sequence scoring and candidate order are
unchanged. The [eight paired checks](validation/spr-sister-reuse-20261219.md)
matched scores, RF, trees, fitted models and search traces. Fixed
GTR+R4 and LG+R4 runs were 9.5–15.3% shorter. The two capped ML
runs were 0.9% and 3.2% shorter. These measurements use η = 0 and
give no estimate for a full search with positive η.

AppleClang Release passed 113/113 tests. GCC 13.2.0 Release passed
79/79 native tests. The [five-method comparison](five_method_comparison.md)
and independent audit covered 560 fresh runs.

## December 19 — Zero transfer and loss under X1

With complete detection and zero transfer and loss, a large-tree SPR
candidate can now be ruled out by checking both direct joins and X1
rotations. The search shares four-category FreeRate sequence work for
these cuts and retains component rankings. The
[10,000-tip benchmark](validation/lossless-x1-spr-20261219.md)
matched all four capped pairs, including the ordered trace, likelihoods
and RF. Elapsed time fell by factors of 19.8–20.7 for GTR+R4 and
7.7–11.5 for LG+R4. Peak RSS rose by up to 661 MiB. Both arms stopped
after 180,000 evaluations with fixed parameters. These factors apply
only to that portion of the search.

The AppleClang Release build passed 113/113 tests including the Python
references. The [five-method comparison](five_method_comparison.md)
verified 560 fresh runs. The Linux benchmark build passed 79/79 native
tests before the extra detection and transfer eligibility checks were
added to the test fixture.

## December 16 — Sequence bounds for unrestricted SPR

Adaptive FreeRate searches with SPR batching can screen placements on
500–999 tips during the η = 0 stage. The [eligibility rules](file_formats.md)
keep the ordinary scan for explicit memory budgets. The timing counter
`spr_dominated_bounds` counts placements that stopped early.

The [eight-core Shirokane study](validation/spr-bounds-20261216.md) on
502–610 tips finished 15/15 pairs normally. Wall time fell in 14 pairs
with median savings of 5.38% overall. Peak RSS rose by a median 270.5 MiB.
All fitted scores, models, trees and search traces agreed. Independent
all-site DTLX evaluation agreed within 3.50 × 10⁻¹⁰. Larger trees were
outside this change. GCC 13.2.0 passed 79/79 native tests and AppleClang
Release passed 113/113 CTests. The [five-method regression](five_method_comparison.md)
verified all 560 fresh runs.

## December 16 — Optional positive-start stopping

DTLX with `--nni-batching positive-start` and a positive adaptive SPR
threshold can release a trailing restart after three small gains.
The last round must be unrestricted. The [eligibility rules](file_formats.md)
leave the primary search and default stop threshold unchanged.

The [Shirokane comparison](validation/positive-restart-20261216.md)
completed 11/11 pairs on eight physical cores. Both orders of the
253-tip DNA simulation saved 9.2–10.3% wall time. No other input
triggered the heuristic. All six winning restarts were retained and
all fits and trees agreed. The sample cannot rule out a missed late
recovery on other inputs. AppleClang Release passed 113/113 CTests,
GCC 13.2.0 passed 79/79 native tests and the
[five-method regression](five_method_comparison.md) passed 560/560.

## December 15 — GeneGalleon substitution model handoff

Commits `8f78121f` and `96b6443d` implement [one-line GTR and LG
starts](substitution_models.md#starting-models-from-genegalleon) for ML
evaluation and inference. The optional screen compares six states on one
tree using at most five extra sequence evaluations. Existing commands
keep their original starts. The transfer file carries no tree, fitted
DNA frequencies, DTL rates or η. A zero FreeRate category prevents
a strictly positive export. With a prefix, the native record remains
available and reports the reason.

AppleClang Release passed 113/113 CTests with reference tests and
benchmarks enabled. GCC 13.2.0 on SHIROKANE passed 79/79 native CTests
in build 135938176. The [standing regression](five_method_comparison.md)
verified 560/560 fresh runs and exact agreement of all 336 aioi fitted
diagnostics and ordered traces. The [transfer study](../benchmarks/model_transfer/README.md)
records the 23 real program handoffs, seven zero-category export limits,
one unavailable upstream checkpoint and 18 short DTLX rescores. The
eight-core speed and tree comparisons require completed, verified arms.

## December 15 — Reuse positive-η DTLX scores across SPR attachments

Grouped, unrestricted adaptive SPR can reuse inside and outside
messages through X1 rotations on eligible trees under 1,000 copies.
The [eight-core GTR+R4 comparison](validation/x1-spr-20261215.md)
on 247 simulated copies reached normal stopping in 189.73 → 162.95 s
with peak RSS 394.2 → 364.1 MiB. The objective, branch-labelled tree
and ordered trace matched. RF to truth remained 38. A pilot also
shortened two empirical DNA searches. The final 400-copy DNA and
502-copy protein measurements were pending at review. This path
does not cover 10,000 copies. Apple Release passed 111/111 tests
across the native, reference and benchmark checks, including one
fixture retry. GCC 13.2 passed 78/78. The [standing JC panel](five_method_comparison.md)
verified 560 fresh runs with no missing or partial results.

## December 15 — Wider DTLX root scans when η screening is unavailable

Eligible positive-transfer scans on 31–62 species-tree nodes can
use up to eight workers at 512 or more root positions when the
contraction bound rules out screening. In two [502-copy Shirokane
pairs](validation/wide-roots-20261215.md) all four searches reached
ordinary stopping. GTR+R4 root scoring took 341.31 → 197.04 s and
whole time was 1027.57 → 873.24 s. LG+R4 root scoring took
39.50 → 24.84 s and whole time was 905.54 → 865.56 s. Both
candidates saw less competing activity, used slightly more CPU
and added 7–12 MiB to peak RSS. Fitted scores, branch-labelled
trees and ordered traces matched within each pair. The shorter
Mac restart showed no overall gain. Apple Release passed 111/111
tests, GCC 13.2 passed 78/78, and the [standing JC audit](five_method_comparison.md)
verified all 560 rows on each platform. The published-version study
is unchanged.

## December 15 — Automatic η bounds on 31–62 species-tree nodes

The nine-point upper bound now applies to eligible positive-transfer
scans on smaller species trees, retaining the four-worker ceiling
and numerical checks. The [400-copy empirical search](validation/small-species-eta-20261215.md)
with automatic η and SPR reached ordinary stopping on eight Shirokane
cores in 319.75 → 285.15 s. Peak RSS was 761 → 759 MiB. In separate
NNI restarts, mean wall time fell by 38.2% over two execution orders.
Fitted parameters, trees with lengths and scores matched exactly.
The ordered traces agreed after excluding evaluation indices.
The 431-copy full search and 502-copy capped restart did not use the
screen. The 431-copy pair took 468.32 → 469.98 s with identical raw
traces. Release passed 111/111 tests on Apple Silicon, 78/78 on Linux
(build 135889098) and the [560-run JC audit](five_method_comparison.md).

## December 15 — FreeRate model fitting and branch sweeps

Eligible adaptive GTR+R4 fits below 250 tips can group fixed-tree
subpatterns and defer ancestor recomputation during branch profiling.
On the [247-copy DNA simulation](validation/sequence-fits-20261215.md),
eight-thread Shirokane tests isolated 12.9% and 10.0% reductions in
mean elapsed time respectively on different hosts. The integrated
Shirokane comparison on one host averaged 251.18 → 187.58 s
and peaked at 428 → 400 MiB. A [separate direct test](validation/sequence-fits-20261215.md#direct-comparison-after-integration)
took 340.99 s for aioi DTLX and 44.68 s for GeneRax DTL on EPYC.
The sequential M2 Max pair took 158.84 → 115.86 s with 614 → 459 MiB
peak RSS. The trees had RF zero between builds and 38 to truth.
Model fitting changed scores and traces slightly. Deferred updates
alone preserved both.

AVX protein branch sweeps now admit the bounded projection cache
from 192 patterns on eligible trees with at least 4,096 tips.
Two 10,000-tip LG+R4 tests reduced mean elapsed by 3.8% and 3.1%
at the evaluation ceiling, with identical fitted states and raw traces
and up to 4 MiB more peak RSS. One individual simulation pair was
slower by 0.06 s. Ordinary stopping remains untested in those runs.
Release passed 111/111 Apple and 78/78 Linux tests plus the
[560-run five-method audit](five_method_comparison.md).

## December 15 — Root and η scoring on smaller gene trees

Eligible constant-undated DTLX searches with at least four threads
now admit ordered parallel root profiles from 128 known candidate
roots. The previous minimum of 505 tree nodes excluded 247-copy
families. The existing upper size, model, cache, memory, CPU and
numerical safeguards remain. The η screen charges all sampled
likelihoods, so evaluation numbers can change.

On the [247-copy DNA holdout](validation/dna-root-20261215.md),
eight-thread Mac Release runs took 331.80 → 170.59 s under mixed
load and 269.08 → 156.83 s in a separate sequential pair. The
latter reduced CPU usage from 519.69 to 409.43 s and peak RSS from
588 to 572 MiB. Peak RSS increased in the first pair. Both retained
the same fitted parameters, tree with lengths, joint score and RF
38 to the generating tree. Ordered decisions and scores matched,
with different evaluation indices. Mac Release passed 111/111 tests,
Linux GCC 13.2 passed 78/78, and the installed Mac binary passed
the [standing audit](five_method_comparison.md) on 560/560 results.
The [247-tip Shirokane retest](validation/dna-root-20261215.md#direct-comparison-after-the-change)
reached ordinary stops in 257.39 s for aioi DTLX and 60.63 s for
GeneRax DTL. Truth RF was 38 and 42 respectively. The common DTL
score favored GeneRax by 2.307 log units.

The separate [GeneRax and prior aioi comparisons](validation/dna-shirokane-20261215.md)
cover four direct simulation runs and 27 ordinary stops on earlier
variants. The [large-tree follow-up](validation/large-r4-spr-workers-20261214.md#december-15-follow-up-at-10000-tips)
reports 32 capped runs. The published comparison remains separate.

## December 14 — Work-based DNA SPR below 250 tips

Adaptive four-category DNA searches can now share sequence partials
below 250 copies. The existing thresholds require 2,048 available
placements and evaluations, or 8,192 for the parallel unrestricted
positive-η DTLX scan. Protein thresholds and explicit memory plans
are unchanged. SPR and NNI grouping defaults are unchanged.

On the [247-copy GTR+R4 DTLX holdout](validation/dna-search-20261214.md#work-based-dna-spr),
the installed Mac Release build took 331.80 s versus 814.13 s for
the control with eight requested threads. CPU usage fell from 844.90
to 605.66 s. Peak RSS increased from 537.5 to 976.4 MiB. All
2,728,575 evaluations, ordered traces, fitted trees, scores and RF
to truth (38) agreed at ordinary stopping. The two pruned families
had matching endpoint scores and trees under a round cap, with
different evaluation counts. Timings are single runs under variable load.

All 111 Mac Release tests, 78 Linux native tests and 560
[five-method records](five_method_comparison.md) passed verification.
The independent [431-tip empirical comparison](validation/dna-search-20261214.md#compact-fitting-at-ordinary-stopping-on-empirical-dna)
also reached normal stopping. Compact fitting reduced total wall
time from 674.97 to 591.13 s, with between-run RF zero and absolute
joint difference below 3 × 10⁻⁸.
The direct eight-core GeneRax comparison (135802960) still had
both tasks queued. No inference about relative performance versus
GeneRax follows from the Mac holdout.

## December 14 — Sharing sequence scores during unrestricted SPR rescoring

At positive η, eligible adaptive DNA searches on 250–499 tips now
share sequence partials when rescoring unrestricted SPR proposals.
Materialized trees retain their fitted lengths and roots. Cached
sequence scoring does not change the reconciliation cursor.

A [431-copy warm-start pair](validation/dna-search-20261214.md#positive-η-unrestricted-rescoring)
on Mac took 358.11 → 98.28 s and 2528 → 1285 MiB. Trees, fitted
parameters, scores and ordered traces matched after 1,672,618
evaluations. The comparison covers the end of a search with fixed η under variable
host load. Shirokane job 135799920 has two separate full-run tasks
pending. All 111 Mac Release CTests and 78 Linux native tests for
the isolated patch passed. The [standing JC audit](five_method_comparison.md)
verified 560/560 results.

## December 14 — Medium GTR+R4 model fitting and optional NNI batching on restart

Adaptive GTR+R4 can reuse fixed-tree pattern classes at 250–499 tips.
The new `--nni-batching positive-start` mode keeps single NNI proposals
in the primary DLX or DTLX search and tries groups in the optional
positive-η restart. It leaves the default and explicit on/off settings
intact. Neither change removes an unrestricted scan or alters the
stopping thresholds.

In the [DNA study](validation/dna-search-20261214.md), the same-settings
253-copy comparison on eight physical Shirokane cores took 269.11 s
before and 254.13 s after compact fitting, with identical splits and
an absolute joint difference below 0.000002. On Mac, combining compact
fitting with grouped SPR and restart-only NNI reduced the mean of two
runs from 222.09 to 93.48 s, with RF to truth 18 → 14 and joint
log likelihood +4.125. Search settings differed. Two short empirical
pairs per OG retained the same unrooted topologies but did not reach
ordinary stopping.

All 111 Mac Release CTests passed, as did 78 native Linux tests on the
compact-fit build. The installed Mac candidate passed the
[five-method audit](five_method_comparison.md) on all 560 records.
The JC panel does not establish GTR+R4 speed or search accuracy.

## December 14 — Faster initial compact GTR+R4 fits

The first compact GTR+R4 fit can defer row normalization while exploring
coefficients. It restores the original scaling for coordinate refinement
and then optimizes three FreeRate weight ratios together within the
existing budget. Later fits and LG+R4 retain the previous policy.

In the [10,000-tip study](validation/r4-fit-scaling-20261214.md),
the Kew 4471 fixed-tree probe averaged 68.44 → 44.75 s across two
runs per build on eight Shirokane cores. Replayed log L improved by
21.572 and peak RSS stayed at 3,916 MiB. One Simulation B DTL round
took 150.54 → 143.89 s. The two estimated topologies had RF zero
and truth RF 112. Replayed joint log L differed by +0.000291.
Evaluation counts and branch updates differed. Ordinary stopping
and DTLX performance remain unmeasured for this change.

Release CTest passed 78/78 native tests on Shirokane (54.35 s) and
111/111 including reference tests on Apple M2 Max (50.73 s). The
[standing five-method comparison](five_method_comparison.md)
verified 560/560 results per host, including 336 matching fitted
states, diagnostics and ordered aioi traces. The
[fixed-tree probe](../benchmarks/cpu_budget_r4/README.md#fast-fixed-tree-model-fit)
now accepts an optional `classes` flag and reports actual class use.

## December 14 — Eight workers for large radius-four SPR scans

A request for eight workers can now use eight independent cuts per
batch on large FreeRate scans. The team persists across pattern blocks.
This applies from 4,096 tips without explicit memory or CPU limits.

In [10,000-tip Kew tests](validation/large-r4-spr-workers-20261214.md)
on eight physical Shirokane cores, mean SPR midpoint time fell
22.7–35.4% for three ML inputs. Overall ML time rose 2.4% on DNA
and fell 5.7% and 25.5% on protein. The last result varied sharply
with run order. All six Shirokane comparisons and one Mac comparison
reached evaluation limits with identical likelihoods, labelled trees,
diagnostics and ordered traces within each comparison. All paired RF
distances were zero. Ordinary stopping at this size remains untested
for this change.

Release CTest passed 78/78 native tests on Shirokane (55.93 s) and
111/111 including reference tests on Apple M2 Max (26.22 s).
The [five-method comparison](five_method_comparison.md) verified
560/560 on each host. The Mac ran 560 fresh analyses. Shirokane
job 135780461 ran 336 fresh aioi analyses and reused 224 exact
GeneRax matches from the same allocation.

## December 14 — Reuse workers for medium SPR midpoint scoring

FreeRate scans on 250–999 tips can reuse cut workers to prepare sites
and score successive pattern blocks. This requires multiple workers
and blocks. Explicit CPU and memory limits keep their previous behavior.
A serial comparison tests both alphabets and a short final block.

On eight physical Shirokane cores, LG+R4 took 4.8% less elapsed
time to reach ordinary stopping at 502 tips and 15.7% less at 524
tips. CPU time increased and competing activity fell in both pairs.
Nine of ten short trials and all four longer capped trials also
showed lower mean elapsed time. All six M2 Max cases were faster
on average, with variable peak RSS. Likelihoods, fitted diagnostics,
labelled trees and ordered traces matched with unrooted RF zero.
See the [measurements](validation/medium-spr-workers-20261214.md).

Release CTest passed 111/111 with reference tests on the Mac (25.51 s)
and 78/78 native tests on Shirokane (69.43 s). The Mac
[five-method comparison](five_method_comparison.md) verified 560/560
fresh results. Linux job 135674541 verified 560/560, including 224
GeneRax results reused within the same allocation.

## December 14 — Ordinary stops with parallel SPR rechecks

All six eight-core DTLX comparisons of `089867ec` against `7a34f08e`
reached normal stopping with identical scores, labelled trees, fitted
diagnostics and ordered search traces. At 502 tips the observed time
reductions were 6.1% on DNA and 10.9% on protein. At 524 tips they
were 9.1% and 6.4%. At 600 tips elapsed time fell by 50.6% and 54.8%,
while CPU time rose 51.1% and 54.8%. Both 600-tip pairs had much
lighter competing load for the candidate.

The separate 600-tip protein branch trial also finished with RF zero
and a 3.4% reduction in elapsed time. These are new measurements of
the binaries already covered by the [five-method comparison](five_method_comparison.md).
See the [SPR timings](validation/subtree-spr-20261214.md) and
[branch timings](validation/subtree-protein-20261213.md).

## December 14 — Parallel SPR likelihood checks on cached subtrees

Eligible Linux x86-64 builds now split exact SPR sequence checks
across eight site ranges at 500–999 tips. At 600 tips and 120,000
evaluations, mean elapsed time fell by 21.0% on GTR+R4 and 43.5%
on LG+R4. Both orders favored the candidate with more CPU time and
lower mean competing load. At 502 and 524 tips short-run differences
were smaller. All 48 runs in 12 capped comparisons agreed within
each case on score, fitted state, labelled tree and ordered trace.
These were partial searches. The six ordinary stops are covered above.

Shirokane build 135623162 passed 78/78 native CTests in 54.42 s.
The Apple M2 Max Release build passed 111/111 reference-enabled
CTests in 25.70 s. Both installed binaries passed the
[five-method comparison](five_method_comparison.md). The Linux
regression also checks that the worker count changes as requested.
[Probe results, timing pairs and limitations](validation/subtree-spr-20261214.md)

## December 14 — Follow-up on branch verification at ordinary stops

On eight physical cores, `7a34f08e` completed LG+R4 DTLX in 1,118 s
versus 1,208 s at 502 tips and 5,919 s versus 6,182 s at 524 tips.
Both pairs had identical scores, trees, fitted diagnostics and
ordered traces. CPU time increased. The 600-tip ordinary-stop pair
is pending. The earlier `f449cb68` integration took 2.2% longer on
493-tip DNA with heavier competing activity and identical outputs.

[Timings, memory and search limits](validation/subtree-protein-20261213.md)
and [the installed five-method checks](five_method_comparison.md)
cover the same two implementations. This follow-up adds measurements
only and reuses the original verified test reports.

## December 13 — Cached protein branch verification

Eligible Linux x86-64 GCC 13 Release builds now use eight site
workers to verify protein branch changes on 500–999 tips with cached
subtree scales. The actual build reduced mean elapsed time by
19.8% at 502 tips and 9.2% at 524 tips on LG+R4 at 120,000
evaluations, with increased CPU time. Fitted states, scores, trees
and ordered traces were identical. These are partial searches.
Three ordinary-stop comparisons remain pending. The earlier
`f449cb68` integration reached an ordinary stop on 493-tip LG+R4
in 3,284 s versus 4,313 s with lighter competing activity.

Shirokane build 135579321 passed 78/78 native CTests in 73.90 s.
The Apple M2 Max Release build passed 111/111 reference-enabled
CTests in 26.40 s. The 500-tip test checks repeated thread-count
changes against a serial search. Both installed binaries passed
the [five-method comparison](five_method_comparison.md).
[Paired measurements, controls and limits](validation/subtree-protein-20261213.md)

## December 13 — Medium FreeRate site workers on Linux x86-64

The ordered GCC 13 Release path now uses eight workers for eligible
individual GTR+R4 and LG+R4 model trials at 250–499 tips and for
large enough branch checks at 400–499 tips. Model trials shortened
two 253-tip DTLX ordinary stops by 12.7% and 5.6%, with lighter
competing load on the candidate. Branch checks reduced mean elapsed
time by a further 4.3–16.2% in separate fixed-budget comparisons.
CPU time increased. All 22 matched pairs had identical scores,
fitted diagnostics, labelled trees and ordered histories. The
integrated empirical ordinary stops are pending.

Shirokane builds 135447635 and 135488350 each passed 78/78 native
CTests. The second used the integrated likelihood source and
x86-specific worker assertions. The portable test now gates those
assertions on the build configuration. Its Apple M2 Max Release build
passed 111/111 reference-enabled CTests in 25.06 s. The portable Linux
test rebuild was submitted as 135531249. Both installed candidates
passed their respective [five-method checks](five_method_comparison.md).

The previous ARM change also finished both 253-tip ordinary stops,
saving 12.7% and 6.2% with RF 18 to truth in all four runs.
[Measurements, limits and earlier follow-ups](validation/x86-medium-site-workers-20261213.md)

## December 13 — Eight-worker medium FreeRate fits on Linux ARM

The GCC 13 ordered Release build now uses site workers for eligible
individual model trials at 250–499 tips and larger branch checks at
400–499 tips. The extended branch test compares serial and parallel
model parameters and owner reuse, including a 253-tip protein fit.
Shirokane AArch64 build 135447605 passed 78/78 native CTests in 194.26 s.
The Mac Release build passed 111/111 reference-enabled CTests in 25.42 s.
Both installed candidates passed the [five-method audit](five_method_comparison.md).

At 45,000 evaluations on an empirical 400-tip family, mean DTLX wall
time fell 25.3% for DNA and 33.2% for protein. CPU time rose 20.8% and
9.6%. All four paired outputs matched, including fitted parameters,
tree lengths and ordered traces. Ordinary ARM stops remain pending.
A separate 493-tip x86-64 GTR+R4 ordinary stop confirmed a 31.4% wall
reduction for the earlier deferred-branch change.
[Measurements and limits](validation/arm-medium-site-workers-20261213.md)

## December 13 — Shirokane verification of medium-tree optimizations

The deferred branch partials in `04d431c6` reduced observed wall time
at ordinary DTLX stopping on two 253-tip simulations by 11.1% each
on eight Xeon cores. Both had RF 18 to truth before and after. All
14 fixed-budget empirical pairs also took less wall and CPU time.
All 16 pairs matched fitted parameters, likelihoods, branch-labelled
trees and ordered traces. Each condition had only one x86-64 pair.

An AArch64 prototype based on `7cc994df` partitioned scalar model
fits and eligible branch checks across sites. It passed 78 native
tests and reduced mean wall time by 11.3–36.0% over eight fixed-budget
conditions. Mean CPU time rose 3.4–25.7%. All 16 pairs matched on
scientific outputs. The integration candidate based on `1f14109e`
passed 111 Mac reference-enabled tests and the installed binary
matched all 560 standing outcomes. Native Linux integration runs and
ARM ordinary-stop checks are pending.
[Measurements](validation/linux-medium-freerate-20261213.md) · [Five-method comparison](five_method_comparison.md)

## December 12 — Six concurrent FreeRate gradient trials on Apple silicon

Eligible 400–499-tip GTR+R4 and LG+R4 fits with eight requested threads
now evaluate up to six finite-difference points per batch. Private
fixed-tree evaluators reuse partial buffers. Across three empirical
OGs, mean DTLX wall time fell 5.8–13.1% against `7cc994df` and mean
CPU time changed by −2.0% to +0.9%. The highest observed peak RSS fell
in each condition, with variation between repeats. All 12 pairs matched
on likelihoods, fitted parameters, labelled trees and ordered traces.
These Mac runs stopped at the 45,000-evaluation ceiling. Ordinary stops
and Linux performance require separate tests.

The Mac Release build passed 111 reference-enabled tests. All 560
standing outcomes matched the parent.
[Measurements](validation/medium-gradient-workspaces-20261212.md) · [Five-method comparison](five_method_comparison.md)

## December 12 — Eight-way branch verification on Apple silicon

On eligible 400–499-tip FreeRate trees, the existing BEAGLE site workers
now also handle branch verification. The reduction order is unchanged.
Against `04d431c6`, 45,000-evaluation DTLX runs on two empirical OGs
took 3.0–9.4% less wall time on GTR+R4 and 14.2–17.4% less on LG+R4.
Mean process CPU time rose 2.6–7.1%. All eight pairs agreed on scientific
outputs, labelled trees and traces. The Mac Release build passed all
111 reference-enabled tests and 560 standing comparisons. The separate
Linux standing pair for `04d431c6` also matched on all 560 outcomes.
Linux timings and ordinary stopping remain open.
[Measurements](validation/medium-branch-verification-20261212.md) · [Five-method comparison](five_method_comparison.md)

## December 12 — Deferred native partials during branch fitting

Flat-scale BEAGLE searches on 250–499 tips can defer updates to strict
ancestors of a profiled branch. The verifier uses independent partials.
The new path covers four-category FreeRate DNA and protein fits with
incremental branch sharing, no pattern blocking and no explicit memory
budget. The shared native root path remains unchanged.

Against `830cf5c0` on an Apple M2 Max with eight threads, mean wall time
fell 9.4–31.2% on GTR+R4 and 25.1–41.3% on LG+R4 across three input
sizes. All 12 reversed-order pairs matched scores, fitted parameters,
branch-labelled trees and ordered traces. CPU time fell on average for
each condition. Four of six peak memory comparisons rose. These runs
stopped at the 45,000-evaluation ceiling. Ordinary-stop performance
remains under test on Shirokane.

All 111 macOS reference-enabled tests and all 78 native tests on each
of Linux x86_64 and AArch64 passed. All 560 standing results matched.
[DTLX measurements](validation/flat-branch-defer-20261212.md) · [Five-method comparison](five_method_comparison.md)

## December 12 — FreeRate single-model pruning on Apple silicon

Eligible eight-thread GTR+R4 and LG+R4 fits now split ordered BEAGLE
pruning across site ranges for single-model evaluations. The selected
path covers 400–499 tips with at least 256 patterns and two million
tip-pattern-state entries on the verified AppleClang 21 configuration.
The smaller 253-tip DNA prototype had inconsistent elapsed times and
keeps the original implementation.

Wall time fell by 14.6% and 19.4% on 400-tip OG0000068 at the 45,000
evaluation ceiling. On the held-out 493-tip OG0000043, one pair per
model took 9.5% and 13.3% less wall time. Trees, objectives, fitted
parameters and ordered traces matched. CPU use rose in all four
conditions and DNA peak RSS rose. The Mac Release build passed 111
reference-enabled CTests and the installed build verified all 560
standing outcomes. Linux trials remain separate. These measurements
do not establish speedups at convergence or on 10,000 tips.
[Measurements and scope](validation/medium-beagle-site-fits-20261212.md) · [Five-method comparison](five_method_comparison.md)

## aioi 0.1.57-dev delivery

The tested source was `13634798` and pre-push GitHub main was
`486674fe`. Mac Release passed 111 reference-enabled
tests and Shirokane GCC Release passed 83 native tests.
Both installed builds passed the version contract. All 21 original
specification files matched the preserved manifest. The standing
comparison verified 560 outcomes, 1,120 independent RF distances
and 336 fitted-state and ordered-trace pairs.
[Delivery verification](validation/main-delivery-057-20261212.json) · [Five-method comparison](five_method_comparison.md)

## December 12 — AArch64 recipient sums on 24-species trees

The single-operand recipient certificate covers the existing small-tree
exception sums. On Triphyophyllum OG0000042, the 502-tip DTLX replays
used about 5% less elapsed time in GTR+R4 and 2–4% less in LG+R4.
Likelihoods, RF and ordered traces matched at 160,000 evaluations.
The independent binary128 audits reproduced 278,184 certified vectors.
[Matched timing and numerical evidence](validation/arm-paired-recipients-20261211.md#single-operand-projection-on-24-species-trees)

## December 12 — Exact SPR rechecks on Linux x86-64

GNU 13 AVX20 Release builds use site workers for large LG+R4 SPR
rechecks and update changed parent paths across skipped candidates.
The 10,000-tip Kew 4757 comparison fell from 158.84–160.72 to
75.90–77.92 seconds at the same evaluation limit. Likelihoods,
RF, traces and all 31,142 recheck scores matched. Shirokane verified all 560 standing outcomes.
[Matched timing and numerical evidence](validation/unrestricted-spr-site-workers-20261211.md#exact-spr-rechecks-on-linux-x86-64)

## December 12 — Linux AArch64 scale order during SPR rechecks

The scaler reuses ordered ranges from the immutable source tree.
At the same 160,000 evaluations, 10,000-tip Kew 4757 LG+R4 elapsed
time fell from 230.83–237.73 to 159.95–166.40 seconds. Likelihoods,
RF, ordered traces and the raw SPR scores matched. Native Release
passed 78 tests. Mac verified all 560 standing outcomes.
[Matched timing and numerical evidence](validation/unrestricted-spr-site-workers-20261211.md#reuse-immutable-subtree-scale-order-during-spr-rechecks)

## December 12 — Exact SPR rechecks on Linux AArch64

Eight site workers handle eligible LG+R4 BEAGLE SPR rechecks, and
skipped candidates reuse partials outside the changed parent paths.
On the 10,000-tip Kew 4757 replay at 160,000 evaluations, elapsed
time fell from 340.59–354.55 seconds to 196.87–203.12 seconds.
Likelihoods, RF, ordered traces and 31,142 raw binary64 scores
matched. Native Release passed 78 tests. The Shirokane and Mac
standing suites verified all 560 outcomes each.
[Matched timings and numerical audit](validation/unrestricted-spr-site-workers-20261211.md#exact-spr-rechecks-on-linux-aarch64)

## December 12 — Nominal residual checks for certified AArch64 solves

The certified AArch64 tree-transfer solver can validate its rounded
solution with an outward bound around a binary64 residual. The two
positive-eta 10,000-tip DTLX replays took 5–6% less wall time. The fitted
502-tip DNA replay took 757.85 → 715.46 seconds. Matched runs preserved
likelihoods, RF and search traces. Two independent binary128 audits
and the 560-outcome native standing comparison passed.
[Matched timings and numerical audits](validation/medium-tree-transfer-residual-20261211.md#nominal-residual-checks-for-certified-aarch64-solves)

## December 12 — Parallel fitted NNI rechecks on Linux AArch64

Eligible fitted NNI candidates use the existing ordered site workers.
With eight cores, 10,000-tip GTR+R4 and LG+R4 runs that also fitted
branches and model parameters preserved likelihoods, RF and traces.
The changed-row phase ran faster in both 3,000-candidate replays.
The latest native five-method audit verified all 560 outcomes.
[Fitted run measurements](validation/free-rate-core-scaling-20261210.md#parallel-fitted-nni-rechecks-on-linux-aarch64)

## December 12 — Two concurrent GTR trials with four pruning bands

At eight requested workers, the initial GTR+R4 model fit uses two
independent trials in the existing four-band workspace. The fixed-branch
Kew and Simulation B comparisons ran faster and preserved the fitted
models, likelihoods and traces. The separate branch-optimization
controls used the native eight-worker fit in both arms.
[Measured fit and whole-process timings](validation/free-rate-core-scaling-20261210.md#two-concurrent-gtr-trials-with-four-pruning-bands)

## December 12 — Observed LG tip columns in the x86-64 NNI prefilter

An observed tip uses the corresponding transition column in the
large LG+R4 NNI prefilter. On the 10,000-tip Kew and Simulation B
inputs, eight-worker NNI scoring took 3.14–3.18 → 2.76–2.78 and
2.82–3.04 → 2.28–2.30 seconds, respectively. Likelihoods, RF and
ordered traces matched. The native five-method audit verified
all 560 outcomes.
[Measured wall time and bit audit](validation/free-rate-core-scaling-20261210.md#observed-lg-tip-columns-in-the-x86-64-nni-prefilter)

## December 12 — Eight site workers for large NNI scans on Linux

The optimized GCC 13 builds use the ordered parallel NNI prefilter
when eight workers are requested. Two simulated and two empirical
10,000-tip alignments ran faster at the same 59,989 evaluations on
the tested Linux configurations. Likelihoods, branch lengths, RF
and traces matched. The standing suite verified 560 outcomes on
each Shirokane architecture.
[Fixed-work timings and CPU costs](validation/free-rate-core-scaling-20261210.md#eight-site-workers-for-large-nni-scans-on-shirokane)

## December 12 — Ordered BEAGLE scale reuse on Linux AArch64

The same ordered cache now applies to optimized AArch64 builds with
default floating-point controls. The fixed-work 10,000-tip Kew
comparisons ran faster in GTR+R4, LG+R4, GTR+G4 and LG+G4.
Each pair matched likelihoods, branch lengths, RF and search traces.
Native and Mac standing audits verified all 560 outcomes.
[Matched timings and accuracy checks](validation/free-rate-core-scaling-20261210.md#gcc-13-linux-aarch64-replication)

## December 12 — Ordered AVX midpoint scoring for longer LG alignments

In the fitted 10,000-tip Kew LG+R4 replay, midpoint scoring took
46.22 → 40.08 seconds and whole wall time took 276.25 → 274.20 seconds
at the same two million evaluations. Likelihood, branch lengths,
RF and ordered trace matched. Two fixed-state replays also used
less CPU time with the optimized kernel.
[Measurements and accuracy checks](validation/unrestricted-spr-site-workers-20261211.md#ordered-avx-midpoint-scoring-for-longer-lg-alignments)

## December 12 — Shirokane verification of the ARM GTR SPR row cache

The installed 2 GiB cache shortened matched 10,000-tip GTR+R4 runs
on eight Neoverse-N1 cores from 458.18 to 419.99 seconds with DTL
and from 108.76 to 96.89 seconds for sequence-only SPR. Both
pairs matched at 1,500,000 evaluations, with about 1,991 MiB of
additional peak RSS. The native build passed 78 CTests.
[Fixed-work measurements](validation/unrestricted-spr-site-workers-20261211.md#shirokane-aarch64-verification-at-the-installed-2-gib-cap)

## December 12 — GCC x86-64 GTR SPR row-cache trials

The 552-pattern empirical run used less time with cached rows.
The 768-pattern simulation took longer in both orders.
All paired likelihoods, trees and traces matched.
[Matched results and peak memory](validation/unrestricted-spr-site-workers-20261211.md#gcc-x86-64-gtr-row-cache-trials-at-several-pattern-counts)

## December 12 — Ordered Apple LG FreeRate edge derivatives

The LG+R4 branch derivative kernel on Apple silicon evaluates
two categories together and retains the ordered reference
arithmetic. On the two fitted 10,000-tip sequence comparisons,
derivative times were 32.15 → 28.33 and
34.96 → 29.88 seconds. The verified
scores, trees and search traces matched.
[Measurements and accuracy checks](validation/free-rate-core-scaling-20261210.md#ordered-apple-lg-freerate-edge-derivatives)

## December 12 — Fitted LG NNI worker-width trial

Six site workers and four produced identical likelihoods, fitted
parameters, branch lengths and traces on three 10,000-tip LG+R4
alignments. Wall-time effects varied across runs and host activity.
The six-worker option remains experimental.
[Matched comparisons](validation/free-rate-core-scaling-20261210.md#fitted-lg-nni-worker-width-measurements-on-apple-silicon)

## December 12 — Transition columns for observed LG tips on GCC x86-64

The x86 AVX LG+R4 unrestricted SPR site pass uses the matching
transition column for observed states. Both 10,000-tip replays
preserved likelihoods, RF, branch lengths and traces at the
same 1.5 million evaluations, with small wall-time gains.
[Matched replays and raw projection audits](validation/unrestricted-spr-site-workers-20261211.md#transition-columns-for-observed-lg-tips-on-gcc-x86-64)

## December 12 — Parallel native NNI rechecks during fitted FreeRate search

Native NNI scoring reuses the changed parents after skipped candidates.
The Apple site workers shorten matched 10,000-tip GTR+R4 and LG+R4
runs that fit branches and model parameters, while preserving likelihoods,
RF and ordered traces. The Mac build passed 111 CTests and the
standing audit verified 560 results. [Matched timings and checks](validation/free-rate-core-scaling-20261210.md#parallel-native-nni-rechecks-during-fitted-freerate-search)

## December 12 — Eight workers in one BEAGLE instance on GCC x86-64

Both 10,000-tip Kew LG+R4 benchmark inputs ran faster in matched eight-core NNI tests, with identical likelihoods, RF and traces. Runtime reporting counts the eight site workers in the ordinary command. [Native and Mac validation](validation/free-rate-core-scaling-20261210.md#eight-workers-in-one-beagle-instance-on-gcc-x86-64)

## December 12 — Reuse ordered BEAGLE scale ranges across NNI candidates

Across 10,000-tip Kew inputs, fixed-work NNI runs sped up in LG+R4 and GTR+R4, with exact likelihood, topology and trace matches.

The common five-method audit verified 560 rows. [Matched timings and checks](validation/free-rate-core-scaling-20261210.md#reuse-ordered-beagle-scale-ranges-across-nni-candidates)

## December 12 — Reuse ordered BEAGLE scale groups for four-category Gamma

Kew 4691 GTR+G4 and Kew 4757 LG+G4 both ran faster at matched 12,000-evaluation endpoints on Apple silicon and Shirokane, with paired likelihoods, RF and traces preserved.

The common five-method audit verified 560 rows. [Matched timings and checks](validation/free-rate-core-scaling-20261210.md#reuse-ordered-beagle-scale-groups-for-four-category-gamma)

## December 12 — Eight workers in one BEAGLE instance for LG+R4 NNI rechecks

On M2 Max, fixed work on 10,000-tip Kew 4757 LG+R4 took 66.69–67.14 → 26.51–26.95 seconds, with the same likelihood, tree and RF. The comparison also includes Kew 4471, a GTR+R4 control and two DTLX replays.

The common five-method audit verified 560 rows. [Matched timings and checks](validation/free-rate-core-scaling-20261210.md#eight-workers-in-one-beagle-instance-for-lgr4-nni-rechecks)

## December 12 — Reuse the BEAGLE NNI frontier after skipped candidates

The slow path for a gap between exact NNI rechecks uses the
parents changed by the last and current proposals. In the matched
10,000-tip Kew NNI runs, GTR+R4 took 5.85 → 5.19 seconds
and LG+R4 took 68.40 → 65.79 seconds. Likelihoods, RF,
trees and ordered traces matched on Apple and Shirokane.
The common five-method audit verified 560 rows.
[Matched NNI timings and checked rows](validation/free-rate-core-scaling-20261210.md#reuse-the-beagle-nni-frontier-after-skipped-candidates)

## December 12 — Enable ordered BEAGLE scale reuse on GCC x86-64

On Shirokane, the same 10,000-tip, three-round empirical runs had
median wall times of 43.54 → 15.72 seconds with GTR+R4 and
157.78 → 142.46 with LG+R4. The paired models, trees, likelihoods,
RF and traces matched. The native build passed 78 CTests and the
installed binary passed the standing five-method verification.
[Matched Linux measurements](validation/free-rate-core-scaling-20261210.md#gcc-13-x86-64-replication)

## December 12 — Preserve and reuse BEAGLE scale groups on Apple silicon

Eligible large topology scans retain unmodified groups of BEAGLE
log-scale factors in their existing summation order. The paired
10,000-tip empirical three-round runs took 16.97 → 5.99 seconds
for GTR+R4 and 78.32 → 70.69 seconds for LG+R4. The Simulation B
DTLX runs took 4.25 → 3.84 and 8.84 → 8.56
seconds. All likelihoods, trees, RF and traces matched. The
Release/reference build passed 111 CTests and verified 560 standing fits.
[Matched timings and resource use](validation/free-rate-core-scaling-20261210.md#preserve-and-reuse-beagle-scale-groups-on-apple-silicon)

## December 12 — Use eight site workers for large NNI scans on Apple silicon

Eligible cached NNI scores at 4,096 tips and above now use eight
site workers when requested. At the same three-round, 59,989-evaluation
stopping point on 10,000-tip Simulation B, GTR+R4 DTLX took
5.88 → 4.12 seconds and LG+R4 DTLX took 14.75 → 8.49 seconds.
Likelihoods, models, trees, RF and ordered traces matched. The
Release/reference build passed 111 CTests and verified 560 standing fits.
[Matched timings and resource use](validation/free-rate-core-scaling-20261210.md#eight-site-workers-for-large-nni-scans-on-apple-silicon)

## December 12 — Cache original GTR+R4 rows across SPR batches

Eligible unrestricted DNA searches retain up to 2 GiB of immutable
full-edge and midpoint rows. The paired 10,000-tip Kew 4471 run took
36.39 → 33.94 seconds at 1,500,000 evaluations. Simulation B took
35.61 → 35.21 seconds, and its midpoint phase took 12.91 → 11.48.
Likelihoods, trees, RF and traces matched. The Release/reference
build passed 111 CTests and verified 560 standing fits.
[Measurements and memory use](validation/unrestricted-spr-site-workers-20261211.md#cache-original-gtrr4-rows-across-large-spr-batches)

## December 12 — Audit the 502-tip nucleotide positive restart

Both Shirokane GTR+R4 DTLX runs returned the same model, tree and
joint log-likelihood at the six-hour search ceiling. The primary
search reached the same 30,165,923-evaluation stop in about 64
minutes. The remaining 82% of each budget went to a positive-eta
restart, which returned a lower joint score than the primary fit.
[Stage timings and numerical checks](validation/auto-eta-root-envelope-20261211.md#six-hour-gtrr4-replay-on-triphyophyllum-og0000042)

Isolated restarts from the fitted tree with original DTL rates
reached the ordinary optimizer stop in 77.54–96.73 seconds on
Apple M2 Max. The joint log-likelihood improved by 7.27003–7.75586
relative to the primary, and both fits ended at eta zero.
[Matched evaluation caps and ordinary stops](validation/auto-eta-root-envelope-20261211.md#restart-from-the-fitted-502-tip-gtrr4-tree)

The matching 253-tip simulation controls also improved the joint
scores of the saved fits. GTR+R4 warm starts returned RF 16–18
to the generating tree, and LG+R4 warm starts returned RF 20.
Both saved trees had RF 18. Warm restarts on the 502-tip
empirical LG+R4 panel improved the primary by 1.90–3.73 joint
log-likelihood units at the 150-second search ceiling.
[Protein and simulated controls](validation/auto-eta-root-envelope-20261211.md#restart-controls-on-protein-and-simulated-trees)

## December 12 — Share LG+R4 SPR matrix projections on Apple silicon

Eligible large unrestricted LG+R4 placement scores use the ordered
paired-site kernel. On 10,000-tip Simulation B, the installed DTLX
comparison took 57.14 → 52.28 seconds at 1,500,000
evaluations. In the 10,000-tip Kew 4471 sequence ML fit, the midpoint
phase took 26.39 → 22.54 seconds. The fitted models, likelihoods,
trees, RF and ordered traces matched. The Release/reference build
passed 111 CTests and verified 560 standing fits.
[Benchmarks and numerical checks](validation/unrestricted-spr-site-workers-20261211.md#share-lg-attachment-projections-on-apple-silicon)

## December 12 — Screen direct SPR placements with zero reconciliation likelihood

Eligible finite-radius SPR scans charge the original comparisons while
omitting sequence scores for proven zero-joint-likelihood placements.
A matched 10,000-tip Simulation B radius-two round took
122.18 → 86.28 seconds with GTR+R4 and 73.47 → 57.17 seconds
with LG+R4. Both used DTLX at zero loss, transfer and eta. Likelihood,
branches, RF and ordered search traces matched. The Release/reference
build passed 111 CTests and verified 560 standing fits.
Two repeated Shirokane pairs per model found median wall reductions
of 33.3% for GTR+R4 and 19.4% for LG+R4 at the same endpoints. The
native build passed 78 CTests. Positive-loss controls exercised the
ordinary scoring path.
[Measurements and eligibility](validation/exact-large-spr-20261208.md#finite-radius-spr-with-exact-zero-reconciliation)

## December 12 — Assemble GTR+R4 edge profiles on Apple silicon

Eligible large DNA branch profiles reuse the four-state ordered
assembly kernel. The installed 10,000-tip comparisons took
67.35 → 65.04 seconds on Kew 4471 sequence-only ML and
41.51 → 40.39 seconds on Simulation B DTLX. The initialization
budgets, likelihoods, models, trees, RF and traces matched.
The Release/reference build passed 111 CTests and verified
560 standing fits.
[Measurements and numerical checks](validation/apple-branch-site-slices-20261212.md#gtrr4-edge-profile-assembly)

## December 12 — Reuse LG+R4 outside projections on Apple silicon

Eligible branch profiles reuse internal sibling products at
repeated patterns. In a paired 10,000-tip Kew 4471 run at 810,000
initialization evaluations, the installed build took
153.74 → 150.21 seconds. The shorter Kew 4757 paired control
at 550,000 evaluations took 40.62 → 38.74 seconds. Likelihood,
model, tree, RF and trace matched. The build passed 111 CTests
and verified 560 standing fits.
[Measurements and numerical checks](validation/apple-branch-site-slices-20261212.md#lgr4-outside-messages-on-apple-silicon)

## December 12 — Fit two initial LG+R4 trials on Apple silicon

Two independent four-category workspaces evaluate the initial
perturbations for eligible LG+R4 fits. At matching 10,000-tip
initialization work, installed elapsed time was 85.85 → 75.03
seconds on Simulation B DTLX and 142.96 → 134.03 seconds on Kew
4471 sequence-only ML. Models, likelihoods, trees, RF, diagnostics
and traces matched. The Release/reference build passed 111 CTests
and verified 560 standing fits.
[Model-fit measurements and scope](validation/large-freerate-trial-pairs-20261211.md#two-initial-lgr4-trials-on-apple-silicon)

## December 12 — Reuse native site-pattern tables on Apple silicon

Large native sequence likelihood workspaces reuse the bounded
child-pair table and retain first-occurrence site representatives.
The installed 10,000-tip comparisons with 59,976 topology candidates
per arm took 97.23 → 81.92 seconds on Simulation B GTR+R4 DTLX
and 180.00 → 172.44 seconds on Kew 4691 LG+R4 ML branch and
topology optimization. Likelihoods, trees, RF and traces were exact.
The Release/reference build passed 111 CTests and verified 560
standing fits.
[Measurements and exact-score checks](validation/exact-large-spr-20261208.md#reusing-site-pattern-pairs-on-apple-silicon)

## December 12 — Extend Apple LG+R4 branch workers to deeper paths

Eligible LG+R4 branch updates cover up to 96 changed rows, subject
to the existing observation workspace limit. The installed
10,000-tip Kew 4471 run took 302.22 → 162.60 seconds at 810,000
initialization evaluations. The 195-column Kew 4757 control took
113.57 → 39.44 seconds at 550,000 evaluations. Likelihoods,
models, trees, RF and traces matched by pair. The build passed 111
CTests and verified 560 standing fits.
[Measurements and numerical checks](validation/apple-branch-site-slices-20261212.md#deeper-lgr4-branch-frontiers)

## December 12 — Parallelize deep GTR+R4 branch updates on Apple silicon

Eligible native DNA branch scoring splits changed postorder rows
across sites while bounding scratch and pinned observations. At the
same initialization work on 10,000 tips, Simulation B DTLX took
51.62 → 41.70 seconds and Kew 4471 sequence-only ML took
124.38 → 67.60 seconds. Fitted likelihoods, models, diagnostics,
trees, RF and ordered traces matched. The Release/reference build
passed 111 CTests and 560 standing fits.
[Measurements and numerical checks](validation/apple-branch-site-slices-20261212.md#gtrr4-branch-updates)

## December 12 — Parallelize large LG+R4 branch updates on Apple silicon

With eight requested threads, eligible branch updates use contiguous
site intervals and the existing ordered protein kernel. The installed
10,000-tip pairs took 138.34 → 97.31 seconds on Simulation B DTLX
at 619,999 evaluations and 341.45 → 295.16 seconds on Kew 4471 ML
at 810,000 evaluations. The initialization endpoints matched likelihoods,
models, trees, RF and ordered traces. The Release/reference build passed
111 CTests and verified 560 standing fits.
[Branch-update measurements and scope](validation/apple-branch-site-slices-20261212.md)

## December 12 — Fit two initial GTR+R4 trials on Apple silicon

Eight eligible workers share the initial finite-difference gradient
between two independent four-category workspaces. On 10,000-tip
Simulation B, the installed build took 56.24 → 51.19 seconds at
650,000 evaluations. Kew locus 4471 took 131.95 → 123.12 seconds
at 810,000 evaluations. Both pairs matched fitted models, likelihoods,
trees, RF and traces. The Release/reference build passed 111 CTests
and verified 560 standing fits.
[Model-fit measurements and scope](validation/large-freerate-trial-pairs-20261211.md#two-initial-gtrr4-trials-on-apple-silicon)

## December 12 — Score possible placements in the no-loss joint SPR pass

An eligible unrestricted joint SPR pass omits sequence work for
proved zero reconciliation scores. Possible placements retain the
original midpoint calculation and all visited proposals still consume
search evaluations. On 10,000-copy Simulation B, a Shirokane LG+R4
fixed-work pair took 76.57 → 40.47 seconds at 1.2 million evaluations.
The GTR+R4 ML pairs took 259.58 → 230.19 seconds on Shirokane and
59.89 → 53.03 seconds on macOS at 1.8 million evaluations. These
pairs matched fitted trees, likelihoods, diagnostics and traces.
GNU AArch64 passed 78 CTests. macOS passed 111 CTests and verified
560 standing fits.
[Exact-score audit and clock comparisons](validation/zero-transfer-spr-20261207.md#score-possible-placements-when-the-spr-pass-uses-only-the-joint-objective)

## December 12 — Retain mapped tip states in the no-loss SPR screen

Consecutive SPR placements reuse the cursor's mapped tip states.
On macOS, 10,000-copy DTLX comparisons at 1.2 million evaluations
matched fitted models, likelihoods, trees, RF and traces for both
GTR+R4 and LG+R4. Reconciliation evaluation fell from 1.048 to
0.808 seconds and from 1.067 to 0.823 seconds, respectively. Whole
elapsed time varied by less than 0.2 seconds. The Release/reference
build passed 111 CTests and verified 560 standing fits.
[Exact-score audit and CLI pairs](validation/zero-transfer-spr-20261207.md#retain-mapped-tip-states-between-placements)

## December 12 — Share AArch64 LG attachment coefficients across two sites

The large unrestricted LG+R4 SPR kernel shares matrix loads across
independent sites and retains the original summation order. On eight
pinned Shirokane cores, 10,000-tip Simulation B and empirical Kew
checkpoints matched likelihoods, fitted trees, RF and traces at
1.5 million evaluations. Wall time fell from 304.52 to 295.63 seconds
and from 436.92 to 430.45 seconds. Peak RSS changed by less than 0.1
MiB. The GNU AArch64 candidate passed all 78 CTests. The byte-identical
macOS rebuild passed 111 CTests and verified 560 exact standing fits.
[Matched runs and arithmetic audit](validation/unrestricted-spr-site-workers-20261211.md#share-aarch64-lg-attachment-matrices-across-two-sites)

## December 12 — Screen zero-likelihood SPR placements at zero loss

Large SPR searches with complete detection and zero transfer, loss and
eta use exact species compatibility to identify zero reconciliation
likelihoods. On Shirokane, 10,000-copy Simulation B replays at 1.2
million evaluations took 138.59 → 55.84 seconds for GTR+R4 and
120.93 → 80.25 seconds for LG+R4. Likelihoods, tree, RF and trace
matched, with peak RSS within 1 MiB. GNU AArch64 passed 78 CTests.
macOS passed 111 CTests and verified all 560 standing fits.
[Matched runs and structural-zero audit](validation/zero-transfer-spr-20261207.md#exact-zero-likelihood-spr-placements-with-complete-detection-and-no-loss)

## December 11 — Batch fixed-model unrestricted SPR with either progress setting

Large fixed-model FreeRate searches with fixed branches now admit
unrestricted SPR sequence batching independently of progress logging.
At 53,000 evaluations on 10,000-tip Simulation B, macOS wall time was
101.99 → 6.01 seconds for GTR+R4 and 59.63 → 16.08 for LG+R4. The
likelihoods, trees and traces matched. LG+R4 peak RSS rose by 733.34 MiB.
The pinned AArch64 pairs reproduced the results in 421.75 → 26.29
and 225.77 → 49.31 seconds, respectively. AArch64 passed 78 CTests.
macOS passed 111 CTests and verified 560 standing fits.
[Fixed-model timings and regression](validation/unrestricted-spr-site-workers-20261211.md#fixed-model-unrestricted-spr-with-optional-progress-logging)

## December 11 — Share exact branch lengths in private AArch64 LG fits

Eligible private LG+R4 model-fit workspaces reuse one transition matrix
per exact branch length. The 10,000-tip Kew locus 4471 comparison at
350 evaluations took 332.51 → 311.74 seconds on 16 pinned cores,
with peak RSS 22580.88 → 21221.38 MiB. The eight-core run used
11357.75 → 10679.56 MiB. The fitted models, likelihoods, trees,
RF and ordered traces matched. The near-unique Simulation B control
retained its previous matrix layout. Native AArch64 passed 78 CTests.
macOS passed 111 and verified all 560 standing fits.
[Fixed-tree measurements](validation/arm-protein-model-fit-bands-20261211.md#share-exact-branch-lengths-in-private-aarch64-site-bands)

## December 11 — Two AArch64 workers per nonzero transfer diagnostic

Eligible positive-eta DTLX fits at zero transfer now use two workers
for each nonzero transfer point in the post-search rate diagnostics.
On 10,000-copy Shirokane pairs at 120 evaluations, diagnostic wall was
15.74 → 8.22 seconds for GTR+R4 and 15.58 → 8.26 for LG+R4.
Whole time was 43.01 → 35.75 and 130.63 → 124.87 seconds. All 19
diagnostics, fitted models, likelihoods, trees, RF and traces matched.
Peak RSS rose by 64.94 and 150.06 MiB. GNU AArch64 passed 78 CTests
and verified all 560 standing fits. macOS passed 111 CTests and
verified its 560 standing fits.
[Native measurements and scope](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#two-workers-for-each-nonzero-transfer-diagnostic)

## December 11 — Eight AArch64 GTR+R4 fit trials with recycled slots

Eligible GTR+R4 initial fits reuse partial slots in private
CPU-4State-Double replicas and can execute eight stencil evaluations
concurrently. In 10,000-tip fixed-branch comparisons at 350
evaluations, Simulation B took 142.55 → 112.90 seconds and Kew
locus 4471 took 94.49 → 70.62 seconds. The fitted results and RF
matched. Peak RSS rose from 7968.44 to 9422.12 MiB and from
14576.31 to 16877.19 MiB. AArch64 passed 78 CTests. macOS passed
111 CTests and verified 560 standing fits.
[AArch64 model-fit comparisons](validation/large-freerate-trial-pairs-20261211.md#eight-gtrr4-trials-with-recycled-aarch64-partial-rows)

## December 11 — Reuse fixed-tree joins of identical species observations

Eligible large constant undated X1 fixed-tree evaluations can reuse
the raw join of two copies of a mapped species observation. The
10,000-copy GTR+R4 and LG+R4 diagnostic phases took 31.19 → 26.14
and 31.52 → 28.53 seconds, respectively, with exact fitted states,
19 rate slices, likelihoods, RF and traces at 120 evaluations.
AArch64 passed 78 CTests. macOS passed 111 CTests and verified
560 standing fits.
[Verified diagnostics and resource use](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#reuse-joins-of-two-observations-from-the-same-species)

## December 11 — Sixteen AArch64 GTR+R4 reconciliation workers for NNI

The eligible 10,000-copy GTR+R4 DTLX pair on 16 cores took
167.92 → 134.21 seconds at 19,997 evaluations, with matching
likelihoods, tree, RF 126 and trace. Peak RSS was 3492.31 →
4553.75 MiB. The fixed-model comparison ended after one round.
The pair including branch and model fitting reproduced the full
1,599,999-evaluation endpoint in 594.53 → 561.42 seconds.
GNU AArch64 passed 78 CTests. macOS passed 111 CTests and
verified all 560 exact standing execution keys and inventories.
[Installed and prototype NNI timings](validation/dtlx-cross-parent-means-20261205.md#sixteen-positive-eta-nni-workers-for-large-aarch64-dna-fits)

## December 11 — Eight concurrent LG+R4 fit trials on AArch64

Eligible initial fits with recycled site bands and at least 16
requested cores use up to eight independent gradient trials. At
350 evaluations with fixed branches, the installed 10,000-copy
Simulation B and Kew locus 4471 runs took 231.24 → 153.59 and
455.76 → 343.17 seconds. Likelihoods, fitted coefficients, trees,
RF and traces matched. Peak RSS rose from 3803.19 to 10903.81 MiB
and from 6186.38 to 22581.00 MiB. AArch64 passed 78 CTests and macOS
passed 111 CTests. Each platform verified all 560 standing runs.
[Exact output and resource comparisons](validation/arm-protein-model-fit-bands-20261211.md#eight-concurrent-trials-on-16-aarch64-cores)

## December 11 — Reduce exact sparse residual products on AArch64

The independent dense verifier reuses the original matrix's nonzero
column order for eligible sparse residuals. At 120 evaluations on
the 10,000-copy X1 fixtures, verification took 4.62 → 3.61 seconds
for GTR+R4 and 7.54 → 6.40 for LG+R4, with matching likelihoods,
trees, RF and traces. GNU AArch64 passed 78 CTests and the arithmetic
audit. macOS passed 111 CTests and verified all 560 standing fits.
[Verified residual timings](validation/zero-transfer-dense-verification-20261211.md#exact-sparse-residual-products-on-aarch64)

## December 11 — Reuse AArch64 LG+R4 fit partial buffers

Private synchronous LG+R4 site bands can recycle retired internal
partial rows during fixed-tree fitting. The installed 10,000-copy
Simulation B comparison at 350 evaluations used 11885.94 → 5514.12 MiB
peak RSS and took 376.82 → 360.21 seconds. Its likelihood, fitted model,
tree, RF and trace matched. The 768-pattern X1 A comparison also matched
and used 10996.00 → 5477.06 MiB, with wall 332.56 → 314.59 seconds.
The installed Kew fit used 22838.25 → 11357.88 MiB and took
411.35 → 403.73 seconds with identical fitted outputs.
The AArch64 build passed 78 CTests and macOS passed 111 CTests.
Both platforms verified 560 standing fits.
[Memory and whole-run measurements](validation/arm-protein-model-fit-bands-20261211.md#reuse-retired-partial-slots-in-private-aarch64-site-bands)

## December 11 — Omit zero-transfer work from independent verification

The dense verifier skips unused zero-transfer recipient projections and
eligible AArch64 factorization updates whose products are positive zero.
At 120 evaluations on 10,000-copy X1 simulations, GTR+R4 verification
fell from 23.26 to 4.59 seconds and LG+R4 from 26.65 to 7.55 seconds.
Likelihoods, tree, RF and trace matched, with peak RSS within 1 MiB.
GNU AArch64 passed 78 CTests. Linux AArch64 and macOS each verified
560 standing runs. macOS passed 111 CTests.
[Matched verification runs and conditions](validation/zero-transfer-dense-verification-20261211.md)

## December 11 — Ordered AArch64 branch likelihood and derivative trials

The Linux AArch64 edge scorer can process two four-category
FreeRate sites at once in the original summation order.
At 120,000 evaluations on 10,000-tip Kew, the two opposite-order
repeats per model averaged 30.74 → 27.25 seconds for GTR+R4
and 55.01 → 52.88 for LG+R4. Both retained the fitted model,
tree, likelihood and trace. The trial phases became shorter
across the controls and whole elapsed varied with run order.
Peak RSS stayed within 1 MiB. AArch64 passed 78 CTests and
macOS passed 111 CTests. Each platform verified 560 standing fits.
[Kew and Simulation B branch controls](validation/arm-dna-branch-slices-20261211.md#ordered-likelihood-and-derivative-trials-on-aarch64)

## December 11 — Retain more clades within AArch64 NNI workers

Large positive-η NNI workers retain additional clade rows within
128 MiB per worker. On Shirokane, 10,000-tip fixed-model GTR+R4
and LG+R4 runs took 298.73 → 286.72 and 209.10 → 195.66 seconds
at the same 19,997 evaluations, with identical likelihoods,
trees, RF and ordered traces. Peak RSS rose by about 340 MiB
in both cases. AArch64 passed 78 CTests and macOS passed 111
CTests and verified 560 standing fits.
[Same-work controls and memory costs](validation/dtlx-cross-parent-means-20261205.md#retaining-more-clades-within-aarch64-nni-workers)

## December 11 — Allow ordered positive DTLX NNI after model fitting

The large positive-η NNI scorer also runs after branch and
model fitting when root eta profiling is inactive. The Mac
10,000-tip replays matched likelihoods, fitted models, trees
with branch lengths, RF and ordered traces. GTR+R4 took
327.03 → 254.01 seconds at 1,649,999 evaluations and LG+R4
took 749.09 → 675.58 seconds at 1,573,005 evaluations.
Both candidates used eight reconciliation workers and more peak RSS.
The installed native LG+R4 pair reproduced its fitted result at
1,570,960 evaluations in 2226.95 → 1803.18 seconds, with peak
RSS 6009.81 → 6294.44 MiB. Both arms reached their round ceiling.
The installed AArch64 build passed 78 CTests and macOS
passed 111 CTests and verified all 560 standing fits.
[Native and Mac fitted-search controls](validation/dtlx-cross-parent-means-20261205.md#positive-nni-scoring-with-fitted-branches-and-models)

## December 11 — Certify AArch64 recipient means on smaller species trees

Paired and single-operand certificates now cover species trees
of 63–8,191 nodes using the existing exact fallback. At
250,000 evaluations on Shirokane, 253-tip GTR+R4/DTLX was
13.9–15.5% faster in two opposite-order pairs. LG+R4/DTLX
was 6.3–10.2% faster in opposite orders. Both models kept
their fitted likelihoods, branch-labelled trees, RF and
ordered traces. A separate 253-tip GTR+R4/DTLX pair reached
its ordinary stop at 4,003,831 evaluations in 1104.23 →
864.73 seconds, with identical likelihood, RF 18 and trace.
Peak RSS changed from 459.88 to 457.62 MiB. The LG+R4/DTLX
ordinary-stop pair preserved the same outputs at 4,163,725
evaluations and reduced wall from 2066.45 to 1806.81 seconds.
Peak RSS was 616.81 → 616.75 MiB. The AArch64
build passed 78 native CTests and the small-tree binary128
shadow audit. The Mac build passed 111 CTests. Each
executable verified all 560 standing fits.
[Matched timings and numerical audit](validation/arm-paired-recipients-20261211.md#species-trees-with-32-or-more-tips)

## December 11 — Fill eligible eight-core LG model fits

The AArch64 two-band fitter can use four concurrent gradient
trials on eight cores within the measured workspace range.
The capped 10,000-tip fits took 247.33 → 191.39 seconds on
Simulation B and 458.60 → 384.24 seconds on Kew, preserving
the fitted output. Kew peak RSS increased from 11.22 to
22.30 GiB. The 768-pattern control kept the existing width.
The native build passed 78 CTests and verified 560 standing
results. The integrated Mac build passed 111 CTests and
verified all 560 exact standing execution keys.
[Initial fit comparison and memory costs](validation/arm-protein-model-fit-bands-20261211.md#four-trials-on-eligible-eight-core-fits)

## December 11 — Certify single AArch64 recipient projections

Large transfer models can certify a projection when its paired
operand is already cached. The native 10,000-tip GTR+R4 replay
certified 43,962 projections, took 106.08 → 96.76 seconds at
1,200 evaluations and added 0.50 MiB of peak RSS. In the
installed LG+R4 replay, elapsed fell from 122.52 to 108.50
seconds. Both replays preserved likelihoods, branches, topology,
RF and search traces. GNU AArch64 passed 78 CTests. macOS
passed 111 CTests. Native and Mac builds each verified all
560 standing results.
[Paired timings and binary128 audit](validation/dtlx-cross-parent-means-20261205.md#certified-single-operand-recipient-projections)

## December 11 — Ordered positive DTLX NNI scoring

Eligible large fixed-model, fixed-branch searches can score
reconciliation placements across up to eight independent owners
while keeping candidate selection and contender checks in the
existing order. A measured serial prefix determines whether
workers can finish useful work under an explicit wall ceiling.
The matched 10,000-tip replays preserve trees, likelihoods,
RF and traces. On the Mac at 59,989 evaluations, whole wall
fell from 278.83 to 80.74 seconds for GTR+R4 and from 305.97
to 105.96 seconds for LG+R4. Peak RSS and process CPU increased.
GNU AArch64 passed 78 CTests and the Mac passed 111 CTests
and verified all 560 standing fits.
[Fixed-work runs and wall-limit controls](validation/dtlx-cross-parent-means-20261205.md#ordered-cli-replays-and-wall-limits)

## December 11 — Share LG transition construction across site bands

On the eligible AArch64 LG+R4 fit, up to 512 distinct site patterns
can share matrix construction between two BEAGLE bands. At 350
evaluations the installed Simulation B build took 278.49 → 236.25
seconds and preserved the fitted state, likelihoods, trace and
RF 120. The installed Kew pair took 920.04 → 824.33 seconds
with exact fitted results and paired RF zero. Peak RSS rose by
approximately 3 MiB in both comparisons. The 768-pattern control
kept its original calculation. GNU AArch64 passed 78 CTests and
the Mac build passed 111. Both independently verified all 560
standing results.
[Paired fit results and scope](validation/arm-protein-model-fit-bands-20261211.md#shared-transition-construction-in-aarch64-lg-bands)

## December 11 — Reuse mapped-leaf rows in large positive DTLX

Eligible searches reuse the numeric leaf observation for the same
mapped species and rate generation while keeping the original
leaf tokens and cache order. Eight-core 10,000-tip fixed-work
replays matched trees, likelihoods, traces and RF in GTR+R4 and
LG+R4. Whole wall was 200.09 → 194.69 and 123.97 → 119.99 seconds,
with approximately 20 MiB more peak RSS. AArch64 passed 78 CTests.
macOS passed 111 CTests and verified the 560 standing scientific
results, with the additional cache header reflected in reported
memory accounting.
[Matched scoring and heap costs](validation/dtlx-leaf-observations-20261211.md)

## December 11 — Certified AArch64 solves on smaller species trees

The binary64-pair replay now admits species trees with at least
31 nodes, with its existing rounding and residual checks. In
matched 1,200-evaluation LG+R4 runs for the 502- and 431-tip
Triphyophyllum families, whole elapsed fell by 6.1% and 12.5%.
All fitted results, rooted trees, diagnostics and traces matched.
On 253-tip simulations, both GTR+R4 arms stopped at 4,003,831
evaluations and both LG+R4 arms at 4,163,725. Likelihoods,
traces and RF 18 matched in each pair. Whole elapsed on eight
AArch64 cores was 5383.29 → 1992.54 seconds for GTR+R4 and
3654.62 → 2051.82 seconds for LG+R4.
The certified replay passed a bitwise binary128 audit on the
2,048-tip simulation and the native boundary tests. GNU AArch64
passed 78 CTests and macOS passed 111 CTests and verified all
560 standing execution keys.
[Matched timings and numerical controls](validation/arm-certified-transfer-replay-20261211.md#certified-replay-on-smaller-species-trees)

## December 11 — Ordered root profiles on smaller species trees

Eligible constant-undated DTLX searches with 31–62 species-tree
nodes can use four independent positive-transfer root profiles.
The 502-tip Triphyophyllum LG+R4 comparison reached the usual
stop with unchanged likelihoods, paired RF zero and the same
10,829,318 evaluations. Root scoring took 171.45 → 63.33 seconds
and whole elapsed fell from 1552.10 to 1453.88 seconds. Peak RSS
was 799.93 → 800.36 MiB. Native AArch64 passed 78 CTests and the
integrated macOS build passed 111 CTests and verified all 560
standing scientific rows.
[Ordinary-stop data and cohort coverage](validation/auto-eta-root-envelope-20261211.md#ordered-root-profile-workers-for-smaller-species-trees)

## December 11 — Overlap the positive DTLX eta slice

Eligible large automatic-eta DTLX reports can score the eta slice while
the other workers score changed DTL rates. In 120-evaluation native
checks, all 24 diagnostics matched at eta 0.05, and the diagnostic stage
took 117.53 → 80.41 seconds on GTR+R4 and 118.16 → 79.60 on LG+R4. Final
trees, scores, traces and RF matched. Native testing passed 78 CTests
and reproduced all 560 scientific rows of the standing comparison.
[Positive and boundary checks](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md#overlap-the-positive-fitted-eta-slice)

## December 11 — Concurrent AArch64 LG+R4 fit trials on eight cores

The eligible two-band initial fit now admits two independent trials on
eight requested cores. Fixed-work Shirokane wall time fell from 1331.92
to 800.96 seconds on Simulation B and from 1243.59 to 881.36 on Kew.
Models, trees, RF and traces matched. Kew peak RSS rose from 6.0 to
11.2 GiB. The integrated macOS build passed 111 CTests and the 560-fit
standing comparison.
[Paired timings and memory](validation/arm-protein-model-fit-bands-20261211.md#concurrent-initial-fit-trials-on-eight-cores)

## December 11 — Reuse recipient means in independent root joins

Large batches of independent joins can reuse the reference recipient mean
of an immutable operand. The new numeric arrays are limited to 16 MiB.
On fixed-work Shirokane comparisons, parallel root diagnostics fell from
218.31 to 144.67 seconds on X1 B GTR+R4 and from 196.87 to 153.66 on X1 A
LG+R4. All root weights, result trees, likelihoods, RF and traces matched.
The integrated macOS build passed all 111 CTests and reproduced 560
verified standing runs. Shirokane AArch64 job 135269580 also verified
all 560 rows.
[Paired root joins](validation/parallel-root-diagnostics-20261211.md#reuse-recipient-means-inside-the-independent-join-batch)

## December 11 — Parallel independent root diagnostics

The conditional root likelihood table now uses the established final
verification worker limit. At the same evaluation counts, eight-core
Shirokane root diagnostics fell from 430.54 to 199.39 seconds on X1 B
GTR+R4 and from 417.68 to 218.10 seconds on X1 A LG+R4. All root
reports, final likelihoods, RF and fitted parameters matched. The peak
RSS change was less than 0.1 MiB. macOS passed 111 reference tests
and reproduced the 560 standing scientific records. Shirokane AArch64
job 135269500 independently verified the same standing panel.
[Root diagnostics measurements](validation/parallel-root-diagnostics-20261211.md)

## December 11 — Direct observed-tip projections in AArch64 LG SPR

Eligible unrestricted LG projections use the transition columns of single
observed tip states. Two 300,000-placement replays matched every binary64
score and audited projection. Mean elapsed time fell from 51.67 to 41.74
seconds on Simulation B and from 48.66 to 41.80 seconds on Kew. CPU time
fell in both pairs and peak memory changed by less than 0.1 MiB. At the
same 1,000,000-evaluation Kew CLI endpoint, midpoint scoring was
115.04 → 103.26 seconds and total elapsed was 1033.74 → 1028.97 seconds.
macOS passed 111 reference tests. The installed AArch64 build passed
78 CTests. Both platforms verified all 560 standing execution keys.
[Paired scoring and arithmetic audit](validation/arm-protein-spr-projection-20261211.md#direct-projections-of-observed-tips)

## December 11 — Batched FreeRate topology scoring with fixed branches

The existing large-tree batch scorer also supports four FreeRate categories
when the substitution parameters and branch lengths are fixed. The same
40,000 evaluations returned identical trees, scores, RF and ordered traces
on the two 10,000-tip Simulation B inputs. Shirokane wall time fell from
554.74 to 45.78 seconds for GTR+R4 and from 1498.09 to 292.82 seconds for
LG+R4 under competing load. Peak RSS rose by 426 and 976 MiB, respectively.
The 4,096-tip, fixed-branch NNI comparison reached the same ordinary stop
and identical fitted state after 2,325,393 evaluations in both arms.
Whole wall was 13456.16 → 1560.17 seconds on the same eight cores
in different run windows, with peak RSS 330.00 → 396.88 MiB.
A repeat with the installed scorer on eight other cores of the same node
returned the same result in 1941.22 seconds at 397.81 MiB peak RSS.
The installed executable passed 78 native tests and 560 standing rows,
and the macOS build passed 111 reference tests and 560 standing rows.
[Fixed-work comparisons and scope](validation/fixed-freerate-topology-batches-20261211.md)

## December 11 — Concurrent AArch64 LG+R4 fit trials on 16 cores

Eligible banded initial fits use two separate gradient trials. With 16
pinned Shirokane cores, 350 evaluations took 444.84 → 276.20 seconds on
Simulation B and 693.16 → 493.14 on Kew. Likelihoods, parameters, tree,
trace and RF matched. Peak RSS rose by 2.07 GiB and 5.19 GiB respectively.
The integrated macOS Release/reference build passed all 111 CTests and
reproduced the 560 verified standing scientific records.
[Paired results and memory costs](validation/arm-protein-model-fit-bands-20261211.md#concurrent-initial-fit-trials-on-16-cores)

## December 11 — Parallel positive-eta DTLX rate diagnostics

Eligible 10,000-copy DTLX final diagnostics use up to four workers for the
changed DTL rates. At the same evaluation ceiling on eight Shirokane cores,
the diagnostic stage took 398.17 → 103.66 seconds on X1 B GTR+R4 and
134.08 → 39.03 seconds on X1 A LG+R4. All diagnostics, likelihoods, fitted
parameters, output trees, RF and traces matched. GNU peak RSS changed by less
than 0.1 MiB in both pairs. The integrated macOS build passed 111 CTests,
two focused sanitizer tests, and the verified 560-fit standing comparison.
[Measurements and scope](validation/positive-dtlx-parallel-rate-diagnostics-20261211.md)

## December 11 — Two BEAGLE site bands for AArch64 LG+R4 fits

The eligible fixed-tree fit uses two contiguous site bands and sums
the returned site log-likelihoods in their original order. At 350
evaluations, the installed build took 1173.14 → 701.27 seconds on
Kew and 757.25 → 446.89 seconds on Simulation B. Fitted parameters,
likelihoods, trees and traces matched. Simulation B kept RF 120.
Process CPU time increased, and Kew peak RSS increased by 6.94 MiB.
The native build passed 78 CTests and the registered regression
reproduced all 560 scientific rows.
[Measurements and scope](validation/arm-protein-model-fit-bands-20261211.md)

## December 11 — AArch64 protein SPR projections

Eligible GNU 13 Release builds project full and half LG attachment
edges together in unrestricted SPR. On eight pinned cores, the
installed sequence scorer visited the same 400,000 placements in
60.18 → 41.50 seconds on Simulation B and 95.89 → 61.29 seconds
on Kew with parallel site preparation. Process CPU time and peak
RSS were measured in the same runs. Each score and every audited
projection reproduced the original arithmetic bit for bit. The
installed build passed 78 native CTests and reproduced all 560
scientific rows in the native standing comparison.
[Measurements and numerical audit](validation/arm-protein-spr-projection-20261211.md)

## December 11 — Short SPR site blocks use several preparation workers

Large unrestricted SPR passes now select the preparation width from the
number of sites in each block. With LG+R4 on eight Shirokane cores,
isolated scoring of the same 600,000 placements took 74.27 → 59.88
seconds on Simulation B and 137.76 → 111.16 seconds on Kew. Every
score matched, and peak RSS changed by less than 1 MiB. The installed
build passed 78 native CTests and the 560-run standing comparison.
[Measurements and scope](validation/unrestricted-spr-site-workers-20261211.md#site-preparation-for-short-blocks)

## December 11 — Sixteen workers for AArch64 protein branch updates

The eligible LG+R4 sequence branch path can use 16 workers when the
alignment has enough site patterns. On 16 pinned Shirokane cores,
the same 120,000-evaluation endpoint on Kew was reached in
49.71 → 40.66 seconds, with a peak RSS increase of 0.50 MiB. The
X1 A DTLX pair reached the same 239,999 evaluations and RF 122 with
mean wall time of 306.95 → 287.74 seconds. Both preserve the fitted
state, likelihoods, tree and trace. Total process CPU time increased.
The installed AArch64 build passed all 78 native CTests and reproduced
all 560 scientific rows of the standing comparison.
[Measurements and scope](validation/arm-protein-branch-slices-20261211.md#sixteen-worker-branch-updates)

## December 11 — Site preparation and cut scoring in unrestricted SPR

With the default memory policy, unrestricted SPR on trees with at
least 4,096 tips can use wider cut scoring teams and prepare independent
site ranges concurrently. On Mac, two million GTR+R4 evaluations
on 10,000-copy Simulation B preserved the tree, fit, trace and RF 118
while mean wall time fell from 118.51 to 111.56 seconds. The SPR
scoring phase fell from 22.58 to 16.54 seconds. Shirokane isolated
GTR+R4 and LG+R4 tests matched all 200,000 scores in each comparison.
Mac passed 111 reference CTests and all 560 standing rows, and the
installed GNU build passed 78 native CTests.
[Benchmarks and scope](validation/unrestricted-spr-site-workers-20261211.md)

## December 11 — Parallel GTR+R4 branch updates on AArch64

On eight Shirokane cores, the installed GCC 13 AArch64 build
reached the initial 120,000-evaluation ceiling in 48.97 → 27.55
seconds on the empirical 10,000-tip Kew DNA alignment and in
41.06 → 35.17 seconds on the 10,000-copy Simulation B alignment.
Both pairs preserved likelihoods, fitted state, tree and trace.
Simulation B kept unrooted RF 120 and used about 1418 MiB peak
RSS. The longer X1 B prototype reached the same 240,000-evaluation
endpoint and RF 128 in 277.92 → 252.27 seconds. The installed
build passed 78 native CTests and matched all 560 standing rows.
Mac passed 111 reference CTests.
[Measurements and scope](validation/arm-dna-branch-slices-20261211.md)

## December 11 — Ordered dense verification on AArch64

Eligible GCC 13 Linux AArch64 builds use vector registers for the
existing eight-right-hand-side forward and backward substitutions.
The installed GTR+R4 DTLX run reached its 1,200-evaluation ceiling
in 117.40 → 113.91 seconds and used 167.23 → 146.89 process CPU
seconds. The X1 GTR+R4 and LG+R4 fitted replays preserved joint
likelihood, tree, fitted state and RF at the same evaluation ceilings.
Mac passed 111 reference CTests and a focused sanitizer check,
and verified all 560 standing records using an identical
executable. The AArch64 build passed 78 native CTests and an
extra dual-replay LU check, and reproduced all 560 rows of the
native standing benchmark.
[Measurements and numerical checks](validation/arm-dense-reference-lu-20261211.md)

## December 11 — Certified outside recipient sums on AArch64

GCC 13 Linux AArch64 now certifies eligible recipient vectors in
the unrestricted DTL SPR outside pass against binary128. Two
10,000-copy simulations reproduced all 524,288 placement likelihoods
bit for bit. Using eight pinned cores, mean wall time fell from
253.26 to 188.66 seconds on Simulation B and from 253.69 to 191.31
seconds on X1 A. Mean process CPU time fell by about 26% in both
assays. The isolated measurements exclude sequence fitting. The
installed build passed 78 native CTests and matched all 560 native
standing rows. Mac passed 111 reference CTests and the standing benchmark.
[Measurements, controls and scope](validation/arm-outside-recipient-sums-20261211.md)

## December 11 — Parallel protein branch updates on AArch64

On eight Shirokane cores, the installed GCC 13 AArch64 build
fit the first 120,000 LG+R4 evaluations in 203.26 → 56.63 seconds
on the empirical 10,000-tip Kew alignment and 106.26 → 54.20
seconds on the 10,000-copy Simulation B alignment. Both pairs
preserved likelihoods, fitted state, tree and trace. Simulation B
kept unrooted RF 120 to its generating tree. The Kew pair used
about 3496 MiB peak RSS and Simulation B about 2070 MiB. The
installed X1 A DTLX trials reached the same 239,999-evaluation
endpoint and RF 122 in 655.70 → 323.93 seconds. The build passed 78 native
CTests and matched all 560 native standing rows. Mac passed 111
reference CTests.
[Measurements and scope](validation/arm-protein-branch-slices-20261211.md)

## December 11 — Wall-time estimates for batched unrestricted SPR

The progress log measures large batched SPR scans over intervals
of at least 30 seconds and uses the recent observed batch cadence
to determine when an estimate has become stale. New observations
can update the rolling window every five seconds. The previous
short window produced intermittent and widely varying estimates
during the 10,000-copy Simulation B scans. The deterministic
timing test covers batch pauses and a later sustained speed change.
Mac passed 111 CTests, both focused sanitizer checks and the
560-run standing audit. An eight-worker Mac replay of 10,000-copy
Simulation B GTR+R4 returned the same sequence likelihood, tree,
model, trace and search counts at a 4,000,000-evaluation ceiling.
The old estimator gave 4,386–906,124 seconds over 12 reported
points. The updated estimator gave 5,675–6,698 seconds over seven
points after its initial sampling period. The scan ended at the
evaluation ceiling, so the full-pass completion time is unmeasured.
[Output semantics](inference_progress.md)

## December 11 — Certified paired recipient means on AArch64

GCC 13 Linux AArch64 now certifies eligible DTLX paired recipient
means against the binary128 result. On eight pinned Shirokane
cores, the fitted 10,000-copy GTR+R4 run took 413.06 → 276.68
seconds at the same 240,000-evaluation ceiling. The fitted state,
tree and RF 128 matched, and peak RSS remained about 2730 MiB.
LG+R4 took 794.66 → 660.39 seconds at 239,999 evaluations with the
same fitted state, tree, RF 122 and about 5531 MiB peak RSS.
The fixed-parameter GTR+R4 and LG+R4 runs took 147.66 → 120.76
and 160.83 → 132.15 seconds at 1,200 evaluations, with identical
outputs. Two dual-replay audits checked more than 109,000 paired
outputs against the original kernel. The native build passed 78
CTests and Mac passed 111 CTests and a focused sanitizer test.
The Shirokane standing suite matched all 558 successful rows and
334 fitted aioi outputs and traces, with the same two DTLX runs
timing out in both builds.
[Measurements and numerical checks](validation/arm-paired-recipients-20261211.md)

## December 11 — Certified transposed residuals on AArch64

Eligible DTL transposed solves verify their binary128 solution with
binary64 residual bounds. Two isolated 10,000-copy SPR assays
produced all 524,288 raw scores bit for bit and cut DTL scoring
from about 104 to 81 seconds. On 10,000-copy Simulation B GTR+R4
with unrestricted SPR, two repeats per build reduced mean wall time
from 853.70 to 758.23 seconds at the same 2,000,000-evaluation
ceiling. Joint likelihood, tree, model and RF 118 matched. Mac
passed 111 reference and two focused sanitizer CTests and the
560-run standing audit. The installed GNU build passed 78 native
CTests and the targeted replay oracle.
[Measurements and scope](validation/arm-transpose-residual-20261211.md)

## December 11 — DTLX root sampling at the wall ceiling

When the wall deadline passes before an η sample can start, the
root sampler leaves the partial table unused and the search takes
its normal wall-limit exit. In a controlled 253-copy GTR+R4 DTLX
test, the previous path returned input-error exit 2. The guarded
run returned a verified partial tree at its 180-second ceiling
after 2,761,831 evaluations. Mac passed 111 reference CTests and
the standing comparison verified all 560 results. The installed
Shirokane AArch64 builds matched all 560 scientific records and
336 paired aioi states in job 135263461.
[Standing five-method comparison](five_method_comparison.md)

## December 11 — Certified positive tree-transfer replay on AArch64

Eligible GCC 13 Linux AArch64 structured solves use two binary64
components and verify each output's rounding interval and residual.
On eight pinned cores, the installed 10,000-copy GTR+R4 DTLX fit
with branch optimization reached the same 240,000-evaluation
endpoint in 693.17 → 408.58 seconds, with the same likelihood, tree
and RF 128. The installed LG+R4 fit reached the same 239,999-evaluation
endpoint in 1069.95 → 798.28 seconds, with identical outputs and
RF 122. Both pairs reached their ceiling during initialization.
The 1,200-evaluation GTR+R4 and LG+R4 prototypes with
two repeats per arm improved 510.19 → 314.25 and 314.33 → 188.60
seconds, respectively. Both had identical fitted states and RF.
The Linux build passed 78 native CTests and an additional replay
oracle. Mac passed 111 reference and two focused sanitizer CTests.
The five-method benchmark passed on both platforms.
[Measurements and numerical checks](validation/arm-certified-transfer-replay-20261211.md)

## December 11 — Unrestricted SPR ranking memory

Eligible full SPR scans retain score prefixes and exploration
positions, and rescore the original placement order after a
parameter update. The stream also supports explicit memory limits
and uses the ordinary memory-planned scorer when replaying candidates.
All 24 paired GTR+R4 and LG+R4 fixtures at 256 MiB reproduced the
fitted state, tree, trace and search counts, including 12 fixed-η
DTLX fits. In a ten-round diagnostic on the 502-copy
Triphyophyllum GTR+R4 alignment, peak RSS fell 559.60 → 429.48
MiB. The fitted state, tree, trace and all 10,337,498 evaluations
matched. The 502-copy LG+R4 run reached the same ordinary stop
at 10,829,318 evaluations with 800.54 → 694.36 MiB peak RSS.
Both 10,000-copy Simulation B restarts exceeded the last evaluation
counts of the earlier allocation failures, with peak RSS of 2.04
and 2.81 GiB. Both remained in progress at the first unrestricted
pass. Mac reference tests, the focused sanitizer tests and
the installed GNU x86 tests passed.
[Inputs, limits and measurements](validation/unrestricted-spr-ranking-memory-20261211.md)

## December 11 — Grouped final verification on Linux AArch64

GCC 13 Linux AArch64 now runs eligible independent DTLX verification
tiles with eight workers. The installed Neoverse-N1 10,000-copy GTR+R4
comparison ran twice per build and reproduced the fitted model,
tree, likelihood and RF 126 after 1,200 evaluations. Mean whole time
fell from 281.50 to 256.69 seconds and peak RSS rose by 6.57 MiB.
The two installed LG+R4 repeats per build took 992.77 → 905.53
seconds on average with the same likelihood and RF 120. The 78
native and 111 Mac reference tests passed. Both
AArch64 aioi builds completed the 336 standing fits, with two
GeneRax methods failing in the AArch64 suite.
[Measurements and failure counts](validation/grouped-dense-verification-20261211.md)

## December 11 — Four concurrent serial FreeRate fitting trials

Eligible GTR+R4 and LG+R4 fits now use four concurrent serial
finite-difference trials. On eight pinned Shirokane cores, the
integrated 253-copy DTLX fits reached their ordinary stops in
522.61 → 492.56 and 525.71 → 500.59 seconds. Both pairs had
identical fitted states, traces and RF 18 to truth. Peak RSS rose
by 30 and 70 MiB respectively. The 111 Mac and 78 GNU CTests,
focused sanitizer test and both standing audits passed.
[Measurements and scope](validation/serial-freerate-trial-width-20261211.md)

## December 11 — Grouped independent dense verification

Eligible large positive-η DTLX searches distribute the existing
independent dense LU tiles across eight verification workers.
The 10,000-copy Simulation B integrated GTR+R4 and LG+R4 runs
reproduced all scientific outputs and RF 118 at the same
1,200-evaluation ceiling. Whole wall times were
37.50 → 35.00 and 52.25 → 49.99 seconds. Final
verification took 15.28 → 12.23 and 26.09 → 22.08
seconds. The 111 Mac and 78 GNU tests, focused sanitizers and
both standing audits passed.
[Measurements and conditions](validation/grouped-dense-verification-20261211.md)

## December 11 — Bounded auto-η root profiles

Eligible medium constant-undated DTLX scans sample nine η values
for each root and bound the joint objective between samples.
Competitive roots receive the ordinary η profile, and all
sampled evaluations are charged to the search budget. On eight
pinned Shirokane cores, the installed build reached the same
ordinary stops on both 253-copy simulations. GTR+R4 took
717.27 → 477.40 seconds and LG+R4 took 685.27 → 517.37 seconds.
Both pairs retained the fitted tree, joint likelihood and RF 18
to truth. Peak RSS fell by 41 MiB in each pair. The 111 Mac and 78
GNU CTests, focused sanitizers and both standing audits passed.
[Measurements and coverage](validation/auto-eta-root-envelope-20261211.md)

## December 11 — Native AVX protein branch normalization

The native AVX protein branch update keeps the 20 state products
in registers through normalization. At the same 200,000-evaluation
endpoints the integrated LG+R4 executable used 99.00 → 79.93 CPU
seconds on the 10,000-copy empirical Kew alignment and 104.85 →
92.89 on Simulation B. Wall time was 44.02 → 44.08 seconds and
54.45 → 50.42 seconds, respectively. Peak RSS changed by less than
1 MiB. The returned trees, likelihoods and RF values matched exactly.
[Measurements and coverage](validation/lg-avx-branch-normalization-20261211.md)

## December 11 — Fixed positive-η directional root scores

Eligible large GTR+R4 and LG+R4 DTLX scans reuse directed inside
vectors for all roots at fixed positive η. The ordered search
cursor verifies competitive placements. On 10,000-copy
Simulation B with eight pinned cores, repeated whole-process
times for 19,998 evaluations fell from 42.72 to 26.34 seconds
for DNA and from 143.73 to 45.75 seconds for protein. Peak RSS
rose by 62 and 139 MiB, respectively. Both exact pairs returned
verified partial results with RF 120 to truth. A four-core
protein holdout at η = 0.8 matched the result at RF 106.
[Measurements and coverage](validation/large-positive-root-scans-20261211.md)

## December 11 — Recipient-mean reuse in medium positive-η searches

Eligible medium species trees reuse immutable recipient projections
within the configured inside-cache allowance. Both 253-copy GTR+R4
and LG+R4 seven-round pairs retained exact scientific outputs and
used about 64% fewer recipient-vector computations. With the
integrated binary on eight Xeon cores, wall time changed from 125.17
to 116.88 and 147.75 to 133.74 seconds, respectively. Peak RSS rose
by about 7 MiB. Ordinary-stop pairs on eight EPYC cores took
725.19 → 682.34 and 995.37 → 970.73 seconds, respectively, with
identical trees, likelihoods and RF. The 111 Mac and 78 GNU CTests,
focused sanitizers and both standing comparisons passed.
[Measurements and coverage](validation/medium-recipient-means-20261211.md)

## December 11 — AVX DNA branch-update rows

Eligible GNU/Linux x86-64 branch updates compute the four DNA states
in AVX lanes with their original accumulation order. On eight
physical EPYC cores, the 1,536-column, 10,000-copy Simulation B
GTR+R4/DTL fit reached the same 1.1-million-evaluation endpoint in
247.21 → 228.21 seconds. The branch phase took 162.20 → 142.92
seconds, peak RSS changed by less than 1 MiB and RF stayed at 120.
The fixed-model repeat, 111 Mac and 78 GNU CTests and both standing
comparisons verified the outputs. The empirical Kew locus 4471
GTR+R4 run reached 1.1 million evaluations in 260.31 → 236.01
seconds with identical outputs and RF zero to the input tree.
[Measurements and coverage](validation/dna-avx-branch-rows-20261211.md)

## December 11 — Native FreeRate fits with smaller worker allocations

Large eligible shared native FreeRate fits use up to four category
workers when their class workspace would otherwise be serial. Two
concurrent initial stencil trials still require enough workers for
both groups. At four cores on 10,000-copy Simulation B, initial
GTR+R4 and LG+R4 model fitting took 246.49 → 81.24 and
325.04 → 81.18 seconds. The 1.1-million-evaluation likelihoods,
branch-labelled trees, fitted models and RF matched. Two-core
GTR+R4 Simulation B and LG+R4 Kew runs and both three-core controls
also matched exactly. The CPU-limit and eight-core controls,
111 Mac Release/reference CTests, 78 GNU CTests and the standing
five-method comparisons on both platforms passed.
[Measurements and conditions](validation/free-rate-small-allocations-20261211.md)

## December 11 — Compact copy counts for medium transfer trees

The ordinary scorer stores short copy-multiplicity rows as sparse
species/count pairs on medium undated transfer trees, preserving the
ordered likelihood correction. The 253-copy GTR+R4 and LG+R4 prototype
pairs reached the same normal endpoints, with about 29 MiB less peak
RSS and wall differences under 2%. The medium-tree regression,
Release/reference, focused sanitizer and GNU checks and 560 standing
fits passed. Integrated seven-round comparisons retained the same
scientific outputs and reduced peak RSS by 33–35 MiB. At the
integrated ordinary stop, the GTR+R4 and LG+R4 pairs retained the
same scientific outputs and used 29–30 MiB less peak RSS. Whole
wall time was 960.23 → 900.32 and 1260.55 → 1339.11 seconds.
[Measurements and scope](validation/sparse-transfer-copy-counts-20261211.md)

## December 11 — Shared pattern classes across concurrent model trials

Eligible fixed-tree model trials now share the immutable site classes.
Peak RSS fell by 28–30 MiB in matched 10,000-copy GTR+R4 and LG+R4 pairs.
Both retained eight model-fit workers and identical fitted models,
tree lengths, likelihoods, RF and search work. The integrated GNU
focused checks, 111 macOS Release/reference tests and all 560 standing
fits passed. Integrated repeats reduced peak RSS by 29.82 MiB on
the 472-column Kew locus and 16.87 MiB on the 768-column Simulation B
protein alignment. [Measurements](validation/free-rate-category-trials-20261211.md)

## December 11 — Paired recipient aggregation during the downward traversal

The DTLX transfer-recipient workspace now completes each row while
propagating the ancestor sum. Two 253-copy simulations with fixed η
reached their ordinary stops with identical likelihoods and RF. The
eight-core elapsed times were 413.89 → 373.30 seconds for GTR+R4 and
580.98 → 564.13 seconds for LG+R4. The recipient phases used 29% and
25% less aggregate time. The paired numerical oracle, native and
sanitizer checks, 111 Release/reference CTests and standing comparison
passed. With η fitted, the GTR+R4 and LG+R4 simulation pairs also
returned identical normal endpoints with RF 18. Their wall times were
823.40 → 789.92 and 1147.95 → 1078.29 seconds, respectively.
[Measurements and limits](validation/paired-recipient-downward-20261211.md)

## December 11 — Concurrent category groups on large FreeRate fits

Eligible GTR+R4 and LG+R4 fits can use four persistent category workers
and evaluate two initial model trials concurrently. In the eight-core
Simulation B GTR+R4 run with 1,536 DNA columns and 10,000 gene copies,
the fit took 158.39 → 84.52 seconds and the complete 1,100,000-evaluation
process took 383.58 → 314.08 seconds. The model, branch-labelled tree,
joint log-likelihood and RF 120 to truth matched. On Kew locus 4471
LG+R4, the same work took 633.19 → 383.25 seconds with identical
results and lower competing core activity in the candidate. The
CPU-limit guard, 111 Release/reference tests, focused GNU checks and
560 standing inferences passed.
The paired 768-column Simulation B LG+R4 checkpoint reached 1.1 million
evaluations at 896.62 → 549.77 seconds with exact likelihoods and RF 118.
[Fixed-work measurements and limits](validation/free-rate-category-trials-20261211.md)

## December 11 — Independent dense check of near-critical DTL witnesses

The full 10,000-copy Simulation B LG+R4/DTL reproduction now emitted a
verified endpoint at 282,727 evaluations, with joint log-likelihood
−1,316,072.885954731 and unrooted RF 114 to truth. The earlier and
balanced-sum-only verifiers both stopped before emitting endpoints.
Replaying their exact fitted rates on a small gene tree independently
confirmed the fix.

A balanced outward sum tightens the dense mean-progeny certificate.
If the dense solve is inconclusive, the reference backend verifies a
tree-derived witness against the independent dense matrix at the same
spectral limit. A formerly rejected fixed DTLX fit on the 1,000-species
Simulation B tree completes on Mac and GNU, with a reconciliation
agreement of 3.13 × 10⁻¹³. The analytic rejection and admission controls,
111 Release/reference tests, focused GNU and sanitizer tests and the
560-outcome standing comparison passed. The 10,000-copy GTR+R4
reproduction also returned a verified endpoint at its eight-round
limit, with RF 116 and zero independent reconciliation difference.
[Failure and reproduction](validation/dtl-independent-witness-20261211.md)

## December 11 — Ordered medium species-tree solves

GNU x86-64 uses its certified residual check and equal sibling reuse at
47 species-tree nodes and above. Replays of 576 actual right-hand sides
across two processors were bit-identical and saved 6–22% per solve. The
two empirical 160,000-evaluation DTLX pairs had shorter solver phases and
identical scientific results and work. Three matched fixed-work pairs,
the GNU focused checks and 111 macOS reference tests passed.
The 502-copy LG+R4 ordinary-stop pair matched after 10,829,318 evaluations.
It used 4.66% less time in the structured solve phase and 0.13% less
whole elapsed time.
[Numerical and whole-process evidence](validation/medium-tree-transfer-residual-20261211.md)

## December 11 — Parallel trials on serial FreeRate workspaces

The first large shared native pattern-class fit can run four ordered
finite-difference trials when there are eight requested workers and
one active scorer per trial. Eight-core Simulation B first-round DTL
wall times fell 325.96 → 209.30 s for GTR+R4 and 599.21 → 423.68 s for
LG+R4. Both pairs matched the exact scientific outputs, work and RF.
The Mac Release/reference suite, both focused GNU checks and all 560
standing fits passed.
[Workloads and measurements](validation/serial-free-rate-trial-workspaces-20261211.md)

## December 11 — Subnormal BEAGLE partials

Normalize positive subnormal maxima without an overflowing reciprocal
in the generic, AVX and NEON CPU scalers. The 600-tip Triphyophyllum
LG+R4/DTLX case reached its 250,000-evaluation ceiling after the prior
build failed with a BEAGLE root error. The corrected GNU run also
reached the ordinary stop at 13,988,397 evaluations in 11,786.30
seconds. The analytic regression, 111
Release/reference tests, both focused sanitizer and GNU kernel checks,
and all 560 verified standing runs passed.
[Numerical and empirical evidence](validation/beagle-subnormal-scaling-20261211.md)

## December 11 — Ordered dense LU panels

The optimized dense fallback applies pivot updates in 32-column
panels and uses AVX512 for independent trailing columns when supported.
At 1,999 rows, the six-observation medians fell from 1.499 to 0.290
seconds on Genoa and from 0.952 to 0.330 seconds on Xeon with
bit-identical solutions. With the direct witness already active, the
Simulation B rate replay took 2.34 → 0.79 s and 2.05 → 0.82 s on those
hosts with identical admissions and likelihoods. Release/reference
passed 111/111 and all 560 exact standing inventories were verified.
[Measurements](validation/dtl-lu-panels-20261211.md)

## December 11 — Direct tree-transfer certificates for DTL rates

When a structured unit-RHS residual exceeds tolerance, certify
subcriticality with a positive vector and outward-rounded sibling
subtree sums before attempting dense LU. The original numerical margin
and the likelihood and final verification checks remain in force. In
the reciprocal 1,000-species Simulation B replays, 90 rate proposals
took 13.33 → 1.70 s on Genoa and 13.47 → 1.85 s on Xeon. Admissions and
the likelihoods at eta 0 and 0.2 matched on all three replay inputs.
[Measurements and verification](validation/dtl-positive-witness-20261211.md)

## December 11 — Integrated FreeRate comparison

The actual integrated executable reproduced all 20 matched
45,000-evaluation DTLX endpoints on ten empirical OGs with both
sequence models. At eight cores the median wall reductions on the
seven eligible 400–499-copy OGs were 9.1% for GTR+R4 and 7.1% for
LG+R4. Normal endpoints were identical for the 434-copy GTR+R4
branch-profile pair (6,289.49 → 5,128.35 seconds) and the 502-copy
LG+R4 positive-eta SPR pair (2,032.55 → 1,937.54 seconds).
Three longer ordinary-stop comparisons are running on Shirokane.
[Fixed-work and ordinary-stop evidence](validation/freerate-ordinary-stop-20261211.md)

## December 11 — Four trials on wide fixed-branch LG+R4 fits

The four-trial BEAGLE-band admission also applies to eligible LG+R4
fits at 32 or more requested workers. The matched 800,000-evaluation
Shirokane quartet reproduced all scientific results at RF 82. The
shared-observation pair took 300.26 → 272.09 seconds at
5,924 → 11,757 MiB for two and four trials. macOS Release passed
111 reference-enabled tests. The five-method benchmark verified
560 successful outcomes and 1,120 independent RF checks.
[Validation](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Four trials on wide fixed-branch GTR+R4 fits

Eligible fixed-branch GTR+R4 BEAGLE bands use four concurrent trials
with at least 32 requested workers. The 800,000-evaluation Shirokane
pair reproduced the scientific endpoint at RF 82, with elapsed time
178.50 → 149.59 seconds and maximum RSS 3,084 → 5,639 MiB relative to
two trials. The reference-enabled macOS build passed 111 tests and the
focused Shirokane build passed both checks. The common standing suite
verified all 560 successful records and 1,120 RF calculations.
[Validation](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Paired initial FreeRate model trials on large trees

The two-workspace fit shares immutable observations and preserves the
existing finite-difference evaluation and acceptance order. On the
16-core Shirokane Simulation B branch-on trials with 10,000 tips,
whole time fell by 26.3% for GTR+R4 and 20.8% for LG+R4 at the
one-round ceiling. The scores, tree, fitted coefficients, trace,
evaluation counts and RF are identical within each pair.
macOS passed 111 reference-enabled Release tests. All 560 standing
outcomes passed verification with unchanged scientific outputs.
[Validation](validation/large-freerate-trial-pairs-20261211.md)

## December 11 — Parallel medium-tree FreeRate branch profiles

Eligible 400–499-copy flat-scale BEAGLE branch scans use the existing
parallel native row pool with at most four site workers. Across the
seven eligible families, the paired 8-core median wall reduction was
11.2% for GTR+R4 and 4.8% for LG+R4 at the registered
45,000-evaluation ceiling. Trees, likelihoods, RF, parameters and
ordered search traces matched. The 111-test macOS reference-enabled
suite passed. The exact-matching standing executable verified all
560 successful outcomes from its cache.
[Validation](validation/medium-branch-profiles-20261211.md)

## December 11 — Positive-eta local SPR on medium gene trees

The ordered DTLX radius-four SPR batch now serves eligible 500–999-copy
FreeRate trees. The first five matched 160,000-evaluation Shirokane cases
reproduced their likelihoods, model, tree, RF and ordered trace. At eight
cores the two-sequence/six-reconciliation split shortened elapsed time
by 1.6–22.7%. macOS Release passed 111 reference-enabled tests. The
standing comparison verified 560 successful outcomes with unchanged
scientific outputs and 1,120 independent RF checks. The empirical
auto-eta comparisons use a separate ordinary-stop protocol.
[Validation](validation/medium-positive-local-spr-20261211.md)

## December 10 — aioi 0.1.56-dev delivery

The tested source is `a686e341` and pre-push GitHub main is
`e0ffe1e0`. macOS Release passed 111 reference-enabled tests
and the installed version contract. Shirokane GCC Release passed
83 native tests. All 21 preserved specification files match
the original manifest. The standing comparison verified all 560
successful outcomes and passed 1,120 independent RF checks. The fresh aioi
runs reproduced the candidate's scientific outputs and evaluation counts.
[Delivery evidence](validation/main-delivery-056-20261210.json) · [Five-method comparison](five_method_comparison.md)

## December 10 — FreeRate inference on empirical orthogroups

DNA inference can initialize conflicting zero-length components before
the first likelihood evaluation when it is estimating branch lengths.
All ten registered Triphyophyllum starts reproduce the explicitly repaired
reference. Four starts require initialization. The two-worker FreeRate
fit evaluates finite-difference trials with separate sequence workspaces
and retains their original reduction and acceptance order. The
work-based check applies to otherwise serial fits and retains the
serial path for explicit CPU or memory limits.

The Release and reference build passed 111 tests. The three focused
ASan/UBSan tests and the ThreadSanitizer model and branch test passed.
All 560 outcomes in the standing comparison completed successfully
with unchanged scientific fields. There were 336 new aioi runs and
224 exact-key GeneRax timing reuses. The SPR frontier prototype reduced
dependency checks. Its wall-time reductions varied by workload and host,
so it remains outside the product build.
[Orthogroup validation and timing](validation/empirical-og-freerate-20261210.md)

## December 10 — aioi 0.1.55-dev delivery

The tested source is `33c755d1` with `23e8f7db` as
the pre-push GitHub main. macOS Release passed 87 native tests and
111 tests with reference checks enabled. The installed CLI and its
JSON outputs passed the version contract. Shirokane GCC Release and
Linux arm64 ASan, UBSan and leak detection passed 83 tests each. The
21 preserved specification files match the original manifest. The
current release binary reproduced all 560 standing scientific results
and passed 1,120 independent RF checks.
[Delivery evidence](validation/main-delivery-055-20261210.json) · [New FreeRate measurements](validation/sequence-model-fit-parallel-20261210.md)

## December 10 — Parallel first-fit experiments

The Release build adds timings for optimizer stages, model installation,
transition preparation, pruning, site sums and ordered root/SPR waits.
The experimental FreeRate switches enable independent finite-difference
scoring, persistent fit workers, compact CPU placement and earlier
root/SPR work. All 111 Release/reference CTests and three focused
optimizer and search tests passed. The standing comparison reproduced
all 560 scientific rows. On 10,000 tips the two-trial native prototype
shortened simulated DNA fits by 9.5–16.8% over a fixed 127-evaluation
interval. Protein and empirical fits were within a few percent.
With branch optimization enabled at 1,000,000 evaluations, the DNA
pair took 86.27 and 83.17 seconds. The corresponding protein pair took
244.63 and 246.07 seconds. Both returned identical models, scores,
trees, traces and RF. At 32 Shirokane cores the fixed-branch GTR+R4
trial improved whole-process elapsed time by 29.9–32.6% using four
model workspaces. Both ordered crossovers reproduced the scientific
endpoints and RF. The 253-tip DTLX dynamic root crossover completed
ordinary-stop inference in 555.65 seconds against 571.72 seconds at
32 physical cores, with identical scientific results.
[Measurement protocol and evidence](validation/sequence-model-fit-parallel-20261210.md)

## December 10 — Wider FreeRate search workers

The scaling candidate retains eligible eight-worker FreeRate kernels when
more workers are requested. It widens ordered root and positive-eta SPR
scoring on eligible medium trees, uses more site bands for large NNI
rescoring, and reuses workers across site blocks in large radius-four
SPR. The macOS Release/reference suite passed 111 CTests and the standing
one-worker suite reproduced all 560 scientific endpoints. Shirokane
ordinary-stop comparisons on 253 tips reduce wall time by 20.1–22.1%
at 16 cores, 28.4–28.5% at 32 and 32.0–32.1% at 64, with exact paired
scientific outputs. On the 10,000-tip DTL ML panel at 800,000 evaluations
and fixed branch lengths, 8 to 64 cores reduced whole-process elapsed time
from 201.54 to 189.34 seconds for GTR+R4. LG+R4 increased from 383.41 to
403.77 seconds. The initial fit used four and eight workers, respectively,
and accounted for 76.0–78.6% of elapsed time at 64 cores. All widths
reproduced the tree, scores, ordered trace and RF 82. [Protocol and evidence](validation/free-rate-core-scaling-20261210.md#whole-process-scaling-and-the-next-optimization)

## December 10 — Positive-eta radius-four SPR

Commit `b8b0e708` batches sequence and reconciliation scores in eligible
medium FreeRate radius-four scans at positive eta. All 111 Release/reference
tests passed, including the extended ordered radius-four cursor case with a
partial worker block. The macOS Release candidate completed all 560 fresh
standing comparisons with exact scientific outputs. On 253-tip simulations,
the matched eight-core normal-stop runs took 11.7–12.5% less wall time for
GTR+R4 and 13.5–15.0% less for LG+R4. The paired scores, rooted trees with
branch lengths, traces, and RF reproduced the baseline. Both positive-eta
controls also verified. The shared root seed and retained SPR cache prototypes
remain experimental. [Registered study and results](validation/positive-eta-local-spr-20261210.md)

## Ordered root profiles and medium LG+R4 SPR

Medium DTLX root-profile lanes can advance to the next reserved root
while the main search publishes results in order. The 253-copy DNA
crossover reduced normal-stop wall time from 972.08 to 881.66 seconds
and from 996.05 to 927.66 seconds on the same respective eight-core
allocations. The exact native objective, fitted model, RF, rooted tree,
trace and evaluation counts matched in both repetitions.

For 250–499-copy adaptive LG+R4, eta-zero SPR can batch sequence scores
and can use the existing graft scorer with grouped SPR. Both ordered
550,000-evaluation comparisons reproduced the exact baseline endpoints
at 3.60–3.67 times the original pace with both batches enabled. The two
same-core LG+R4 crossovers reached normal stops in 1,210.09–1,253.76
seconds, 2.69–2.70 times as fast as their baselines.
The 247-copy positive-eta and 502-copy protein controls returned exact
reference outputs. The macOS Release build passed 101 CTests, including
the extended ordered-tail case, and 560 fresh fits
in the standing suite. [Validation](validation/medium-root-pipeline-lg-spr.md)

## December 9 — SPR batches for smaller FreeRate families

Eligible 250–499-copy GTR+R4 scans at eta zero batch sequence and
reconciliation scores when at least 2,048 placements fit. An ordinary
rescore near each candidate ranking cutoff restores the original
shortlist on the 253-copy validation case. Eligible positive-eta
scans at 253–499 copies use ordered reconciliation lanes and sequence
batching. The combined variant finished the Shirokane 253-copy DNA
case in 979.27 seconds with the exact reference score, fitted model,
rooted tree, trace and evaluation count. The audited run found 22.22%
of reconciliation source rows and 0% of sequence source rows could be
reused across the nine unrestricted passes. The Release/reference
build passed 101 CTests. The standing suite completed all 560 fresh
fits. [Validation](validation/medium-spr-scoring-20261209.md)

## December 9 — All-edge root tables for large LG+R4 trees

Eligible LG+R4 searches at eta zero use directional reconciliation
tables in full-root scans. The transfer-zero tables use compact
ancestor paths. The positive-transfer native replays on two
10,000-copy alignments returned identical rooted trees with lengths,
likelihoods, RF and work. Median wall fell by 31–33% for their
19,998-evaluation replays, with peak RSS increases of 178–182 MiB.
A branch-enabled candidate-refinement comparison returned exact
scientific outputs at 1,566,298 evaluations and took 211.50 →
176.87 seconds. The integrated Mac Release/reference build passed
101 CTests and its fresh 560-fit standing check matched all prior
scientific outputs. Adaptive and held-out timings are in progress.
[Measurements and scope](validation/large-lg-dtl-root-tables-20261209.md)

## December 9 — Unrestricted SPR source-row cache trial

Shirokane job 135008424 compared 512 MiB and 2 GiB reuse of original
sequence rows across cut batches with the ordinary midpoint scorer.
Four signed 10,000-copy GTR+R4 or LG+R4 cases reached the same
1,050,000-evaluation ceiling in all 12 arms and reproduced the
scientific results, RF and search accounting. The 2 GiB variant
changed complete wall by −8.0%, −0.2%, +0.1% and +5.2% across
the four inputs. The 512 MiB variant also had changes in both
directions. Both remain experimental. The signed receipts and
phase times are under
`/opt/benchmark/user/local-benchmarks/aioi-root-tables-spr-reuse-20261209.jU8L3tH5`.

## December 9 — Parallel root and eta profiles in medium DTLX

Eligible 253–999-copy constant undated DTLX +R4 fits run independent
root profiles with up to eight workers and admit results in ordinary
cursor order. In fixed-work replays on 541-copy simulations, wall
fell by 72–74% on GTR+R4 and 65% on LG+R4. Peak RSS rose by 511–574 MiB.
Likelihoods, eta, search traces and trees including branch lengths
matched. Independent scores agreed within 2.28e-13 log units.
The Mac Release/reference build passed 101 CTests and all 560 fresh
standing fits reproduced the previous scientific outputs. Adaptive
ML and normal-stop timings are still in measurement.
[Measured scope and jobs](validation/medium-dtlx-root-profiles-20261209.md)

## December 9 — Bounded batches in large unrestricted R4 SPR

Eligible four-state R4 and LG+R4 unrestricted searches with 4,096
to 10,000 tips use the midpoint sequence scorer at eta zero.
Matched Shirokane replays produced identical output trees, branches,
models and likelihoods. At 160,000 evaluations, the
baseline took 1.53–2.95 times the batch elapsed time.
Peak RSS rose by about 1–698 MiB. The ordinary sequence workspace
is retained. The integrated Mac Release build passed 101
reference-enabled CTests and matched the ordinary fixed-work
search on both signed DNA and protein cases. All 560 fresh standing
runs reproduced the previous scientific outputs. Adaptive and
empirical full-process effects remain in measurement.
[Measured pairs and scope](validation/large-unrestricted-r4-spr-20261209.md)

## December 9 — 0.1.53-dev delivery

Release checks passed 87 macOS native tests, 101
macOS reference-enabled tests, 83 Shirokane native tests, the
installed version contract, and 83 Linux arm64 sanitizer tests
with ASan, UBSan and LSan enabled. All 21 specification hashes matched.
All 560 fresh standing runs reproduced the prior scientific records.

The completed 800,000-evaluation 10,000-tip GTR+R4 DTL crossover
returned identical trees, scores and traces. Median wall time at
eight requested workers was 289.47 → 272.85 seconds for the selective
wake-up change. Median peak RSS was 1,369.99 → 1,368.79 MiB. In the
four wake-up-only 45-minute ML comparisons, the paired trees and
native likelihoods matched. All eight arms hit their search ceilings.
The combined 45-minute and six-hour comparisons remain in progress.
[Delivery receipt](validation/main-delivery-053-20261209.json)

## December 9 — Parallel native NNI and SPR worker wake-ups

Retaining four active workers for screened SPR work now avoids waking
the four extra workers left by eight-worker branch rescores. Voluntary
context switches fell by 24.8–26.9% in six 10,000-tip GTR+R4 DTL pairs,
with identical fixed-work scientific results. Separate warmed SPR
replays showed shorter elapsed times on EPYC and Xeon.

Eligible large-tree NNI frontiers also use the ordered site workers.
The complete 19,996-candidate replays matched every likelihood. At
550,000 fixed DTL evaluations, the four CLI crossovers reproduced
the fitted trees, scores, traces and verification. Median process wall
fell to 91.65 s from 106.65 on GTR+R4 EPYC and to 69.23 s from
81.80 on Xeon. LG+R4 fell to 63.10 s from 77.61 on EPYC and to
54.27 s from 70.16 on Xeon. Median peak RSS changes were within 2 MiB. The macOS Release/reference suite passed 111 tests, the
new x86 NNI path passed its focused regression and the standing
560 fits reproduced all scientific fields. Longer ML checks are in
progress. [Evidence and pending runs](validation/native-candidate-workers-20261209.md)

## December 8 — 0.1.52-dev delivery

This delivery preserves the published six-model SHIROKANE report from
`0.1.51-dev` and integrates the subsequent large-tree pruning,
reconciliation cache, verifier and progress changes. The macOS Release
build passed 87 native tests, 111 reference-enabled tests
and the installed version contract. Shirokane GCC Release passed
78 tests and Linux arm64 Clang ASan, UBSan and LSan passed 83. The
first Shirokane sanitizer run could not reserve shadow address space
under its virtual-memory limit. The container verification kept
all sanitizers enabled.
All 21 original specification hashes matched. The 560 fresh standing
fits reproduced the prior scientific endpoints. The large-tree
timing records retain their original build versions. Separate queued
profiling jobs use the 0.1.52-dev source and binary hashes.
[Delivery receipt](validation/main-delivery-052-20261208.json)

## December 8 — Large X1 cache admission and dense final verification

At zero transfer and positive eta, the large X1 inside cache can
retain more entries within the existing 64 MiB byte ceiling. At
positive transfer, normal large X1 scoring prioritizes completed deep
clades. Dense independent final verification can use two ordered
tiles on Genoa for positive transfer. At 160 fixed evaluations with
T=.01 and eta=.02, the matched cache comparisons took 239.01 → 23.96 s
on GTR+R4 Xeon and 372.42 → 44.48 s on LG+R4 EPYC. Joint likelihoods,
branches, traces, independent checks and RF agreed. At T=0 the time
reductions were 18–20% and maximum RSS grew by 51–83 MiB. The separate
positive-transfer two-worker verifier shortened complete EPYC
64-evaluation runs by 6–9 s. Both optimizations are covered by the
101 macOS Release/reference tests, 78 Shirokane GCC Release tests
(job 134816004) and the fresh 560-fit standing panel. [Validation and measured limits](validation/large-x1-cache-and-verification-20261208.md)

## December 8 — Compact inside rows and batched reference LU

Large zero-transfer inside rows now allocate only their mapped species
ancestor path. Dense pivoted LU still constructs the independent final
reference and uses the original matrix for residuals. Batches with sparse
factors skip exact zero coefficients during substitution.

In two reciprocal Shirokane pairs per model at 160 fixed DTLX evaluations,
the final median wall was 40.99 → 11.58 s on B GTR+R4 and
44.67 → 14.71 s on C LG+R4. The four pairs gave identical trees,
scores, traces and independent verification, with approximately 63 MiB
less peak RSS. These are fixed-work
measurements using T=0 and eta=0.02. The compiled macOS arm64
Release/reference build passed 101 CTests, Shirokane x86-64 Release
passed 78 CTests, and the composed binary reproduced the scientific
outputs of all 560 standing fits. Weak-entry collection is batched in
the compact cache, and short copy-count rows are merged in ascending
species order. In the 800,000-evaluation DTL CLI pairs on Shirokane,
median wall fell from 324.57 to 271.33 s on B GTR+R4 and from 263.63
to 226.16 s on C LG+R4, with identical endpoints and traces and
58–60 MiB less peak RSS. [Validation and limits](validation/sparse-reconciliation-and-lu-20261208.md)

## December 8 — Experimental SPR restart and X1 handoff

No early restart was accepted in four paired 40-minute ML comparisons.
Both adaptive eta probe comparisons stayed at eta zero. Re-evaluating
their final trees at fixed rates over a finer eta grid gave gains of
at most 0.267 on B GTR+R4 and 0.100 on C LG+R4, below the 1.0 handoff
threshold. The experiments remain outside the default search.
[Endpoints, resources and conditions](validation/large-spr-restart-and-eta-probe-20261208.md)

## December 8 — Exact large-tree SPR scoring

The eta-zero and transfer-zero inside recurrence solves only the species
ancestors of each clade's mapped tips in the existing large-tree evaluator.
The ordered zero-transfer Shirokane replays took 2.55 → 1.44 and 2.96 → 1.78 s,
with exact scores across both families and the positive-transfer controls.
In the 800,000-evaluation DTL CLI pairs, wall fell from 562.79 to
535.03 s for GTR+R4 and from 320.52 to 286.64 s for LG+R4. Likelihoods,
search traces, trees and independent verification matched.

Native x86-64 pruning on large DNA and protein trees uses a reusable
bounded table for ordered child site-pattern pairs. Median wall fell by
18.9–44.6% in the six matched sequence windows, with exact scores and
peak RSS within 1 MiB per pair. Whole CLI wall fell by 32.4% and 17.6%
in the 800,000-evaluation GTR+R4 and LG+R4 pairs with identical outcomes.
macOS Release/reference passed 101 CTests,
and Shirokane Release passed 78 native CTests. All 560 fresh standing
fits reproduced the previous science. [Matched measurements, conditions
and limits](validation/exact-large-spr-20261208.md)

Normalization and the root probability now use the same zero-transfer
support. Large X1 rotations and mixtures at positive eta also use their
mapped species ancestors. Relative to `aac0c253`, same-allocation DTL
fits at 800,000 evaluations took 516.60 → 307.23 s for GTR+R4 and
340.12 → 284.80 s for LG+R4. The DTLX pairs at fixed eta 0.02,
fixed branches and 160 evaluations took 88.97 → 42.40 s and
108.02 → 68.11 s. Each pair reproduced the final tree with branches,
likelihoods and trace. Peak RSS differed by less than 2.4 MiB in these
four pairs. The final build passed 101 macOS Release/reference CTests,
78 Linux x86-64 Release CTests and all 560 standing fits.
[Matched endpoints and scope](validation/exact-large-spr-20261208.md)

The 40-minute ML replay reproduced both final trees and likelihoods
while scoring 3.44× and 2.72× as many unrestricted candidates at the
last progress tick. Repeating the early X1 handoff with faster
zero-transfer rotations improved RF on two simulated panels and
lowered native objectives by 5.12 and 13.26 log units. The handoff
is experimental. [Time-limited ML and X1 measurements](validation/shirokane-six-hour-x-20261208.md)

All four 10,000-tip six-hour pairs returned verified endpoints. The
adaptive SPR and parallel-pruning build improved the native objective
in every panel. RF fell in both DNA/DTL panels and rose in both
protein/DTLX panels. The protein/DTLX runs reached the ceiling in the
eta-zero phase. Peak RSS and elapsed values for each arm are in the
[six-hour comparison](validation/shirokane-six-hour-x-20261208.md#six-hour-comparison).

## December 7 — Large adaptive SPR and parallel candidate pruning

Adaptive radius-four SPR on trees with at least 4,096 gene tips expands on
small gains or a stall. The B DNA DTL interim comparison found a 252.11-log-unit
advantage for the new schedule by 930 seconds. The reciprocal short trials
and six-hour trials are registered on Shirokane. The separate early NNI and X
wall allocation trials are experimental.

Eligible x86-64 GTR+R4 and LG+R4 SPR frontiers use up to four site workers.
All candidate score streams matched in the six repeated 10,000-tip tests.
The additional zero-transfer join loop matched the ordered likelihoods with
both zero and positive transfer in paired Shirokane runs. The adopted
macOS Release build passed 101 CTests and reproduced the scientific outputs
of all 560 fresh standing fits. [Search and sequence evidence](validation/large-adaptive-spr-20261207.md)
· [Reconciliation evidence](validation/zero-transfer-spr-20261207.md)

## December 7 — Zero-transfer reconciliation in SPR

The triangular solve now checks its residual during species postorder.
The optimized eta-zero, transfer-zero inside recurrence retains the same
normalized join row directly. Nine paired 8,192-placement unrestricted SPR
replays on Shirokane and a radius-four pair had identical ordered scores.
Median paired wall time fell by 25.75% in the unrestricted replays. The
combined macOS Release build passed 101 CTests and reproduced the science
in all 560 fresh standing fits. [Timing and numerical scope](validation/zero-transfer-spr-20261207.md)

## December 7 — 0.1.51-dev benchmark publication

This delivery publishes the [SHIROKANE six-model run](../benchmarks/shirokane_six_20261206/README.md)
from December 6 with the 0.1.47-dev benchmark binary. It contains 72 verified
trees from 12 inputs, including 53 normal stops and 19 budget-limited
endpoints. The figure includes maximum sampled process-tree RSS and event
totals from fixed saved histories. The package version advances to 0.1.51-dev.

Against delivery base `7be4818faf667c353f42328074e0347f9c061be7`, the macOS
Release/reference build passed 111 CTests and the installed version contract.
All 21 preserved specification hashes matched. Publication checks reconciled
the 72 outcomes, memory measurements, RF values and event totals with the
recorded suite and reproduced the PNG and PDF byte for byte. The timing data
are the original SHIROKANE measurements.

## December 6 — 0.1.50-dev delivery

The release integrates the compact LG+R4 NNI recheck, on-demand radius-four LG+R4 SPR storage, and parallel evaluation of positive-eta DTLX diagnostic points after an eta-zero fit. The native large-tree comparisons retain their original 0.1.49-dev timing version. The 0.1.50-dev executable passed 87 macOS native CTests, 111 macOS reference-enabled CTests, installed version verification, and 83 Linux arm64 ASan, UBSan and leak-detection CTests. All 21 preserved specification hashes matched. The 560 fresh standing fits reproduced the published 0.1.49-dev scientific results. [Delivery evidence](validation/large-lg-defaults-delivery-050-20261206.json) · [Large-tree measurements](validation/large-lg-defaults-20261206.md)

## December 6 — Large LG search memory and DTLX diagnostics

Eligible GNU x86-64 LG+R4/DTLX NNI rechecks use one compact missing-state BEAGLE owner per scan. On the 10,000-copy Simulation A run, peak RSS fell from 6,178.55 to 4,277.93 MiB, with the same tree, fitted state, scores, trace and 81,089 evaluations. The Linux radius-four LG+R4 SPR workspace can map its site rows on demand for the 10,000-taxon, 472-pattern layout. The 239,110 ordered Kew4471 scores matched and peak RSS fell by 125.90–128.96 MiB in the replay.

Eligible CLI DTLX diagnostics use the existing four workers to overlap two positive-eta points with the original owner's work after an eta-zero fit. The 10,000-copy GTR+R4 and LG+R4 pairs reproduced all diagnostics and their independently verified inference. The measured diagnostic intervals took 12.30 → 4.91 and 12.19 → 5.05 seconds, with whole-process peak RSS flat or lower. The positive-eta NNI FIFO remains experimental because numerical equivalence through a full scan is unresolved.

Linux Release passed 78 CTests for the memory changes. The composed macOS Release/reference build passed 111, and all 560 fresh standing fits matched the preceding scientific results. The GNU x86-64 translated AVX20 regression matched 676,288 state and partial values. [Measurements and scope](validation/large-lg-defaults-20261206.md)

## December 6 — 0.1.49-dev delivery

The delivery integrates the candidate-count and memory-budget checks for DTL SPR graft scoring and the factored scorer for larger species trees. The Shirokane implementation patch matches the code in this delivery. Its 500- and 1,000-species checks retain the original 0.1.48-dev measurement version and conditions. The 0.1.49-dev build passed 87 macOS native tests, 111 macOS reference-enabled tests, the installed version contract, and all 83 Linux arm64 sanitizer tests. All 21 original specification hashes matched, and the 560 fresh standing fits reproduced the prior trees, RF and quartet metrics, objectives and eta estimates. [Delivery checks](validation/dtl-graft-delivery-049-20261206.json) · [Shirokane measurements](validation/dtl-graft-budget-20261206.md)

## December 6 — Memory-budgeted DTL SPR graft scoring

The graft scorer uses the existing forward and transposed tree-transfer factors beyond the 511-node dense kernel. Admission uses the estimated optional workspace, the process plan and RSS reserve when active, and the number of SPR placements that fit the current search allowance. The default optional workspace ceiling is 128 MiB. The factored path requires at least twice the gene-tree node count in placements, with a floor of 2,048.

At 240,000 evaluations on eight Shirokane cores, the final four 500- and 1,000-species DNA and protein comparisons ran 2.43–3.16× faster with identical ordered traces, work, fitted models, trees, likelihoods and final reconciliation checks. Peak RSS rose by 40.20–73.34 MiB. Placement scores agreed within 2.73e-12 over 108,864 checks across both study builds. In 1,000-species DNA inference, fully reserved 1792 MiB and 2 GiB plans used ordinary scoring. With about 180 MiB of spare planned space at 2304 MiB, the scorer handled 47,368 placements and reduced elapsed from 107.01 to 48.85 seconds. The 768 MiB stress runs were stopped during the baseline arm.

The final build passed 83 native Linux tests, all 111 macOS Release/reference tests, the focused graft ASan/UBSan test and 560 fresh audited standing fits. [Measurements and reproduction](validation/dtl-graft-budget-20261206.md)

## December 6 — Work-based DTL SPR graft admission

Eligible positive-transfer SPR scans and retained-move replays on 64–511 species-tree nodes use graft scoring when the current budget and candidate inventory cover at least 2,048 placements. The cursor check stops at that threshold. The original 63-node workspace and admission policy still serve small species trees. CLI profiles on 125- and 250-species DNA inputs confirmed ordinary scoring at 2,047 and graft scoring at 2,048 with identical verified endpoints at each cap.

At 500,000 evaluations on eight Shirokane cores, observed elapsed ratios ranged from 1.77× to 2.29× across four target-size DNA and protein cells, with identical final trees, fitted model and likelihood. Three cells had small differences in search work accounting. Peak RSS increased 0.64–10.60 MiB. The 24-species control reproduced exact search work and used 0.03 MiB more peak RSS. Same-candidate checks agreed within 2.27e-12, and each of the three families saved elapsed time at 2,048 placements in all four one-worker pairs. Native Linux Release passed 83/83, macOS Release/reference passed 111/111 after 11 dependency retries, focused ASan/UBSan passed 2/2, and all 560 fresh standing fits passed independent audit. [Measurements and reproduction](validation/dtl-graft-admission-20261206.md)

## December 6 — Experimental DTL SPR graft species limit

Shirokane Release trials widened the 63-node ceiling to 255 and 511 nodes for 125- and 250-species trees. On eight physical cores, fixed-work radius-four DTL placement scoring was 8.33–9.35× faster at 125 species and 5.74–6.39× at 250 species. The 179,960 checked placements agreed within 2.27e-12 log-likelihood units. At the common 500,000-evaluation inference stop, elapsed fell by factors of 1.74–2.40× with identical fitted trees and objectives. Three cells had small differences in the search work breakdown. Peak process RSS increased 1.56–14.88 MiB in the four target-size cells.

Both 250-species families were slower on 256 placements in all four pairs and faster on 1,024. The trial leaves the default at 63 nodes. All three Linux builds passed 83 native CTests each, and the macOS trial completed all 560 independently audited standing fits. [Measurements and reproduction](validation/dtl-graft-species-limit-20261206.md)

## December 6 — 0.1.48-dev delivery

The delivery integrates the large-input inference and memory changes since 0.1.47-dev, including the initial DTLX four-worker fit and LG AVX branch profiles. The CLI and reports read the development version from the CMake project version. The updated README figures reproduced all four checked PDF and PNG outputs. The complex example regenerated its scientific document and static figures exactly, and its HTML viewer exported successfully. The release checks passed 87 macOS native tests, 111 reference-enabled tests, the installed version contract, and 83 Linux arm64 sanitizer tests with leak detection. All 21 original specification hashes matched. The delivery binary reproduced the previous scientific results in 560 fresh standing fits. [Delivery evidence](validation/performance-delivery-048-20261206.json)

## December 6 — Initial DTLX category lanes and prefit LG branch profiles

The eligible Linux x86-64 10,000-copy DTLX initial model fit uses four FreeRate category workers. Observed first-fit wall fell from about 313 to 84 seconds for GTR+R4 and from 377 to 95 seconds for LG+R4, with exact science and no competing-load matches in eight pairs. The GNU Release LG+R4 AVX branch profile saved 3.33–3.55 seconds on the second initial sweep in three load-matched pairs, with about 10% less phase CPU and peak RSS within 4 KiB. The combined native CLI reproduced both ordinary first-fit checkpoints with the LG AVX dispatch confirmed. The product passed 78 GNU and 111 macOS CTests and 560 fresh standing fits. [Measurements and validation](validation/dtlx-r4-initial-lanes-and-lg-avx-20261206.md)

## December 6 — Compact fully missing observations in the Kew4471 176-pattern LG fit

Eligible x86 10,000-tip 176-pattern LG+R4 fixed-branch fits use private missing rows in two independent 88-pattern AVX20 bands. The signed Kew4471 176-column slice took 23.85–25.52% less whole wall over 100 evaluations and used 45.00 MiB less GNU peak RSS in both orders. The fitted model, score, branch tree, trace and independent verification matched. The exact source and width regression passed 78 native and 111 local CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-kew176-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in the two independent TL17 LG bands

Eligible GNU x86 10,000-tip, 184-pattern LG+R4 fits can use private missing-state row padding in the two independent 92-pattern AVX20 banks. On empirical TL17, paired fixed-branch 100-evaluation runs saved 24.04–24.55% elapsed, with 3.00–3.01 MiB higher GNU RSS. Model, Q, branch tree, trace, work and independently verified likelihood matched. Native 78 CTests and the width-92 regression passed. The actual integrated executable passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-tl17-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in two interned 195-pattern LG fitting banks

Eligible 10,000-tip, 195-pattern native x86 LG+R4 fixed-branch fits use private missing-state rows in the 97/98-pattern interned AVX20 banks. On real Kew4757, matching 100-evaluation orders reduced whole wall 27.70–27.84% and GNU peak RSS by 127.50 MiB, with exact fitted state, tree, trace, work and independently verified likelihood. Native 78 CTests, the 97/98 width checks, local 111 CTests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-kew4757-two-fit-row-padding-20261206.md)

## December 6 — Compact fully missing observations in shared three-band LG+R4 fitting

Eligible 10,000-tip, 256-pattern GNU x86 LG+R4 fixed-branch fitting uses private missing-state pads in its existing 85/85/86-pattern shared AVX20 bands. Four quiet native 100-evaluation orders on independent Simulations A and B saved 12.56–13.66% whole wall. GNU peak RSS changed by 0–4 KiB in those comparisons. Fitted model, Q, tree, trace, all ordered captured site and scaling values, work counts and independent score matched. Composed native checks and the integrated Release/reference build passed, including 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-shared-fit-row-padding-20261206.md)

## December 6 — Reuse recipient projections for explicit 256 MiB active DTLX root profiles

Eligible active root-eta profiles can use the existing per-evaluation recipient table with the explicit 256 MiB, 16,384-entry directional cache. Signed 10,000-copy GTR+R4 prefixes fell from 253.36 to 191.80 seconds on Simulation A and from 68.98 to 52.57 seconds on B, with exact trial scores, work and winners. GNU peak RSS rose by 5,472 and 4,172 KiB. The 128 MiB active default and explicit memory policy remained in force. The composed native guard and the integrated Release/reference build verified admission, 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-explicit-256-active-root-projections-20261206.md)

## December 6 — Compact fully missing observations in four LG+R4 fitting banks

The eligible eight-worker GNU x86 LG+R4 fixed-root and fixed-branch fitter stores fully missing observations as compact tips in its four interned AVX20 banks. On Kew4471 (10,000 tips, 472 patterns), two native 100-evaluation whole-process orders fell from 52.90 to 39.84 seconds and from 53.52 to 40.57 seconds. GNU peak RSS changed by −4 and +3,072 KiB. The model, Q, tree, ordered trace, work counts and independent score matched. The composed native build reproduced those scientific outputs and passed the focused test. The integrated Release/reference executable passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-fixed-fit-row-padding-20261206.md)

## December 6 — Directional cache capacity for booked fixed-eta DTLX root sweeps

The fixed-parameter GTR+R4/DTLX CLI can use 256 MiB of directional cache for a fully booked root sweep on 10,000 copies from 1,000 species. Existing 128→256 MiB options reduced matched Simulation B process elapsed from 132–133 to about 55 seconds in both orders, adding about 85.5 MiB peak RSS with exactly matching roots, model, tree and verification. Native checks confirmed the omitted default, a short sweep, the following 32 ordered NNI scores, explicit limits and the application memory plan. The composed native CLI reproduced all 19,998 charges and the exact 256 MiB result. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-booked-root-cache-default-20261206.md)

## December 6 — Parallel changed-rate diagnostics for large eta-zero DTLX fits

Eligible constant-undated DTLX runs with fitted eta zero use four workers on independent changed-rate diagnostic points. Two quiet isolated orders saved about 5.53 seconds, and the matched 10,000-copy GTR+R4 CLI pair took 17.48 → 11.87 seconds in the diagnostic interval. GNU whole wall was 299.49 → 298.99 seconds, and peak RSS rose by 644 KiB. The complete diagnostics, 83,388-evaluation search, tree, fitted model and independent verification matched. Focused native guards and error controls passed. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-parallel-final-diagnostics-20261206.md)

## December 6 — Full-width NNI rechecks with exact missing DNA

The eligible GNU x86 GTR+R4/DTLX ordinary NNI recheck can retain compact fully missing tips in one private 768-pattern BEAGLE owner. The 73 signed contender replays matched all scores and per-site scales. Two quiet timing orders saved 25.42–26.52% of the recheck scope and 289.50 MiB of its GNU peak RSS. The clean native CLI matched the previous 83,388-evaluation endpoint and independently verified tree and scores with 2,796,272 KiB of absolute peak RSS. The native product passed 78 CTests and its added row-padding control passed with the same runtime. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/nni-missing-row-padding-20261206.md)

## December 5 — Four-state GTR root fold for native branch verification

The eligible GNU x86 GTR+R4 dirty branch verifier uses a four-state ordered root fold and skips negligible terms under verified floating-point conditions. Both exact direct orders saved 75.53–76.54 microseconds per root. On the actual Kew4471 first-round A/B, GNU whole wall fell from 211.99 to 207.49 seconds and coordinate verification from 67.71 to 63.14 seconds. The candidate matched model, Q, tree, trace and a fresh independent likelihood. The inverse whole direction was omitted after placement previews. The native build passed 78 CTests. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/gtr-branch-root-arithmetic-20261205.md)

## December 5 — Four resident site blocks for ordinary NNI rechecks

The eligible GTR+R4/DTLX fixed-branch scan can reuse four 192-pattern CPU-4State-Double owners. Across both native replay orders the 73 scores were bitwise exact and peak RSS was 568.50 MiB lower. The complete candidate verified the same final state at 83,388 evaluations and peaked at 2,796,460 KiB. Both whole timing orders missed quiet admission for one arm. The native build passed 78 CTests, the actual integrated-library contender replay, and resource and numerical recovery controls. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/nni-resident-recheck-site-bands-20261205.md)

## December 5 — LG sibling projection reuse across site classes

The eligible GNU x86 LG+R4 branch optimizer reuses a sibling projection for sites in the same exact class at 10,000 taxa, 472 patterns and eight requested workers. Two quiet 4,096-coordinate replays reduced edge-outside time by about 13.2% with exact values, scales and branch scores. In three complete first rounds, the new path reproduced the fitted model, tree and independent likelihood. Load prevented a qualified full-round timing pair. Both native Release builds passed 78 CTests. The integrated Release/reference build passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/lg-sibling-site-representatives-20261205.md)

## December 5 — Windowed eta-zero DTLX incumbent root scoring

The eight-thread constant-undated GTR+R4/DTLX main-stage incumbent search can batch a fully booked eta-zero scan across 12 windows while eta profiling is inactive. The reconstructed Simulation A root phase returned all 19,997 scores and the ordinary near-incumbent fallback exactly, with elapsed of 8.33 → 3.93 and 8.49 → 3.95 seconds across two qualified orders. Peak RSS grew by 57.60–57.79 MiB and phase CPU by about five seconds. The CLI excludes explicit CPU ceilings from this route. Exact partial cancellation and existing prefix controls passed. The whole-CLI timing allocation had zero qualified pairs. The integrated Release/reference build passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-incumbent-eta-zero-windows-20261205.md)

## December 5 — Recipient projection reuse during active DTLX root-eta profiling

Aioi reuses recipient means within one large positive-eta root trial while keeping numerical cache operations in their original order. On native Simulation A GTR+R4/DTLX, two matched two-root prefixes took 67.06 → 52.07 and 66.99 → 52.04 seconds, and an eight-root prefix took 255.62 → 194.91 seconds. Peak RSS rose by about 3.85 MiB. The LG+R4 two-root prefix took 68.13 → 52.83 seconds, with 3.32 MiB additional peak RSS and exact trial scores. The separate independent LG verifier confirmed the returned state. The clean native product passed 78 CTests. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-profiled-root-projections-20261205.md)

## December 5 — Directional DTLX root-cache capacity on two 10,000-copy families

Using the existing 256 MiB root-cache option reduced the fixed-eta root phase by 90.77% on Simulation A and 78.58% on Simulation C, with exact scores and rankings at all 19,997 root placements. GNU peak RSS grew by 76.34–91.50 MiB in the matched one-core trials. A normal GTR+R4/DTLX CLI pair on Simulation A took 264.81 → 54.41 seconds and produced the identical independently verified final state, with 90.00 MiB additional peak RSS. The 192 MiB comparisons showed a family-dependent tradeoff. [Measurements and reproduction](validation/dtlx-root-cache-capacity-20261205.md)

## December 5 — Reuse recipient means across parents of a DTLX candidate

The large positive-eta DTLX candidate scorer reuses recipient means across parents within the same evaluation. Two quiet, exact 128-evaluation GTR+R4 trials on one physical core took 237.86 → 213.80 and 238.53 → 213.78 seconds. A longer matched comparison took 833.51 → 738.85 seconds at 512 evaluations. GTR+R4 peak RSS rose by 3.75 MiB. Two matched 128-evaluation LG+R4 trials took 245.00 → 223.04 and 244.97 → 220.13 seconds, with 4.50 MiB additional peak RSS. The paired scientific results, tree, Q, trace, LRU and independent verification matched at each cap. Native value, collision, allocation-failure and fallback checks passed. The native product candidate passed 78 CTests. The integrated Release/reference executable passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-cross-parent-means-20261205.md)

## December 5 — Fixed-eta recipient projection reuse during DTLX root scoring

The original DTLX root cursor reuses recipient projections within fixed positive-eta scopes. On the registered 10,000-copy, 1,000-species fixture, scoring all 19,997 roots took 318.96 → 236.58 and 318.45 → 237.65 seconds in two quiet native orders. GNU peak RSS rose by 4.50 MiB. Both complete ordered score sets, warm-cache provenance and independent checks matched. Exact native incumbent CLI, allocation refusal and macOS candidate-refinement reachability passed. Both native builds passed 78 CTests. The integrated Release/reference executable passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-fixed-eta-cursor-means-20261205.md)

## December 5 — Repeated eta endpoint scoring in large DTLX root profiles

Four repeated endpoint calls used 6.16 seconds in a measured 66.43-second active GTR+R4/DTLX prefix with 10,000 gene copies. A score-reuse prototype matched all 112 ordered trials through eight roots in each of two warm histories. The change skips cache mutations that can affect the rounding of later roots, so it remains on hold. [Measurements and exactness controls](validation/dtlx-root-eta-endpoints-20261205.md)

## December 5 — Eta-zero incumbent root scoring during DTLX warmup

On Simulation A GTR+R4, an eta-zero table prototype reproduced all 19,997 root scores during the inactive main-stage profile. Replays of the actual incumbent took 8.48 → 1.29 and 8.61 → 1.31 seconds in the root phase and added about 178 MiB peak RSS. Both exceeded the memory gate, and no whole-CLI timing pair qualified. The prototype remains on hold. [Measurements and reproduction](validation/dtlx-incumbent-eta-zero-warmup-20261205.md)

## December 5 — Latest cumulative GTR+R4/DTLX comparison at 10,000 copies

Two sealed Aioi 0.1.47-dev executables from `aff12cd5` and `9db9dc53` ran the same 40-evaluation workload at fixed eta 0.5, root and branches on eight physical cores. 1 of 2 planned orders qualified. The first qualified order ran in 114.69 → 71.15 seconds. Completed runs returned the same tree, model, trace and independently verified likelihood. Both builds passed 78 native CTests. Two separate 128-evaluation jobs remain unpaired and are reported with their activity and omissions. [Measurements and reproduction](validation/cumulative-latest-dtlx-10k-20261205.md)

In a separate all-root auto-eta run, cycle-start `aff12cd5` reached its search wall limit after 43,095 evaluations and 930.27 seconds GNU wall. `edd254a3` reached the configured round limit after 83,388 evaluations and 312.70 seconds GNU wall. Both endpoints passed independent verification. The programs matched exact progress states through the boundary NNI. The completed work and competing-core activity differed at the endpoints, so no whole-process pair qualified. [Auto-eta CLI records](validation/cumulative-dtlx-auto-cli-20261205.md)

In four isolated cold NNI replays from that search, 192-pattern blocks reproduced all 768 site values and the reported likelihood bit for bit. Peak RSS was 2,084.8 → 484.3 MiB. In the diagnostic replay of all 73 ordinary rechecks, the scores remained bitwise exact. Rebuilding the single resident block added 38.15 seconds of scoring time, so that approach remains on hold. Four resident blocks also matched all 73 scores and lowered GNU peak RSS by 568.50 MiB in two isolated warm replay orders. [NNI replay records](validation/cumulative-dtlx-auto-cli-20261205.md)

In an empirical Kew4471 GTR+R4 first-round observer with branches enabled, pruning and final root accumulation accounted for 43.93 and 13.32 seconds of the archived 60.38-second coordinate verification phase. Dispatch outside the worker kernels accounted for 0.82 seconds. An exact root arithmetic shortcut saved 67.54–68.09 µs per root in isolated replay, projecting below the full-run screen. [Kew phase and root replay records](validation/cumulative-kew-integrated-20261205.md)

## December 5 — Packed three-tip rows at shorter LG+R4 widths

GNU x86 LG+R4 branch scoring uses three-tip partial packing at 184 or 195 compressed patterns when the estimated net reduction reaches 128 MiB. Qualified runs on two independent 10,000-tip empirical plant loci used eight physical cores and saved 113.88–131.64 MiB with whole wall within 1.41% of baseline. All 17 completed measured arms preserved exact branch records. Both native builds passed 78 CTests, and an uninstrumented 1,025,241-evaluation topology round reproduced the verified scientific output. The integrated Release/reference executable passed 111 CTests. All 560 standing fits were reverified from exact keys on the same macOS host using the identical executable and runtime from the preceding December 5 panel. [Measurements and reproduction](validation/lg-short-three-tip-packed-clv-20261205.md)

## December 5 — Shared transition preparation in three-band LG+R4 fits

The 256-pattern fixed-branch LG+R4 route shares one bounded, ordered transition tile among three existing native handles. In four qualified 100-evaluation, 10,000-copy Sim A and B orders on eight physical cores, whole elapsed fell by 4.24–5.65 seconds and process CPU fell by 31.27–33.26 seconds. GNU peak RSS changed by −1.50 to +1.50 MiB. All per-fixture scientific outputs and physical operations matched, as did 50,688 binary64 site scores from native readbacks. Both native builds passed 78 CTests. Later-tile allocation failure and fatal-error recovery passed. The integrated Release/reference executable passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/lg-shared-three-band-fit-matrices-20261205.md)

## December 5 — Exact sister-leaf reuse in native x86 structured DTL solves

The GNU x86-64 structured solver reuses identical sibling-leaf quotients in the supported floating-point environment. Both qualified direct orders saved about 2.67 microseconds per complete solve with identical output and memory. On the actual 10,000-copy Sim A GTR+R4/DTLX product, the qualified 128-evaluation pair took 224.30 → 213.63 seconds with equal whole peak RSS and exact independently verified inference. The reverse baseline missed quiet admission. The 512-evaluation work is reported separately with its timing qualifications. Both native builds passed 78 CTests. The integrated Release/reference executable passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/x86-symmetric-leaf-tree-solves-20261205.md)

## December 5 — Packed three-tip partial rows in the Kew LG branch sweep

Eligible GNU x86 shared-root LG+R4 branch scoring can pack three-tip clades using the existing expansion bank at 10,000 taxa and 472 patterns. On the empirical Kew4471 sweep, both activity-qualified orders reproduced 19,986 branch records at 411,251 evaluations. Peak RSS fell by 366.99–370.00 MiB, and whole elapsed took 46.52 → 45.63 and 47.86 → 48.99 seconds. Both native builds passed 78 CTests and all 15 linked controls passed. The uninstrumented production executable passed 78 tests and independently confirmed the registered work and scientific output. The integrated Release/reference executable passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-kew-three-tip-packed-clv-20261205.md)

## December 5 — Capacity-gated live partial slots for shorter GTR fits

Eligible fixed-root scalar GTR+R4 fits reuse live internal partial slots at 512–767 compressed patterns when the actual tree saves at least 512 MiB of partial storage. Both native orders at 100 evaluations matched all scientific outputs and the independent likelihood on the registered 10,000-species TL17 and Kew4757 inputs. GNU peak RSS fell by 594.00 and 664.52–666.00 MiB, and elapsed fell by 0.96–1.13 and 1.75–2.20 seconds. Both native builds passed 78 CTests and all 59 linked controls passed. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/gtr-narrow-fixed-root-partial-slots-20261205.md)

## December 5 — Live internal partial slots in the 1,414-pattern Kew GTR fit

The x86 fixed-branch scalar GTR+R4 fitter now uses the live internal partial plan on both standard four-band widths. Two qualified orders on empirical Kew4471 at 10,000 sequences and 100 fixed-branch evaluations matched the model, tree, trace, work and independent likelihood. Elapsed took 17.83 → 15.47 and 17.43 → 15.04 seconds. Process peak RSS fell by 1677.02–1680.00 MiB. Both 78-test native builds and all 34 linked controls passed, including the all-dense ordinary owner, 768-pattern retention and stable-slot promotion. The integrated Release/reference binary passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/gtr-kew1414-fixed-root-partial-slots-20261205.md)

## December 5 — Live internal partial slots in the 768-pattern GTR fit

The eligible x86 scalar fixed-branch GTR+R4 fit can reuse internal BEAGLE partial slots at 10,000 tips, 768 compressed patterns and eight requested workers. Across qualified Simulation A orders at 100 evaluations, elapsed took 11.38 → 8.88 and 11.47 → 8.84 seconds, with peak RSS lower by 897.00 and 894.00 MiB and exact scientific output and independent sequence likelihood. The native builds passed 78 CTests per arm and the linked suite passed all 27 controls, including promotion to stable IDs for NNI, SPR and branch edits. The integrated Release/reference build passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/gtr-fixed-root-partial-slots-20261205.md)

## December 5 — Uninterned LG fit bands at shorter widths

The x86 fixed-branch LG+R4 fitter uses two private uninterned bands on eligible 10,000-tip inputs with 176–255 compressed patterns under its fixed-root, eight-request and modeled payload checks. The existing 195-pattern route remains separately qualified. On the registered Kew4471 176-pattern slice, the final source took 74.47 → 42.41 seconds at 100 evaluations and GNU peak RSS took 1577.03 → 1498.68 MiB, with exactly matching fitted outputs and independent likelihood. A 255-pattern selection control stayed full-width. Native tests passed 78 per arm and all 22 linked controls. The integrated Release/reference binary passed 111 CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-narrow-uninterned-fit-site-bands-20261205.md)

## December 5 — Nominal x86 structured DTL residual certificate

Eligible GNU x86-64 Release solves can certify their original x87 residual with a bounded binary64 replay. In the eight-core GTR+R4 positive-eta Sim A DTLX 512-evaluation comparison, whole elapsed fell from 934.96 to 822.36 seconds and peak RSS rose 1.49 MiB. Both runs accepted the same NNI and matched all scientific outputs and the independent objective. The composed 40-evaluation pair repeated the gain at 81.01 → 72.98 seconds with equal peak RSS. Native direct tests, native 78-test builds and the exact final product passed. The integrated Release/reference binary passed 111 CTests and the 560 fresh standing fits. The LG two single-arm receipts supply exactness evidence. [Measurements and reproduction](validation/x86-nominal-tree-residual-20261205.md)

## December 5 — Two GTR fit bands at odd compressed widths

The exact eight-request x86 GTR+R4 fixed-branch fitter can use two BEAGLE bands at odd 513–767 compressed patterns under the actual width-weighted compact-tip gate. At 100 evaluations on the registered Sim A and Kew 4757 slices, four qualified native pairs saved 8.62–9.62 seconds of wall with identical model, Q, tree, trace and fresh likelihood. True GNU peak RSS rose about 6 MiB. A fresh composed Kew pair saved 9.37 seconds. Both composed native builds passed 78 CTests and 14 linked controls. The integrated executable passed 111 Release/reference CTests and 560 fresh standing fits. [Measurements and reproduction](validation/gtr-odd-two-band-fixed-fit-20261205.md)

## December 5 — Native sequence frontiers across skipped SPR proposals

The shared-root sequence scorer can reuse dependency state when the same SPR cursor skips scored revisions. Two qualified eight-core TL17 LG+R4 first-round pairs matched all scientific results at 1,025,241 evaluations and reduced whole wall from 238.17 → 228.91 and 236.46 → 225.56 seconds. GNU peak RSS fell 1.05–1.31 MiB. The scorer replaced 377,301,134 full-scan rows with 786,929 frontier rows and preserved numeric matrix and partial counts. Direct LG and GTR checks matched bitwise. Both native builds passed 78 CTests; the integrated Release/reference executable passed 111 CTests and 560 fresh audited standing fits. [Measurements and reproduction](validation/spr-skipped-view-frontier-20261205.md)

## December 5 — Kew 4471 at a shared 450-second search ceiling

On the registered 10,000-species empirical locus, checkpoint `122bf74c` reached higher independently verified sequence likelihoods than goal-start `aff12cd5` at the same 450-second search ceiling. GTR+R4 reached 1,936,591 → 2,948,967 evaluations with a +230.8247 log-likelihood difference and GNU peak RSS 2870.43 → 2680.84 MiB. LG+R4 reached 895,671 → 1,251,617 with a +792.3410 difference and peak RSS 4335.53 → 3316.38 MiB. Both pairs used matched eight-core native allocations and passed the measured activity gates. The original GTR checkpoint missed preview. Its replacement used two fresh arms. [Measurements and reproduction](validation/cumulative-kew-current-matched-wall-20261205.md)

## December 5 — Simulation A DTLX through 512 NNI evaluations

The goal-start `aff12cd5` and checkpoint `d314adb9` builds matched at 512 GTR+R4 positive-eta DTLX evaluations on the registered 10,000-copy, 1,000-species Simulation A family. Whole elapsed took 1249.17 → 908.93 seconds, process CPU 1241.05 → 916.71 and GNU peak RSS 2294.83 → 2167.33 MiB. Both fixed-root runs accepted the same single NNI and returned identical scientific output with fresh verification. The 11,861,143 structured solves took 645.66 → 477.40 seconds. Both eight-core native builds passed 78 CTests. [Measurements and reproduction](validation/cumulative-sim-a-dtlx-512-20261205.md)

## December 5 — Two interned site bands in the 195-pattern LG fit

Eligible eight-request x86 LG+R4 fixed-branch fits at 10,000 taxa and 195 patterns can use two site bands with a shared exact branch-length index. Two qualified Kew 4757 orders took 77.47 → 45.77 and 70.35 → 40.56 seconds at 100 evaluations. Process CPU rose 8.70–9.70 seconds and GNU peak RSS rose 11.71–11.92 MiB. The model, likelihood, tree, trace and fresh verification matched across all four fits. Both native builds passed 78 CTests, seven composed layout and recovery controls passed, and the integrated executable passed 111 Release/reference CTests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-kew4757-195-interned-fit-site-bands-20261205.md)

## December 5 — Simulation A joint inference checkpoint

An eight-physical-core checkpoint comparison of `aff12cd5` and `c3ce6d8d` used the registered 10,000-copy, 1,000-species Simulation A GTR+R4 alignment. DTL at 1,050,000 evaluations took 119.25 → 112.28 seconds with GNU peak RSS 1992.45 → 1871.60 MiB. Fixed-eta DTLX at 40 evaluations took 113.72 → 77.53 seconds with peak RSS 2291.82 → 2165.83 MiB. Each same-host pair matched the fitted model, likelihood components, reconciliation state, tree, search trace and independently verified scores. Both builds passed 78 native CTests in each allocation. [Measurements and reproduction](validation/cumulative-sim-a-joint-20261205.md)

## December 5 — Two site bands in the 184-pattern LG fit

Eligible x86 LG+R4 fixed-branch fits at 10,000 taxa and 184 patterns use two site bands when the actual compact-tip payload meets the gate. Qualified TL17 fits with 100 evaluations matched all scientific records and fresh likelihood. The two orders reduced elapsed from 66.14 → 40.59 seconds and 66.18 → 40.72 seconds. The composed source repeated the result at 65.41 → 40.78 seconds. Across all three comparisons, process CPU rose 11.92–12.54 seconds and GNU peak RSS fell 29.98–52.24 MiB. Native Release CTests and joined recovery controls passed, along with 111 integrated Release/reference tests and 560 fresh standing fits. [Measurements and reproduction](validation/lg-tl17-184-fixed-fit-site-bands-20261205.md)

## December 5 — Data-gated four-band GTR fits at shorter widths

The exact eight-request x86 GTR+R4 fixed-branch fit can use four BEAGLE bands at even 512–766 pattern counts when the actual compact-tip layout meets the payload gate. Two qualified orders on each 10,000-species Kew DNA locus matched the fitted model, tree, trace and fresh likelihood at 100 evaluations. Whole wall saved 4.19–4.46 seconds over the two-band path, CPU rose 1.85–2.53 seconds and peak RSS rose 12.00–13.50 MiB. A fresh TL17 reverse pair replaced the original incomplete enrollment. The integrated source matches the four qualified native timings and passed 111 Release/reference CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/gtr-shorter-four-bands-fixed-fit-20261205.md)

## December 5 — Two site bands for shorter fixed-branch GTR fits

The exact eight-request x86 GTR+R4 fixed-branch fit can use two BEAGLE bands at even 512–766 pattern counts under the existing compact-tip gate. Two qualified orders on each of the 10,000-species Kew 4757 and TL17 DNA alignments matched the fitted model, tree, trace and fresh likelihood at 100 evaluations. Whole wall saved 8.41–9.59 seconds, CPU rose 0.22–0.63 seconds, and peak RSS rose about 6 MiB. A quiet-preview skip in the original 4757 reverse enrollment led to a fresh matched pair using the same runtime. Both native 78-test builds, 111 integrated Release/reference tests, and all 560 fresh standing fits passed. [Measurements and reproduction](validation/gtr-shorter-fixed-fit-site-bands-20261205.md)

## December 5 — Cumulative checkpoint on two additional empirical loci

An eight-physical-core native comparison of `aff12cd5` and `ce36dc15` used two further registered 10,000-species Kew alignments. On locus 4757 GTR+R4 with 585 DNA columns, equal first-round work took 229.36 → 118.90 seconds and peak RSS fell 75.69 MiB. On locus 4691 TL17 LG+R4 with 184 amino acid columns, the matched round took 300.23 → 256.47 seconds and peak RSS fell 516.54 MiB. Both pairs passed activity gates and matched their models, tree, trace, and independent likelihood. All four measurements use the registered round ceiling. Each native Release source passed 78 CTests. [Measurements and reproduction](validation/cumulative-kew-heldout-loci-20261205.md)

## December 5 — Cumulative empirical Kew search checkpoint

An eight-physical-core comparison of goal-start `aff12cd5` and checkpoint `0864e696` repeated the first topology round on the 10,000-species Kew 4471 sequences. GTR+R4 elapsed was 307.59 → 198.91 seconds at 1,318,709 evaluations with peak RSS 2855.73 → 2668.07 MiB. LG+R4 elapsed was 497.89 → 359.94 seconds at 1,181,013 evaluations with peak RSS 4329.70 → 3315.89 MiB. Both pairs passed activity gates and matched the fitted model, tree, trace and independently verified likelihood. Each source passed 78 native CTests. The original LG baseline missed its quiet preview, and both arms of the fresh retry supplied the reported pair. [Measurements and reproduction](validation/cumulative-kew-integrated-20261205.md)

## December 5 — Three site bands in the 256-pattern LG fit

Eligible x86 fixed-branch LG+R4 fits at 10,000 taxa and 256 patterns can use three data-gated site bands with eight requested workers. Each band uses two matrix workers. Both qualified Simulation A orders matched the model, tree, trace and independently verified likelihood at 100 evaluations. Whole wall was 48.28 → 40.51 seconds and 48.09 → 40.10 seconds. The final source repeated the gain at 48.15 → 40.16 seconds. Across the three pairs, CPU time rose 17.91–18.64 seconds and peak RSS rose 9.00 MiB. The native direct checks passed for Simulations A and B, including joined resource errors and the two-band payload fallback. The integrated Release/reference build passed 111 CTests and all 560 fresh standing fits. [Measurements and reproduction](validation/lg-three-bands-fixed-fit-20261205.md)

## December 5 — Four interned site bands for the Kew LG fit

The x86 fixed-branch LG+R4 fit can use four 118-pattern bands on eligible 10,000-taxa, 472-pattern trees with eight requested workers. The capacity gate uses actual compact observations and exact-length transition sharing. Two qualified Kew comparisons with 100 evaluations matched all scientific outputs and reduced whole elapsed from 87.24 to 54.54 seconds and 87.35 to 54.38 seconds. Process CPU rose 13.44–14.99 seconds, and peak RSS rose 16.5–18.0 MiB. The original reverse arms exhausted their quiet previews. The composed Release build passed 78 native tests and joined fallback, along with 111 integrated Release/reference tests and the 560 fresh standing fits. [Measurements and reproduction](validation/lg-four-interned-bands-kew-fit-20261205.md)

## December 5 — Four site bands for the Kew GTR fit

The nonshared x86 fixed-branch GTR+R4 fitter supports four 353/354-pattern bands at 1,414 patterns and eight actual requested workers. On empirical Kew with 10,000 DNA sequences, two qualified 100-evaluation orders matched all scientific results and independent likelihood. Whole elapsed was 26.63 → 23.09 seconds in the forward order and 28.49 → 17.94 seconds in the fresh reverse pair. CPU rose 18.82% and 8.08%. GNU peak RSS rose about 12 MiB. The original reverse candidate exhausted its quiet preview. Native direct controls, both 78-test Release builds, 111 integrated Release/reference tests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/gtr-four-bands-kew-fixed-fit-20261205.md)

## December 5 — Four site bands in fixed-branch GTR fits

The nonshared x86 GTR+R4 fitter can score four independent 192-pattern BEAGLE bands at 768 patterns with eight requested workers. On 10,000 DNA copies in Simulation A, two qualified Intel Xeon orders matched model, Q, tree and independent likelihood at 100 evaluations. Whole elapsed fell from 17.19 to 10.54 seconds and 17.15 to 10.78 seconds. CPU rose 6.38–7.17%, and maximum RSS rose about 12 MiB. A qualified AMD EPYC 9654 pair matched the same scientific results at 22.40 → 16.87 seconds wall, with CPU 38.27 → 46.86 seconds and peak RSS 2,099.84 → 2,111.81 MiB. Exact Sim A/B direct controls verified bitwise scores and joined owner recovery. Both 78-test native builds, 111 integrated Release/reference tests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/gtr-four-bands-fixed-fit-20261205.md)

## December 5 — Four-worker independent DTLX verification

Eligible Intel AVX-512 positive-eta DTLX analyses with eight requested workers use four final-verification workers at large family and species-tree sizes. Simulation A GTR+R4 with 10,000 copies and eta 0.5 matched all scientific outputs at 40 evaluations in both qualified orders. The whole process fell from 84.77 to 79.27 seconds and 84.39 to 78.84 seconds. Final verification saved 4.65–5.02 seconds, and peak RSS stayed within 4 KiB. Both native builds, 111 integrated Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/dtlx-four-worker-final-verification-20261205.md)

## December 5 — Live internal partial slots in fixed-branch LG fits

Eligible x86 sequence-only LG+R4 fits with fixed branches and root reuse internal BEAGLE partial slots while the tree is certified. The ordinary handle retains capacity for stable node IDs when topology or edge scoring begins. The two private fit bands reserve only live slots. On empirical Kew with 10,000 sequences, 472 patterns, eight cores and 100 evaluations, the qualified pair matched all scientific results and reduced GNU peak RSS from 6,167.20 to 3,338.20 MiB. Whole-process elapsed in that order was 91.08 → 87.56 seconds. The reverse order failed its quiet previews before execution. A post-fit NNI control matched all counters and the normal peak range. Both native CTest arms, 111 integrated Release/reference tests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-fixed-root-partial-slots-20261205.md)

## December 5 — Four-worker LG site bands up to 512 patterns

The nonshared x86 fixed-branch LG+R4 fitter can use two site bands across the existing even 256–512 pattern range with four requested numerical workers. The qualified Kew 10,000-protein comparison used 472 patterns and 100 evaluations. Whole-process wall fell from 167.84 to 96.23 seconds, exact results and independent likelihood matched, CPU rose 2.08%, and peak RSS rose 7.49 MiB. An initial attempt completed the parent and omitted the candidate after its quiet preview. The native composition passed 78 CTests with exact owner and fit checks. All 111 integrated Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-four-worker-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Two-worker fixed-branch GTR site bands

Eligible nonshared x86 GTR+R4 fixed-branch fits can use the existing two site bands with two or four requested numerical workers. On the 10,000-copy Simulation A alignment with two pinned cores, the qualified 100-evaluation pair matched the fitted model, tree and independent likelihood. Whole-process wall fell from 30.51 to 16.44 seconds, CPU from 30.33 to 29.49 seconds, and peak RSS rose 6.00 MiB. The reverse pair exceeded the measured activity threshold. Requested-four direct controls and composed Kew 1,414-pattern and recovery checks passed, along with 111 Release/reference tests and all 560 fresh standing fits. [Measurements and reproduction](validation/gtr-two-worker-fixed-fit-site-bands-20261205.md)

## December 5 — Fixed-branch GTR site bands up to 1,536 patterns

The nonshared x86 GTR+R4 fitter can split even 768–1,536-pattern inputs into two equal site bands. On the 1,414-pattern Kew DNA alignment with 10,000 taxa, the activity-qualified 100-evaluation pair matched the model, tree and independent score, with wall 47.41 → 26.36 seconds, CPU 47.06 → 45.73 seconds, and peak RSS about 6 MiB higher. The other order reproduced the scientific result and exceeded the co-load difference threshold. Composed native controls, 111 Release/reference tests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/gtr-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Four-worker site bands in fixed-branch LG fits

Eligible x86 256-pattern LG+R4 fixed-branch fits can use two independent BEAGLE site bands with four requested numerical workers. On 10,000 Sim A protein copies, the composed-source matched pair reduced 100-evaluation wall from 99.92 to 55.34 seconds with identical fitted results and independent likelihood. Process CPU rose 2.78% and peak RSS rose 7.50 MiB. One opposite-order pair on the earlier source met the activity gate and reproduced the wall reduction. Native failure controls, 111 Release/reference CTests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-four-worker-fixed-fit-bands-20261205.md)

## December 5 — Independent site bands in fixed-branch GTR fits

Eligible x86 GTR+R4 fits with 768 patterns can score two contiguous bands concurrently and preserve the globally ordered weighted sum. The activity-qualified comparison on 10,000-copy Sim A matched all results at 100 evaluations with elapsed 30.03 → 16.07 seconds, CPU 29.84 → 28.72 seconds, and peak RSS approximately 6 MiB higher. A second order returned the same result with a baseline outside the activity threshold. Direct A/B checks, native exact failure controls, 111 Release/reference CTests and 560 fresh standing fits passed. [Measurements and reproduction](validation/gtr-fixed-fit-site-bands-20261205.md)

## December 5 — Fixed-branch LG site bands up to 512 patterns

The x86 nonshared LG+R4 fitter can divide even 256–512-pattern alignments into equal bands under the existing ownership and resource gates. On 10,000 Kew protein sequences with 472 distinct patterns, a same-core 100-evaluation pair gave 186.92 → 107.62 seconds wall with identical scientific output and independent likelihood. CPU rose 2.08% and peak RSS rose 5.98 MiB, with higher other-core activity in the candidate window. Direct exact controls include the 235-pattern half-band case and second-handle allocation failure. Both native CTest arms, all 111 Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-larger-fixed-fit-site-bands-20261205.md)

## December 5 — Independent BEAGLE site bands in fixed-branch LG fits

Eligible x86 LG+R4 fits with 256 patterns can score two contiguous site bands in private BEAGLE workspaces and preserve the original ordered weighted root sum. Both eight-core run orders on 10,000 Sim A protein copies returned identical models and verified results at 100 evaluations. Whole elapsed fell 47.82–48.80%, process CPU rose 2.01–2.62%, and peak RSS rose about 6 MiB. The Linux owner-side cleanup controls, 111 Release/reference CTests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-fixed-fit-site-bands-20261205.md)

## December 5 — Cumulative performance on Simulation B

Two eight-core comparisons of `aff12cd5` and `0898823f` on the independent 10,000-copy, 1,000-species Simulation B family matched all fitted models, scores and search outputs within each alphabet. At 500,000 GTR+R4/DTL evaluations, wall was 169.06 → 142.77 seconds and peak RSS 1,582.82 → 1,481.25 MiB. At 481,325 LG+R4/DTL evaluations, wall was 162.83 → 122.81 seconds and peak RSS 2,134.18 → 1,703.77 MiB. Each result accepted one SPR and improved unrooted RF to truth from 120 to 66. Both are fixed-work pairs and both checkpoint windows had higher other-core activity. [Measurements and reproduction](validation/cumulative-sim-b-20261205.md)

## December 5 — Parallel LG transition generation for fixed-branch fits

Large fixed-branch LG+R4 fits on the native x86 nonshared BEAGLE path can generate missing matrices in bounded batches. Matrix publication, pruning and root scoring keep the same order and handle. At 100 evaluations on 10,000 Sim A protein copies, the clean eight-core pair fell from 111.18 to 99.29 seconds elapsed with identical scientific results and independent verification. Process CPU rose 1.14%, and peak RSS remained at approximately 3,469.43 MiB. Both orders of the diagnostic pair reproduced the timing gain. Clean native controls, 111 Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-parallel-beagle-matrices-20261205.md)

## December 5 — Cumulative Kew DNA performance through `fd38edff`

An eight-core fixed-work crossover compared `aff12cd5` and `fd38edff` on 10,000 empirical Kew sequences under GTR+R4. Both completed the first topology round and independent verification at 1,318,709 evaluations with identical fitted models, trees, traces and sequence likelihood. Wall was 325.71 → 215.30 seconds, CPU 531.19 → 549.27 seconds and peak RSS 2,856.75 → 2,666.76 MiB. This pair ran the checkpoint first, with lower other-core activity in its window. Both fresh native builds passed 78/78 tests. [Matched measurements and reproduction](validation/cumulative-kew-dna-20261205.md)

## December 5 — Fixed-width DNA branch profile assembly

The native x86 four-state FreeRate branch path specializes the existing ordered profile assembly. A Kew DNA first-round pair with 1,318,709 evaluations returned identical scores, models, scientific outputs and work at 60,112 edge profiles. Edge outside time fell from 20.47 to 11.97 seconds. Whole CPU rose 0.69%, peak RSS stayed within 0.02 MiB, and elapsed fell 1.32% with lower other-core activity. Both short orders reproduced the stage savings with lower process CPU. Native exact controls, 111 Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/dna-native-profile-assembly-20261205.md)

## December 5 — Ordered AVX categories in LG branch trials

Native x86 LG FreeRate branch profiles can evaluate four categories in AVX lanes while keeping the state sums and scalar reductions in their existing order. On a matched first-round Kew protein pair with 1,181,013 search evaluations, the likelihood and derivative trial phases fell from 33.15 to 18.59 seconds. Whole CPU fell 0.83%, peak RSS rose 1.63 MiB, and observed elapsed fell 5.62% with lower other-core activity in the candidate arm. Both builds returned identical results. The integrated live-profile guard preserved the trajectory in both short run orders, and x86, SIMD-off, 111 Release/reference tests and 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-branch-category-packets-20261205.md)

## December 5 — Parallel verification on long DNA branch paths

Native x86 GTR+R4 branch verification can dispatch long certified paths with up to 1 MiB of additional representative scratch and fewer than 64 compact-observation accesses. Two opposite-order eight-core Kew DNA pairs completed the first topology round at 1,318,709 evaluations and 56,938 branch verifications with identical scientific outputs. Whole elapsed fell by 28.27–33.48% and verification by 56.65–57.81%. Process CPU rose by 5.65–5.66%, and all four peaks were within 4 MiB. Latest-source native short and boundary comparisons, 111 Release/reference CTests and 560 fresh standing fits passed. [Measurements and reproduction](validation/dna-long-path-branch-workers-20261205.md)

## December 5 — Exact zero-length projections in large LG SPR scoring

The pooled x86 radius-four LG FreeRate scorer can reuse the exact identity projection for zero-length branches under the default floating-point environment. In two eight-core Kew first-round comparisons with 1,181,013 evaluations and identical scientific outputs, SPR midpoint scoring fell by 9.90–13.71% and process CPU by 1.20–2.46%. Observed whole wall fell 1.31% in one order and rose 4.98% in the other, alongside recorded occupancy changes. Peak RSS rose by about 2 MiB. The cleaned x86 build reproduced about 10.8% faster first-fill scans with exact ordered scores. Native checked controls, 111 Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-spr-identity-projections-20261205.md)

## December 5 — Cumulative fixed-eta DTLX through `21d30c91`

Eight verified fixed-work runs compare goal-start `aff12cd5` with `21d30c91` on 10,000 copies from 1,000 species at eta=.5 and 40 evaluations. Scientific outcomes matched in both models. Two clean eight-core GTR+R4 pairs reduced whole wall by 26.39–27.07% and process CPU by 19.61–20.33%. A clean LG+R4 pair reduced wall by 25.81% and CPU by 19.03%. Peak RSS fell by 126 MiB in every pair. The separate instrumented GTR pair reproduced 842,746 structured solves while reducing their inclusive time from 45.919 to 35.365 seconds. [Paired measurements and reproducibility](validation/cumulative-dtlx-10k-20261205.md)

## December 5 — Binary64 snapshots for structured DTL solves

The structured solver reuses extended-precision elimination scratch and snapshots the original RHS in binary64. Two opposite-order 10,000-copy GTR+R4/DTLX pairs at fixed eta=.5 and 40 evaluations reproduced scientific output, all 842,746 structured solves and all cache fields. Wall fell by 4.03–4.08 seconds and CPU by 3.88–3.98 seconds, with peak RSS within 1.08 MiB. An ordinary GTR+R4/DTL guard reproduced scientific results at 1,050,000 evaluations and lowered direct solve time from 46.68 to 42.29 µs per call. Its peak RSS rose by 19.65 MiB. The checked x86 and AArch64 replays, exact memory and rate-cache guards, 111 Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/tree-transfer-typed-rhs-20261205.md)

## December 5 — Kew throughput under a shared search wall ceiling

Two opposite-order empirical Kew LG+R4 pairs shared a 450-second search wall ceiling. With the long-path branch verifier, Aioi completed 14.28–15.42% more evaluations, completed one topology round in both orders and improved the independently verified sequence log likelihood by 137.885–145.411. All four fits ended at the wall ceiling and passed final verification. In a separate exact first-round pair, the start-of-cycle `aff12cd5` and the `9da929a6` checkpoint reproduced the model, scores, tree and trace at 1,181,013 evaluations. Wall fell from 530.26 to 395.02 seconds and peak RSS from 4,329.65 to 3,316.50 MiB. [Matched-wall and equal-work evidence](validation/lg-kew-matched-wall-20261205.md)

## December 5 — Terminal work in the structured DTL solve

The structured solver materializes terminal doubles and checks terminal residual equations when their parent produces the needed incoming values. On three eight-core 10,000-copy DTLX pairs at fixed eta=.5 and 40 evaluations, process CPU and wall fell by approximately six seconds, with identical scientific outputs and all 842,746 structured solves and cache fields. The ordinary 1,050,000-evaluation GTR+R4/DTL controls matched scientific results and had lower process CPU. Direct profiled solve time fell from 53.09 to 46.06 microseconds per call. Native x86 checked numerical replays, active Linux AArch64 binary128 enclosure and scalar fallback controls, 111 integrated Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/tree-transfer-leaf-fusion-20261205.md)

## December 5 — Cumulative 10,000-tip comparison through `8207db0d`

Twelve eight-core native benchmark runs compare the cycle-start `aff12cd5` with `8207db0d` at fixed work. The runs reproduced the scientific results for Sim A GTR+R4/DTL and fixed-eta DTLX, and the empirical Kew LG+R4 first round. Kew peak RSS fell by 23.35% and CPU by 13.36–13.43%. DTLX wall fell by 17.30–17.79% and peak RSS by 5.50% at 40 evaluations. GTR+R4/DTL peak RSS fell by 83–86 MiB, with observed wall changes in opposite directions as host activity varied. [Matched conditions, outcomes and receipts](validation/cumulative-10k-checkpoint-20261205.md)

## December 5 — Parallel verification on long LG branch paths

The native x86 LG FreeRate verifier can dispatch existing pattern-band workers on long certified branch paths when both pin banks have room. In both orders of a clean eight-core Kew 10,000-sequence LG+R4 crossover, the first 1,181,013 evaluations reproduced the registered model, scores, tree, trace and work counts. Branch verification fell by 64.14–67.78%, whole wall by 23.97–24.84%, process CPU rose by 3.32–3.76% and peak RSS changed by +2.94 and −5.34 MiB. Short clean latest-source and simulation guards matched. Fourteen asserted native controls, 111 Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-long-path-branch-workers-20261205.md)

## December 5 — Directional prefixes of evaluation-capped DTL root scans

Candidate refinement can use the existing directional scorer for a near-full GTR+R4 DTL root prefix under an explicit evaluation ceiling. Four paired 10,000-copy cases reproduced the model, scored and attempted counts, stopping point, tree, trace and independent verifier. At 1,050,000 evaluations, the 18,463 requested roots were scored in order with their full dependency closure. Root scoring fell from 20.08 to 13.02 seconds, process CPU from 448.53 to 443.69 seconds and peak RSS rose 0.39 MiB. An isolated direct prefix probe matched every score bit. The asserted native boundary checks passed, both time-ceiling guards reproduced scientific output with zero new prefix work, and Release/reference passed 111 tests and 560 fresh standing fits. [Measurements and reproduction](validation/dtl-capped-root-prefix-20261205.md)

## December 5 — Compact DNA internal site representatives

The bounded native four-state FreeRate likelihood stores internal representative indices in a 16-bit slab and widens them for the existing branch kernels. Three eight-core GTR+R4/DTL comparisons on 10,000 copies reproduced scientific outputs at 1,050,000 evaluations and reduced matched branch RSS by 44.13–44.25 MiB. Whole-process peak RSS fell by 28.68–163.84 MiB. Wall changes varied with run order and selected-core activity, and process CPU rose by 0.16–0.55%. The native LG+R4 guard matched scientific outputs and peak RSS within 0.02 MiB after rounding. Checked native probes, 111 Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/dna-narrow-native-representatives-20261205.md)

## December 5 — Packed LG cherry partials

The native shared-root LG workspace stores one conditional row per exact site class for qualifying cherries. Two eight-core Kew 10,000-sequence LG+R4 comparisons reproduced all scientific output at the first-round boundary of 1,181,013 evaluations. Peak RSS fell by 790–791 MiB (19.2%) and elapsed time grew by 0.52–1.42%. The 1,050,000-evaluation GTR+R4/DTL control matched scientific output and had mixed elapsed changes by order. Integrated first-fit guards also matched the scientific results. Five checked native probes, 111 Release/reference CTests and all 560 fresh standing fits passed. [Measurements and reproduction](validation/lg-packed-cherries-20261205.md)

## December 5 — Reuse of X1 parent recipient projections

Large native positive-eta candidate evaluations can reuse recipient mean vectors across X1 rotations within one parent. Three eight-core GTR+R4/DTLX comparisons on 10,000 gene copies reproduced all scientific results at 40 evaluations and fixed eta=.5. Whole elapsed time fell 10.77–11.70%, near unchanged peak RSS. Ordinary GTR+R4/DTL outputs matched in both orders. The comparable-load GTR guard had similar elapsed time and a late RSS increase of 122.59 MiB. Repeated runs of an unchanged executable showed approximately the same late RSS variation. Release/reference passed 111/111 tests and all 560 fresh standing fits matched. [Measurements and reproduction](validation/dtlx-parent-recipient-projections-20261205.md)

## December 5 — Reuse of inside projections in LG edge profiles

The native internal-edge profiler reuses inside spectral projections across exact site classes for eligible LG models with four effective rate slots. A Kew 10,000-sequence LG+R4 first-round pair reproduced all 1,181,013 evaluations and reduced the edge-outside phase from 53.48 to 45.95 seconds and whole elapsed time from 501.89 to 491.86 seconds. On a 10,000-copy LG+R4/DTL simulation, the phase fell from 19.00 to 16.42 seconds and whole elapsed time rose from 172.44 to 186.19 seconds as parameter-fit elapsed time increased. Both capped LG runs and both reordered GTR+R4/DTL controls matched scientific outputs. Release/reference passed 111/111 tests and all 560 fresh standing fits reproduced the preceding scientific records. [Measurements and reproduction](validation/lg-edge-projections-20261205.md)

## December 5 — Compact DNA tip masks in native site classes

The bounded native four-state FreeRate path uses compact tip masks directly when building an internal node's site classes. The same first occurrences and taxon dependency tokens drive the pruning and cache. Two eight-core GTR+R4/DTL runs on 10,000 gene copies from 1,000 species matched all tested output and work at the 1,050,000-evaluation ceiling. Peak RSS fell by 57.62–61.48 MiB. Elapsed time grew by 0.97% in one order and fell by 7.81% in the other. The direct LG+R4 guard reproduced the scientific results and the first branch memory checkpoint. Both native Release builds passed 78/78 tests, the macOS Release/reference build passed 111/111 tests and all 560 fresh standing fits reproduced the preceding scientific records. [Measurements and reproduction](validation/dna-compact-tip-masks-20261205.md)

## December 5 — Pooled LG+R4 SPR half-edge matrices

The large radius-four LG+R4 scorer retains original half-edge matrices for the current cut batch, reuses its overlap with the next batch and uses the existing identity for exact zero-length edges. At equal work on eight Shirokane cores, the final pool lowered peak RSS by 219–222 MiB on 10,000 gene copies mapped to 1,000 species, with identical likelihoods, trees, traces and work. Whole wall went down in one arm order and up in the other. The exploratory pool lowered peak RSS by 222–224 MiB in the 10,000-sequence Kew first-round comparisons. Both workloads stopped at the specified search boundaries. The deep-tree UBSan and retry checks matched, Release/reference passed 111/111 tests and all 560 fresh standing fits reproduced the preceding scientific records. [Measurements and reproduction](validation/lg-spr-half-matrices-20261205.md)

## December 5 — Parallel final DTLX verification at positive eta

Large constant-undated DTLX infer runs can use two final dense verification workers at positive eta while retaining the original eight-node X1 batches. CPUs with the existing paired backward solve retain one worker. On 10,000-copy GTR+R4 at fixed eta .5 and the 40-evaluation ceiling, four Intel and Apple pairs returned exact outputs and cut verification wall by 7.37–8.45 seconds. The EPYC control retained its original paired solve and exact output. Release/reference passed 111 CTests, the focused ASan/UBSan checks passed, and all 560 fresh standing fits matched. [Measurements and reproduction](validation/dtlx-final-positive-eta-20261205.md)

## December 5 — Parallel final DTLX verification at eta zero

Large constant-undated DTLX infer runs can use the existing four-worker dense verifier when final eta is exactly zero and no explicit memory limit applies. Eight GTR+R4 and LG+R4 pairs on 10,000 gene copies and 1,000 species returned identical trees, traces, models, work and independent scores at their 240-evaluation ceiling. Verification was 2.95–4.09 seconds faster, whole wall fell 1.64–4.92 seconds, and peak RSS increased 7.50–13.22 MiB. One-worker, explicit-memory and positive-eta controls retained their original dispatch. Release/reference passed 111 CTests, native ASan/UBSan passed 82, and all 560 fresh standing fits matched. [Measurements and reproduction](validation/dtlx-final-eta-zero-20261205.md)

## December 4 — Parallel full-pattern fixed-tree LG+R4 fits

The native eight-worker LG+R4 fitter can split a balanced tree at one subtree while sharing the full pattern-class layout. Unsuitable cuts retain the existing two-band implementation. Two paired 705,000-evaluation DTL searches on 10,000 copies reproduced the fitted model, tree, scores and accepted trace, with an 8.1% median elapsed reduction. The Kew 4471 sequence-only first round reproduced all 1,181,013 evaluations and outputs, with wall time 528.45 → 524.38 seconds and CPU 942.69 → 834.44 seconds. The combined Release/reference build passed 111 tests and reproduced all 560 fresh standing fits. [Reproducible fit and search evidence](validation/lg-fixed-model-frontier-20261204.md)

Two reversed 300-second LG+R4/DTL crossovers on the same frozen simulation both reached the wall limit and returned independently verified endpoints. The selected build completed 8.63–10.57% more evaluations, raised the terminal joint log likelihood by 53.95 units and lowered unrooted RF to the generating tree from 58 to 50 on both hosts. All four processes finished in 308.69–309.10 seconds including final verification and reporting. [Matched-wall measurements](validation/lg-fixed-model-frontier-20261204.md#300-second-lgr4dtl-search)

## December 4 — Conditional DTLX roots at positive eta

Constant undated DTLX can evaluate positive-eta root likelihoods from dense directional inside values, preserving the independent solver's ordered X1 mixture. On OG0000042, all 1,001 scores and weights matched and both 256-draw support reports agreed. The AMD EPYC conditional pair took 11.78 and 4.51 seconds at about 81 MiB peak RSS. The positive-eta 10,000-copy probe returned all 19,997 weights in 143.20 seconds and matched each of three independently rescored roots. The combined CLI still used the sampler preflight to skip root weighting when its mixed-root support was guaranteed unavailable. Release/reference passed 111/111 CTests and all 560 standing fits matched. [Measurements and reproducibility](validation/dtlx-positive-eta-roots-20261204.md)

## December 4 — DTLX support above the sampler limit

For feasible constant undated DTLX, the CLI skips internal mixed-root weights when every root would exceed the existing sampler expression limit and root diagnostics and evidence are unrequested. The sampler still supplies the unavailable report, and the analytic-empty loss fallback retains mixed conditioning.

On the 10,000-copy eta-zero simulation, the complete Stage A pair went from 37.61 to 9.99 seconds with identical native and support outputs. The eta=.5 and event-only mixed baselines remained in root support at the 180-second watchdog, while the candidate completed in 30.96 and 25.55 seconds with the existing sampler outcomes. Explicit root diagnostics and boundary controls matched. The combined build passed 111 reference-enabled tests and 560 fresh standing fits. [Measurements and reproduction](validation/dtlx-unavailable-support-20261204.md)

## December 4 — DTLX conditional roots at eta zero

Constant undated DTLX uses the independent dense directional scorer for conditional root likelihoods when the final eta is zero and the directional workspace fits. On OG0000042, all 1,001 likelihoods and weights and both 256-draw support reports matched on Apple M2 Max and GCC/Xeon. The Xeon conditional pair took 3.79 and 2.04 seconds, with 78 MiB peak RSS in both arms. On the 10,000-copy simulation the candidate computed all 19,997 root weights. Three independently rescored roots matched exactly. The subsequent sampler reported the existing event-decision expression ceiling. Release/reference macOS passed 111/111 CTests, both GCC arms passed both focused checks, and the standing comparison passed all 560 fits. [Measurements and reproducibility](validation/dtlx-eta-zero-roots-20261204.md)

## December 4 — X1 inside-row lifetime

Large-tree lazy X1 evaluation releases a grandchild's temporary inside row after its final use in the current node's rotations. The change applies at positive eta with at least 511 species-tree nodes and 8,191 gene-tree nodes. The shared caches retain their own row owners.

On the 10,000-copy GTR+R4 DTLX simulation at fixed eta=.5, the paired Release runs used 40 evaluations and returned identical trees, fitted state, scores, search traces and cache counts. Whole-process peak RSS fell from 2,291.84 to 2,165.84 MiB, and elapsed time went from 114.90 to 113.45 seconds in this pair. Both outputs were independently verified at the evaluation cap. The 240-evaluation fitted control returned eta=0 and matched outcomes. All 24 fixed-tree checks agreed on likelihood and cache/solver counts, all 111 reference-enabled CTests passed, and all 560 fresh standing fits matched. [Measurements and reproducibility](validation/x1-memo-lifetime-20261204.md)

## December 4 — Reuse of LG+R4 branch projections

On large AVX protein alignments with at least 384 patterns, native branch verification can reuse the unchanged child's matrix projection. On Kew 4471 the selected build reduced verification time from 217.25 to 183.33 seconds and whole-process time from 563.55 to 548.66 seconds at the same fixed work. The independent branch replay matched all 50,563 ordered verifications. All 111 Release/reference CTests and 560 fresh standing comparisons passed. [Large FreeRate validation](validation/batched-dtl-roots-20261204.md)

## December 4 — Parallel scoring in large DNA DTL root scans

Large GTR+R4 DTL root scans compute ready directional and root joins with private worker backends. The 10,000-copy simulation reproduced all six fixed-work endpoints and traces. Relative paired elapsed time fell 10.2% for the process and 54.5% for root scoring at the medians. The Release build passed 111 reference-enabled tests and all 560 fresh standing fits. [Large FreeRate validation](validation/batched-dtl-roots-20261204.md)

Three paired 30-minute GTR+R4 searches reproduced their final joint scores and RF to truth. They reached the same earlier branch-sweep objective 235–370 seconds sooner. The empirical orthogroup batch completed seven normal fits per eight-fit allocation in all three worker layouts. Four two-thread fits reached all seven in about 70 minutes, compared with 94–96 minutes for eight one-thread fits. In all six allocations the 1,149-copy LG+R4 DTL fit reached the 7,500-second ceiling. [Equal-wall and throughput results](validation/batched-dtl-roots-20261204.md#eight-core-orthogroup-throughput)

## December 4 — 0.1.47-dev performance delivery

The delivery procedure passed 87 native Release tests, 111 reference-enabled tests, the installed version contract and 87 sanitizer tests. All 21 original-specification hashes matched. The 560 fresh standing fits reproduced the previous scientific records and independent RF values. The release source contains the prior unpublished FreeRate, DTL and DTLX optimizations plus synchronized version strings. [Delivery evidence](validation/performance-delivery-047-20261204.json)

## December 4 — Parallel FreeRate branch rescoring and faster DNA reconciliation search

Native x86 branch verification assigns site pattern ranges to persistent workers. Each range recomputes the edited branch's dependency path and the coordinator sums it in the existing pattern order. Large four-state FreeRate DTL searches can reuse directed inside likelihoods across a complete root scan. Each row is released after its final consumer. Close root candidates receive ordinary rescoring. Medium four-category FreeRate DNA DTLX profiles evaluate already prescribed eta seeds in private workers before the standard serial refinement.

At fixed work on 10,000 gene copies from 1,000 species, the production build reduced median paired elapsed process time by 25.0% on GTR+R4 and 10.1% on LG+R4. All six pairs agreed on work counts, likelihood components, fitted parameters, accepted-search trace, tree and branch lengths. The Kew sequence-only first-round pairs agreed in both models, with a 5.4% elapsed reduction on DNA and a 2.3% increase on protein. All eight 30-minute simulation runs returned independently verified partials with the same final likelihood and RF within each model. In the 502-copy empirical DTLX convergence runs, the eta prototype reduced the median paired DNA time by 5.9% and reproduced all endpoint outputs. The two protein pairs had opposing elapsed changes. All eight DTL and eight DTLX controls reached their own stopping criteria. The final Release/reference suite passed 111 tests and the standing comparison verified all 560 fits. [Run details, exact software identities and validation](validation/branch-root-eta-20261204.md)

## December 4 — Parallel site preparation for large radius-four SPR

Native large-tree GTR+R4 and LG+R4 SPR scoring now prepares independent site ranges in parallel. The scorer reconstructs the unprojected sibling row from existing child likelihoods and keeps only the projected rows for reuse across cuts. Parallel preparation finishes before ordered candidate scoring. The existing four-category eligibility and protein AVX gate apply.

The six fixed-evaluation Shirokane pairs reproduced scores, candidate order, fitted parameters, trees and branch lengths. The median elapsed time fell 4.3% on GTR+R4 and 9.5% on LG+R4, while peak RSS fell 42 and 97 MiB. The eight 30-minute runs returned independently verified endpoints. The Kew first-round pairs reproduced their outputs, and the OG0000042 DTL and DTLX controls reached their respective stopping rules. The Release build passed 111/111 reference-enabled checks, and the focused ASan/UBSan and GCC checks passed. The standing five-method comparison passed all 560 fits and the independent audit checked 1,120 RF values. [Runs and evidence](validation/spr-workspace-preparation-20261204.md)

## December 4 — Transposed rooted NNI reconciliation scoring

Eligible large positive-transfer DTL scans evaluate rooted NNIs with the existing transposed SPR workspace. On Shirokane, the two GTR+R4 and two LG+R4 comparisons reproduced their exact fitted outputs. End-to-end times fell by approximately 6–12%. The direct fixed-tree check covered 19,996 moves per alphabet with a maximum DTL discrepancy of 2.19 × 10⁻¹¹. Both matched whole-search FreeRate profile pairs returned the same result, and directional cache retention slightly increased root-scoring time. The combined Release/reference, focused sanitizer and GCC checks passed. [Measurements and reproducibility](validation/large-rooted-nni-20261204.md)

## December 4 — Batched radius-four sequence scoring

On eight Shirokane cores, the compact DNA batch reduced 760,000 GTR+R4/DTL evaluations from 366–376 to 200–212 seconds. The AVX protein batch reduced 705,000 LG+R4/DTL evaluations from 361–362 to 262–282 seconds. All four production pairs returned the same fitted trees, parameters, traces and likelihoods. In four separate 30-minute DNA runs, the compact prototype reached 4.44 million evaluations and RF 34 to the generating tree. The original build reached 2.43 million and RF 48. The improved endpoints gained 2,872.45 joint log-likelihood units. On the 10,000-species empirical Kew DNA locus, the new build completed the first topology round in 385 seconds. The original reached its 900-second search limit earlier in the round and returned a sequence score 119.05 units lower. The 111 Release/reference checks and the standing five-method suite completed. [Measurements and reproducibility](validation/large-radius4-sequence-20261204.md)

## December 4 — Zero-transfer final verification

The independent final verifier now certifies the zero-transfer branching process through a shifted positive witness in species postorder. On the original 1,999-node species tree with the rates captured from a failed 10,000-copy GTR+R4 run, the old binary exited 2 and the new binary returned a verified result at its requested evaluation limit. The independent dense likelihood matched the search score exactly. Release/reference passed 111/111. The new regression passed under ASan/UBSan and under GCC on Shirokane. [Reproduction, numerical scope and common comparison](validation/zero-transfer-final-verification-20261204.md)

## December 3 — Balanced SPR scoring and dense subcritical certificates

On the 10,000-copy simulation, the unrestricted DTL scoring command went from 9.11 to 2.90 s on eight selected Shirokane cores, with all 98,304 ordered scores identical. The radius-four control measured 3.09 and 3.08 s. Four adaptive CLI pairs returned identical fixed-budget results through radius four. Four branch-fixed unrestricted CLI pairs had identical scores and trees at the same 720-second search ceiling. DNA SPR candidate counts increased by 2.4–7.1%, and protein counts changed by −1.8% and +17.5%. The independent subcriticality proof recovered 11 additional certifiable dense test matrices with the original margin. Release/reference 111/111, ASan/UBSan 87/87 and targeted GCC 2/2 checks passed. The combined build also completed the standing five-method suite. [Measurements, archive coverage and numerical limits](validation/spr-worker-load-20261203.md)

## December 3 — Skipping zero leaf multiplicity terms in DTL verification

Four matched one-core 10,000-copy GTR+R4/DTL root reports finished 3.6–7.1% sooner when the independent join skipped zero log-factorial corrections. All 19,997 root records, scores and counters agreed. [Native comparisons, output checks and scope](validation/sparse-observation-multiplicities-20261203.md)

## December 3 — Matched real 502-copy DTL searches and additional topology controls

On Triphyophyllum OG0000042 (502 gene copies, 24 species, 1,503 nucleotides), Aioi's joint GTR+R4/DTL search with the adaptive stopping policy took 174.93 and 188.59 seconds on two eight-core Shirokane allocations. GeneRax took 195.37 and 282.24 seconds on those same allocations. All four programs reached their native stopping rule. After independent sequence profiling and common DTL rescoring, the Aioi topology scored 9.16 log units higher in both comparisons. [Direct matched comparison and protein inventory](validation/integrated-og502-dtl-20261203.md)

On independent 10,000-copy protein simulations, prioritizing compatible NNIs improved the capped objective by 404.26 and 404.97 units. RF distances to the generating genealogies fell from 230 to 0 and from 212 to 180. In the 502-copy Kew holdouts, effects depend on the starting tree. [Complete and outstanding paired searches](validation/ten-thousand-nni-first-20261203.md) [Direct Kew comparison with IQ-TREE](validation/kew502-eight-core-direct-20261203.md)

## December 3 — Two-tile backward substitution on EPYC Genoa

Ten-thousand-copy all-root wall time fell 5.9–13.3% in four same-allocation EPYC comparisons. Restricting the kernel to AMD family 25, model 17 kept the existing Xeon path. Three Xeon timings differed by at most 1.4% and one was 14.0% slower. All scientific outputs and work counters matched. [Native comparisons, output checks and scope](validation/hardware-specific-dense-backward-20261203.md)

## December 3 — Reusing the sequence memory allowance during the conditional-root report

With 4–6 GiB application limits, four 10,000-copy GTR+R4/DTL fixed-tree evaluations emitted all 19,997 conditional roots in 58.93–70.52 seconds. The previous build reached the 180-second watchdog on all four matched allocations. Scores, weights and rooted trees agreed with the unrestricted reference. [Native comparisons, output checks and scope](validation/phase-memory-conditional-roots-20261203.md)

## December 3 — experimental fixed-mean FreeRate weight update

Two additional full scorer evaluations improved a cold fixed-tree fit on real 10,000-tip Kew DNA by 120.115690 log units. On the same data in ordinary branch-optimizing topology searches, the dedicated eight-core comparisons produced identical DNA and protein trees, branch lengths, coefficients and trace files. Both returned their original likelihoods after one round. Direct post-search reweighting gained 0.002446 on DNA and 0.001050 on protein. The general inference method retains its existing fitting rule. The experiment passed the five-method comparison and release, sanitizer and Linux tests. [Empirical runs, numerical controls and reproducible experimental patch](validation/fixed-mean-r4-weights-20261203.md)

## December 3 — One and eight workers on the complete conditional-root report

On 10,000 copies the current fixed-topology GTR+R4/DTL report took 46.96 / 42.97 and 46.99 / 43.80 seconds with one / eight workers on paired Shirokane allocations. All 19,997 root records agreed. These capped commands cover verification and report generation without topology exploration. [Per-process measurements](validation/ten-thousand-root-report-thread-scaling-20261203.md)

## December 3 — unrestricted SPR screening on two independent Kew loci

On published starting trees with 502 single-copy species, screening additional regrafts on 128 sites increased wall time in all four eight-core searches. IQ-TREE fixed-topology refits improved by 26.02 and 25.27 log units for DNA and protein on locus 4691 and fell by 44.57 and 7.54 on locus 4757. All eight searches reached the practical stopping condition. [Matched runs and preregistered species selection](validation/independent-kew-502-search-20261203.md)

## December 3 — fixed-tree FreeRate probabilities on very short branches

The compact GTR+R4 and LG+R4 model fitter recovers finite likelihoods on positive subnormal branches and preserves zero probability for incompatible states on zero-length branches. All six empirical 502-tip and 10,000-tip fits retained their original coefficients, likelihoods and evaluation counts. Independent pruning covered 4,608 site/category probabilities and 1,120 exact zeros. The actual source passed 110 release/reference, 86 sanitizer and 77 Linux tests, plus the 560-fit standing comparison. [Numerical bounds, six empirical fits and validation](validation/fixed-tree-r4-numerics-20261203.md)

## December 3 — DTL scoring across large SPR neighborhoods

Eight-core joint inference on 10,000 copies and 1,000 species took 249.94 / 218.72 and 247.15 / 217.46 seconds before / after for GTR+R4. The LG+R4 pairs took 319.54 / 283.14 and 344.20 / 311.58 seconds. All four comparisons reached the same evaluation cap with equal fitted models, scores, trees and accepted-move traces. [Native comparisons, output checks and scope](validation/batched-spr-reconciliation-20261203.md)

## December 3 — Conditional-root scoring within an explicit memory limit

On 502 Triphyophyllum copies, all 1,001 conditional-root scores agreed across 24 paired comparisons. Under a 256 MiB cap, GTR+R4/DTL took 2.231 seconds before and 0.192 seconds after. With 10,000 copies and an 8 GiB budget, the new code completed all 19,997 outputs in 73.33 and 77.18 seconds. The previous implementation timed out at 180 seconds on both allocations. The completed reports matched the verified unbounded result. [Native comparisons, output checks and scope](validation/memory-limited-conditional-roots-20261203.md)

## December 3 — fitting compatible NNIs before distant cuts

An experimental order of topology moves improved the objective in 6/6 limited 10,000-copy searches. On held-out simulated protein A it gained 231.70 joint log units and reduced RF to the generating tree from 186 to 150. On real Kew protein the native gain of 19.12 fell to 0.001 after independent fixed-coefficient branch fitting. All 21 IQ-TREE profiles completed. Comparisons used bounded adaptive searches on a shared Mac. The six-pair follow-up includes independent 502-species inputs. [Native and independent endpoints](validation/ten-thousand-nni-first-20261203.md)

## December 3 — AVX-512 forward substitution on large species trees

A guarded eight-lane forward solve reduced single-core wall time for the full 19,997-root GTR+R4/DTL report on 10,000 copies from 50.98 to 46.77 seconds and from 52.34 to 49.87 seconds with sidecars. Output and work agreed in both paired runs. It activates at dimension 1,024 with AVX-512F. [Native measurements and dimension checks](validation/large-dense-forward-20261203.md)

## December 3 — certified residuals on repeated-coefficient matrix rows

For the independent verifier on 10,000 copies and 1,000 species, certifying repeated-coefficient rows reduced full conditional-root evaluation from 59.64 to 47.97 seconds, and from 58.88 to 48.42 seconds in the reverse-order sidecar comparison. All 19,997 root outputs and score components agreed. Both compilers sent every one of 118,415 failing test lanes back to ordered dense calculation. The integrated build passed 110 release/reference tests, 86 sanitizer tests, 77 GCC tests and all 560 common fits. [Native runs, numerical bounds and failure tests](validation/certified-dense-row-residuals-20261203.md)

## December 3 — reusing IQ-TREE coefficients at a supplied starting tree

For Kew D2HGDH DNA on eight Shirokane cores, supplying the donor IQ-TREE frequencies, exchangeabilities and FreeRate parameters reduced adaptive Aioi search time from 141.23 to 115.03 seconds, with identical shared-coefficient topology scores. Across three donors on one core, two paired runs improved and one slowed. The same node-bc30b donor reproduced all scientific outputs at one and eight workers. All eight searches and 16 independent IQ-TREE checks completed. [Individual times, endpoints, stops and CPU use](validation/kew502-iq-model-starts-20261203.md)

## December 3 — vectorized independent dense solves

For the 10,000-copy family C across 1,000 species with GTR+R4/DTL, ordered AVX reduced single-core evaluation with all 19,997 conditional roots from 196.74 to 60.09 seconds on Shirokane. With two additional JSON outputs the reversed pair took 198.21 and 69.40 seconds. All reported roots, weights, scores, ordered Newicks and work counters matched. The Triphyophyllum 502-copy DL/DTL study completed 32 paired fixed-tree measurements across both alphabets and root-output settings. The integrated source passed 110 release/reference, 86 sanitizer and 77 GCC tests. [Fixed-tree timings, matrix checks and ordinary-search scope](validation/ordered-dense-solves-20261203.md)

## December 3 — reciprocal initial trees on Kew D2HGDH

On the same IQ-TREE 502-species DNA starting tree, the radius-four Aioi search gained 0.39 log units and single-start adaptive SPR gained 165.76 when IQ-TREE independently fitted branch lengths at common GTR+R4 coefficients. The adaptive run from the published protein tree scored 38.99 LG+R4 units above the best of three IQ-TREE replicates on protein. The default radius-four protein run reached its two-hour wall ceiling. All 63 fixed-topology checks completed. The restarted runs on the shared Mac and the original eight-core Shirokane searches have distinct timing conditions. [Reciprocal searches, branch-length controls and pairwise RF distances](validation/kew502-reciprocal-search-20261203.md)

## December 3 — model fitting on 502-tip DNA and protein alignments

On the Triphyophyllum orthogroup and Kew D2HGDH locus, subtree site-pattern classes gave a median 5.64× wall speedup for 96-evaluation model fits using four workers on the shared Mac. Four simultaneous finite-difference models gave a median 2.27× speedup at the 96- and 400-evaluation ceilings. The finite-difference trial preserved every model, tree with lengths, score and trace in 16 native three-round comparisons, with up to 2.70× peak memory. The class trial preserved the unrooted topology in eight comparisons and changed the objective by up to 0.00000631. Full-search and dedicated-core comparisons have separate registrations. [Empirical fit and whole-process measurements](validation/medium-freerate-fitting-20261203.md)

## December 3 — progress estimates during repeated NNI scans

On four 10,000-copy FreeRate searches, using the measured distribution of work along the preceding completed NNI pass reduced second-pass median ETA error from 2,562–2,694 seconds to 2–13 seconds. Four additional simulation runs reduced median error from 2,469–2,786 seconds to 3–34 seconds. On empirical Kew DNA the 780 comparable forecasts were identical to the rolling estimator. The ETA predicts the end of the current pass. The eight prospective resource runs returned the same branch lengths, likelihood, trace and 59,988 candidates. The integrated source passed 110 release and reference tests, 86 sanitizer tests, 77 native Shirokane tests and the 560-fit five-method comparison. [Forecast validation and execution records](validation/nni-progress-eta-20261203.md)

## December 3 — streaming every conditional-root topology

On 10,000 copies across 1,000 species, Aioi can emit all 19,997 rooted Newicks in their original order while holding a single rendered tree in memory. The full GTR+R4/DTL record was 2.20 GB. The shared Mac run used 3.09 GiB peak RSS and 59.22 CPU seconds, compared with 7.57 GiB and 88.76 CPU seconds before streaming. On a single Shirokane core under a 16 GiB virtual-memory ceiling, the streamed command finished in 196.18 seconds for stdout and 197.99 seconds when also writing both JSON files. The old command hit its memory limit in all four attempts. It had no complete wall-time observation under this ceiling. Full root rows, numerical fields and every rooted topology matched the Mac baseline. [Output measurements, numerical equivalence and full five-method records](validation/streamed-conditional-roots-20261203.md)

## December 3 — conditional-root support on 502 and 10,000 gene copies

For constant undated DL and DTL with η zero, the independent dense verifier reuses the two oriented conditional likelihoods at each gene-tree edge. On Triphyophyllum OG0000042 (502 copies, 24 species, 1,503 nt), the time to evaluate the tree and emit all 1,001 root rows fell from 3.351 to 0.244 seconds for DTL and from 3.337 to 0.245 seconds for DL. Each comparison has three matched pairs on one physical Shirokane core. Every printed score, conditional weight and root ordering matched. On simulated family C (10,000 copies across 1,000 species, 768 nt), all 19,997 root rows agreed with the directional reference table. Two prespecified roots also received separate full dense recomputations. The original all-root evaluation on C did not complete. [Empirical pairs, all-root checks and five-method results](validation/dense-conditional-roots-20261203.md)

## December 3 — distant cut selection on 10,000 tips

All 32 before/after scores across eight GTR+R4 and LG+R4 panels matched independent whole-tree evaluations within 10⁻⁹. Stratified cuts improved the joint score by 630.20 on simulated C DNA and reduced RF from 78 to 38. B DNA gained 2.40 and RF increased from 120 to 122. A capped C DNA native search retained RF 36 when rerooting preceded the distant scan. The selection strategy remains experimental. [Complete panel, matched search budgets and candidate counts](validation/ten-thousand-distant-cuts-20261203.md)

## December 3 — distant SPR moves on 502 Kew species

From the published D2HGDH tree, the existing single-start adaptive SPR search reached −154,091.1350 in 22 rounds. IQ-TREE reproduced its fixed-state likelihood. At shared coefficients and independently refitted branch lengths, the topology scored 4.88 log units above the best of the three completed IQ-TREE trees. From the earlier radius-four endpoint, a single distance-14 SPR gained 138.65 while all 1,000 locally fitted NNIs yielded at most 0.017. The additional sampled-site search spent more evaluations on this locus. [Full search budgets, independent fits and all move screens](validation/kew502-distant-spr-20261203.md)

## December 3 — topology-search accuracy on 502 Kew plant species

On one independent 1,416-nt locus, IQ-TREE reached three distinct topologies from the same published start in 327–452 seconds. Six radius-four Aioi searches returned one tree in 3,447–3,494 seconds. The frozen Aioi GTR+R4 coefficients and independent branch-length fits gave the three IQ-TREE trees likelihood gains of 129.16–265.24. Fixed-state scores from the two programs agreed to 0.000049 log units. The alternate Aioi start used 47.0% of all evaluations without improving its endpoint. [Same-allocation searches and model-transfer experiment](validation/kew502-likelihood-20261203.md)

## December 3 — cached empirical protein transition matrices

Triphyophyllum OG0000042 (502 gene copies, 24 species) reached the same fitted LG+R4/DTL endpoint in 373.40 → 364.52 seconds on eight physical Shirokane cores. All three within-allocation pairs improved, with a median paired speedup of 1.030×. On 10,000 simulated tips the LG+R4 run reached the same evaluation-limited endpoint in 183.24 → 162.09 seconds across three pairs. All model states, trees, search traces and evaluation counts matched. The 10,000-tip runs stopped at their evaluation ceilings. [Eight-core timings, independent scores and validation](validation/empirical-matrix-cache-20261203.md)

## December 3 — ordered parallel positive-η SPR scoring

For a full eight-core adaptive DTLX search on 502 tips, the parallel prototype took 673 seconds on DNA versus 1,234 seconds for the single-cursor indexed scorer (three paired allocations). On protein, combining the index and worker changes reduced 1,897 to 1,076 seconds (two pairs). All search traces, likelihoods and external profiles agreed within pairs. Production adds recovery after interrupted block generation and reproduced 3,903,674 ordinary-run placement scores. [Per-model baselines, timings and tests](validation/dtlx-spr-production-20261203.md)

## December 3 — clade retention after cache saturation on large gene trees

On 10,000 gene copies from 1,000 species, retaining expensive clades after the cache turned over reduced one family’s time to identical partial endpoints from 5,426 to 277 seconds on DNA and 3,361 to 504 seconds on protein. A second family gave 110 to 119 seconds and 357 to 327 seconds. All four matched on search work, Newick, fitted parameters and component scores. None finished the first NNI round. Peak memory increased in three of four comparisons. [Wall times, memory and validation](validation/large-dtl-cache-20261203.md)

## December 3 — indexed subtree and raw-join caches

On Triphyophyllum OG0000042 with GTR+R4 and DTLX, indexing cached joins by ordered subtree identifiers reduced the median complete eight-core search from 1,423.23 to 1,233.99 seconds in three paired allocations. All fitted quantities, independent profiles and search traces matched. The isolated index change was measured on DNA. [Measurements and build checks](validation/dtlx-spr-production-20261203.md)

## December 3 — reuse of transfer recipient means in DTLX

Positive-eta reconciliation can reuse recipient means on medium gene families with 16–31 leaves in the species tree and sufficient cache capacity. In the 502-copy family, five paired eight-core runs reproduced fitted trees, all score components, complete accepted traces and independent scores. Median wall time fell by 16% on GTR+R4 and 13% on LG+R4. [Timings, memory and verification](validation/dtlx-spr-production-20261203.md)

## December 2 — medium-tree DTL scoring with fewer than eight workers

Eligible native FreeRate DTL searches on 500–999 tips can reuse the reconciliation calculation across SPR placements at every worker count. All 12 paired searches on the 502-copy empirical family reproduced their fitted trees, likelihoods, model coefficients and independently profiled scores. On four cores DNA took 217.30 s versus 570.55 s and protein took 602.36 s versus 969.50 s. The production executable independently reproduced all four paired DNA and protein endpoints in two repeated conditions and passed 108 reference, 84 sanitizer and 75 native Linux tests. The production scorer returned bit-identical streams across five worker counts covering 7,916,608 placements each. [Wall and CPU times, memory, search work and independent checks](validation/medium-dtl-graft-workers-20261202.md)

## December 2 — retrying interrupted search calculations

The SPR scorers now discard incomplete sequence and DTL cut batches after an allocation fails. The directional root cache also rolls back a queued entry if its corresponding map insertion fails. Previously a retry could read an unfinished score or leave an entry outside the cache's byte accounting. On three 10,000-tip inputs, 6,300 uninterrupted root evaluations reproduced their original score streams, retained sizes, join counts and solve counts. Both builds passed all 108 reference-enabled tests on macOS. The SPR repair passed all 84 Debug sanitizer tests. With the root-cache repair, 83 passed and the ML parameter-bounds test exceeded its 60-second limit, including on two isolated retries. Running its inference command to completion reproduced the preceding build’s fitted coefficients, objective and search counts. The same source also passed all 84 Release sanitizer tests, including the bounds test in 6.06 seconds. [Allocation failures, GCC/Linux checks and five-method verification](validation/search-cache-recovery-20261202.json)


## December 2 — common DTLX rescoring of empirical endpoints

All ten 502-tip DNA and protein endpoints were rescored under four common reconciliation parameter sets per alphabet. The directional scorer and an uncached dense solver agreed within 1.82 × 10⁻¹² at all 40,040 root placements. Strict DTL and DTLX differed by about 0.05 joint log units on DNA. On protein, the winner depended on the common rates. [Absolute scores, comparisons with IQ-TREE starts and GeneRax, and parameter sensitivity](validation/og502-common-dtlx-20261202.md)

## December 2 — eight-worker protein SPR scoring

On 502-, 505- and 508-tip LG+R4/DTL families, wider unrestricted SPR batches reduced the grouped search wall time by a median paired factor of 1.33×, 1.28× and 1.32×. The 502-tip search took 370.44 seconds against 1,041.73 seconds for GeneRax on the same eight physical cores. The 502-tip individual search improved by 1.14×. All nine Aioi pairs reproduced their complete search traces and endpoints. Peak memory rose by 26–28 MiB. All 1,976,852 empirical midpoint scores agreed across worker configurations. [Allocation-matched timings, independent scores and numerical checks](validation/medium-protein-spr-workers-20261202.md)

## December 2 — search precision on 502-copy DNA and protein

Starting from the same IQ-TREE tree within each alphabet, disabling the explicit one-log-unit SPR stop added 219 seconds on GTR+R4 and 639 seconds on LG+R4 to median eight-core search time. Independent fixed-DTL joint scores improved by 0.1126 and 0.0005 respectively. Both practical endpoints recovered the same positive-length splits as the corresponding stricter search. The 36 DNA and 24 protein fits reached their specified stopping rules and were independently rescored. [DNA results](validation/og502-dna-stopping-20261202.md) and [protein results](validation/og502-protein-stopping-20261202.md)

## December 2 — eight-worker FreeRate model fitting on 10,000 tips

At the same evaluation ceilings and on the same eight physical cores, splitting the model fit across eight workers reduced full-search wall time by a median 1.16–1.17× on simulated GTR+R4 and 1.08–1.11× on simulated LG+R4. Kew locus 4471 gave 1.025× for GTR+R4 and 0.970× for LG+R4. All 18 paired comparisons reproduced the tree with branch lengths, fitted model, likelihood, trace and evaluation count. Each run stopped at its evaluation ceiling. The selected code passed 108 reference, 84 sanitizer and 75 Linux tests. [Search work, 400-second controls and comparison evidence](validation/large-freerate-workers-20261202.md)

## December 2 — deterministic DNA scoring and grouped protein SPR

On 502-tip GTR+R4/DTL, paired DNA site scoring and balanced unrestricted cuts reduced median time from 192.10 to 178.06 seconds with identical work and output. On 502-tip LG+R4/DTL, sharing rooted DTL values across grouped SPR attachments reduced median time from 844.87 to 497.99 seconds against 1,034.85 seconds for GeneRax. Two further 505- and 508-copy protein orthogroups improved by 1.36× and 1.27× with the same final trees and objectives. All 3,953,704 empirical attachment scores agreed with ordinary DTL within 3.64 × 10⁻¹². The grouped protein build passed 108 reference, 84 sanitizer and 75 Linux tests. [Complete matched measurements and single-move scope](validation/grouped-protein-dtl-20261202.md)

## December 2 — medium-tree branch and SPR memory

On the 502-tip GTR+R4/DTL search at eight physical cores, the depth-indexed outside profiles, compact tip observations and unrestricted SPR worker expansion reduced median peak RSS from 1,000 to 569 MiB and median process wall time from 216.65 to 188.18 s in four matched allocations. All 5,010,096 evaluations, 26 search rounds and final scores agreed. On the LG+R4 fixed-work control, median RSS fell from 1,289 to 658 MiB at equivalent wall time. The selected source passed 108 reference, 84 sanitizer and 75 Linux tests, and reproduced all 560 default-suite outputs. [Measurements and scope](validation/medium-freerate-memory-20261202.md)

## December 2 — DNA branch profiles and SPR midpoint scoring

On the 502-tip OG0000042 DNA alignment, six unrestricted GTR+R4/DTL searches at eight physical cores matched the preceding Aioi tree, lengths, full trace and score. Median wall times were 373.4 s for the parent, 215.4 s for the selected version and 251.2 s for GeneRax. The selected version defers unused ancestor partials in medium-tree branch sweeps and shares more work across DNA SPR cuts. The AVX midpoint kernel produced bit-identical scores for all 1,981,452 placements across two empirical trees. All 108 macOS reference, 84 sanitizer and 75 Linux native tests passed. The common-score advantages over GeneRax were 9.16 fixed-DTL and 0.95 GeneRax-EVAL joint log units. [Paired times, score-stream checks and controls](validation/dna-edge-scoring-og502-20261202.md)

## December 2 — shared DTL graft likelihoods on 502-tip DNA

On the 502-copy, 24-species Triphyophyllum OG0000042 DNA alignment (1,503 sites), the adaptive GTR+R4/DTL search now shares rooted reconciliation likelihoods across eligible SPR attachments. Full searches on eight physical Shirokane cores took a median 377.9 s against 731.2 s before this change and 263.7 s for GeneRax 2.1.3 on the same allocations. All 6 matched comparisons reproduced the previous rooted tree with branch lengths, model and native sequence, DTL and joint scores. The respective common fixed-DTL and GeneRax-EVAL joint advantages over GeneRax were 9.16 and 0.95 log units.

Each of macOS and Linux checked 3,962,904 empirical attachment scores over two trees and two rate vectors. The maximum difference from ordinary DTL scoring was 4.09e-12 log units. This acceleration covers zero-eta undated DTL on eligible 500–999-tip adaptive DNA searches with up to 32 species-tree leaves and eight or more requested threads. The unbounded, radius-two and unscreened radius-four scans retain the ordinary contender and final checks. All 108 reference-enabled and all 84 sanitizer tests passed on macOS. [Matched runs, complete numerical checks and wall-budget controls](validation/dtl-graft-og502-20261202.md)

## December 2 — 0.1.46-dev FreeRate search delivery

Merged the FreeRate improvements with 0.1.45 input provenance and output transaction handling. The FIFO replacement regression now synchronizes at the quality input after parsing the mapping and passed 30 consecutive optimized runs. Release passed 83 native and 107 reference-enabled tests, the installed version check, and all 83 sanitizer tests. All 21 original bundle hashes matched. All 560 fresh default-method fits reproduced the preceding FreeRate trees, scores and RF metrics. [Delivery evidence](validation/free-rate-delivery-046-20261202.json)

## December 2 — matched eight-core empirical DTL searches

On OG0000042 (502 gene copies across 24 species), Aioi and GeneRax 2.1.3 began from the same optimized IQ-TREE 3.1.4 tree for each alphabet. With eight physical cores, individual SPR on GTR+R4 took 12.11 min against 3.21 min for GeneRax. Its independently refitted sequence / fixed-DTL joint / GeneRax-EVAL joint score gains were −3.76 / +30.33 / +31.48 against −10.15 / +21.17 / +30.53. Grouped SPR on LG+R4 took 16.81 min against 15.27 min for GeneRax and scored +36.19 / +94.25 / +86.32 against +9.03 / +66.94 / +80.34. The Aioi settings use adaptive SPR and an explicit stopping tolerance. The standing five-method comparison uses the defaults. [One-, four- and eight-core results, matched-clock controls and holdouts](validation/free-rate-empirical-search-20261202.md)

## December 2 — unrestricted SPR on medium trees and the DTL residual check

Unrestricted GTR+R4 SPR scoring now shares graft messages up to 2,000 tips. LG+R4 uses the same extension when the number of distinct site patterns is at least the tip count. The empirical 1,149-copy Triphyophyllum family OG0000005 has 3,134 amino-acid sites, 2,332 distinct columns and 20 represented species. On two order-reversed one-core Shirokane pairs, the isolated change reduced the first 9,000 evaluations from 255–256 s to 141–142 s. Both fits made the same 8,837 topology proposals and returned the same tree, parameters, score and trace. Peak process RSS increased from 3,395 to 3,496 MiB. The fit estimated the FreeRate model and held branch lengths fixed. Six additional macOS CLI controls verified the new dispatch on 999, 1,000, 2,000 and 2,001 tips, including a short-protein control. Its bounded-radius and short-protein controls retain their previous scorer.

The final binary repeated both real-protein pairs in 124–128 s against 222–238 s for its parent (1.74–1.92×), with identical outputs and work. All eight final-build controls reproduced the tree, model, scores, trace and counts of their paired baselines. These include two 2,000-tip DNA runs, two short-protein controls and two bounded-radius controls.

The tree-transfer solver now reuses a child sum after its parent has consumed it, validating the returned double solution as it traverses the species tree. The residual tolerance and fallback contract are unchanged. On the 24- and 1,000-species topologies, five order-alternated pairs on one EPYC core gave 1.08× for the solver on each size, with identical returned vectors. The corresponding macOS medians were 1.08× and 1.04×. At 250,000 matched evaluations all six complete paired traces and trees matched, including all fitted objectives. [Inputs, wall clocks and validation](validation/free-rate-midrange-spr-transfer-20261202.json)

## December 2 — four-core FreeRate fitting on large trees

On AVX-capable x86, fixed-model pruning now reuses child projections for repeated DNA and protein site classes. The adaptive search can divide the four rate categories across physical cores for supported native workspaces from 1,000 tips. Three paired 502-tip fits at 120 evaluations produced identical parameter vectors and scores and reduced one-core wall time by a median factor of 1.25 for GTR+R4 and 1.39 for LG+R4. At 10,000 tips and 21 fixed evaluations, the four-core fit was 2.79× and 3.83× faster than the preceding four-core invocation, which used one worker in this phase.

On 10,000 copies from 1,000 species, three paired four-core DTL searches per alphabet reproduced the tree, objective trace and fitted parameters exactly at matched work. Median paired speedups were 2.23× for GTR+R4 at 500,000 evaluations and 2.92× for LG+R4 at 481,325 evaluations. The final unrooted RF distance to truth was 66, down from 106 at the supplied start. The matched-clock controls include endpoints with a higher native score and a larger RF distance. The real 10,000-species Kew check covers all 19,996 fixed-branch NNI proposals on 1,416 nucleotide and 472 protein columns. The shared SIMD sequence scorer agreed with individual full rescoring to within 3.2×10⁻⁹. [Inputs, wall clocks and validation](validation/free-rate-large-model-workers-20261202.json)

## December 2 — practical stopping and separately verified SPR additions

The opt-in `--spr-stop-gain 1` inspects gains on two fully scanned unrestricted SPR rounds and verifies the remaining continuous improvement before terminating. With adaptive staging, `--spr-batching on` can accept several disjoint attachment changes after checking each addition against the exact joint objective. The batch trace and the evaluation-budget result both retain the number of accepted cuts.

On the 502-tip IQ-TREE start, the four-core GTR+R4 DTL fit with batching off terminated after 801 s and 4.12 million topology proposals. Relative to the initial tree, the independently refitted sequence, fixed-DTL joint and GeneRax-EVAL joint scores changed by −3.76, +30.33 and +31.48. Single-core GeneRax finished in 972 s with −10.15, +21.17 and +30.53. The same Aioi setting on one core took 1,245 s. Turning batching on finished in 673 s on four cores but reduced the EVAL gain to 20.43.

For LG+R4 on the same orthogroup, the four-core batched fit terminated after 1,177 s and gained +36.19, +94.25 and +86.32. GeneRax took 5,353 s and gained +8.16, +62.41 and +71.28. These are empirical comparisons with explicit stopping rules, unequal core allocations for the four-core rows, and different assigned nodes. The primary benchmark retains default settings for all five methods. [Inputs, wall clocks and validation](validation/free-rate-adaptive-spr-stop-20261202.json)

## December 2 — vectorized graft scores and NNI workspace reuse

The x86 AVX backend projects four parent states together, with the existing order of additions for each state. Shared NNI scoring stores each outside message in its sibling's retired inside row. On a 10,000-tip empirical Kew alignment, reusing this storage saved 166 MiB for DNA and 197 MiB for protein. All 19,996 candidate scores were identical between shared implementations and within 3.15e-9 of independent native scoring. This times a single fixed-branch neighborhood.

On the 502-tip Triphyophyllum family, unrestricted DTL search at 250,000 evaluations ran 4.18× faster with GTR+R4 and 6.76× faster with LG+R4 than the December 2 delivery. The three paired LG+R4 searches took 125–157 s versus 891–936 s. All six pairs matched on the tree, objective, parameterization, proposal counts and trace. Against the immediately preceding build, the median unrestricted gains were 0.99× for DNA and 1.18× for protein. In staged radius-four searches they were 1.07× and 1.09×. [Inputs, wall clocks and validation](validation/free-rate-avx-grafts-20261202.json)

## December 2 — repeated site patterns and 10,000-tip NNI

Adaptive FreeRate fitting can share identical subtree site patterns on 500–999-tip inputs and divide rate categories across workers. On the 502-tip empirical family, 120 fixed-tree evaluations ran 1.12× faster for GTR+R4 and 1.35× faster for LG+R4 on one EPYC core (median of three pairs). Using four cores gave 1.67× and 2.75× over the earlier one-core fit. All fitted quantities matched between one and four grouped workers. The largest difference in fitted log likelihood against the earlier scorer on Linux was 0.00000044.

The native shared NNI scorer now also covers 1,000–10,000 tips. On 10,000 simulated copies from 1,000 species, one fixed-branch, sequence-only NNI round tested all 19,996 proposals in both builds. Two same-core pairs on each alphabet reproduced the tree, model and final objective exactly. GTR+R4 took 553–668 s (previously 890–973 s), and LG+R4 took 787–805 s (previously 972–982 s). The DTL rounds exhausted their 1,200-second wall budgets. The separate four-worker DTL searches record both matched evaluation counts and matched search time, including independent RF to simulation truth. At 400 seconds, adaptive fitting achieved a lower native objective in both alphabets. [Inputs, wall clocks and validation](validation/free-rate-pattern-classes-20261202.json)

## December 2 — parallel SPR scoring and adaptive branch fitting

On OG0000042, the shared-scoring build at 250,000 evaluations gained a median 3.11× in DNA DTL and 4.12× in protein DTL over the pushed version for unrestricted SPR. The corresponding DTLX gains were 2.08× and 2.60×. Sizing the last cut batch to the remaining budget added 1.15× and 1.34× in separate paired DTL runs. Four threads gave an additional median 1.17× and 1.33× over one thread on the same binary. Bounded-radius gains from four threads were only 1.01× and 1.03×. Each fixed-work pair matched on the final Newick, scores, model, trace and work counts. [Measurements, archive hashes and test results](validation/free-rate-spr-workers-20261202.json)

The opt-in `--spr-staging radius4-adaptive` starts with fewer branch sweeps, refits parameters every third improving round, and periodically scans unrestricted SPR. On the 502-tip DNA input and a 972-second wall budget, the common fixed-DTL score gained 31.27 log units over the initial IQ-TREE topology. GeneRax finished in 972 seconds and gained 21.17. The independent GeneRax EVAL gains were 31.28 and 30.53. On the second, 505-tip protein family, adaptive fitting improved the common fixed-DTL gain from 958.72 to 1,136.82 after 900 seconds. Both wall-budgeted Aioi comparisons are partial. [Commands and independent profiles](validation/free-rate-spr-workers-20261202.json)

## December 2 — local SPR, NNI and x86 likelihoods

A four-category FreeRate fit on 500–999 tips can score both NNI exchanges at each eligible internal edge in one traversal. Radius-two and radius-four SPR scoring now reuses the original outside likelihood above the affected neighborhood. On AVX-capable x86 processors, the double-precision CPU backend also projects DNA partials across four parent states and scales four rate categories for DNA and protein. At 250,000 DTL evaluations on the 502-copy family, the combined changes sped up radius-four-then-full search by a median 1.37× for GTR+R4 and 1.33× for LG+R4 against the pushed 0.1.43 build. The six pairs had identical final trees with branch lengths, parameter values, score components and work counts. The local directional workspaces added about 61 MiB for DNA and 119 MiB for protein at peak on this workload. [Per-pair resource use, independent candidate scoring and test results](validation/free-rate-bounded-candidates-20261202.json)

## December 2 — shared sequence likelihoods across SPR grafts

A broad SPR scan on 500–999 tips can now reuse the sequence likelihood on both sides of a graft edge. The same cut stem, midpoint branch lengths, candidate order and reconciliation evaluation are used. The ordinary sequence scorer verifies contenders near the incumbent. On the 502-copy GTR+R4 input, three same-core pairs at 250,000 joint evaluations took 362–383 seconds with the previous Shirokane production binary and 132–140 seconds with shared graft scoring. The six capped runs had identical final trees, model parameters and scores. Peak RSS increased by approximately 52 MiB. All 107 reference-enabled CTests passed. [Benchmark records](validation/free-rate-spr-midpoint-20261202.json)
## December 2 — input snapshots, allocator recovery and progress tests in 0.1.45-dev

Run records hash each input's original bytes when the parser reads it, including its UTF-8 BOM. Search, event reporting and legacy history restoration use the validated gene-to-species mapping. A FIFO regression replaces the input pathname after open. The installed CLI retained the original hashes for all seven supplied inputs in evaluate, infer and unscored budget records. Valid inputs reproduced 0.1.44-dev scores, trees and fixed states.

The compact-tip allocation test checks recovery after failed initial and replacement allocations for DNA and amino acids with one or five categories. It verifies all 2,448 resulting partial values. Existing memory-budget and event-readout tests cover the other prototype cases, including conditional loss support and both cache ceilings. The CLI migration table records the disposition of all seven prototype options. [Search and transfer options](model.md#search-and-transfer-options-from-the-development-prototype).

The 0.1.44-dev Linux sanitizer failure occurred when a periodic heartbeat repeated the search-start action. The test now distinguishes that unchanged snapshot from the update that started a new search. Linux arm64 ASan/UBSan passed four targeted tests and ten further runs of the affected test. macOS Release passed 83 native and 107 reference-enabled tests. ASan/UBSan passed all 83 native tests. [Validation record](validation/input-provenance-045-20261202/summary.json) · [Five-method comparison](five_method_comparison.md).

## December 2 — stricter rate input and DLX restoration in 0.1.44-dev

The CLI reads DTL rates with the common JSON parser and enforces the three numeric rate fields. The standalone fixed-state schema and the copy embedded in the run schema accept DLX and species branches measured in substitutions. Restoration preserves those units for constant undated models and rejects scaled-branch runs. The installed CLI replayed 0.1.43-dev evaluate and infer records with embedded state and also restored legacy-format versions of those records. Valid rate inputs produced identical trees and scores in both versions.

macOS native 83/83, reference-enabled 107/107, ASan/UBSan 83/83, and Linux arm64 reference-enabled 103/103 passed. The installed version contract and 21 original specification hashes passed. [Validation record](validation/rate-state-044-20261202/summary.json) · [Five-method comparison](five_method_comparison.md).

## December 2 — recoverable output publication on 0.1.43-dev

Forced replacement on the baseline left a new gene tree and diagnostics next to the old run record after an injected final rename error. The shared writer now withdraws the old marker first and publishes the new one last. Scored, no-scored-state and restored-history output have rollback and manual process-interruption recovery. The prefix fault tests cover both sides of the final rename. Five original file hashes matched after rollback and after recovery from a killed writer.

macOS Release passed 107/107 reference-enabled tests, Linux arm64 Release passed 79/79 native tests, and macOS ASan/UBSan passed 83/83. The five-method panel completed 560/560 runs. [Recovery instructions](output_recovery.md) · [Fault and test results](validation/output-publication-20261202/summary.json) · [Five-method results](five_method_comparison.md).

## December 2 — 0.1.43-dev delivery

The Release build passed 83 native and 107 reference-enabled tests, including the installed CLI version contract. The sanitizer build passed all 83 native tests. The 21 original specification file hashes matched the bundle manifest. The standing regression completed 560 fresh runs on 112 inputs, with all 1,120 independent RF checks passing.

On Shirokane the six original OG0000042 searches from the IQ-TREE starts reached their native stopping criteria. On LG+R4, DTL, DTLX and GeneRax DTL took 95.11, 162.38 and 1.38 hours on one core each. Common fixed-rate joint log-score gains over the starting topology were 87.77, 88.77 and 62.41. The optimized DNA run and its score tradeoffs are in the November 29 entry. [Delivery checks and completed OG0000042 comparison](validation/free-rate-delivery-043-20261202.json)

## November 29 — screened sequence-based starts

`--sequence-seed screened` gives a distinct alternate seed up to two complete root and NNI sweeps at the incumbent parameters, with the branch lengths held fixed. It gates the separate full ML search on the resulting score gap and improvement within the probe. A nonfinite or incomplete probe leaves the score-based gate open.

Replays with stored models from the 502-copy family completed two sweeps and screened out the alternative in GTR+R4 DTL and DTLX and LG+R4 DTL. Each pilot used 4,003 evaluations. The recorded gaps were 31.35, 27.80 and 89.63 log units, respectively. These are retrospective decisions on one family. The CLI contract also covers an alternate that needs a full parameter fit to become feasible. The macOS Release build passed all 107 reference-enabled CTests and the complete 560-row standing five-method regression. [Probe commands and default-regression evidence](validation/sequence-seed-screening-20261129.json)

The integrated GTR+R4 DTL run from the IQ-TREE start completed normally in 2.49 hours on one EPYC core. It scored 4,003 probe trials and skipped the full alternative. Its Newick and independent score profiles matched the `--sequence-seed off` run exactly. The full alternate previously took about 4.68 hours total on the same node and increased the common profiles by 0.027 log units. This is one empirical family. [Ordinary-stop results and archive checksums](validation/sequence-seed-screening-20261129.json)

In the original LG+R4 DTLX comparison, the final alternate search added 0.669 to the native DTLX objective after 49.81 hours. Its outcome is recorded separately from the three retrospective screening cases. [Full alternate-search measurement](validation/sequence-seed-screening-20261129.json)

## November 27 — radius-four SPR with expansion on a stall

`--spr-staging radius4-then-full` runs the existing radius-four round with branch and rate refinement and tries unrestricted SPR when the search stalls. An improvement returns it to radius four. The search reports ordinary termination after an unrestricted round stalls. The option requires radius zero and four-category FreeRate ML with ordinary root and branch scoring.

On the 502-copy GTR+R4/DTL family starting from the IQ-TREE solution, the isolated prototype reduced the counted work from 33.08 million to 16.17 million evaluations and the proposal count from 26.40 million to 6.40 million. After common rescoring, its fixed-DTL and GeneRax-EVAL joint scores increased by 2.66 and 3.98 log units. Its sequence score decreased by 7.83. Both runs ended normally. They used different Shirokane CPUs, with observed elapsed times of 17.35 and 5.38 hours. The integrated per-subtree scale cache and expansion run used 16.16 million evaluations in 4.68 hours on the same EPYC host as the prototype. It returned the same unrooted splits and independently refitted scores as the prototype. The product is opt-in. All 107 reference-enabled macOS Release CTests and all 560 standing five-method rows passed. [Protocol, scores and verification](validation/staged-spr-fallback-20261127.json)

With the same executable, node and supplied tree, adding `--sequence-seed off` reduced the expansion run to 8.49 million evaluations and 2.45 hours. That fit also stopped normally. Its unrooted RF distance from the extra-seed result was two, and the common sequence and joint scores decreased by 0.027 log units. This is one empirical family. [Matched-input runs and independent score profiles](validation/staged-spr-fallback-20261127.json)

## November 27 — cached BEAGLE subtree scale totals

Four-category FreeRate searches with 500–999 nucleotide or protein copies can reuse cached subtree scale totals when scoring changed branches and topologies. Each total contains the local BEAGLE scale and the two child totals. The independent final scorer uses its existing full accumulation.

Three adjacent Shirokane pairs per model used the 502-copy Triphyophyllum family, one bound EPYC 9654 core per pair and 250,000 counted evaluations per arm. Baseline-to-candidate wall-time ratios were 1.35–1.47 for GTR+R4 and 1.00–1.24 for LG+R4, with medians of 1.46 and 1.15. All six pairs returned identical unrooted splits, and the maximum sequence log-likelihood difference was 0.0000121. The accumulation order can change low-order likelihood bits, branch fitting and the split between branch trials and topology trials. These results measure budget-limited searches. All 107 reference-enabled macOS Release CTests and the 560-row standing comparison passed. [Measurements and verification](validation/beagle-subtree-scales-20261127.json)

## November 26 — elapsed-time estimates in inference progress

The optional JSONL progress log reports completed work and a remaining wall-time estimate for the active NNI, SPR, root scan or branch-optimization pass. It uses recent completed work from the current pass and suppresses the estimate when the pace is stale or insufficiently measured. The log reports the remaining `--max-wall-seconds` search allowance separately. The number of rounds to natural convergence remains open during adaptive search.

The reference-enabled macOS Release build passed 107/107 CTests, including a pace-change and stale-estimate test. On Triphyophyllum OG0000042, one-round fixed-parameter GTR+R4 and LG+R4 DTL tests produced NNI and radius-four SPR estimates. Logging on and off gave identical final trees, model values, scores, search traces and evaluation counts. [Progress log fields and terminal example](inference_progress.md)

## November 24 — cost-ordered family scheduling

The optional local batch runner starts higher-cost families first in a bounded pool. At four simultaneous one-thread jobs, it reduced elapsed time for the same twelve GTR+R4 or LG+R4 DTL tasks from 57.09 to 51.84 seconds and from 59.97 to 51.48 in the reversed-order pilot. The final runner repeated the second input order in 59.60 and 50.73 seconds. The 502-copy and 10,000-tip inputs all returned verified evaluation-limited partial fits. All 36 matched pairs preserved trees, scores, model estimates, stopping status and counted work. The runner uses only the Python standard library. [Manifest and command](../benchmarks/cpu_budget_r4/README.md#scheduling-independent-families) · [Timing and exit-code checks](validation/upstream-performance-20261124/family-batch.json)

## November 24 — optional SPR batching

`--spr-batching on` groups disjoint radius-limited SPR moves and verifies that the group improves on the leading single proposal. With NNI batching disabled and a 108-second search ceiling, the pilot and reversed-order Release comparisons on the 502-copy family improved GTR+R4 DTL by 895.03 and 758.78 log units and LG+R4 DTL by 105.85 and 101.31. The Release runs accepted three eight-move DNA batches and one eight-move protein batch. All endpoints reached the elapsed search ceiling and their sequence scores agreed with independent IQ-TREE evaluation within 0.00005. All 97 reference-enabled macOS Release CTests passed. [Paired controls and standing audit](validation/upstream-performance-20261124/spr-batch.json)

## November 24 — optional branch fits for NNI batch candidates

`--nni-prefit on` fits the center branch of up to eight improving or competitive NNI candidates before grouping them. Candidates within one log unit of the incumbent receive additional local fits. With 110 seconds of search and matched warm starting trees, the two pairs on the 502-copy family improved GTR+R4 DTL by 520.13 and 510.92 log units and LG+R4 DTL by 15.41 and 39.09. The two models come from the same family. The feature is opt-in. All 97 reference-enabled macOS Release CTests passed. [Pilot, reversed-order product results and standard suite](validation/upstream-performance-20261124/nni-prefit.json)

## November 24 — paired site patterns in DNA branch calculations

The Apple arm64 Clang 21 Release kernel scores two site patterns at a time for four-state, four-category branch likelihoods and their derivatives. The GTR+R4 timed edge calculations took 0.240 to 0.144 seconds on 502 empirical copies and 0.115 to 0.069 seconds on the 10,000-tip fixture. Every value matched exactly. Four-worker site dispatch was slower in all four probe conditions. The protein derivative prototype changed low-order bits and retained the existing production path. Both matched-work whole commands preserved branch lengths, scores, model estimates and evaluation counts. In the reversed-order 10,000-tip pair, elapsed time was 30.23 and 27.29 seconds. Shared-host elapsed times varied between pairs. All 97 reference-enabled Release CTests passed. [Kernel and whole-command timings, numerical checks and audit](validation/upstream-performance-20261124/branch-packets.json)

## November 24 — optional staged SPR

`--spr-staging on` adds a radius-two pass and a directionally screened radius-four pass before the requested-radius scan for FreeRate ML SPR. On the full 502-copy Triphyophyllum orthogroup with NNI batching explicitly disabled, the default-off production build improved the 125-second DTL objective by 861.62 for GTR+R4 and 27.04 for LG+R4. An earlier independent prototype pair showed the same direction of effect. The 180-second tests with NNI batching enabled ended before reaching the staged passes. All 97 macOS Release reference-enabled tests passed. [Full wall-limited controls and standing audit](validation/upstream-performance-20261124/staged-spr.json)

## November 24 — NNI batching by default for FreeRate ML SPR

FreeRate ML inference with SPR and branch optimization now uses NNI batching by default. `--nni-batching off` selects the usual SPR scan after single NNI proposals. MAD rooting, local MSC selection and other ineligible searches have batching disabled. The default matched explicit `on` on the integration fixture and reproduced the prior explicit-on tree, branch lengths, model estimates, scores, work and accepted batch sizes in all four OG0000042 controls. The controls used GTR+R4 and LG+R4, each with and without DTL, under fixed evaluation ceilings. All 97 reference-enabled macOS Release CTests passed. [Eligibility, empirical controls and standing audit](validation/streamed-spr-20261124/nni-batching-default.json)

## November 24 — empirical and 10,000-tip search quality

The four full OG0000042 comparisons of grouped NNI against ordinary search at fixed evaluation ceilings yielded higher objectives and shorter elapsed times. On the 10,000-tip simulation, moving targeted SPR earlier recovered an additional split correction under the DNA evaluation ceiling and lowered the protein joint objective. Six independent IQ-TREE checks of native sequence scores agreed within 0.00005 log units. The original empirical comparison had six completed endpoints out of eight at the recorded snapshot. [Program endpoints, wall comparisons, split distances and independent scoring](validation/streamed-spr-20261124/empirical-and-10k.md)

## November 24 — elapsed-time budgets for parallel inference

`--max-wall-seconds` gives all search stages and threads one monotonic elapsed-time allowance. The search and verification clocks are reported separately. All six 502-copy or 10,000-tip GTR+R4/LG+R4 DTL jobs stopped on their wall limit and returned independently verified partial trees. The macOS Release build passed 97/97 CTests. Both targeted GNU Linux tests passed, and the current run schema validated both unscored timeout modes and six scored field outputs. [Actual search and end-to-end durations](validation/streamed-spr-20261124/README.md#a-wall-clock-search-allowance)

## November 24 — four-category pruning scale factors

The arm64 BEAGLE kernel now vectorizes four-category log scaling. The full-alignment 502-copy GTR+R4/DTL run at 200,000 evaluations returned the same tree, fitted model, objective and work counts in 182.53 s versus 258.23 s in one matched pair. Reversed-order empirical and simulated scoring prefixes retained every score bit-for-bit on Apple arm64, and the two empirical GNU arm64 controls also matched. The reference-enabled macOS build passed 97/97 CTests. [Prefix distributions and full-command evidence](validation/streamed-spr-20261124/README.md#four-category-partial-likelihood-scaling-on-arm64)

## November 24 — optional grouped NNI search for FreeRate ML

Under finite evaluation ceilings, grouped NNI proposals improved the full objective across eight paired comparisons on 493–505 empirical copies. IQ-TREE independently reproduced all 16 returned sequence scores to within 0.000045 log units. The unchanged default passed the 560-row standing suite and all 97 CTests. Use `--nni-batching on` to enable the experimental search. The small FreeRate controls completed naturally at both settings; the empirical comparisons in the table have fixed ceilings. [Coverage, timing and topology agreement](validation/streamed-spr-20261124/README.md#grouping-improving-nnis-before-an-spr-scan)

## November 24 — compact protein tips on arm64

Ordered SIMD state/partial projections accelerated an LG+R4 SPR prefix on the 10,000-tip unmasked simulation from 3.00 to 2.45 seconds. On 502 empirical copies with 227 compact tips the 4,096-proposal prefix fell from 5.41 to 4.59 seconds. Both runs retained the same scores at every move. The full empirical alignment contained no completely unambiguous tip, and the 70,000-evaluation search on the high-coverage subset had similar whole-run times. All 97 CTests passed. [Eligibility by workload and per-build comparisons](validation/streamed-spr-20261124/README.md#arm64-compact-protein-tips)

## November 24 — fixed-parameter topology-search termination

With branch optimization off and all parameters fixed, a completed NNI scan on each native empirical endpoint now needs 1,001 evaluations instead of 2,001. Mean wall time on 502 copies fell from 3.96 to 2.36 seconds for GTR+R4 and from 14.14 to 6.89 seconds for LG+R4. The tree, score, 1,000 tested topology proposals and natural stopping reason agreed. All 97 reference-enabled CTests passed. [Full-length NNI and SPR4 measurements](validation/streamed-spr-20261124/README.md#completing-searches-with-fixed-branches-and-model-parameters)

## November 24 — evaluation-bounded unrestricted SPR on large trees

The rooted SPR iterator computes the exact size of the distinct unrestricted binary-tree neighborhood in one pass. A partially affordable scan retains its best tree while releasing the need for per-proposal ranking storage. On a 502-copy seven-column GTR+R4 control with 510,000 evaluations the two runs used under 8 MiB each. The full 1,503-column comparison had mixed wall and RSS measurements. All 97 CTests passed. [Full-length control, exact counts and independent checks](validation/streamed-spr-20261124/README.md#exact-unrestricted-neighborhood-size-and-partial-scans)

## November 24 — exact SPR generation for multicopy and 10,000-tip trees

On 502 empirical gene copies, enumerating all 977,526 unrestricted SPR moves reduced mean peak RSS from 1,418 to 2.7 MiB and mean elapsed time from 9.82 to 1.24 seconds. On the 10,000-tip tree the complete radius-four stream contained the same 259,420 moves in the same order. All 97 tests passed, including the forced-collision and independent neighbor comparisons. [Seven-column whole searches, 10,000-tip measurements and exhaustive equivalence](validation/streamed-spr-20261124/README.md#enumerating-unique-rooted-spr-neighbors)

## November 24 — reconciliation cache for medium species trees with large gene families

On an empirical family with 502 copies in 24 species, retaining unchanged reconciliation subtrees halved DTL proposal time and reduced DTLX proposal time by about 37–39%. Maximum log likelihood difference was 9.1e-13. At 200,000 evaluations the first full GTR+R4 joint command used 219.87 seconds versus 267.30 seconds with identical verified scores, branches and topology. All 97 release tests passed, including an expanded candidate regression for 15, 16 and 24 species. [Measurements and cache scope](validation/streamed-spr-20261124/README.md#updating-only-changed-reconciliation-subtrees)

## November 24 — eight-pattern protein partials on arm64

Sharing matrix loads across eight site patterns reduced empirical LG+R4 proposal-scoring wall time by a further factor of 1.78 on Apple and 1.50 on GNU AArch64, with identical candidate scores. The Apple Release build passed 97/97 CTests, and the GNU kernel passed the independent arithmetic regression. At a 70,000-evaluation ceiling the first whole-command pair was 1.14× faster. [Workloads, raw measurements and limitations](validation/streamed-spr-20261124/README.md#sharing-protein-matrices-across-patterns)

## November 24 — comparison of alternative sequence starting trees

Computing one unrooted topology key at 10,000 balanced tips took 0.00413 seconds on Apple arm64, down from 13.21 seconds when all root placements were serialized. On the 502-copy empirical starting tree it took 0.499 milliseconds, down from 40.72 milliseconds. All 97 CTests passed. [Input conditions and scope](validation/streamed-spr-20261124/README.md#comparing-optional-starting-topologies)

## November 24 — hidden-lineage solves on medium species trees

Starting at 16 species, the optimized reconciler reuses the verified tree factorization for repeated right-hand sides. Empirical 24-species DTL proposal scoring was 1.79–2.32× faster on Apple arm64 across two rate sets. Maximum score differences on Apple and GNU were below 1.4e-12. Timings of whole joint searches were mixed. The Apple build passed 97/97 CTests. [Method, whole-search timings and numerical checks](validation/streamed-spr-20261124/README.md#reconciliation-on-1631-species)

## November 24 — arm64 protein likelihood during SPR search

On a 502-copy, 501-column LG+R4 alignment the arm64 kernel reduced the median time for 2,048 sequence proposal scores from 18.98 to 11.85 seconds. All scores matched bit for bit. At a 70,000-evaluation ceiling the complete sequence-only command took 281.43 and 190.07 seconds with identical verified partial outputs. The release passed 97 Apple CTests, the GNU AArch64 arithmetic regression and the standing five-method comparison. [Measurements, commands and coverage](validation/streamed-spr-20261124/README.md)

## November 23 — 21:00 JST campaign close

The full 10,000-tip R4 campaign compared production elapsed time to matching scores, repeated original and current searches from the same displaced tree, and independently rescored the IQ-TREE and GeneRax checkpoints. The closing report includes per-platform gains and slowdowns, complete worker and accuracy controls, qualified standard-suite counts, and the state of all four external searches at the deadline. [Campaign results and external stopping state](validation/r4-score-trajectories-20261123/campaign-close.md)

## November 23 — adaptive rate accuracy confirmed at exactly equal work

The full multicopy LG+R4 follow-up improved the joint score by 14,626.234 at exactly 539,253 evaluations in both one-worker arms. The entire tree and branch lengths were identical, and both terminal states passed independent likelihood replay. Separate held-out inputs include small losses, so this is a data-specific experimental result. [Equal-work evidence](validation/r4-score-trajectories-20261123/model-refit-crossover.md#end-to-end-effect-of-adapting-freerate-steps-after-the-first-branch-sweep)

## November 23 — completed 10,000-tip adaptive FreeRate search trial

All 24 ordinary trial outputs passed independent rescoring. At 120 aggregate search CPU seconds the full multicopy LG+R4 replacement gained 14,628.36 joint log units on an identical fitted tree and full empirical TL17 gained 57.03. Matched-work results for short empirical GTR+R4 and full multicopy B protein showed small losses. The adaptive step remains experimental. [Data-specific results, budgets, CPU and elapsed traces](validation/r4-score-trajectories-20261123/model-refit-crossover.md#end-to-end-effect-of-adapting-freerate-steps-after-the-first-branch-sweep)

## November 23 — completed full empirical Apple and GNU panels

At 900,000 evaluation ceilings the four-thread production build shortened Apple elapsed time by factors of 1.26 for full empirical Kew GTR+R4 and 1.24 for TL17 LG+R4, with identical fitted outputs versus the release parent. GNU wall ratios were 0.98 and 0.79, respectively. The expanded panel closed with 30 verified runs and two signal-9 exits among 32. [Results by platform, CPU use and time to the common verified score](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#full-empirical-runs-on-both-systems)

## November 23 — conditional branch fitting on four 10,000-tip topologies

On the full simulated DNA alignment, IQ-TREE reoptimized all 19,997 lengths from 0.1 under one fixed GTR+R4 model. The production joint topology retained a 653.82 sequence log-likelihood advantage over the ordinary IQ-TREE checkpoint topology. All four DNA fits completed and were scored by both engines. The protein joint and IQ checkpoint topologies were identical; two unique protein fits timed out under the 600-second ceiling. [Conditional scores, RF, timing and all eight enrolled rows](validation/r4-score-trajectories-20261123/iqtree-default-checkpoints.md#comparing-topologies-after-a-common-branch-length-fit)

## November 23 — direct comparison of one, two and four workers

All 12 ordinary searches returned identical outputs within each 10,000-tip input at the three worker counts. The short empirical LG+R4 command took 221.37, 136.06 and 82.88 elapsed seconds; the two GTR+R4 inputs saw smaller four-worker gains of 1.12× and 1.11×. The separate LG projection prototype verified all 54 endpoints but had mixed full-command timings. [Wall time to a common score, process CPU and complete results](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#one-two-and-four-workers-in-the-same-apple-release)

## November 23 — reproducible elapsed-time comparisons across worker counts

The R4 benchmark accepts separate candidate and reference thread counts, records actual usage and elapsed score checkpoints, and measures when the candidate first reaches the verified reference score. Twelve CLI invocations covered both alphabets at 32 and 10,000 tips, the one-thread default, and forced timeouts. Eight independent production traces at one and four workers reproduced all 64 elapsed checkpoints. [Commands and interpretation](../benchmarks/cpu_budget_r4/README.md) · [Verified outputs and elapsed checkpoints](validation/r4-score-trajectories-20261123/elapsed-benchmark-checks.json.gz)

## November 23 — full-length original-versus-current 10,000-tip searches

In four ordinary full-length R4 fits under the same 300-second search CPU ceiling, the one-worker original took 480–615 elapsed seconds and the four-thread current build took 212–281. Both current DTL runs recovered the generating tree, improving the joint objectives by 8,577.55 and 8,718.11 over the original. Both sequence-only fits also improved their terminal objective. The comparison combines algorithm and worker-count changes. [Matched elapsed checkpoints, topology and independently checked terminal scores](validation/r4-score-trajectories-20261123/iqtree-default-checkpoints.md#original-and-current-aioi-at-the-same-elapsed-times)

## November 23 — full-length 10,000-tip multicopy protein and empirical timing

The released four-thread Apple build reached the same full-length multicopy LG+R4 joint score in 421.78 s against 863.38 s for its parent, with identical terminal trees and models. The complete empirical TL17 protein pair on the shared GNU host took 988.16 s against 780.87 s, despite a shorter model-fit phase. Independent one- versus four-worker runs of the same executable improved short TL17 elapsed time by 2.04× on Apple and 1.71× on GNU. The fixed-work comparison, peak memory and outstanding or failed runs are recorded in the [whole-search results](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#full-length-multicopy-protein-and-empirical-whole-search-scaling).

## November 23 — two experimental extensions on the parallel production parent

The fixed-work empirical TL17 LG+R4 search gained 54.48 terminal log units from its four recipient-derived rate proposals. The same schedule on short Kew GTR+R4 lost 0.00694 despite an immediate gain of 371.53. A separate exact LG child-projection prototype reduced ordinary TL17 wall in two orders, but increased it on the first multicopy C pair. Both remain experimental. Each build passed 107 CTests and the fresh 560-run standard comparison. [Adaptive recipient trials](validation/r4-score-trajectories-20261123/model-refit-crossover.md#four-recipient-derived-proposals-in-the-ordinary-production-search) [LG pruning trial](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#reusing-protein-child-projections-inside-four-worker-fitting)

## November 23 — qualified Linux protein rerun and full empirical DNA

The adopted four-thread release completed the Linux 10,000-tip multicopy protein comparison in 385.19 seconds against 1,120.03 for the parent at 600,000 identical evaluations. The joint score, model and tree matched. A separate full-length empirical GTR+R4 pair at 900,000 evaluations took 261.77 seconds against 257.41 for the parent. The reverse-order same-binary Kew short Apple control measured 1.38× from one to four workers. [Whole times, first SPR, common targets, resource counters, original signal exits and verified scores](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#linux-protein-rerun-and-full-length-empirical-dna)

## November 23 — completed Apple whole-command parallel qualification

At 600,000 counted evaluations on 10,000-tip multicopy C LG+R4/DTL, the production release reduced whole elapsed from 596.81 to 270.09 seconds (2.21×) and time to the common terminal score from 578.54 to 253.53 seconds. Peak RSS rose from 2,320 to 2,483 MiB. Three further completed pairs gave 1.00–1.17×. All eight returned matching scientific outputs and passed independent sequence scoring. The full 256-site B protein comparison of the preceding Linux prototype measured 832.53 to 484.77 seconds (1.72×) at equal work. [Runs, platform and implementation differences, and five-method evidence](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#four-completed-apple-production-comparisons)

## November 23 — full-length ordinary production versus GeneRax checkpoints

For 10,000 tips and 1,000 species under a common DTL root and common propensities, the adopted four-thread joint searches scored +1,371.97 on GTR+R4 and +5,089.86 on LG+R4 against GeneRax's radius-3 DNA and radius-1 protein checkpoints. The sequence components gained +1,356.68 and +5,073.76. Aioi recovered the generating unrooted topology in both cases. GeneRax's checkpoints were each 44 RF splits away and both searches were unfinished. [All 24 fixed-score evaluations, topology and continuous-parameter crossovers](validation/r4-score-trajectories-20261123/generax-checkpoints.md#current-production-versus-the-ordinary-generax-dna-and-protein-checkpoints)

## November 23 — ordinary four-thread searches versus full IQ-TREE checkpoints

The adopted production release completed four verified 10,000-tip native searches using a 300-second search CPU ceiling and the same original alignment/start as ordinary IQ-TREE. Whole elapsed times were 211.65–281.44 seconds. Aioi sequence-only minus IQ-TREE checkpoint was +424.84 GTR and +2,969.22 LG. With joint DTL the corresponding sequence gains were +1,718.56 and +4,182.79. Only the joint fits recovered both generating topologies. The two IQ-TREE runs were unfinished. [Elapsed times to the checkpoint, RF, stopped fits and fixed-state verification](validation/r4-score-trajectories-20261123/iqtree-default-checkpoints.md#ordinary-production-searches-from-the-shared-starting-tree)

## November 23 — adaptive four-proposal FreeRate fitting

On 12 fitted 10,000-tip inputs, choosing a step length from scores on the recipient's own FreeRate direction improved eight and tied four with the same number of full-data likelihood trials. The largest further gain was 1,301.24 log units on multicopy C protein. The 64 direct fits and 352 independently replayed model-state observations are complete. These are fixed-tree sequence likelihoods. [Design, results, recovery of four interrupted replays and limits](validation/r4-score-trajectories-20261123/model-refit-crossover.md#choosing-the-step-length-of-a-recipient-derived-freerate-proposal)

## November 23 — parallel FreeRate model fitting on large arm64 trees

The native compact fitter now distributes GTR+R4 and LG+R4 categories across up to four requested threads on eligible arm64 trees with at least 8,192 tips. On three 10,000-tip Linux inputs, ordinary whole-command wall time improved by 1.04×, 1.47× and 1.69× at identical search work and fitted state. Both initial multicopy C protein attempts received signal 9. Apple's same-binary fixed-fit speedups were 1.12–1.15× on DNA and 2.12–2.33× on protein. Apple and GNU passed 107/107 and 103/103 CTests. All 560 fresh standard comparison runs succeeded. [Search times, CPU, memory, precision, eligibility, failures and reproducibility records](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#production-category-parallel-freerate-fitting)

## November 23 — 10,000-tip protein checkpoint has the same topology

The experimental 300-search-CPU-second LG+R4 joint fit and IQ-TREE 3.1.4 iteration-10 checkpoint share all unrooted splits on 10,000 tips. Crossing their states attributed +4,184.92 to +4,184.96 sequence log units to the aioi FreeRate coefficients and −2.12 to −2.16 to its branches. The endpoint gain is +4,182.80 against the replayed external checkpoint. Both independent engines scored all four states. IQ-TREE's default search was ongoing. [Comparison and replays](validation/r4-score-trajectories-20261123/iqtree-default-checkpoints.md)

## November 23 — 10,000-tip GTR+R4 against the running IQ-TREE default

On 768 sites from 10,000 tips in 1,000 species, the registered 300-search-CPU-second aioi joint DTL fit scored 1,693.53 higher in sequence log likelihood than the IQ-TREE 3.1.4 iteration-3 checkpoint. Crossing their returned states, the tree plus its branch lengths accounted for 628.85 and the model coefficients for 1,064.68–1,064.69. The four crossed scores agreed between independent engines within 0.000049. The external search was unfinished. [Trees, experimental design, input precision and archived replays](validation/r4-score-trajectories-20261123/iqtree-default-checkpoints.md)

## November 23 — Branch order after early SPR at 10,000 tips

Visiting graft endpoints first improved the displaced C3 LG+R4/DTL objective by 124.50 at 30 search CPU seconds and by 10,547.62 at 120 seconds. At 120 seconds the same change lost 339.87 on C3 GTR+R4/DTL and 8.57 on Kew4757 GTR+R4. RF distance stayed the same across the three orderings in all ten complete comparisons. The CPU ceilings allowed different amounts of work. The five-method regression suite completed all 560 runs with matching scientific output. [Actual counts, objectives, controls and partial coverage](validation/r4-score-trajectories-20261123/early-spr-order.md#visiting-graft-adjacent-branches-first-after-early-spr)

## November 23 — Original 10,000-tip baseline at common elapsed times

On 1,000-species multicopy C, the four-worker prototype’s recorded 120-wall-second joint objective exceeded the single-worker 899a80c8 baseline by 10,888.58 units on GTR+R4 and 10,573.36 on LG+R4. The prototype first reached each original terminal score at 104.2 and 92.1 elapsed seconds respectively. Final RF was 76 versus 114 on both. Original protein runs reached a 180-search-CPU-second ceiling while the parallel runs reached their evaluation limits. Every fit was independently rescored. [Common-time scores, work and stopping conditions on the four matched inputs](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#comparison-with-the-original-single-worker-revision)

## November 23 — Elapsed time for multicopy LG+R4/DTL

On 10,000 tips and 1,000 species, four requested threads with parallel R4 fitting cut an ordinary 600,000-evaluation run from 658.71 to 303.83 elapsed seconds. The returned tree, branch lengths and joint score matched, and peak memory was 2,202 MiB in both arms. The first improving SPR appeared at 76.2 versus 95.0 seconds, and the final common objective first appeared at 270.2 versus 622.8 seconds. All four original reduced-alignment GTR/LG comparisons have now returned identical endpoints. [Measured wall and CPU times, equal-wall incumbents and serial controls](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#multicopy-lgr4dtl-and-serial-controls)

## November 23 — Four-thread elapsed time in ordinary R4 inference

At the same fixed work and four requested threads, the compact category-parallel prototype cut whole elapsed time from 197.07 to 113.96 seconds on TL17 LG+R4, from 21.27 to 13.39 on Kew4757 GTR+R4 and from 162.66 to 146.93 on multicopy C GTR+R4/DTL. The two builds agreed on every fitted endpoint and tree including branch lengths. On C the first accepted SPR appeared at 56.6 and 56.8 wall seconds respectively, and the same final joint score first appeared at 131.1 and 115.7 seconds. Six of 28 enrolled ordinary runs were independently audited at this snapshot. The five-method GNU suite completed 560/560. [Full-process elapsed time, equal-time scores and scope](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#elapsed-time-to-an-identical-10000-tip-search-result)

## November 23 — Four-worker R4 model-fitting prototype on Linux arm64

On eight fixed 10,000-tip conditions, four workers reduced model-fitting wall time by 3.16–3.40× on LG+R4 and 1.66–2.17× on GTR+R4. Aggregate fit CPU rose 4–11% and 45–66% respectively. All 36 processes matched their serial reference on score, fitted parameters and evaluation count, with native and IQ-TREE fixed-parameter replays. The prototype passed 103/103 Linux tests. These timings cover 21 model-optimizer evaluations per process. Ordinary tree-search and cross-platform measurements are reported separately as they finish. [Results and full receipts](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#four-worker-r4-model-fitting-on-gnulinux-arm64)

## November 23 — Equal-CPU search after short-pattern fitting

Four of six planned three-arm groups have independently checked 10,000-tip endpoints. Against its immediate parent, short-pattern fitting improved the 30-CPU-second C GTR+R4/DTL objective by 314.05 with RF distance 76 in both arms. At 120 CPU seconds the two C DNA endpoints matched. The corresponding 30-second C LG+R4 endpoints also matched. TL17 gained 0.22 sequence log likelihood at 120 CPU seconds with the submitted topology. The actual Apple-only checkout completed 558/560 common-suite runs and a ten-run diagnostic completed 7/10. [Scores, first reached targets and timeout inventories](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#short-pattern-searches-at-equal-cpu-budgets-on-macos)

## November 23 — Short-pattern fitting enabled on GNU/Linux arm64

All four paired 10,000-tip ordinary searches on GCC 13 arm64 Release reproduced the parent’s tree including branch lengths, fitted coefficients, scores and search work. Multicopy C LG+R4/DTL used 1,040.44 → 612.29 process CPU seconds (41.1% less). Empirical Kew4757 GTR+R4 used 53.00 → 17.77 seconds (66.5% less). The unified executable repeated all four endpoints. Linux passed 103 CTests, macOS passed 107, and both Linux builds passed all 560 standing comparisons. [All four work-matched comparisons and qualification limits](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#short-pattern-fits-on-gnulinux-arm64)

## November 23 — Early topology recovery under GTR+R4 and LG+R4

At 30 search CPU seconds, testing up to twelve improving early SPR groups recovered more true splits than three on all four displaced 10,000-tip comparisons. On six displaced clades, RF fell from 118 to 10 under both models. On twelve, RF fell from 316 to 30 for GTR and 320 to 34 for LG. On empirical Kew4757, up to twelve scored 8.34 log-likelihood units below three at 120 search CPU seconds. The production reference scored a further 820.01 units above the three-group prototype. These small panels support retaining the experimental status of the early schedule. [Nine complete groups and all 65 enrolled runs](validation/r4-score-trajectories-20261123/independent-multicopy.md#early-spr-accuracy-across-both-models-and-an-empirical-alignment)

## November 23 — Independent short-pattern checks on Linux arm64

Two equal-work 10,000-tip Linux pairs returned exactly matching models and trees. CPU fell 233.96 → 185.12 seconds for one-worker GTR+R4/DTL and 336.31 → 177.33 seconds for four-worker empirical LG+R4. All twenty fixed-model probes passed independent scoring, and the candidate passed all 103 tests in this Linux configuration. A macOS reverse-order repeat confirmed mean CPU 125.54 → 63.71 seconds on multicopy C. The full Linux five-method qualification is still running. Its independent auditor now checks GNU time's KiB peak RSS against the recorded byte count. [Benchmarks and independent checks](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#short-pattern-qualification-on-linux-arm64-and-an-independent-macos-repeat)

## November 23 — Repeated cut sets in early SPR candidate generation

Reusing exact nearest-outside-tip searches on 10,000-tip alignments gave identical candidate order, stem lengths and deterministic moves in all ten benchmark conditions. Proposal-generation CPU over five inputs per alphabet fell 4.08 → 0.82 seconds for DNA and 1.45 → 0.41 for proteins. These figures measure the proposal stage of the experimental early search. [All 34 processes and the scope of the comparison](validation/r4-score-trajectories-20261123/independent-multicopy.md#reusing-nearest-tip-distances-as-the-topology-changes)

## November 23 — Recipient-only FreeRate initialization at 10,000 tips

Four proposals from a gene family's own tree and alignment improved full-data fixed-tree scores on six of six proteins and three of six DNA alignments. On multicopy C the gains over its incumbent were 16,451.86 for GTR+R4 and 14,164.96 for LG+R4. Empirical Kew4471 gained 2,879.67 and 71.37, respectively. Constructing the proposals took 0.008–0.061 CPU seconds. Separate native and IQ-TREE runs verified all 60 fixed model/recipient scores. [All six recipients, comparisons to external models and full costs](validation/r4-score-trajectories-20261123/model-refit-crossover.md#initializing-four-rates-from-the-recipients-own-tree-and-alignment)

## November 23 — Linux arm64 benchmark host identification

The Linux comparison collector now records ARM implementer, part, variant and revision when the kernel supplies those fields instead of a CPU model name. On the arm64 runner the collector read the 112 registered inputs, resolved both executable dependency inventories and measured a GeneRax process successfully. Reordered and repeated CPU records gave the same identification, and an x86-style model name retained its previous value. [Host, execution receipts and verification fixture](validation/r4-score-trajectories-20261123/linux-arm64-collector.json)

## November 23 — Short-pattern model fitting in ordinary 10,000-tip searches

On AppleClang 21 arm64 Release, compact model fits now also cover 16–63 patterns at 8,192 or more tips. Matched-work 10,000-tip inference used 113.97 → 59.61 process CPU seconds for GTR+R4/DTL on multicopy C and 208.64 → 132.54 for four-worker LG+R4 on empirical TL17. Each pair returned identical fitted trees, parameters, scores and work. TL17 used 111 MiB more peak memory. The measured build passed 107 CTests, independent native and IQ sequence checks, and 560 fresh standing comparisons. [Timing, limits and input scope](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#short-pattern-acceleration-in-ordinary-inference)

## November 23 — Early SPRs on more displaced 10,000-tip starts

At the same 30-second search CPU ceiling, extending early full-score SPRs from three to at most twelve improved the joint score by 3,034.61 on GTR+R4/DTL with twelve displaced clades and 411.82 on LG+R4/DTL with six. RF to the simulated truth fell from 316 to 30 and 118 to 10. Both correct starts retained RF zero. Five complete comparisons are available, including separate native and IQ-TREE sequence checks. [All five schedules, exact denominators and resource use](validation/r4-score-trajectories-20261123/independent-multicopy.md#early-sprs-on-easier-and-more-displaced-starting-trees)

## November 23 — Standing checks for three ordinary-search prototypes

The terminal GTR update, graft branch ordering and model-budget refill each completed 560 fresh five-method rows. All scientific results and counted native evaluations matched the reference under the common wall ceiling. [Five-method timings and all run inventories](validation/r4-score-trajectories-20261123/terminal-search-standing.json.gz)

## November 23 — Ranking FreeRate candidates after branch fitting

Scoring candidates on a stratified quarter of the sites recovered the best full-data likelihood in all 12 GTR/LG cases. Whole-process CPU summed over six fixed trees per alphabet fell from 6.93 to 6.29 seconds for GTR and 36.57 to 35.17 for LG. Each eighth-site seed recovered 8/12. Full replays covered all 92 candidate/recipient combinations. The independent four-run GTR kernel comparison also completed on family C, with identical scores and mean CPU 142.20 → 125.82 seconds (−11.52%). [Candidate ranking, data-specific costs and gains](validation/r4-score-trajectories-20261123/model-refit-crossover.md#ranking-external-freerate-mixtures-after-branch-fitting) · [All four C kernel runs](validation/r4-score-trajectories-20261123/checkout-dna-class-c-complete.json.gz)

## November 23 — Higher protein score at identical work and tree

On 10,000-tip multicopy B LG+R4/DTL, two interpolated FreeRate steps after the spread screen raised the final joint score by 2,060.98 at exactly 478,946 evaluations. All four arms returned an identical tree including branch lengths and passed native joint and independent native/IQ sequence checks. This four-arm comparison is the first of the enrolled matched-work conditions. [Matched evaluation counts, scores, time and memory](validation/r4-score-trajectories-20261123/model-refit-crossover.md#freerate-update-after-the-spread-screen-at-exactly-478946-evaluations)

## November 23 — Sampled versus full GTR directions

On eleven fixed 10,000-tip states, quarter-site gradients followed by full-data line trials reduced aggregate fitting CPU from 13.56 to 11.36–11.54 seconds. Both seeds lost likelihood gain on eight states, gained on two and tied on one. On held-out Kew 4471 DNA the full and two quarter fits gained 4,230.38, 4,372.92 and 4,246.69 sequence units. All 48 fits passed independent scoring. [GTR slopes, complete-data trial scores and resources](validation/r4-score-trajectories-20261123/gtr-start-default.md#estimating-a-gtr-direction-from-a-subset-of-sites)

## November 23 — Complete 10,000-tip FreeRate site-subset comparisons

At a ten-evaluation ceiling, using a quarter of the sites for the proposed FreeRate direction cut summed fit CPU from 44.67 to 34.19–34.68 seconds across eight states. Both seeds improved the full-alignment score over the full-site update on three of eight states and lost on five. Fitch-ordered strata recovered more of the independent C protein gain, while a deterministic diversity-center rule improved the Kew 4471 protein result. Independent native and IQ-TREE checks cover all 100 enrolled original conditions, 140 successful stratification fits and 64 direction-retention fits. [Per-input times, gains and failed-process denominators](validation/r4-score-trajectories-20261123/terminal-site-sampling.md#two-full-data-checks-after-estimating-a-freerate-step-on-fewer-sites)

## November 23 — Native 10,000-tip GTR+R4 projection reuse

The release fitter now reuses DNA child-class projections on eligible AppleClang 21 arm64 nodes. At matched evaluations the first checkout pairs reduced whole CPU from 216.08 to 191.90 seconds on A (four threads) and from 144.27 to 128.12 on independent C (one thread), with identical trees, scores, fitted parameters and work counters in both pairs. All four endpoints passed fixed-state aioi and IQ-TREE checks. Four of 16 checkout fits were available at adoption. The preceding qualification completed 20 fits, including empirical and LG controls with dataset-dependent timings. All 107 CTests and 560 fresh common five-method runs passed. [Performance, compiler scope and pending repetitions](validation/r4-score-trajectories-20261123/dna-projection.md#adoption-in-native-gtrr4-model-fitting)

## November 23 — Profiling FreeRate weights during ordinary 10,000-tip searches

Reserving five evaluations for rates and weights instead of rates alone gained 1.46–6.82 log units across the three matched-evaluation GTR/LG searches. Six 120-search-CPU-second pairs improved by 0.62–29.57, and a 15-second Kew pair lost 5.80. Native and IQ-TREE checks passed for all 33 fitted states. Three four-thread requests returned unsupported in this single-worker prototype. The standing five-method benchmark completed 560/560 fresh runs. [Ordinary search comparisons and controls](validation/r4-score-trajectories-20261123/model-refit-crossover.md#fitting-freerate-weights-in-the-final-five-evaluations-of-ordinary-search)

## November 23 — Choosing better model steps at a fixed budget

With the same 13 full likelihood evaluations, adaptive GTR step lengths improved nine of ten fixed states and tied once. Early C gained 1,191.33 sequence units versus 653.01 with preset lengths. Empirical Kew 4757 gained 225.82 versus 59.81. In a separate 120-cell panel, transferring a complete same-source FreeRate mixture improved 6/10 fitted endpoints and a cross-source mixture improved 1/10. [Equal-work GTR fits](validation/r4-score-trajectories-20261123/gtr-start-default.md#choosing-all-four-gtr-step-lengths-at-the-same-evaluation-cost) · [FreeRate transfer on submitted and fitted branches](validation/r4-score-trajectories-20261123/model-refit-crossover.md#transferring-a-fitted-freerate-mixture-between-gene-families)

## November 23 — Historical baseline and all 120-second GTR schedules on family C

Production beat 899a80c8 by 82,143.86 joint units. The three-early-SPR plus rate schedule beat it by 80,712.35 and moved its first clade at 2.71 versus production's 52.05 search CPU seconds. The early schedule finished after consuming 111.03 of its 120 search CPU seconds. At matched shared-edge lengths the early topology gained 417.12–1,580.34 sequence units across four GTR+R4 assignments. [All eight search receipts, time to baseline, memory and both scoring engines](validation/r4-score-trajectories-20261123/independent-multicopy.md#all-eight-120-second-dna-searches-on-family-c)

## November 23 — A faster recipient-only GTR update on ten 10,000-tip states

The 13-evaluation forward-difference update recovered the 21-evaluation centered update's gain within 0.0182 log units on all ten fixed states. Fitting CPU fell 37.7% and whole-process CPU fell 22.9%. On the early family-C tree it gained 653.01 sequence units at fixed lengths and mixture, compared with 3.83 for 13 ordinary coordinate evaluations. All 64 fits passed independent checks. The separate full crossover found another 1,734.15 units on that tree with the GTR block from a second completed search. [Per-state fits and resources](validation/r4-score-trajectories-20261123/gtr-start-default.md#estimating-the-gtr-update-in-13-likelihood-evaluations) · [All 27 crossed states](validation/r4-score-trajectories-20261123/family-c-dna-blocks-all.json.gz)

## November 23 — Complete 20-run AppleClang qualification

At fixed work the DNA projection preserved all 16 fitted states. Mean CPU was 200.15 versus 179.54 seconds on A and 112.57 versus 113.00 seconds on Kew 4757. At 120 search CPU seconds it gained 2,440.16 joint units on B GTR and lost 43.74 sequence units on Kew. The formatted checkout compiled to exactly the same likelihood object as the calibrated candidate. [All 20 fits, per-input timing and checks](validation/r4-score-trajectories-20261123/dna-projection.md#completed-calibration-of-the-appleclang-gated-dna-projection)

## November 23 — DNA quartet accuracy versus joint score on family C

Moving three early SPRs reduced the 120-second GTR+R4/DTL quartet error from 1.690463% (RF 76) on production to 0.00017529% (RF 16). Its joint score still finished 1,431.52 lower. All six pairs of returned trees passed two independent exact quartet implementations. On protein, reversing the optimization order on the 44 differing edges reproduced every topology contrast within 0.00011 log units. [Quartet counts and fitted scores](validation/r4-score-trajectories-20261123/independent-multicopy.md#exact-quartet-accuracy-of-the-dna-search-schedules) · [Reverse-order branch fits](validation/r4-score-trajectories-20261123/family-c-reverse-discordant-lengths.json.gz)

## November 23 — Default five-method checks for three 10,000-tip studies

The adaptive early-SPR study, current-checkout repeated reconciliation solver and independent-mixture trial completed 560/560 standard comparisons each. All default scientific fields and counted evaluations matched the common reference across the 1,680 new runs. [Five per-method timing columns and full denominators](five_method_comparison.md#november-23--early-spr-counts-repeated-reconciliation-solves-and-a-donor-freerate-mixture)

## November 23 — FreeRate updates within the ordinary model fit

Two interpolated steps gained 2,067.63 joint units while executing on B LG+R4/DTL and 2,664.47 sequence units on empirical Kew 4757 GTR+R4. The much larger final B advantage also reflected a 16-second difference in first-SPR time before the update. All eight 120-search-CPU-second runs were independently rescored. [Local gains, equal-time endpoints and matched-work follow-up](validation/r4-score-trajectories-20261123/model-refit-crossover.md#freerate-updates-during-the-ordinary-model-fit)

## November 23 — Separating the GTR and FreeRate effects on family C

At 120 search CPU seconds, three early SPR moves recovered a closer DNA tree (RF 16 versus 76) but finished 501.39 joint units below the adaptive model schedule. Using the adaptive run's GTR frequencies and exchangeabilities on the early tree, with its own lengths and mixture, gained 1,287.34 sequence units. Replacing its mixture alone lost 47,379.01. Both inference results and all eight crossed states passed native and IQ-TREE fixed-tree checks. [Parameter combinations and original scores](validation/r4-score-trajectories-20261123/independent-multicopy.md#gtr-exchangeabilities-frequencies-and-freerate-on-family-c)

## November 23 — Locally refitting the protein edges that differ

After fitting the 44 topology-specific lengths on each family-C tree, the early topology retained gains of 279.89–918.77 sequence log units across four combinations of shared lengths and mixture. All 24 intermediate states from eight forward-order fits passed independent score checks. [Fixed shared edges, local cost and external replays](validation/r4-score-trajectories-20261123/independent-multicopy.md#fitting-the-44-topology-specific-lengths)

## November 23 — Exact 10,000-tip quartet accuracy and faster counting

Against the known family-C protein tree, production disagreed on 1.69046% of quartets and the early three-SPR plus FreeRate schedule disagreed on 0.00017845%. Comparing the harder six- and twelve-displacement starts now takes 6.87 CPU seconds on average versus 45.31 in the first completed reference run, with identical counts. Python 3.9 and 3.12 passed independent quartet checks. This speedup applies to accuracy benchmarking. [Denominators, quartets corrected and lost, CPU and peak memory](validation/r4-score-trajectories-20261123/independent-multicopy.md#exact-quartet-accuracy-on-family-c-and-counting-time)

## November 23 — Wider pattern tables in ordinary Linux inference

The bounded sparse pattern table matched all 18 fixed-work outputs and all 28 direct probe fingerprints on Linux. Its whole CPU time ranged from 1.3% slower on B GTR to 1.3% faster on Kew 4757 GTR, with a 0.2-second difference on the 297-second A fit. All 24 inferences passed independent rescoring. Four recent study executables also completed the five-method regression, with matching outputs on every one of their 560 rows. [Linux results](validation/r4-score-trajectories-20261123/pattern-class-construction.md#whole-linux-searches-with-the-wider-and-sparse-pair-tables) · [Five-method results](five_method_comparison.md#november-23--initial-model-fitting-and-subtree-pattern-indexing)

## November 23 — Platform dependence in the fixed-model DNA projection

Across 38 completed macOS and GNU/Linux 10,000-tip inferences, all 28 runs with fixed evaluation limits matched their platform's original fitted outputs. The unconditional projection on A GTR+R4/DTL at 554,103 evaluations used 200.98 versus 176.52 CPU seconds on macOS and 292.33 versus 308.08 on Linux. [Full timings, other loci, CPU-capped outcomes and state checks](validation/r4-score-trajectories-20261123/dna-projection.md#full-macos-and-linux-search-calibration-for-the-unconditional-projection)

## November 23 — Realized cost of reserving ten final model evaluations

In full 120-search-CPU-second runs, interpolation in the second FreeRate step finished 562.97 joint units below uninterrupted search on B LG+R4/DTL and 663.02 sequence units below it on Kew 4757 GTR+R4. Kew used only 106.08 of its 120 search CPU seconds. All eight returned states passed native and IQ-TREE checks. [Fit CPU, target crossings, RF and budget boundaries](validation/r4-score-trajectories-20261123/model-refit-crossover.md#terminal-interpolation-in-full-120-second-searches)

## November 23 — Matching branch lengths isolates an early SPR topology gain on family C

The two 10,000-tip protein trees shared 19,953 edges and differed by 44 internal splits on each side. With identical lengths on shared edges and 0.1 on each different edge, the early tree gained 283.03–908.74 sequence log units across both fitted LG+R4 mixtures and both sources of shared lengths. All 20 protein cells passed native and IQ-TREE checks. [Conditional contrasts, RF and original fitted lengths](validation/r4-score-trajectories-20261123/independent-multicopy.md#comparing-the-two-protein-topologies-at-matched-branch-lengths)

## November 23 — Faster 10,000-tip benchmark input preparation

The final generator reduced mean setup CPU from 9.95 to 6.23 seconds (37.4%) and elapsed time from 42.72 to 25.10 seconds. Mean peak RSS went from 159.7 to 150.5 MiB. Both alphabets and four starting RF distances reproduced every expected input hash. The reuse measurements start with an existing simulated family and cover input preparation. [Generator, conditions and full timing evidence](validation/r4-score-trajectories-20261123/independent-multicopy.md#preparing-multiple-starting-trees-on-the-same-10000-tip-alignments)

## November 23 — Reusing identical internal reconciliation solves on 10,000 tips

A four-worker candidate reduced physical dense solves on B LG+R4/DTL from 10,999 to 7,872. One complete 481,325-evaluation search used 523.19 versus 499.18 whole CPU seconds with the same tree, rates and score. On A GTR+R4/DTL the corresponding 554,103-evaluation pair took 216.92 and 214.18 seconds. All 26 returned endpoints passed independent score checks. Both 10,000-tip positive-X DTLX arms timed out at one hour. [Full controls, single-thread result and accounting](validation/r4-score-trajectories-20261123/leaf-columns.md#sharing-identical-internal-reconciliation-solves)

## November 23 — Selecting a FreeRate step at a ten-evaluation limit

On 12 fixed 10,000-tip states, interpolating the second rate update beat the best of three preset schedules ten times and tied twice. Giving the fits fifteen trials produced eight wins, two ties and two losses. At the ten-trial limit the interpolated and joint controls used the same 120 total evaluations and 63.96 versus 63.94 fitting CPU seconds. All 135 experimental and boundary fits passed independent score checks. [Per-state gains, actual expenditures and receipts](validation/r4-score-trajectories-20261123/model-refit-crossover.md#choosing-the-length-of-a-freerate-update-on-a-fixed-tree)

## November 23 — Whole-process calibration of the first pattern-class lookup on GNU/Linux

All 28 fixed-tree probes and 24 ordinary 10,000-tip inferences passed under GCC on Linux arm64. All 18 fixed-evaluation outputs agreed with production. A DNA at 554,103 evaluations used 301.05 versus 296.87 whole CPU seconds, while Kew DNA at 693,674 used 94.90 versus 96.25. The constructor improvement has mixed whole-process effects. [Full conditions, CPU-budgeted scores and external checks](validation/r4-score-trajectories-20261123/pattern-class-construction.md#whole-inference-gnulinux-calibration-of-the-first-combined-lookup)

## November 23 — Most of the independent protein-family score gain is associated with its fitted rate mixture

In 16 fixed-state LG+R4 comparisons on 10,000-tip family C, replacing production's mixture with that from the early three-group fit gained 12,565.12 sequence units on production's tree and 19,048.00 on the early tree. Averaging both orders of replacement assigns 15,806.56 to FreeRate and 1,792.93 to the tree plus fitted lengths. Every cell was verified in native and IQ-TREE. [Full four-by-four likelihood table, interaction and RF](validation/r4-score-trajectories-20261123/independent-multicopy.md#crossing-fitted-branch-vectors-and-rate-mixtures-on-family-c)

## November 23 — Warm IQ-TREE continuation on 10,000-tip fixed topologies

Eight independent branch-then-model optimization stages on the balanced GTR+R4 simulation preserved every submitted split. Across two starts per topology, the best verified aioi-topology sequence likelihood was 1,355.91 above the independently refitted GeneRax radius-three checkpoint. Two model refits on the aioi tree returned slightly lower scores than their supplied branches and model, so the report retains both stages. Unconstrained external searches were still running. [Fitted increments, timings and independent scorer receipts](validation/r4-score-trajectories-20261123/generax-checkpoints.md#alternating-model-and-branch-refits-on-the-two-fixed-topologies)

## November 23 — Early SPR improves accuracy on independent 10,000-tip family C

Under a one-worker 120-search-CPU-second LG+R4/DTL ceiling, three early SPR groups plus a short terminal rate fit improved the joint score by 17,599.28 over production, with true unrooted RF 16 versus 76. The first accepted move occurred at 4.49 versus 97.97 search CPU seconds, and the prototype reached the production endpoint score by 41.08 seconds. Whole-process CPU was 147.09 versus 141.63 seconds. All eight pre-specified protein arms passed independent state rescoring. [Eight schedules, equal ceilings, consumed CPU, RF and target crossings](validation/r4-score-trajectories-20261123/independent-multicopy.md#all-eight-120-second-protein-searches-on-family-c)

## November 23 — Model fitting at the empirical search-budget boundary

On a 10,000-tip Kew 4757 GTR+R4 tree, 135 additional stock model trials on the same branch vector gained 2,987.03 sequence units. The early-rate schedule's advantage fell from 4,114.54 at 693,539 total evaluations to 14.41 at 700,000. Across three paired 120-search-CPU-second runs its Kew score difference ranged from −85.57 to +2,760.41. On TL17 LG+R4 all three gained 480.10–489.18. Both fixed-state scorers verified all 24 endpoints. [Evaluation counts, repetitions and score crossings](validation/r4-score-trajectories-20261123/common-scale.md#how-the-model-fitting-phase-changes-the-empirical-score-at-a-budget-boundary)

## November 23 — Four-worker 10,000-tip DNA inference with platform-specific class projection

On multicopy A, two reversed-order pairs at 554,103 evaluations reduced mean whole-process CPU from 200.15 to 179.54 seconds (10.30%) with identical fitted state and score. The first empirical Kew pair took 108.02 and 110.04 seconds for production and the candidate. Independent native and IQ-TREE scoring passed on all six endpoints. The 20-run calibration of this release-only Apple-arm64 candidate continues. [Conditions, complete A repetitions and empirical control](validation/r4-score-trajectories-20261123/dna-projection.md#whole-search-calibration-of-the-apple-arm64-class-projection)

## November 23 — Standing comparison for three optimizer experiments

The platform-dispatched DNA class projection, protein branch matrix cache and terminal FreeRate interpolation executables each completed all 560 rows with identical scientific fields and counted evaluations relative to the reference. The five methods each contributed 112 fresh successful runs per executable. [Per-method wall means, execution conditions and inventories](five_method_comparison.md#november-23--platform-dispatch-protein-transition-matrices-and-terminal-model-interpolation)

## November 23 — Bounded indexing of sparse subtree pattern pairs

Widening the dense lookup and using bounded linear probing for sparse pairs improved the previous constructor prototype on all eight 10,000-tip alignments. Relative to stock in the same run, construction fell from 91–163 to 41–51 ms for protein and from 230–264 to 86–101 ms for DNA. All 100 second-panel processes reproduced the original class identifiers and layout. Whole-inference calibration remains separate. [Per-input timing, actual path counts and large-input fallback](validation/r4-score-trajectories-20261123/pattern-class-construction.md#using-bounded-arrays-for-sparse-child-pairs)

## November 23 — Faster construction of subtree site classes on eight 10,000-tip alignments

Bounded lookups for tip observations and child-class pairs, with direct assignment for unique children, reduced median construction CPU from 90–156 to 57–89 ms on four protein inputs and from 223–250 to 97–131 ms on their DNA alignments. All 100 measured processes reproduced the complete stock class representation. This measures fixed-tree model workspace setup. Linux and macOS inference calibrations were registered separately. [All five implementations, per-input times and exact-output checks](validation/r4-score-trajectories-20261123/pattern-class-construction.md)

## November 23 — Sampling sites to fit FreeRate on six 10,000-tip endpoints

At five evaluations, both quarter-site samples improved multicopy B LG+R4 by 755 full-alignment log units in 3.71–3.74 fit CPU seconds, versus 742 in 5.17 seconds using all sites. On Kew 4471 LG+R4 they retained 18–30 of the full update's 90-unit gain. On TL17 the two subsets placed above and below the full-site score. All 30 reported configurations passed fixed-state native and IQ-TREE scoring. Twenty additional workspace-lifetime controls preserved the fitted result in every run, with mixed peak RSS changes. [Scores, subset seeds, failure recovery and memory](validation/r4-score-trajectories-20261123/terminal-site-sampling.md)

## November 23 — Early branch-scale profiling consumed the first topology move on both 10,000-tip protein families

At the same 120 search CPU seconds and one worker, early FreeRate selection with a full-data branch-scale profile left zero topology candidates on both multicopy LG+R4 families. The stock schedules evaluated nine and eight candidates. Their final joint scores were higher by 11,717.89 and 13,200.09 units. On GTR+R4 the same experimental schedule gained 1,279.89 units on B and lost 316.43 on A. Native and IQ-TREE fixed-state replays verified all 34 study and reference endpoints. [Per-family schedules, first accepted moves and consumed budgets](validation/r4-score-trajectories-20261123/common-scale.md#matched-cpu-schedules-on-multicopy-families-a-and-b)

## November 23 — Cost of reserving time for FreeRate under the default topology schedule

In the first complete ordinary four-arm comparison on multicopy B LG+R4, fitting FreeRate for ten evaluations improved the pre-reservation score by 1,682.17 units. Continuing the existing search improved it by 2,231.06 units, yielding a 548.89-unit advantage under the same 120-CPU-second ceiling. The experimental adaptive schedule used 115.80 CPU seconds. The four returned topologies were identical and both fixed-state scorers verified every endpoint. [CPU consumed, scores, first topology moves and comparison with the early-SPR schedules](validation/r4-score-trajectories-20261123/model-refit-crossover.md#reserving-time-with-the-adopted-topology-schedule)

## November 23 — FreeRate schedule sensitivity on empirical and simulated DNA

With the same GTR+R4 block-swap protocol, the early FreeRate mixture gained 2,226–2,233 sequence units on Kew 4757 and lost 39,472–39,577 on multicopy B, conditional on the two fitted branch vectors. Moving the update between the sweeps reduced the B deficit and introduced a material nucleotide-model contribution. All 32 DNA block combinations and 56 branch-scaling tests passed fixed-state native and IQ-TREE verification. [Model contributions, actual CPU, trial counts and selected branch scales](validation/r4-score-trajectories-20261123/free-rate-stencil.md#opposite-freerate-effects-on-empirical-and-simulated-dna)

## November 23 — IQ-TREE refits on 10,000-tip GeneRax and aioi topologies

Six IQ-TREE fits compared two frozen GTR+R4 topologies on the balanced 10,000-tip simulation. The experimental 300-CPU-second aioi tree exceeded the GeneRax radius-3 checkpoint by 1,326.01 sequence units after model-only fitting, and by 1,293.06 or 1,293.04 after joint model and branch fitting from the two specified initial branch vectors. All returned splits matched their submitted topology and the two fixed-state scorers agreed within 0.00005. [Fitting modes, timing and all returned branch vectors](validation/r4-score-trajectories-20261123/generax-checkpoints.md#refitting-both-topologies-with-iq-tree)

## November 23 — Complete calibration of the adopted 10,000-tip DNA branch cache

All 18 registered inferences reached their budget with verified output. On B GTR+R4/DTL with one worker, 831dae40 reached the historical 899a80c8 joint score after 34.77 of 120 search CPU seconds, and finished 34,786.06 units higher at RF 66 versus 120. Relative to its immediate code predecessor it gained 2,424.06 sequence units at the same RF. On multicopy A at a fixed 554,103 evaluations the same result used 200.83 versus 211.51 whole-process CPU seconds. The four-worker matched-work LG control retained its previous score and timing. [Complete calibration, timing and native/IQ-TREE verification](validation/r4-score-trajectories-20261123/dna-projection.md#complete-calibration-of-the-adopted-dna-branch-cache)

## November 23 — Protein likelihood kernels after branch and model changes

Three isolated variants completed 98 direct runs with identical numerical results. Constructing observed-tip columns for all eligible LG+R4 nodes and caching ancestor transition matrices each took more kernel CPU on every fitted 10,000-tip protein alignment. Restricting columns to pairs of observed children gave mixed results. The separate workspace-handoff and transition-arithmetic study binaries each passed 560/560 fresh standing fits. [Four datasets, ambiguity and zero-rate controls, and standing-suite receipts](validation/r4-score-trajectories-20261123/dna-projection.md#exact-kernels-for-observed-protein-tips-and-changed-branches)

## November 23 — Early model and branch effects across all four 10,000-tip conditions

All 20 interventions returned the same unrooted topology as their respective stock comparison. When the rate update preceded both sweeps, the fitted model contributed +2,259.10 log units on Kew GTR and +505.88 on TL17 LG at the emitted branch scales. On multicopy B LG the corresponding model and branch-vector effects were −2,234.37 and −15,533.59. All 64 model/tree combinations passed native and IQ-TREE checks. [Paired contributions and resources](validation/r4-score-trajectories-20261123/free-rate-stencil.md#model-and-branch-contributions-across-all-four-conditions)

## November 23 — Ordinary LG+R4/DTL controls on held-out 10,000-tip family C

At the 120-second, one-worker search CPU ceiling the adopted 831dae40 build improved over 899a80c8 by 11,566.81 joint log units and reduced unrooted RF to simulated truth from 114 to 76. It reached the historical endpoint at 97.97 search CPU seconds. Whole-process CPU was 149.70 versus 141.63 seconds and peak RSS 4.33 versus 2.10 GiB. These are two verified fits out of 24 registered, one per binary, on a new family with 1,000 species. [Comparable model, branches, CPU, resource use and fixed-state replays](validation/r4-score-trajectories-20261123/independent-multicopy.md#third-independently-generated-family-at-120-cpu-seconds)

## November 23 — Source of the early rate-step loss on 10,000-tip multicopy B DNA

Under the 120-second, four-worker GTR+R4/DTL schedule all six unrooted topologies on B matched. After adjusting the common branch scale on both returned trees, the fitted early FreeRate mixture accounted for losses of 39,576.83 and 39,471.54 sequence log units. The GTR nucleotide blocks accounted for 26.14 and 26.02. Every returned and crossed state passed native and IQ-TREE checks. Results are scoped to these fitted models, family and budget. [Reciprocal branch/model swaps, conditional contributions and all tested scales](validation/r4-score-trajectories-20261123/free-rate-stencil.md#why-the-early-rate-step-lost-39132-joint-units-on-multicopy-b-dna)

## November 23 — Platform-specific eligibility for fixed-tree pattern reuse

Across 104 direct checks of fixed-model child-class projection, a ratio of 1.5 gave the lowest kernel CPU on all five fitted AppleClang GTR+R4 states. It slowed four of five under GCC. All 24 GNU ordinary fits passed independent native and IQ-TREE replays, including exact agreement within every fixed-work group. An AppleClang-only candidate passed 107/107 reference-enabled tests. Both the always-on study and the adaptive terminal-model study completed 560/560 fresh standing fits with zero scientific differences. [Thresholds, GNU whole-search results, guarded build and method inventories](validation/r4-score-trajectories-20261123/dna-projection.md#how-many-child-pattern-classes-justify-reuse)

## November 23 — Protein transition arithmetic in 10,000-tip ordinary searches

All 40 macOS/Linux budget-limited fits passed independent terminal checks. On GNU the 2.45-fold matrix-construction speedup produced whole CPU changes from 31.47 to 30.78 seconds on TL17 LG and from 258.04 to 258.29 on the 478,958-evaluation B LG fit. On AppleClang the latter fit took 149.29 versus 142.59 seconds in one pair. Trees, fitted parameters, scores and work matched in every fixed-work group. [Full inference measurements, timed controls, RF and paired native/IQ scores](validation/r4-score-trajectories-20261123/dna-projection.md#whole-search-effect-of-faster-protein-transition-matrices)

## November 23 — Testing whether to repeat a successful FreeRate direction

All 80 fixed-tree fits in the ten-state panel completed, plus 24 fits on six additional starting states. A successful rate step gave conflicting guidance on the next five evaluations. On a production B LG endpoint the next rate step recovered 47.06 log units and a joint rate-and-weight step recovered 244.29. On the earlier Kew 4757 GTR endpoint the gains were 403.34 and 61.55. Independent native and IQ-TREE checks verified all returned states. [Ten- and fifteen-evaluation results and additional empirical and simulated controls](validation/r4-score-trajectories-20261123/model-refit-crossover.md#when-the-next-freerate-direction-changes)

## November 23 — Longer search budgets on multicopy and empirical 10,000-tip families

The frozen GTR initialization build reached the historical 899a80c8 600-second joint score in 65.74 search CPU seconds on multicopy A and 71.26 on B. At 600 seconds its incremental changes relative to the immediate parent were +0.44 and −2.62. The 300-second LG control matched its immediate parent. All 15 prespecified fits completed with recorded budget exhaustion. All 45 tree/model combinations and both selected scales for 20 additional comparisons passed independent aioi and IQ-TREE checks. [Five longer searches with per-family limits, RF, resources and score attribution](validation/r4-score-trajectories-20261123/gtr-start-default.md#five-longer-searches-at-300-or-600-cpu-seconds)

## November 23 — Early FreeRate timing on two empirical loci and multicopy DNA and protein

At 120 search CPU seconds, moving the rate-only model update ahead of both branch sweeps improved Kew 4757 GTR by 2,218.21 and TL17 LG by 485.54, but lowered multicopy B GTR and LG joint scores by 39,131.71 and 17,767.96. Moving it between sweeps produced +2,760.41, +480.10, −3,449.29 and +622.08 respectively. All 24 terminal states passed independent native and IQ-TREE replays. The four-worker B comparisons all finished at RF 66 to truth. [All six schedules, scores, resources and historical targets](validation/r4-score-trajectories-20261123/free-rate-stencil.md#timing-an-early-freerate-step-across-four-10000-tip-conditions)

## November 23 — Platform dependence of fixed-tree DNA projection reuse

At 554,103 evaluations on 10,000-tip family A, four-worker GTR+R4/DTL returned identical models, trees, scores and work within each platform. Adding fixed-tree child-class reuse to branch-sweep reuse reduced mean CPU from 206.49 to 177.93 seconds on AppleClang across two runs per arm. On the Linux GCC 13.3 checkout pair it increased CPU from 292.33 to 308.08 seconds. Linux fixed-tree checks matched in 28/28 processes, and the separate dense LG+R4 tip-column trial matched in 34/34 with higher kernel CPU on all four fitted data sets. These experimental changes are under investigation. [Complete family A factorial cell, GNU checkout comparisons and LG controls](validation/r4-score-trajectories-20261123/dna-projection.md#reusing-dna-child-projections-during-fixed-tree-model-fitting)

2026-11-23 — The rate-only and conditional-weight terminal-refit prototypes finished their shared 112-input, five-method regression suites. Each recorded 560 successes and identical scientific endpoints and work counts. The rate-only run reused 224 inventory-verified November 22 GeneRax rows. The conditional-weight run executed all 560 jobs fresh. [Regressions, method timings and provenance](five_method_comparison.md)

2026-11-23 — In two four-arm 10,000-tip family-B LG+R4/DTL runs, a reserved five-evaluation rate update improved joint log likelihood over ordinary continuation by 1,565.56 (two early SPR moves, RF 28) and 1,559.57 (three, RF 8). Peak RSS on the two-move fit rose from 2.14 to 4.15 GiB. All eight budget-limited fits and 40 separate ten-evaluation fixed-branch fits passed independent scoring. The second rate direction beat a joint direction on all six productive starts; a joint direction improved three of four initially flat states. [Per-fit scores, CPU, RSS and replays](validation/r4-score-trajectories-20261123/model-refit-crossover.md#two-versus-three-early-moves-with-a-reserved-update)

2026-11-23 — The fixed-topology 10,000-tip IQ-TREE continuous-refit audit finished all 24 registered processes. Sixteen states passed both native and IQ-TREE replays. Six original model-only invocations rejected the selected fixed-branch option, and two combined fits reached their wall limits. At the 600-search-CPU-second multicopy-B GTR endpoint, external branch-only and model-only gains were 0.44 and 6.81; allowing both to vary gained 70.31. [All six endpoints, original errors, timeouts and CPU costs](validation/r4-score-trajectories-20261123/model-refit-crossover.md#optimizing-branches-and-the-model-on-each-returned-topology)

2026-11-23 — On the regenerated balanced 10,000-tip GTR+R4 benchmark, the 300-search-CPU-second experimental aioi fit recovered the generating topology (RF 0). The three available ordinary GeneRax stage checkpoints shared RF 44. At each program's own continuous parameters the aioi sequence score was 1,341.46 units above the radius-3 incumbent. The ranking reversed under the GeneRax model on both programs' branch vectors. All 18 fixed-state replay processes passed. The GeneRax search was still running and the budgets differ. [Checkpoints, model swap, root and DTL convention, costs and audit](validation/r4-score-trajectories-20261123/generax-checkpoints.md)

2026-11-23 — In the first four-arm 10,000-tip ordinary family-B LG+R4/DTL comparison, reserving a five-evaluation rate update under the same 120-search-CPU-second ceiling improved joint log likelihood by 1,559.57 over ordinary continuation. All four fits returned verified budget-limited results, RF 8 and the same reconciliation score. The prototype passed 107/107 CTests and all 18 controls. Forty other registered ordinary fits lie outside this first-group snapshot. In the separately completed fixed-tree study, profiling FreeRate weights improved five of six states at cap 5 but lost on four at cap 10. All 54 sequence fits passed native/IQ-TREE replays. [Scores, resource costs, limitations and inventories](validation/r4-score-trajectories-20261123/model-refit-crossover.md#reserving-part-of-the-ordinary-inference-budget)

The native 10,000-tip DNA branch sweep now caches the unchanged child's projection for eligible four-category FreeRate fits. The adopted build passed 107/107 reference-enabled CTests and all 560 fresh five-method runs. With counted work and full output fixed, mean CPU on Kew 4757 GTR+R4 fell from 15.80 to 14.02 seconds, and one four-worker multicopy B LG+R4 control took 134.12 versus 134.36 seconds. The integrated 10,000-tip A GTR+R4 family at 554,103 evaluations saved 7.2% CPU on macOS and 13.2% on AArch64 Linux (one pair per platform). [Production checks, peak memory and measured limitations](validation/r4-score-trajectories-20261123/dna-projection.md#adopted-dna-branch-projection-cache)

The fixed-state IQ-TREE replay now represents an exact zero FreeRate category as an invariant class. On 10,000-tip Kew 4757 GTR+R4, independent scalar pruning confirmed aioi at −771,945.937418. IQ-TREE's literal zero-category replay differed by +1,056.0267; explicit invariant mass agreed within 0.0001. Ten boundary and positive controls across GTR and LG passed and all 23 archived positive-rate state command pairs were preserved. The fixed comparison still observes a 1.65-log-unit discrepancy at a strictly positive rate near 1e−12 on Kew. [Model specifications and independent site-level reconstruction](validation/fixed-r4-iqtree-20261123/README.md#fixed-models-with-an-exact-zero-rate)

The AArch64 GNU scalar transition regression reproduced 343 differences in 1,200 historical values. A compiler-specific accumulator correction passed all 1,200 with contraction enabled and disabled. A protein/codon candidate using independent output rows on GNU and weighted source rows on AppleClang matched 39,071,712 transition entries across both compilers, both contraction modes and public/cached-factor paths. The GNU LG four-row component used 0.675 versus 1.654 kernel CPU seconds; the AppleClang LG weighted-row component used 1.229 versus 1.424. Ordinary tree-inference timings are being measured separately. [Arithmetic controls and timing by generator](validation/r4-score-trajectories-20261123/dna-projection.md#recovering-scalar-transition-accuracy-and-cpu-efficiency)

The integrated DNA branch-projection candidate completed 46/46 budget-limited 10,000-tip fits. All 34 fixed-evaluation outputs reproduced the paired trees, branch lengths, model, scores and work. At 554,103 evaluations on multicopy family A, process CPU fell from 221.11 to 205.25 seconds on macOS and from 372.44 to 323.26 seconds on AArch64 GNU/Linux. Three multicopy DNA comparisons entered the first improving SPR 6.63–7.88 search CPU seconds sooner. A four-worker macOS protein control returned a 2,239.71 lower joint score under a 120-second CPU ceiling. [All fixed-work and timed results, negative controls and 899a80c8 crossings](validation/r4-score-trajectories-20261123/dna-projection.md#two-platform-whole-search-comparison-on-the-integrated-parent)

The six-state 10,000-tip native refit panel completed all 54 fits and their fixed-model aioi and IQ-TREE score checks. Raising the rates-only ceiling from five to ten evaluations retained the better three-move B LG+R4 topology at a smaller joint margin of +168.46. Both B trees plateaued by ten evaluations. On multicopy A GTR+R4, changing rates alone gained zero, while adding joint rate and weight proposals gained 709.37 at cap twenty. These measurements add work after tree inference. [Efficacy, actual evaluation counts and whole-process costs](validation/r4-score-trajectories-20261123/model-refit-crossover.md#where-a-second-rate-update-pays-off)

The 10,000-tip Kew 4757 study reproduced early recovery of the first unsplit GTR+R4 target at 61–63 search CPU seconds. At the 120-second limit its rates-only advantage against the concurrent unsplit fit changed from +2,760.41 to −632.54 across two experimental binaries. On identical unsplit branch lengths the ordinary parameter fits completed 12 versus 147 trials. Independent aioi and IQ-TREE scores verified all 16 terminal states across three panels. On the separate 10,000-tip LG dataset, independent one- and four-thread IQ-TREE searches retained the same iteration-1 candidate, with unrooted RF 44 to the supplied tree. Both searches were still in progress at collection. [Kew matched objectives](validation/r4-score-trajectories-20261123/free-rate-stencil.md#repeat-of-the-kew-schedule-comparison) and [IQ-TREE checkpoint agreement](validation/r4-pruning-kernels-20261122/README.md#intermediate-result-from-the-full-iq-tree-lgr4-search)

Five additional full-data evaluations of the native FreeRate proposal reversed the joint-likelihood ranking of the two original 10,000-tip LG B trees. Three early SPRs (RF 8) gained 2,261.85 sequence log units versus 557.70 with two SPRs (RF 28). Separate constant-DTL evaluations measured a final +1,225.63 joint advantage for three moves. The rate step took about 5.1 CPU seconds on each tree, in addition to the original 120-second inference budget. All 18 initial fits and ten fixed-DTL replays were verified. [Matched five-evaluation comparison](validation/r4-score-trajectories-20261123/model-refit-crossover.md#five-native-evaluations-after-the-topology-search)

Model refitting reversed the likelihood ordering of two 10,000-tip LG+R4 trees on multicopy family B. Three early SPRs reached RF 8 versus 28 for two, but initially scored 492.87 sequence log units lower. On fixed branches, IQ-TREE model refits favored three moves by 201.95. Refitting all branches and the model favored three by 201.92. All 60 model-block combinations and 24 global branch-scale profiles were replayed independently in both engines. The refit work is additional to the original inference budget. [Fixed-tree refit and search accuracy](validation/r4-score-trajectories-20261123/model-refit-crossover.md)

On eight matched 10,000-tip Mac CPU-budget conditions, a 32-pattern FreeRate proposal checked on all sites followed by one early SPR reached both the unscreened and the historical 899a80c8 terminal objective in 8/8. At 15 seconds on simulated family B with LG+R4, moving first instead recovered two more splits but lost 18,730 joint log units. With 120 seconds on family B GTR+R4, moving first and delaying the rate screen gained 596.2 over the unscreened fit. All 100 registered fits were budget-limited and verified, and the exact frozen binary passed 83 native tests. [Methods, all schedules and trajectories](validation/r4-score-trajectories-20261123/early-spr-order.md)

On 10,000-tip empirical Kew 4757, an ordinary 120-search-CPU-second GTR+R4 fit gained 2,760.41 sequence log units against stock by updating FreeRate rates after one branch sweep. Updating both rates and weights gained 1,508.70. All four verified fits retained the input topology, and both engines independently rescored their endpoints. [First four ordinary fits and time to common targets](validation/r4-score-trajectories-20261123/free-rate-stencil.md#early-freerate-updates-in-ordinary-120-cpu-second-kew-inference)

A 96-fit fixed-branch comparison found a 4.77-log-unit gain from a smaller joint FreeRate step on a 600-second GTR endpoint, while larger unit-scaled steps recovered considerably more likelihood on early Kew GTR and multicopy LG endpoints. Every fitted state was checked in both engines. [Model-specific step lengths and controls](validation/r4-score-trajectories-20261123/free-rate-stencil.md#step-length-and-joint-freerate-directions)

Across 72 fixed 10,000-tip states, two bounded common-scale searches agreed with a wider reference on 32 strict model choices and four ties. A 32-pattern pilot reduced the worst shortfall on independent multicopy B from 28,174.86 to below 0.000001 sequence log units. The pilot added CPU cost and missed up to 6.23 log units on the original cohort. [Per-site shortfalls and independent scores](validation/r4-score-trajectories-20261123/common-scale.md)

In an AArch64 GCC 13 replication on 10,000-tip multicopy family B, nine matched-work pairs preserved the scientific results. Four-worker whole-process CPU fell 6.0% on the long GTR+R4 fit and 1.4% on LG+R4. The 15-CPU-second LG fit lost 63.19 joint log units at the same RF. [All 22 GNU runs and single-copy control](validation/r4-score-trajectories-20261123/leaf-columns.md#gnulinux-replication-on-multicopy-family-b)

On 10,000-tip GTR+R4 fitted branches, joint frequency and exchangeability proposals gained 59.81, 448.14 and 350.86 sequence log units on Kew 4757 and multicopy B and A, respectively, at 21 evaluations. The corresponding stock gains were 11.21, 2.61 and 1.26. [Seven-state fixed-tree comparison with external replays](validation/r4-score-trajectories-20261123/gtr-start-default.md#joint-frequency-and-exchangeability-updates-on-fixed-branches)

The corrected fixed-tree analytical FreeRate gradient was timed in 68 successful alternating processes on 17 10,000-tip states. The 15 interior states reduced physical traversals from five to one. Two exact-zero controls retained 13 traversals. [Per-model kernel and whole-probe CPU and RSS](validation/r4-score-trajectories-20261123/free-rate-stencil.md#cpu-cost-of-the-corrected-analytical-gradient)

On two 10,000-tip LG+R4 topologies at the same fixed model, setting every unrooted branch to the same length reduced the intermediate IQ-TREE checkpoint’s sequence advantage over the input tree from 18,009.41 to 2,156.64. Its DTL advantage was 16.25 under both length treatments. [Rooted comparison and independent fixed scores](validation/r4-pruning-kernels-20261122/README.md#how-much-of-the-intermediate-protein-score-carries-over-at-common-branch-lengths)

On 10,000-tip trees at fixed fitted branch lengths, one FreeRate update using per-pattern derivatives gained 2,336.86 sequence log units on Kew GTR+R4 and 2,616.25 on multicopy B LG+R4 in five evaluations. The direction that improved Kew GTR yielded no gain on either simulated GTR start, where jointly updating rates and weights gained 659–1,267. All 39 corrected fits passed independent fixed-state replay, including small-budget and boundary controls. [All starts, CPU, acceptance and replay coverage](validation/r4-score-trajectories-20261123/free-rate-stencil.md#one-freerate-update-before-further-branch-adjustment)

Fifty-four fixed-tree optimizer fits on genuine 10,000-tip GTR+R4/LG+R4 alignments retained independently verified scores. At 112 counted evaluations, the five-traversal gradient raised five of seven sequence log likelihoods by 11.82–453.77. At convergence on TL17 LG it took 260 evaluations and 118.86 process CPU seconds versus 372 and 167.18 with stock. [Whole-optimizer budgets and per-arm measurements](validation/r4-score-trajectories-20261123/free-rate-stencil.md#fixed-tree-optimizer-under-evaluation-limits)

A single-traversal analytical FreeRate derivative passed independent numerical checks on 15 positive 10,000-tip fitted or boundary-adjacent states and exactly matched the original bounded calculation on two zero-rate controls. The second trial corrected category-order handling and distinguished finite-difference truncation from an incorrect slope on a fitted empirical GTR state. The method remains experimental. [All 145 processes and tolerances](validation/r4-score-trajectories-20261123/free-rate-stencil.md#direct-differentiation-of-freerate-on-fitted-branches)

## Shared species observations in the default DTL verifier (2026-11-23)

The production Release build now reuses dense solutions for duplicate species observations while checking the residual of every mapped gene tip. All 97 reference-enabled checkout tests passed. The actual release executable reproduced the frozen candidate on two multicopy 10,000-tip fits and one empirical sequence-only control, including exact tree, likelihoods, model, counters and verification diagnostics. All 560 fresh five-method runs completed. [Default path and measured resource use](validation/r4-score-trajectories-20261123/leaf-columns.md#checkout-verification)

On the registered 10,000-tip LG+R4 alignment, the live default IQ-TREE search recorded −2,912,205.35041 at iteration 8 with RF 44 from the starting tree. The archived aioi evaluation-limited and 300-search-CPU-second fits scored 1,217.10 below and 2,728.82 above this intermediate sequence likelihood. The IQ-TREE checkpoint marked the search unfinished. Fixed-state scoring agreed across engines within 0.000014 with a common full-precision model. [Search state, score components and scope](validation/r4-pruning-kernels-20261122/README.md#intermediate-result-from-the-full-iq-tree-lgr4-search)

Reusing a child's transition products within a fixed-tree model evaluation preserved all root-category vectors in 52 full-width checks. In 24 optimizer processes the scientific fields matched exactly between paired runs. GTR+R4 fixed-tree fits took 1.15–1.28 times as much process CPU with the original kernel as with reuse. LG+R4 showed no consistent gain. [10,000-tip model and dataset breakdown](validation/r4-score-trajectories-20261123/dna-projection.md#reuse-during-fixed-tree-model-optimization)

An independent GCC 13 AArch64 component comparison confirmed that caching the unchanged DNA child projection reduced one-worker whole-process CPU by 12.8% on Kew 4757 at 100,000 evaluations and 3.6% on multicopy family A at 180,000. All eight CLI fits and 40 direct traces retained their respective exact outputs. The archive preserves the initial signal-9 interruption separately. [GNU/Linux measurements and RF](validation/r4-score-trajectories-20261123/dna-projection.md#gnulinux-component-replication)

Two 10,000-tip fixed-tree endpoints now have a complete GTR+R4 model crossover. Independent aioi and IQ-TREE replays agreed within 0.000050 across all 32 mixtures. On Kew locus 4757 at 120 search CPU seconds, replacing only the four R4 rates gained 2,734.14 sequence log units of the available 4,094.74. On multicopy family B at 600 seconds, the entire model refit gained 6.82. Both engines also replayed the eight globally scaled branches per endpoint. [Model blocks and interactions](validation/r4-score-trajectories-20261123/gtr-start-default.md#which-model-coefficients-account-for-the-fixed-tree-gap)

## External conditional refits of two 10,000-tip endpoints (2026-11-23)

On the 120-search-CPU-second Kew 4757 GTR+R4 topology, IQ-TREE improved the sequence log likelihood by 4,094.73 by fitting only the 14 model parameters. On the 600-second multicopy B endpoint, refitting only the branch lengths gained 0.44. Independent fixed-state evaluators agreed within 0.000021. Two refits, one rejected default command and 21 outstanding conditions form the first snapshot. [Scores, elapsed CPU and fitted states](validation/r4-score-trajectories-20261123/gtr-start-default.md#how-much-likelihood-remained-on-two-returned-topologies)

## Early SPR count on an independent multicopy family (2026-11-23)

In 20 one-worker 10,000-tip searches with known truth, three early SPR moves recovered RF 8 under GTR+R4 and LG+R4, versus RF 28 with two. The third move improved joint likelihood at 15 search CPU seconds under both models. The 120-second joint scores and exact quartet errors are recorded for every schedule. [All five schedules, resource use and scores](validation/r4-score-trajectories-20261123/independent-multicopy.md#two-or-three-early-spr-moves-on-independent-family-b)

## Shared observations in the independent DTL verifier (2026-11-23)

On two 10,000-tip multicopy families, sharing dense solutions for identical species observations reduced the physical solve count from 19,999 to 10,999 while preserving each tip’s independent residual check. All nine fixed-work macOS pairs returned identical scientific outputs. Four-worker process CPU fell from 221.34 to 212.23 seconds for GTR+R4 and 144.56 to 137.73 for LG+R4 on family A. [Integrated and component measurements, memory, and regression controls](validation/r4-score-trajectories-20261123/leaf-columns.md)

## Timing the early topology proposal on its own (2026-11-23)

On the independent 10,000-tip family the isolated first SPR recovered RF 66 for GTR+R4 and LG+R4. In the two fresh 15-second pairs it finished below the GTR-start control by 1,952.15 and 417.23 joint units, respectively. The combined FreeRate and SPR schedule outscored the isolated move in the short comparisons. All 22 GNU executions returned verified partial results. [Simulated truth, empirical controls and both longer-budget results](validation/r4-score-trajectories-20261123/early-spr-linux.md)

## Five traversals for the FreeRate part of a numerical gradient (2026-11-23)

On nine fitted 10,000-tip GTR and LG states, five full-data traversals estimated all six FreeRate derivatives 2.52–2.67 times faster than the separate central evaluations. The method met its registered score and gradient tolerances in 15/15 conditions, including two zero-rate exact fallbacks. The prototype uses exact scores to accept states. The ordinary search speed and terminal likelihood are measured separately. [Numerical errors, timing and source models](validation/r4-score-trajectories-20261123/free-rate-stencil.md)

## Evaluation ceilings around the first GTR rearrangement (2026-11-23)

Ten new fixed-ceiling searches on 10,000-tip multicopy family B reproduced all four previously observed GTR+R4 120-second endpoint states at their work indices. The parent had higher joint likelihood at all four shared ceilings. The new start gained 15,266.82 units at 432 evaluations after each arm’s first SPR, using 32,645 more total evaluations. Eighteen independent fixed-state replays confirmed the sequence scores. [CPU, exact work and RF](validation/r4-score-trajectories-20261123/gtr-start-default.md#matching-the-work-around-the-first-spr)

## Integrated GNU/Linux site-block comparison with historical 899a80c8 (2026-11-23)

Four matched 10,000-tip multicopy LG+R4 fits at 1,000 evaluations and 6 GiB on GNU/Linux used 505.89 and 489.03 CPU seconds for the parent, versus 413.85 and 402.99 for the integrated implementation. The returned trees, model parameters, scores and logical evaluation counts matched. At 120 search CPU seconds, the integrated version reached the historical terminal objective at 107.74 seconds on the multicopy family and 114.37 seconds on empirical Kew 4471. All 16 eligible fits returned verified partials and both 32 MiB controls rejected the run. [Endpoint scores, CPU, RSS, RF and per-execution inventories](validation/blocked-edge-endpoint-20261123/README.md#integrated-gnulinux-run-against-899a80c8)

## Fixed-work DNA sibling projections on two 10,000-tip multicopy families (2026-11-23)

On macOS the GTR+R4 prototype reduced CPU from 223.10 to 213.71 seconds on multicopy A at 554,103 evaluations. At 180,000 evaluations CPU fell 6.7% on A, 1.5% on independent B and 13.6% on empirical Kew 4471. All fixed-work pairs matched in tree with branch lengths, parameters, all scored components and counters. All 28 searches and 40 direct processes returned verified outputs. A separate GNU/Linux component retry is in progress following a killed parent process. [Raw timings, empirical controls and historical scores](validation/r4-score-trajectories-20261123/dna-projection.md)

## The GTR start on independent multicopy DNA at 600 CPU seconds (2026-11-23)

With 10,000 tips, 1,000 species and one worker, the new and preceding versions recovered the same topology (RF 68) and differed by 2.62 joint log units in favor of the preceding version. The new start exceeded historical 899a80c8 by 12,192 joint units and reached its 600-second score at 71.26 search CPU seconds. Nine tree/model combinations and eight rescaled states were independently evaluated with native aioi and IQ-TREE. Historical targets are now available for all 16 earlier short runs. [Timings, RSS, historical scores and branch-scale analysis](validation/r4-score-trajectories-20261123/gtr-start-default.md#independent-multicopy-b-at-600-search-cpu-seconds)

## Moving sequence-model fitting ahead by one branch sweep (2026-11-23)

At 120 search CPU seconds on the 10,000-tip multicopy simulation, shortening the initial sweep schedule advanced the first SPR to 35.72 seconds from 62.87 under GTR+R4 and to about 53 from 100 under LG+R4. The shorter fits ended 7,158 and 5,105 joint log units lower, at the same RF 66. At 410,000 evaluations, the GTR result favored the shorter schedule by 16,319 units at RF 66 versus 106. The shorter schedule improved four of ten timed conditions and the default retains two initial sweeps. All 36 searches and 22 boundary checks returned verified partials. [Individual gains, empirical controls, timings, RSS and historical targets](validation/r4-score-trajectories-20261123/sweep-allocation.md)

## Fixed-state IQ-TREE replay of the GTR initialization benchmark (2026-11-23)

IQ-TREE 3.1.4 and the native checkout independently scored the eight actual terminal trees and fitted models used in the 120-second GTR comparisons and the 15-second LG control. All 16 evaluations succeeded, with a maximum IQ-TREE deviation below 0.00005 sequence log units. This reproduces the sequence component for the returned states. The external end-to-end searches have separate stopping criteria. [Per-state score differences and all eight trees and models](validation/r4-score-trajectories-20261123/gtr-start-default.md#independent-terminal-sequence-likelihoods)

## Initializing large GTR+R4 fits from sister-tip observations (2026-11-23)

The default 10,000-tip GTR+R4 search now scores a sister-pair estimate of base frequencies and exchangeabilities before optimizing branches. At 120 search CPU seconds, the integrated implementation gained 11,351 and 15,178 joint log units on two independent 1,000-species multicopy families at equal RF 66, and 28,785 sequence log units on Kew 4757. Its first SPR occurred later on both simulations. The update cost 0.26–0.46 process CPU seconds and one full evaluation. The checkout passed 97 tests and two ordinary 10,000-tip parity checks. The benchmark build passed 107 tests and all 336 aioi runs in the common 560-run panel. [Eligibility, timing, memory, topology and comparison with 899a80c8](validation/r4-score-trajectories-20261123/gtr-start-default.md)

## Testing start estimates that account for sister-pair distance (2026-11-23)

On the 10,000-tip Kew 4471 and 4757 alignments, the stratified GTR start gained 177–362 sequence log units over direct counts across the primary 15- and 120-second trials. On the asymmetric multicopy simulation it gained 1,286 joint log units at 15 seconds and lost 318 at 120, with equal RF in each pair. Delaying the FreeRate screen until after the first branch sweep cost 36,458 log units at 15 seconds and gained 3,362 at 120 when both arms made an early SPR. All 107 CLI runs returned verified budget-limited fits. [Fixed-tree checks, timings, RF and all outcomes](validation/r4-score-trajectories-20261123/stratified-start.md)

## Early topology recovery on the independently generated multicopy family (2026-11-23)

At 15 search CPU seconds, a 32-pattern FreeRate screen followed by one early SPR reduced RF from 120 to 66 under GTR+R4 and to 68 under LG+R4 in both execution orders. The other five arms retained the starting topology. At 120 seconds LG still gained 4,567.85 joint log units over the warm-start control, while DNA reached the same RF 66 and scored 766.36 lower. All 36 processes are accounted for, including the historical LG memory failure and 35 verified partial fits. [Independent suite, quartet changes, first moves, CPU, RSS and all outcomes](validation/r4-score-trajectories-20261123/independent-multicopy.md)

## Separating frequencies and exchangeabilities in initial GTR estimates (2026-11-23)

On two 10,000-tip multicopy simulations and three Kew loci, the estimated exchangeabilities alone recovered 88.7–93.4% of the gain from updating the entire GTR model on the starting tree. All 48 fixed-state evaluations succeeded, with native and IQ-TREE sequence scores differing by at most 0.000049. At 120 search CPU seconds, the experimental start improved the joint score by 18,714 on the first multicopy family and 26 on the independent family. Each pair finished at the same RF distance. On an earlier 300-second pair the joint score rose by 34 while RF worsened from 66 to 68. [All 44 search outcomes, first moves, costs and parameter controls](validation/r4-score-trajectories-20261123/gtr-start.md)

## Reusing resident site blocks during branch optimization (2026-11-23)

At 300 evaluations on the 10,000-species Kew 4757 alignment, LG+R4 CPU fell from 67.70 to 49.57 seconds with a 3 GiB limit and GTR+R4 from 28.23 to 23.69 seconds with 2 GiB. Both pairs matched in final tree with lengths, scores, parameters and search work. On the simulated 10,000-tip multicopy family with 6 GiB, LG+R4 used 17–19% less CPU on Linux and 22% less on macOS with a 1,000-evaluation ceiling (1,000 consumed on Linux and 999 on macOS). IQ-TREE 3.1.4 independently reproduced all four fixed-tree sequence log likelihoods within 0.0001. The integrated binary passed 107 CTests and all 336 aioi fits in the 560-fit comparison. [Per-arm CPU, wall time, RSS, scientific checks and limits](validation/blocked-edge-endpoint-20261123/README.md)

## Timing the FreeRate screen within the first branch pass (2026-11-23)

On Kew TL17 LG+R4, delaying the 64-pattern screen until 625 or 2,500 of 19,998 edges had been adjusted still cost 637 or 549 sequence log units relative to disabling it at 15 search CPU seconds. All four fits returned identical FreeRate weights and rates. On the asymmetric protein simulation all four 120-second fits reached RF 66. The disabled screen accepted its first SPR at 100.40 seconds, the immediate screen at 104.65, and the delayed screens at 104.15 and 103.09. All 52 comparison fits and 12 evaluation-boundary controls returned verified partials. [Full panel, RSS, historical targets and stopping reasons](validation/r4-score-trajectories-20261123/branch-prefix.md)

## Comparing verified scores at unequal search CPU limits (2026-11-23)

The R4 benchmark can run a 15-second candidate against a 120-second reference in one command. It records both search limits, the verified terminal score difference and the ratio of measured whole-process times when the candidate reaches the reference score. Ten native CLI invocations exercised shorter, longer, equal, fixed-work and single-arm fits, including a candidate paired with a deliberately failed reference command. Six invalid configurations were rejected before input generation. The comparison reproduced all 30 verified short-to-long pairs in the 10,000-tip Linux archive, including the six that reached their reference. [Benchmark options](../benchmarks/cpu_budget_r4/README.md) · [Linux data and denominators](validation/r4-score-trajectories-20261123/linux-six-arm.md)

## Effect of absolute branch length on fitted FreeRate comparisons (2026-11-23)

On Kew 4757, independently optimizing one common length multiplier at each fitted tree/model pairing reduced the primary LG+R4 model–branch interaction from 2,474.17 to 0.0012 log units at 15 search CPU seconds and from 2,501.06 to 0.0092 at 120. All six model/ceiling/order comparisons retained their winner. The 24 profiles used 460 additional full-alignment evaluations outside the search budgets. The public replay verified all 24 scaled Newicks with native aioi and IQ-TREE 3.1.4 within 0.000052 log units. [Scale profiles and reproduction](validation/fixed-r4-iqtree-20261123/kew-4757.md#profiling-a-common-multiplier-on-all-branch-lengths)

## Six-arm Linux search budgets on 10,000 tips (2026-11-23)

Across 86 registered fits, 84 returned independently verified partial results and two historical LG+R4 processes were killed by the Linux OOM killer. An experimental early FreeRate screen improved the result over the same binary with the screen disabled in six of six 15-second conditions and three of six 120-second conditions. Its verified 15-second fits exceeded the historical 120-second terminal scores on asymmetric joint GTR+R4 and Kew 4757 sequence GTR+R4, using 72.77 versus 187.29 and 15.56 versus 120.93 total process CPU seconds, respectively. Both matched LG comparisons fell below the longer historical fit. [Scores, RF, memory, time and inventory](validation/r4-score-trajectories-20261123/linux-six-arm.md)

## Fixed-state comparison on independent Kew locus 4757 (2026-11-23)

On 10,000 empirical species, the 32-pattern FreeRate prototype gained 435.58 sequence log units over the 64-pattern prototype with 15 search CPU seconds under GTR+R4, then lost 414.39 at 120 seconds. All 32 fits stopped at their CPU limits before testing any topology move. Exchanging fitted models and branch lengths across 44 states separated the two contributions. All 88 fixed-score processes passed, with a maximum absolute difference of 0.000049 between aioi and IQ-TREE 3.1.4. [All arms, repeat, resource use and replay](validation/fixed-r4-iqtree-20261123/kew-4757.md)

## Parallel final verification and rate diagnostics in undated DTL (2026-11-23)

`infer --threads 4` parallelizes independent dense verification tiles and diagnostic parameter points in large constant-rate undated DTL fits. The default uses one worker. On the registered 1,000-species, 10,000-tip family, elapsed time at fixed work fell from 210.07 to 164.59 seconds for GTR+R4 and from 261.64 to 221.83 seconds for LG+R4. All 15 fixed-work processes reproduced their control's scientific outputs, including trees with branch lengths and likelihood components. Four additional search-CPU-limited fits returned verified partial results. Checks passed for 97 reference-enabled CTests, 24 macOS CLI cases, four ThreadSanitizer runs and the 560-run five-method comparison. [Timing, CPU and memory](validation/parallel-dtl-verification-20261123/README.md)

## Time to baseline objective in the 10,000-tip R4 benchmark (2026-11-23)

The paired CPU-budget runner records the first accepted NNI/SPR and the first recorded primary-search state reaching the verified baseline score. Five native CLI smoke runs covered paired and single-binary output. A separate 421-snapshot replay checked all 14 bounded Linux fits across seven conditions, including two crossings inside a branch sweep. With 120 search CPU seconds on the asymmetric GTR+R4 input, 7970c0b3 improved RF from 106 to 66 relative to 899a80c8 but finished 98,148.65 joint log units behind it. [Paired results, timing definitions and stopping limits](validation/r4-score-trajectories-20261123/README.md)

## Structured DTL residual checks with Clang and explicit memory limits (2026-11-23)

On Linux AArch64, Clang 18 now uses the bounded residual check, and GCC and Clang can use it under an explicit memory limit. On one 10,000-tip family the long fixed-evaluation Clang runs took 272.87 → 237.73 process CPU seconds for GTR+R4 and 328.64 → 301.55 for LG+R4. Across both compilers all eight fixed-work pairs had identical trees, scores, parameters and diagnostics. All 24 bounded fits returned partial results, and all four 32 MiB runs rejected the input. The three numerical replay builds passed 156/156 processes in total. [Conditions and verification](validation/tree-transfer-residual-20261123/README.md#clang-and-explicit-memory-limits)

## Exact quartet counts for early 10,000-tip SPR moves (2026-11-23)

Under a 15-second search CPU ceiling, one early SPR reduced exact quartet error by 10.50%, 13.95% and 9.98% relative to the grid-only control on three simulated families. All 12 pilot fits, including the Kew sequence-only control and local polishing arms, returned partial results. A development-only comparator reproduces corrected and lost quartets from the archived topologies. [Inputs, exact counts, scores and limits](validation/early-spr-quartets-20261123/README.md)

## Empirical confirmation input for FreeRate site selection (2026-11-23)

The Kew input generator now reproduces locus 4757 (LOC_Os05g06330), selected in release order after TL17. The two preceding loci yielded 63 and zero eligible species. Locus 4757 yielded 17,399, from which the registered sample takes 10,000. The nucleotide alignment has 585 columns and the protein alignment has 195. A separate run through the command-line generator reproduced all ten files byte for byte, including the generated input inventory. [Selection protocol, measurements and input hashes](../benchmarks/cpu_budget_r4/kew_4757_suite.json)

## Bounded residual check for the structured DTL solve (2026-11-23)

On a 1,000-species, 10,000-tip Linux AArch64 family, total process CPU fell from 241.35 to 209.52 seconds for GTR+R4 and from 269.33 to 257.55 seconds for LG+R4. Both fits used the same evaluation limits as their controls and returned identical trees, scores and model parameters. The Release GCC 13 implementation retains the binary128 verifier for uncertain residual bounds. The 560-run standing audit and all 36 numerical replay processes passed. On this family the new build had a higher terminal joint score in all four paired 15/120 search CPU runs. The 120-second GTR pair reached the same RF of 66 and the new build gained 10,502.78 joint log units with 2.52 seconds more whole-process CPU. All eight fits stopped at their limits. [Measurements and eligibility](validation/tree-transfer-residual-20261123/README.md)

## Matching LG frequencies in the fixed-state replay (2026-11-23)

The fixed-state comparison now supplies IQ-TREE with the 20 stationary frequencies from the fitted aioi LG model. On held-out TL17, the engines differed by up to 0.000156 in total sequence log likelihood when each used its built-in LG frequencies. Matching the frequencies brought both fits within 0.000045, including an independent full-matrix reconstruction. The expanded replay passed 22/22 processes on 11 fixed states. [Protocol and measurements](validation/fixed-r4-iqtree-20261123/README.md)

## Held-out empirical 10,000-tip FreeRate input (2026-11-23)

The CPU-budget benchmark now rebuilds Kew release 4.0 locus 4691 (TL17) with `kew_control.py --locus 4691`. The deposited alignment and tree yielded 15,344 eligible species. The registered 10,000-species sample has 552 nucleotide or 184 amino acid sites. A fresh build of each registered locus reproduced its label map, both alignments, both gene/species tree pairs, and both mappings byte for byte. The comparison measures sequence-only searches against a shared empirical starting topology. [Protocol and reproduction command](../benchmarks/cpu_budget_r4/README.md#empirical-10000-species-sequence-only-control)

## Cross-engine checks of 10,000-tip fitted states (2026-11-23)

On two families, aioi and IQ-TREE 3.1.4 evaluated ten fixed GTR+R4 or LG+R4 tree/model combinations. The largest absolute difference in total sequence log likelihood was 0.000045. Crossing the fitted GTR models with both sets of branch lengths quantified the contributions to the short-search gain. The archived states cover fixed-state scoring and do not establish search convergence. [Fitted trees, model parameters and independent replay](validation/fixed-r4-iqtree-20261123/README.md)

## Bounded native FreeRate tip observations (2026-11-23)

On the 10,000-tip empirical Kew locus at fixed work, bounded native tip observations reduced GNU/Linux whole-process peak RSS from 4.109 to 3.410 GiB for LG+R4 and from 3.020 to 2.600 GiB for GTR+R4. Returned model, tree, diagnostics, scores and work matched the prior binary. The registered five-method suite passed 560/560. [Coverage, asymmetric DTL results, tests and timings](validation/native-tip-observations-20261123/README.md)

## Independent FreeRate verification at 10,000 tips (2026-11-23)

A fresh, nonincremental BEAGLE verifier can stream the independent sequence pass for large GTR+R4 and LG+R4 fits. In Linux AArch64 single-thread fits on 1,000 species and 10,000 gene tips, whole-process peak RSS fell from 2.550 to 1.849 GiB for GTR+R4 DTL and from 3.920 to 2.464 GiB for LG+R4 DTL. Search work, tree, model and scores matched at their fixed evaluation caps. On the empirical 10,000-tip protein fit, peak RSS fell from 6.049 to 4.109 GiB in a fresh pair at 160,000 evaluations. macOS Release passed 83/83, and all five methods completed the 560-run standing comparison. [Whole-process timings, fitted-state checks, resource ceilings and coverage](validation/r4-verification-blocks-20261123/README.md)

## Branch-sweep memory at 10,000 tips (2026-11-22)

During eligible native FreeRate branch sweeps, numeric outside messages are cached by root-to-edge depth. In the Linux AArch64 6,500 MiB cgroup, empirical Kew GTR+R4 reached 776,185 evaluations in 188.51 CPU seconds with 3.837 GiB peak RSS. Both earlier implementations exceeded the memory limit. On the asymmetric 1,000-species, 10,000-gene LG+R4 DTL family, the baseline and candidate reached identical fitted states at 481,325 evaluations. Peak RSS fell from 6.323 to 3.920 GiB. macOS Release passed 83/83 and the standing five-method audit passed 560/560. [Exact measurements, platform and coverage limits](validation/branch-sweep-outside-20261122/README.md)

## Fixed-tree FreeRate model fits at 10,000 tips (2026-11-22)

Aioi reuses exact subtree site classes across model parameter trials for supported native GTR+R4 and LG+R4 fits. On Linux AArch64, two fixed-work asymmetric GTR+R4 runs per executable reduced mean whole-process CPU from 263.68 to 245.14 seconds with identical trees, fitted parameters and scores. The standing comparison passed 560/560, the macOS Release suite passed 78/78, and sanitized scorer comparisons matched the full native likelihood bit for bit on 30 states. [Full-search and optimizer timings, empirical Kew data, eligibility, accuracy and replicate counts](validation/compact-r4-model-fit-20261122/README.md)

## FreeRate DNA repeat reuse at 10,000 tips (2026-11-22)

The native scalar pruning path copies a repeated DNA site across all rate categories at once. In fixed-work single-worker GTR+R4 searches, mean process CPU fell 14.2% on the registered multicopy family and 14.5% on the independent heterogeneous family. All 20 scheduled GTR+R4 and LG+R4 fits returned verified partials with identical fitted coefficients, score components, work counts and tree bytes across versions. One additional interrupted Kew attempt was rerun. The 90 numerical checks matched byte for byte, CTest passed 78/78 and the standing comparison passed 560/560. [Per-input runtime, memory, numerical checks and limits](validation/dna-repeat-rows-20261122/README.md)

## Bounded GTR+R4 and LG+R4 model-fit benchmark (2026-11-22)

The optional release benchmark times the sequence optimizer on a supplied tree and independently verifies its returned model with full BEAGLE pruning. The benchmark target built with testing disabled. On the registered 32-tip inputs, limits of 1 and 12 used exactly that many evaluations for each model. With a limit of 3,000, GTR+R4 finished in 1,158 and LG+R4 in 770. All six scores agreed with the independent verifier. [Build, inputs and JSON fields](../benchmarks/cpu_budget_r4/README.md#fast-fixed-tree-model-fit)

## Asymmetric 10,000-tip topology recovery (2026-11-22)

A registered AliSim panel covers one uneven 1,000-species family with 4–16 sequenced copies per species. Independent regeneration reproduced all ten input hashes. Starting from unrooted RF 106, the committed GTR+R4 and LG+R4 searches reached RF 66 and 66, respectively, under individual 120-CPU-second limits. Both returned verified partials. [Inputs, component scores and timing](validation/asymmetric-10k-20261122/README.md)

## Empirical 10,000-species R4 regression panel (2026-11-22)

Kew release 4.0 provides a deposited nuclear coding alignment and gene tree covering 16,594 angiosperms. A registered, reproducible 10,000-species selection yields 1,416 nucleotide columns and 472 homologous protein columns. Both models ran under sequence-only radius-four defaults. At matched work, 6d9720bd and an interleaved-sweep prototype reproduced all fitted model parameters, tree bytes and sequence log likelihoods exactly (587,894 GTR and 255,963 LG evaluations). Independent 120-CPU-second runs stopped at different branch updates. All eight runs returned verified partials. This empirical control complements the synthetic 10,000-copy / 1,000-species reconciliation benchmark.

[Paired scores and resource measurements](validation/kew-4471-10k-20261122/README.md)

## BEAGLE root scale precision on large trees (2026-11-22)

A 10,000-tip GTR+R4 + DTL run could lose its output at a short CPU cutoff. Grouping per-node BEAGLE log scales reduced the sequence discrepancy against the retained native score from 1.27 × 10⁻⁷ to 9.31 × 10⁻¹⁰ at 181,581 evaluations. All three fixed-work replays retained the exact tree, and two independent 15-second runs returned verified partials. On the separate 10,000-tip scalar regression both fresh and cached BEAGLE errors fell from 8.70 × 10⁻⁷ to 3.73 × 10⁻⁹. The same absolute 10⁻⁷ verification check applies. Four matched-work GTR+R4/LG+R4 sequence-only and joint controls preserved trees and fitted models. Release passed 78/78 tests and the 560-fit standing comparison.

[Cutoff reproduction, scalar error, matched-work timings and hashes](validation/grouped-root-scales-20261122/README.md)

## Early constant-undated DTL fitting and compact observation reuse (2026-11-22)

At the same 90 or 120 search CPU seconds, all six 10,000-tip comparisons improved the joint objective by 7,253.77–7,503.12 over 6072e5ba. Almost all of the gain came from fitting D/T/L before the full sequence-model optimizer. The six unrooted RF distances stayed the same. On the real 1KP single-copy locus the screen retained the original rates. Fixed-work sequence-only plant scores, parameters and trees matched exactly. Isolated cache timings across 16 exact 10,000-tip replays reduced mean whole-process CPU by 7.8–17.3% for DNA and 2.7–6.4% for protein. The long protein result spans two repetitions per arm with overlapping times. The regular Release passed 78/78 tests and the 560-fit standing comparison.

[Measured effects, IQ-TREE fixed-state replay and limits](validation/positive-dtl-mask-cache-20261122/README.md)

## Distance-guided SPR for small clades (2026-11-22)

The default large FreeRate search now also tests small clades with unusually long stems. On two independently seeded 10,000-tip families the joint log likelihood rose by 605.63–748.17 across four matched-budget GTR+R4/LG+R4 comparisons. RF from the generating tree fell from 82 to 4 and from 118 to 44. The correct-start controls retained RF zero. On the original registered protein family the 90-second run scored 244.87 lower; at matched evaluation counts DNA and protein reproduced the prior scores and trees exactly. The empirical 1KP locus also reproduced both objectives and unrooted splits at fixed work. All 78 native tests and the 560-fit comparison passed.

[10,000-tip comparisons, component scores and limits](validation/clade-spr-20261122/README.md)

## Early tip-guided SPR on large R4 fits (2026-11-22)

The ordinary single-worker binary probes the four longest pendant branches after initial branch fitting in eligible unlimited-SPR searches. A move must improve the full configured objective. In four 1,000-species, 10,000-tip synthetic comparisons the new 90-CPU-second fits exceeded the preceding 300-CPU-second fits. For GTR+R4 and LG+R4 the unrooted RF distance from the generating tree changed from 44 to 0 on the original family and from 114 to 82 on the independently seeded heterogeneous family. All eight fits returned verified partial results. On 1,022 tips from the empirical 1KP dataset, both models reproduced the preceding scores and splits at the same evaluation counts. The final Release build passed 78/78 native CTests and the independent 560-fit standing regression.

[Target workloads, measurements and reproduction](validation/early-tip-spr-20261122/README.md) · [Five-method regression](five_method_comparison.md)

## FreeRate starting-point screening (2026-11-22)

The regular Release binary screens two additional FreeRate mixtures once after the first branch sweeps on default GTR+R4 and LG+R4 starts with at least 1,000 tips. On two 10,000-tip synthetic alignments the joint log likelihood improved by 1,061.66 and 4,089.10 at the earlier fixed evaluation ceilings. At 300 search CPU seconds the gains were 0.044 and 225.06. The fixed-work runs took 3.3 and 7.7 additional wall seconds on the shared host. Both trees retained their starting topology. The 1,000-tip heterogeneous, correct-topology controls reproduced the previous scores and splits. All 78 native CTests passed, including interruptions during candidate selection, and the independent FreeRate oracle and 560-fit standing audit passed.

[Results, limits and reproduction](validation/r4-start-screen-20261122/README.md) · [Five-method results](five_method_comparison.md)

## Apple arm64 FreeRate pruning (2026-11-22)

The regular single-worker Release build on Apple Clang 21 vectorizes the parent-state calculations in large protein FreeRate families. A 1,000-species, 10,000-gene-tip LG+R4 fit took 107.46 s versus 160.28 s at the same evaluation ceiling (one pair). The native regression checks raw edge coefficients and also evaluates the tree independently with BEAGLE. The normal Release test suite passed 78/78 and the focused Release ASan/UBSan test passed.

In the separate macOS four-worker prototype, median wall time on that target changed from 61.27 to 47.43 s for LG+R4 and from 37.85 to 37.30 s for GTR+R4. All 28 bounded threaded-study fits matched the serial control and its binary branch trace. Both builds passed the 560-slot registered comparison. The parallel implementation is distributed in the study's cumulative patch. [Large-family R4 comparison](validation/r4-pruning-kernels-20261122/README.md) · [Five-method audit](five_method_comparison.md)

## Four-worker FreeRate and verifier efficiency (2026-11-22)

The macOS arm64 experimental binary shares transition matrices across equal
branch lengths, reuses valid tip rows, parallelizes the root and branch-profile
calculations, and distributes independent eight-column LU tiles in final
DTL verification. At 1,000 species / 10,000 gene tips, four-worker median
wall time changed from 51.31 to 37.57 s for GTR+R4 and 77.57 to
61.29 s for LG+R4. Four-worker efficiency relative to each
binary's serial time changed from 40.8% to 54.4% and from
55.8% to 67.8%, respectively.

All 40 primary and additional fits matched the production fit and branch
rescore trace controls at their evaluation ceilings. Sixteen boundary cases,
two ThreadSanitizer fits, an additional bit-exact numerical check including
DTLX and streaming block replacement, 13 selected CTests and all 560
standing single-worker fits passed. The study contains a cumulative patch
against `6c7b5bf6`.

[Measurements, patch and reproduction](validation/parallel-r4-efficiency-20261122/README.md) ·
[Standing five-method comparison](five_method_comparison.md)

## Site-pattern parallelism for branch rescoring (2026-11-22)

A macOS arm64 research binary parallelized the changed branch-to-root path
over site patterns. On a single family spanning 1,000 species and 10,000
gene tips, median four-worker wall time was 51.28 s for GTR+R4 and
78.58 s for LG+R4. Relative to the previous four-worker prototype,
whole-process speedups were 1.25× and 1.78×. The branch rescoring phase
sped up 2.26× and 3.13×. All 24 bounded DTL fits matched the
production control on scores, returned tree, estimates and search trace. At
10,000 tips the one- and four-worker traces matched on all 39,965 DNA and
39,934 protein branch rescoring events. Sixteen threshold/mixed-mask
controls, two ThreadSanitizer fits, ten selected CTests and the 560-fit
standing control passed. The production build in that comparison accepted one compute thread.

[Raw observations, implementation and reproduction](validation/branch-site-rescore-20261122/README.md) ·
[Standing five-method control](five_method_comparison.md)

## Within-family FreeRate threading experiment (2026-11-22)

The production CLI at `6c7b5bf6` accepts one compute thread. A separate
macOS prototype parallelized independent internal-node rows in large native
whole-tree FreeRate updates. At 1,000 tips the four-worker median wall speedup
was 1.70× for GTR+R4 and 1.39× for LG+R4. At 1,000 species and 10,000 gene
tips, single observations gave 1.21× and 1.10× for whole DTL fits through
their fixed evaluation ceilings. All 34 fixed-work partials matched stock
exactly on tree, trace, scores and fitted parameters. Eight 20-CPU-second
runs showed shorter wall time and lower final joint log likelihoods with
four workers. Ten targeted Release CTests passed, and four parallel
ThreadSanitizer runs reported no race. The registered single-worker
five-method control completed 560/560 fits.

The separate 10,000-tip fixed-tree GTR stress state exposed a pre-existing
absolute discrepancy of 1.50 × 10⁻⁷ between native pruning and BEAGLE.
The stock CLI also exited 4 on those parameters. The scalar reference
matched the native value. Fixed-tree speedups exclude this condition.

[Experiment, reproduction and measurements](validation/thread-scaling-r4-20261122/README.md) ·
[Standing control](five_method_comparison.md)

## Process CPU search budget and R4 scale (2026-11-22)

`infer --max-cpu-seconds` limits the process CPU spent from initialization
through the last search stage, including seed, branch, root, topology and
parameter trials. Cooperative stops emit a verified partial or an explicit
unscored receipt. The record separates verification CPU from charged search
time. The optional progress stream timestamps committed states on the same CPU
clock. Numeric evaluations and rounds can still bind independently.

The reference-enabled Release build passed 107/107 CTests. The expanded
large-native FreeRate test also passed on rerun. Forced unscored output,
input-prefix collision handling, deadline interruption during a branch or
topology trial, independent rescoring and an earlier evaluation ceiling are
covered. All 21 bundled source hashes matched. All 560 standing JC fits
succeeded and matched the preceding fixed-work results. The R4 driver ran
DNA and protein DTL fits on 32–10,000 tips. The 300-second target returned
verified partials in both models, with no topology proposals in the default
schedule. Keeping the two initial branch passes preserves the default search.

[Workloads and measurements](validation/cpu-budget-r4-20261122/README.md) ·
[Standing comparison](five_method_comparison.md) ·
[CLI and output contract](file_formats.md#inference-budgets)

## Automatic CLI inference budgets (2026-11-22)

When an inference limit is omitted, the CLI sizes the evaluation ceiling from
the number of gene tips and the SPR neighborhood. The first round calibrates
the observed work. Improving rounds receive further allocations based on
measured round costs. The independent round ceiling scales with tip count.
Fixed-tree `evaluate` retains its previous limits. Stage diagnostics
count finished neighborhoods and fully completed rounds, including for fixed
limits.

All 106 reference-enabled Release CTests passed. Across eight matched inputs,
the released default hit its evaluation limit in 8/8. The new default
completed 8/8 and matched the high-budget reference on output tree, score
components and search counts. Specifying both former limits reproduced the
released outcomes on 8/8. The 256-tip unrestricted DTL search completed in 131.2 s with 3,457,322 evaluations at the extended ceiling.
The 1,000-tip default reached the external 90-second wall limit during the
first SPR scan. The 560 standing results matched the preceding release on
tree hashes, objective, metrics and stopping reasons.
[Controls and complete results](validation/adaptive-search-budget-20261122/README.md) ·
[Standing comparison](five_method_comparison.md#automatic-inference-budget-regression-2026-11-22)
## Manuscript benchmark delivery, 0.1.42-dev (2026-11-23)

This delivery adds the archived benchmark designs, code, figures and summaries for 11 studies. The product change is the CMake version metadata. The standing panel was rerun with the final executable.

The delivery entrypoint passed 82/82 Release tests, 106/106 tests with reference checks enabled, the installed version contract and 82/82 macOS ASan/UBSan tests with leak detection disabled. All 21 original specification hashes matched.

[Delivery receipt](validation/manuscript-benchmark-delivery-20261123/delivery-042.json) · [Manuscript benchmark archives](manuscript_benchmark_archives_20261123.md).

## Sequence-only search delivery, 0.1.41-dev (2026-11-21)

The release sets the sequence-only SPR radius to four when omitted. The
study patches retain the experimental search policies. The release passed
82 native tests, 106 reference-enabled tests, the installed version contract
and 82 macOS ASan/UBSan tests (leak detection off). All 21 original
specification files matched their SHA-256 manifest. The five-method
comparison completed all 560 planned fits. All tree hashes, objectives and
accuracy metrics matched 0.1.40-dev.
[Delivery checks and standing audit](validation/two-round-seed-20261121/delivery-041.json)

## Two-round extra-start screening within SPR4 (2026-11-21)

A separate Release build tested a one-nat cutoff after the ordinary two-round
NNI probe in 13 empirical conditions and 12 DNA column-resampling conditions.
At 90 seconds the gate completed 24 of 26 high-budget empirical searches
with two partials. Ordinary seeded SPR4 completed 22 with two partials
and two timeouts. In completed empirical comparisons, including the longer
32-protein follow-up, the largest loss from gating was 0.000020 nat.
The gate skipped eight of 12 resampled starts, with a median wall-time
reduction of 31.6%. One rejection lost 0.15869 nat, reproduced on repeat.
Top-eight five-edge NNI sped up two LG+G4 conditions and slowed the other
two when tested on its own. Ordinary seeded SPR4 remains the reference.

All 128 exported native fits passed fixed-state replay in IQ-TREE 3.1.4
within 0.000064 nat. Four focused Release CTests passed. The standing
suite completed 560 of 560 records, including 336 fresh native fits.
[Results, cutoffs and experimental patch](validation/two-round-seed-20261121/README.md) ·
[Five-method comparison](five_method_comparison.md#two-round-extra-start-research-build-2026-11-21)

## Sequence-only SPR4 policy experiments (2026-11-21)

A separate Release build tested an earlier topology schedule with final
polish, top-eight five-edge NNI refinement within SPR4, and a screened
sequence seed. The registered study used eight previous DNA and protein
conditions with GTR+G4, GTR+R4, LG+G4 and LG+R4. It ran 96 paired
high-budget trials, including IQ-TREE 3.1.4, and 40 native trials with
a 10,000-evaluation cap. All runs used one thread and a 90-second wall
limit.

Earlier topology reduced first-move evaluation counts in all seven
cases with a move and the median count ratio was 0.781. Its median
completion ratio was 1.099. Top-eight NNI was faster in four of eight
cases in both blocks. Its largest high-budget final likelihood
difference from ordinary SPR4 was 0.00237 nat. Its 10,000-evaluation
results lost 3.04 nat on one GTR+R4 input and 0.65 nat on one LG+R4
input.

Screening reduced the 56-sequence GTR+G4 seed cost from 114,372 to
13,000 evaluations with the same final score. It completed 12 trials
and timed out four times during full continuation on the two yeast
conditions. The 40 native tight-cap trials exported partial results.

All 116 exported native fits passed fixed-state replay within 0.000064
nat. Four focused Release CTests passed. The standing reconciliation
suite completed 560 of 560 runs, with 336 fresh native measurements
and 224 inventory-verified exact-key GeneRax reuses.
[Study results, controls and patch](validation/spr-policy-screen-20261121/README.md) ·
[Standing benchmark](five_method_comparison.md#spr4-policy-research-build-regression-2026-11-21)

## Batched sequence-only NNI prototype (2026-11-21)

A separate Release research build implements compatible five-edge NNI
batches, local scans around accepted changes, and an optional perturbed
candidate pool. The 80-invocation study compared four aioi arms with
IQ-TREE 3.1.4 using a common terminal-rooted NJ per alignment, one
thread, a 90-second wall cap, and up to one million native evaluations
and 50 rounds. Timing blocks reversed arm order and kept the search
seeds fixed. The research switches are provided in the experimental patch.

Batched local NNI finished all 16 trials. Relative to the old five-edge
NNI prototype, the median per-case wall ratio was 0.743. Its median
completion time was lower in all eight conditions, with four final
likelihood gains above 0.1 nat and two losses above 0.1 nat. With an
IQ-TREE final-likelihood target minus 0.1 nat, the old NNI, batched NNI,
and SPR radius 4 reached the target in 3, 4 and 6 out of 8 conditions,
respectively. Batched NNI reached the target sooner than IQ-TREE in the
21-protein LG+R4 condition. The pool exported four complete trials and
ten partial trials. Two additional trials hit the wall limit. It
increased the exported likelihood over batched NNI on the 25-sequence
GTR+R4 and yeast LG+G4 conditions. Yeast LG+R4 logged an improved
incumbent before the wall limit.

All 62 exported native scores matched fixed-tree, fixed-parameter
IQ-TREE replay within 0.000065 nat. The separate fixed-topology refits
left the large DNA-56 and yeast gaps in place. Four focused Release
CTests passed (analysis, model, sequence branch and version contracts).
The standing reconciliation comparison completed 560 of 560 runs, with
336 fresh aioi measurements and 224 exact-key GeneRax cache reuses.
[Detailed results and patch](validation/iqtree-batched-nni-20261121/README.md) ·
[Standing benchmark](five_method_comparison.md#batched-nni-research-build-regression-2026-11-21)

## Sequence-only SPR radius 4 and search strategy diagnostics (2026-11-21)

The `infer --reconciliation none` CLI now uses SPR radius 4 when the
radius is omitted. The analysis contract checks this default, an explicit
radius of 0 and the default reconciliation search. Four focused Release
CTests passed.
[Initial IQ-TREE, profiling and radius comparisons](validation/sequence-search-controls-20261121/README.md)

A separate research build isolated search changes using the same native
sequence likelihood, branch optimizer, model and terminal-rooted NJ tree.
Eight DNA and protein conditions covered GTR and LG with +G4 and +R4,
under a 90-second wall ceiling, one million native trials and 50 rounds.
The staged SPR arm advanced from radius 1 to 5 at successive stalls.
The five-edge NNI arm refined the five adjacent branches of each move.
The stochastic arm added six perturbed starts from a pool after that NNI
search and locally refined them at the fitted model.

| Search | Complete / planned | Timeout | Comparison with fixed radius 4 |
|---|---:|---:|---|
| aioi SPR radius 4 | 8 / 8 | 0 | Baseline |
| aioi staged SPR | 5 / 8 | 3 | Slower in all five complete pairs. Log likelihood changes from −1.919 to +0.00236 nat. |
| aioi five-edge NNI | 8 / 8 | 0 | Faster in seven cases. Six lost 0.832–4.807 nat. |
| aioi stochastic NNI | 7 / 8 | 1 | Zero gains over the first NNI fit in the seven complete trials. |
| IQ-TREE with common NJ | 8 / 8 | 0 | Separate ordinary IQ-TREE search reference. |

Yeast LG+G4 was the useful five-edge case. It took 28.8 and 30.7 seconds
versus 61.9 and 62.8 seconds for SPR radius 4, with equal log likelihood
within 0.000001 nat. The second pair reversed arm order. A separate
default-search pilot used each tool's own internal stopping rules. All
four aioi runs returned an evaluated partial state at 10,000 trials
and IQ-TREE completed all four. The registered limits and status apply
to every run in the two comparisons.

Across the 50 experiments, 42 completed, four were internal-limit
partials and four timed out. Fixed-state IQ-TREE replay verified all
34 emitted native estimates within 0.000053 nat. The Release executable
passed the standing five-method regression. The research search variants
are available as an experimental patch.
[Protocol and measured rows](validation/search-strategies-20261121/search-diagnostics.json.gz) ·
[Research patch](validation/search-strategies-20261121/research-search.patch) ·
[Standing checks](validation/search-strategies-20261121/standing-audit.json)

## Experimental sequence-only SPR escalation and stopping (2026-11-21)

A Release prototype compared fixed SPR radius 4, stall-triggered expansion
to radius 8 and all distances, a likelihood stopping rule, and both changes
together with IQ-TREE 3.1.4. All aioi arms used sequence-only ML, the same
NJ start, a fixed root and no additional sequence seed. Five alignments
were fitted with both +G4 and +R4, including two new Coraxlib fixtures. On
the seven conditions where both finished, expanding SPR took 1.4–1.9
times the fixed-radius wall time and increased log likelihood by at most
0.000070 nat. Three escalation runs reached the 90-second cap.

The stopping rule checks the candidate neighborhood after two consecutive
rounds with unchanged topology and continuous gains at most 0.05 nat.
On the 17-tip GTR+G4 case it reduced wall time from 10.1–10.3 to 7.2–7.6
seconds with less than 0.000001 nat lost. On the new 25-tip GTR+R4 case it
lost 0.838452 nat in both repetitions. The combined arm lost 0.810989 nat
on that case. Two supplementary capped LG+R4 replays preserved the
resulting score within 0.00185 nat of the best logged fixed-radius score
and reproduced the chosen round exactly. Counting small gains on all
rounds, including topology changes, would have missed later gains greater
than 0.1 nat in 3/10 fixed-radius traces, with a maximum loss of 6.51 nat.
The experiment ran in a separate scratch build.

Four focused Release CTests and three option-rejection checks passed.
The 56 study executions produced 47 complete, 2 internal-limit
replays and 7 timeouts. All 39 emitted native states agreed with fixed-state
IQ-TREE scoring within 0.000049 nat. The same executable passed the standing
five-method ordinary-search comparison.
[Experimental patch](validation/adaptive-spr-20261121/experimental-search.patch) ·
[Protocol, timing and numerical evidence](validation/adaptive-spr-20261121/sequence-search-study.json.gz) ·
[Standing verification](validation/adaptive-spr-20261121/standing-audit.json)

## Directional final-root evidence with site-rate mixtures (2026-11-21)

Explicit directional root reports now combine site-specific rate mixtures
with three-cycle DNA, fixed protein NQ.PFAM, or a shared synonymous
fourfold-box circulation on GY94/MG94. The implementation reuses partials
across midpoint roots and uniformization powers across rates and branches.
Rate mixtures are integrated per site and circulation components per family.
The conditional root report is available from both `infer` and `evaluate`.
General DNA UNREST profiling remains constant-rate.

All 96 Release/reference and 96 ASan/UBSan/reference tests passed.
Independent site pruning at all seven candidate midpoints agreed within
5.7e-13 log likelihood. Root weights and scores matched the initial
implementation exactly in the timed power-reuse comparison, with a codon
median wall ratio of 0.479. The paired +R4 benchmark completed all 120
histories in each alphabet and both arms. Joint versus reconciliation-only
roots were correct in 93 vs 92 DNA, 85 vs 91 protein, and 87 vs 91 codon
families. Directed transfer micro-F1 was 0.356 vs 0.335, 0.364 vs 0.361
and 0.325 vs 0.327 respectively. No alphabet qualified for held-out
terminal NNI. The new options are explicit.
[Study and figures](rate_mixture_roots_20261121.md) ·
[Build and numerical checks](validation/rate-mixture-roots-20261121/verification.json).

A matched-CDS follow-up used the same 900 nucleotides or their exact translation
in all three representations for 120 families. From a common protein-based NJ
start, reconciliation-only root accuracy was 90/120 in each representation.
Adding directional evidence gave 88, 86 and 86 correct roots for DNA, protein
and codons. The paired median end-to-end codon/DNA wall ratio with joint
evidence was 95.9. [Matched-CDS comparison and figures](matched_cds_20261121.md).

## UNREST for topology selection from NJ (2026-11-21)

A benchmark-only NNI search fit native UNREST at every tested topology and
midpoint. Across the same 120 mixed-process families, early versus final-only
UNREST in matched NNI recovered 99 versus 102 roots and had identical directed
transfer counts (29 TP, 38 FP, 44 FN); paired median native wall ratio 6.66.
On the 120 general-UNREST families, roots were 99 versus 97 and directed F1
0.420 versus 0.436. The two panels overlap by 20 families. Three sweep-capped
fits in one family retained all accuracy endpoints with an extended search.
The public CLI and its ordinary search policy stay as at 899eff0. Quartet
recovery passed in Release and ASan/UBSan, and three affected CTests passed.
[Study, scope and figures](unrest_search_20261121.md).

## Faster native root profiles (2026-11-20)

Native DNA UNREST reuses the forward likelihood calculation for the gradient
at the same rate vector. Three-cycle skips internal scaling when a lower bound
on every positive assignment certifies sufficient numerical range. On 660
matched families, the paired median wall reductions were 14.4% and 12.0%,
respectively. The paired UNREST/three-cycle wall ratio was 4.81 for the fixed
root report and 1.027 for complete ML inference on 120 matched families.
The winning sequence and joint splits agreed for all families,
all UNREST scores and fitted rates were identical, and the maximum three-cycle
score difference was 5.46e−12 nat. Both the release (82 native, 105 with
references) and ASan/UBSan (82) suites passed. [Paired timing, memory and
normal-search study](native_root_speed_20261120.md).

## Native UNREST, NQ.PFAM and 61-state codon models (2026-11-20)

The public CLI now supports per-root stationary UNREST on DNA, fixed NQ.PFAM
protein root evidence and standard-code GY94/MG94 sequence likelihoods with
tree search and branch fitting. In 660 matched families (20,362 midpoints),
native and IQ-TREE UNREST selected identical sequence-only and joint roots.
Independent pruning agreed within 9.0e−12 nat across all five codon model and
composition combinations. Root profiles require constant-rate input.
The ordinary default remains the three-cycle DNA report. Release passed 82
native and 105 reference-enabled tests, ASan/UBSan passed 82 native tests,
and the fresh five-method suite passed 560/560 rows.
[Usage, measurements, figure and remaining limits](native_models_20261120.md).

## Stationary DNA circulation versus general UNREST (2026-11-20)

On matched sequence-only NJ trees, the released GTR three-cycle scorer and IQ-TREE 3.1.4 per-root UNREST fits evaluated all 20,362 midpoint roots of 660 simulated families. With the same DTLX evidence, three-cycle versus UNREST top-root accuracy was 409/540 versus 402/540 on the previous panel and 94/120 versus 97/120 on independent general-UNREST families. On the general-UNREST families, sequence alone recovered 53/120 versus 63/120. All 660 final comparisons passed numerical and output checks. This benchmark concerns root ranking at fixed branch lengths. [Primary literature, paired intervals, runtime and data](unrest_root_20261120.md)

## Three-cycle support on the fitted DNA tree in 0.1.39-dev (2026-11-20)

The default DTLX report integrates three four-base cycles on the final tree. On the 540-family replay the highest-supported root was correct in 431 families, up from 404. Both versions returned the same 540 primary trees, representative histories and default event votes. Optimized three-cycle scoring took 23.7% less wall time per family than the research scorer (paired median on 24 families). Whole-process paired wall was 2.9% lower than 0.1.38. Release 82/82, reference-enabled 104/104 and sanitizer 82/82 tests passed. Independent all-edge pruning, 24 base relabelings and all 560 standing inventories passed. [Measured accuracy, costs and limitations](three_cycle_default_20261120.md)

## Independent terminal replacement and three-cycle DNA tests (2026-11-20)

On true rooted genealogies, the terminal replacement supplement added four false transfers and zero new true transfers across 108 replacement families (strict F1 0.627 to 0.615). It missed the advancement criterion. Six ordinary methods were evaluated on 324 separate MSC families. On 540 additional families, three-cycle versus published one-cycle normal DTLX searches gave correct root fractions of 0.861 versus 0.741 for the prespecified 216 alternate-cycle loci (paired difference +0.120, 95% interval +0.060 to +0.185). Normal-search T2 micro-F1 with mixed roots was 0.4164 versus 0.4190 on all 540. The median within-family wall ratio was 1.26. Research binaries only. [Design, both independent panels and figure](replacement_cycles_20261120.md) All 24 nucleotide relabelings, independent SciPy pruning, 225 public reconciliation scores and ASan/UBSan quartet checks passed. All 560 standing records passed independent verification.

## Default terminal nonreversible NNI in 0.1.38-dev (2026-11-20)

Eligible DTLX searches now finish ordinary optimization before testing all midpoint roots and up to two local NNI sweeps at the fitted parameters. The original root search is available with `--terminal-nni off`. The public CLI reproduced the prototype's rooted tree, lengths, objective, moves and fixed-root transfer totals on all 432 replayed families. With standard mixed-root calls, directed transfer micro-F1 changed from 0.3731 to 0.3731, and primary root accuracy changed from 312/432 to 328/432. Native, reference-enabled and ASan/UBSan builds passed 82, 104 and 82 tests respectively. The standing five-method run completed all 560 rows. [Eligibility, verification and end-to-end timings](terminal_nni_default_20261120.md)

## Direct nonreversible SPR from NJ (research prototype, 2026-11-20)

The prototype uses circulation from its first NJ score through all root, branch and SPR decisions and fits each family's D/T/L/eta. In matched circulation (108 families), the paired JC and nonreversible controls recovered 78 and 91 roots. Rescoring only the final roots of those same JC fits recovered 93. Mean unrooted RF was 0.01603 and 0.01687 and directed transfer F1 was 0.3188 and 0.2857, respectively, for the from-NJ pair. All 2,592 family-strategy outputs were verified. Extending the round limit in all four affected families preserved the accuracy totals. The candidate missed the adoption criteria. [Six-strategy comparison, figure and limitations](nonreversible_initial_spr_20261120.md)

## Terminal NNI under nonreversible DNA evidence (research prototype, 2026-11-20)

A terminal NNI prototype scored all midpoint roots for every unrooted neighbor using the production circulation and DTLX kernels. Of 432 new simulated families, one recovered a missing split and three false directed transfers disappeared in that family. In matched circulation, rerooting alone raised correct primary roots from 77/108 to 93/108. The extra NNI stage recovered the same 93 roots. Its RF gain against rerooting or an equal-search reversible NNI control had a paired 95% interval touching zero. The candidate missed the prespecified topology criteria. The corrected probe completed 432/432 families and passed an exhaustive quartet oracle and sanitizer checks. [Research report and figure](nonreversible_nni_20261120.md)

## Sequence-informed root reporting in 0.1.37-dev (2026-11-20)

The eligible default DTLX root report combines stationary DNA circulation and reconciliation evidence. Default event draws use reconciliation weights. All 432 independent families reproduced the previous loss and D/T2/X calls and votes. On the matched 108-family panel, root accuracy rose from 75.93% to 92.59% (paired gain +16.67 points, 95% interval +8.33 to +25.00). The other three panels produced the same root accuracy as the baseline. Reusing the verified reversible likelihood, midpoint endpoint distribution and compressed patterns reduced isolated all-edge time by 26.4%. Across 48 normal searches the observed whole-process wall change was +0.02%. The Release and ASan/UBSan configurations each passed 81 tests, the reference-enabled build passed 103 and all 560 standing comparisons completed. [Default rules, limitations and measured costs](circulation_default_20261120.md) · [Validation receipts](validation/circulation-default-20261120/checks.json)

## Stationary non-reversible DNA evidence for root reporting (2026-11-20)

Experimental `--root-evidence sequence|joint` computes a family-local five-point stationary circulation likelihood for every edge midpoint after ordinary search. Joint weights feed the existing mixed-root DTLX loss and event calls. All 324 simulated families completed. On non-reversible DNA, joint root accuracy gained 10.65 points (95% interval +2.31 to +19.44), with +0.50 points for directed transfer F1 (−4.17 to +4.93) and five additional false transfers. The two control conditions reproduced baseline root accuracy and pooled T2 counts. The transfer criterion was missed. Median paired reporting wall increased 3.27 ms, and full-search paired wall increased 0.23% on the 36-family timing panel. All 103 distinct CTest checks passed across the reference and benchmark-enabled configurations. The independent direct-pruning reference also passed under ASan/UBSan. [Model, results and limitations](nonreversible_roots_20261120.md) · [Standing comparison](five_method_comparison.md)

## Root sampling efficiency in 0.1.36-dev (2026-11-20)

Preparing resolution weights once per root reduced paired fitted-state wall time by 33.8% at 256 histories and 53.6% at 1,024 histories. The observed ordinary-search wall reduction was 0.6% on 48 pairs. All 600 fitted families reproduced the previous event calls, vote counts, tree, scores and representative history. All 560 fresh standing fits matched the earlier tree hashes and metrics. Native, reference-enabled and sanitizer suites passed 81/81, 102/102 and 81/81 respectively. [Timing, memory and uncertainty](../benchmarks/root_sampler_20261120/README.md) · [Release verification](validation/root-sampler-20261120/checks.json)

## Mixed-root support for individual duplications and local discordance (2026-11-20)

The constant-rate undated DTLX reporter now tallies duplication (D) and local discordance (X) on the same 256 conditional histories used for losses. The default adds individual calls to `outputs.observable_event_support`. Passing `--event-support dtx` includes directed transfers with sampled descendants on both sides (T2). The reported tree and representative reconciliation are the ordinary search outputs. A user with an externally supplied root can select `--support-roots fixed` when evaluating that tree.

On 600 newly simulated families from two generators, root mixing raised D micro-F1 from 77.64% to 78.36% and reduced false positives from 307 to 279. For X the corresponding figures were 68.78% to 69.43% and 132 to 122. The paired 95% F1 intervals in percentage points were [+0.32, +1.10] for D and [−0.28, +1.58] for X. T2 gained 1.44 points at 35% support and 0.18 at 50%, with both intervals spanning zero. All 600 families reproduced their previous ML fits, representative reconstructions and loss votes under ordinary search. Summed wall changed +0.024% and median peak RSS from 13.91 to 13.97 MiB. The release/reference suite passed 102/102 and targeted ASan/UBSan checks passed 4/4. All 560 standing fits passed inventory verification and reproduced the previous trees and accuracy metrics. [Accuracy, runtime and validation](native_event_support_20261120.md) · [Native and standing checks](validation/native-event-support-20261120/verification.json)

## Mixed-root DTLX loss support adopted (2026-11-20)

Constant-rate undated DTLX now defaults to likelihood-weighted sampling across root edges for observable loss calls. The ordinary configuration uses an equal edge prior. MAD-enabled runs include the MAD edge prior. The fixed-root mode (`--loss-support-roots fixed`) and disabling sampling (`--loss-support-draws 0`) are available. The sampler allocates 256 histories in total and applies the existing 0.35 threshold after pooling. Root diagnostics and loss sampling can share one set of probabilities.

On the same 600 confirmation families, 1,200 new ordinary searches reproduced the corresponding prototype calls and vote counts in both modes. Mixed vs fixed gave 147 vs 164 false positives with 913 true positives in each arm. The micro-F1 gain was 0.50 percentage points (paired 95% interval −0.06 to +1.08). The adoption decision prioritised observed precision and F1 at equal pooled recall. The original study decision is recorded below. Median whole-process wall was 1.468 vs 1.475 s, and peak RSS was 13.79 vs 13.78 MiB. Release and mathematical reference checks passed 102/102, and targeted ASan/UBSan checks passed 4/4. All 560 standing fits passed the full inventory audit and reproduced the previous tree hashes and metrics. [Native comparisons and scope](loss_roots_20261120.md#production-default-after-the-adoption-decision) · [Build, tests and standing verification](validation/loss-root-default-20261120/release-verification.json)

## Gene-tree root uncertainty in loss reporting (2026-11-20)

A standalone research implementation compared fixed-root and likelihood-weighted mixed-root observable loss calls using 256 histories per family on 600 independent ordinary searches per method. For aioi DTLX, the mixture reduced false positives from 164 to 147 at equal pooled recall, with a paired F1 difference of +0.50 points (95% interval −0.06 to +1.08). The registered gate failed. The research decision at that point retained the fixed-root report. Conditioning on the true gene tree and species origin recovered only 4 of 121 recipient-only transfer-associated loss boundaries in a separate diagnostic. Explicitly distinguishing extinction from nondetection under controlled masking reduced physical-loss F1 at the frozen threshold.

All 3,600 independent fits succeeded. Production CLI replay validated all 600 DTLX fixed reports with occurrence votes and 636 root weight distributions. The sanitizer build agreed on all 20 probe checks. The standing five-method comparison verified 560 earlier exact-key fits on the same release binary. [Data, resource use, controls and reproduction](loss_roots_20261120.md) · [Verification hashes](validation/loss-roots-20261120/checks.json)

## Default observable loss support (2026-11-20)

Constant undated DTLX now reports per-occurrence observable loss support in the primary run JSON by default using 256 conditional draws, seed 0, and threshold 0.35. In paired ordinary search on all 1,200 confirmation families, loss F1 rose from 71.59% to 72.67% and recall rose from 61.87% to 63.22%. Summed task wall increased 0.65%, with median process peak RSS 13.95 MiB off and 14.00 MiB on. All 1,200 original-seed replays reproduced every reported occurrence and vote count. Incomplete detection can account for a missing side. Bounded-memory and unsupported branch models expose the reason when sampling is unavailable.

The release/reference build passed all 102 tests. ASan/UBSan passed four targeted tests with macOS leak detection disabled. All 560 fresh standing fits had identical output trees and accuracy metrics to their previous records. The audit verified all 560 inventories and 336 native schema/budget/trace records. [Design, measurements and limits](loss_validation_20261119.md) · [Build and test evidence](validation/loss-validation-20261119/native-checks.json) · [Five-method verification](validation/loss-validation-20261119/native-standing-checks.json)

## Observable loss support and family selection (2026-11-19)

A standalone fixed-state probe reproduced 1,200 archived DTLX histories' loss and directed-transfer scores. A loss support threshold trained on 120 separate families improved confirmation recall by 1.18 percentage points (paired 95% interval 0.52 to 1.83) while observed precision increased by 0.52 points. A numerical replication and analytic tests included repeated loss boundaries in transfer cycles. Ascertainment-adjusted single-family loss estimation missed its accuracy gate on 128 newly simulated pairs. The original study used a standalone reporter. On the same 1,200 families, 256 draws added 1.49% to summed task wall time and 1,024 added 4.22%. Ordinary search set the peak resident memory in every family at both depths. [Results, build and verification](loss_validation_20261119.md)

## External AleRax comparison (2026-11-19)

The native AleRax and MrBayes pipeline completed all 1,600 families, of which 1,576 passed the frozen diagnostic criteria. Directional transfer F1 favoured aioi DTLX on the primary simulation and AleRax on the coalescent panel. All seven methods were matched by family, and complete fits with convergence flags were retained for sensitivity analysis. The external comparator uses majority-supported transfer calls sampled under undated DTL. [Seven-method evaluation, figure and source inventory](manuscript_alerax_20261119.md)

## Independent simulation confirmation (2026-11-19)

The release build of aioi 0.1.35-dev and GeneRax 2.1.3 completed all 9,600 ordinary searches on 1,200 new event-labelled families and 400 coalescent genealogies. Each family was fitted by six methods. Failed, partial, missing and timed-out fits each numbered zero. Generating histories, inputs, binary fingerprints, resource use and per-family estimates accompany the report. A second tree library verified every unrooted RF score. DTLX improved pooled directional transfer F1 and reduced false transfers on coalescent controls. Its sensitivity to the registered terminal replacement direction fell by 10.5 percentage points relative to aioi DTL. [Design, measurements and figures](manuscript_confirmation_20261119.md)

## Natural-HGT panel across additional lineages (2026-11-19)

Four case-study families and two separately scored W/S yeast survey families were added. All 36 paired ordinary searches completed. aioi DTL and DTLX each recovered the published direction in 1/4 named cases (URA1); GeneRax DTL recovered 0/4. All three recovered 0/2 survey directions. The extension contains positives only. No inference implementation changed. [Collection, results and limitations](natural_hgt_breadth_20261119.md) · [Input audit](validation/natural-hgt-breadth-20261119/verification.json)

## Expanded empirical evaluation of natural HGT (2026-11-19)

Added 15 plant-to-whitefly families with genomic corroboration, three Orobanchaceae families with independent intron-based donor evidence and 32 BUSCO controls. Re-ran all original inputs and the 50 additions with the same binaries. All 1,134 normal searches and 189 paired support calculations completed within the recorded limits. No partial, failed, missing or timed-out rows. Ordinary aioi DTL recovered 17/23 directions with 28/166 controls called positive. GeneRax DTL recovered 14/23 with 33/166, aioi DTLX 15/23 with 11/166, and the within-family rate mixture 13/23 with 26/166. All 945 family inputs in the combined archive pass SHA-256 verification. The benchmark extends the evidence for the release executable and retains its existing defaults. [Study and figure](distant_hgt_20261119.md) · [Evidence registry](validation/distant-hgt-20261119/positive-evidence.tsv) · [Full results](validation/distant-hgt-20261119/summary.json)

## Four accuracy prototypes with ordinary topology search (2026-11-19)

Development code implements mixed DL/DTL short starts, bootstrap expected-RF selection, a fixed-root inside/outside calculation integrating over within-family D/T/L rates, and a shared-GTR codon-position comparison using IQ-TREE. None qualified for default use. On independent DL and DTL families (120 each), rate integration improved directed F1 by .0233 over plug-in support (paired 95% interval −.0033 to +.0534). The ordinary history recovered 4/5 labelled natural transfer directions and both support decoders recovered 3/5. The sequence-side position model improved mean normalized RF by .0031 on 120 heterogeneous families (interval for improvement −.0044 to +.0110).

Independent reference checks covered 24 labelled bifurcations and verified the shared partition model. The four primary analyses completed. Two auxiliary native GTR+R3 controls returned partial and reproduced their round/evaluation limits. The release binary matched the 182-file source inventory. The standing comparison verified and reused all 560 release runs from the same date. These changes are confined to the benchmark and its report. The applicable native, reference and sanitizer results for this executable are recorded in the delivery entry below. [Study and figures](accuracy_four_20261119.md) · [Run inventory](validation/accuracy-four-20261119/summary.json) · [Numerical checks](validation/accuracy-four-20261119/numerical-check.json)

## 0.1.35-dev delivery checks (2026-11-19)

The release build passed 81/81 native tests, the installed CLI version contract, and 102/102 reference-enabled tests. The separate macOS ASan/UBSan build passed 81/81 tests with leak detection off. The delivered executable and GeneRax 2.1.3 completed all 560 standing runs. Trees and accuracy metrics matched the measured pre-version-change build on all 560 rows. Native scientific reports and ordered search traces matched on all 336 native rows after accounting for version, invocation paths and measured resources. All 21 frozen specification files verified.
[Release checks](validation/aioi-0.1.35-delivery-20261119/delivery.json) · [Sanitizer checks](validation/aioi-0.1.35-delivery-20261119/safety.json) · [Standing audit](validation/aioi-0.1.35-delivery-20261119/standing-audit.json) · [Optimization study and figures](small_gains_20261119.md)

## Exact DTLX sequence-seed and reconciliation reuse (2026-11-19)

The default implementation reuses the constant-rate JC sequence seed across matching auto-eta DTLX stages, shares the two extinction solutions at exactly unit detection on every species tip, and omits recipient means in internal normalized joins at exactly zero transfer. The public join and dense final verifier retain the full calculation. The seed records the evaluations physically executed in addition to its logical budget charge.

In the 20-family factorial, all three changes reduced median paired DTLX CPU time by 7.31% (95% interval 6.51–9.89%). On 120 prespecified families from a separate simulation panel, DTLX CPU fell 11.09%, wall fell 11.14%, and peak RSS increased 2.49%. All 480 native method/family pairs matched in likelihood, rates, ordered trace, tree and representative history. All 560 fresh five-method standing runs succeeded. The additional 336 native traceback pairs matched. In the 11 boundary controls only the deliberately tight 300-evaluation case returned partial on both sides. The reference-enabled release passed 92/92 CTests and the ASan/UBSan build passed 76/76 with macOS leak detection off. Both builds also passed all three focused regression tests after the new assertions. Optional benchmark targets were disabled for these builds. All 21 original specification hashes matched.
[Factorial and independent results](small_gains_20261119.md) · [Standing comparison](five_method_comparison.md) · [Audit](validation/small-gains-20261119/audit.json)

## Four GeneRax comparison trials (2026-11-18)

The retained inference executable is 0.1.34-dev. Root marginalization improved the
mean refitted DNA candidate nRF by 0.0049 and reached the same zero nRF on eight
AA families. A joint T/eta grid on 48 rooted AA families yielded no superior
interior fit. Reusing the constant-JC sequence seed preserved histories and search
results on 112 inputs. The paired full-command median CPU reduction was 3.65%
against the registered 5% threshold. Ranked-candidate sequence rescoring occupied
2.57% and 2.01% of CPU in the large DL and DTL strata. All four trials are closed
at their registered gates. The study includes the experimental implementations,
a native/Python quartet oracle, targeted release and ASan/UBSan checks, two
matched 480-family six-method runs, and 560 fresh standing observations.
[Results and figures](generax_review_trials_20261118.md) ·
[Verified evidence](validation/generax-review-trials-20261118/audit.json)

## Numerical corrections and efficiency delivery (0.1.34-dev, 2026-11-14)

This version includes the dated reconciliation memory reductions, input and
serialization optimizations, and fixes for extreme dated, GTR and FreeRate
parameters. The delivery entrypoint passed 81/81 native Release tests, 102/102
reference-enabled tests, the installed version contract and 81/81 macOS
ASan/UBSan tests. The macOS safety run used leak detection off. All 21 original
specification hashes matched. All 560 fresh standing runs succeeded, with
scientific output and input hashes matching in 336 native rows after
accounting for the version field in documents and traces.
[Release checks](validation/aioi-0.1.34-delivery-20261114/delivery.json) ·
[Safety checks](validation/aioi-0.1.34-delivery-20261114/safety.json) ·
[Standing comparison](five_method_comparison.md)

## Dated species metadata serialization (2026-11-14)

Merge sorted clades of tip IDs and reuse each escaped label. All 120 independent
trees matched the baseline bytes and the clade and time fields verified in
Python. In skewed 480-tip and 1,536-tip native trees, median paired CPU ratios
were .351 and .388 and peak RSS ratios were .757 and .816. The dated CLI and
both ordinary searches matched. Release/reference passed 102/102 and targeted
ASan/UBSan passed 2/2. All 560 fresh standing runs passed, with exact science
and input hashes for all 336 native runs.
[Validation and measurements](time_metadata_clades_20261114.md).

## Dated loss with subnormal detection (2026-11-14)

Carry observed tip detection in the log scale for loss-only models and use
analytic epoch survival for subnormal ascertainment. The independent confirmation
matched the analytic scores and rounded probabilities in 120/120 cases, compared
with 12/120 for the baseline. Both panels' 48 ordinary cases, 140 zero-rate
controls and two ordinary searches matched. Release/reference passed 102/102
and targeted ASan/UBSan passed 2/2 after aligning the new unit test tolerance
with the registered integration tolerance. All 560 fresh standing runs succeeded
with exact scientific outputs and input hashes on all 336 native runs.
[Validation and reproduction](dated_subnormal_leaf_20261114.md).

## Numeric locale in input validation JSON (2026-11-14)

Serialize validation reports and time metadata with the classic C++ locale.
With a decimal-comma and thousands-separator locale, all 120 independent
reports now parse and match their classic baseline bytes. All 120 baseline
reports failed to parse in that locale. Dated validation CLI bytes and both
ordinary searches matched. Release/reference passed 102/102, targeted
ASan/UBSan passed 2/2, and all 560 fresh standing runs passed, with exact
science and input hashes for all 336 native runs.
[Validation and reproduction](validation_numeric_locale_20261114.md).

## Dated ascertainment at subnormal detection (2026-11-14)

Scale the nonempty-observation calculation before weighting by branch time
for zero-rate dated reconciliation with subnormal detection. Keep its log
probability for conditioning. All 120 independent cases matched the analytic
likelihood, compared with 60/120 before the fix. The 20 controls and two
ordinary search replays matched. Release/reference passed 102/102 and
targeted ASan/UBSan passed 2/2. All 560 fresh standing runs passed, with
matching science and input digests for all 336 native runs.
[Validation and reproduction](dated_rare_detection_20261114.md).

## Dated log likelihood below double probability range (2026-11-14)

Compute the uniform-origin log integral on a binary scale when the ordinary
probability becomes subnormal or zero. All 144 independent analytic cases
matched, compared with 80/144 before the fix. All 24 ordinary/zero-stem
controls and both ordinary searches matched exactly. The smallest positive
root-stem CLI case now succeeds with the finite analytic log likelihood.
Release/reference passed 102/102, targeted ASan/UBSan passed 2/2, and all 560
standing runs passed with exact scientific results and digests in 336 native
runs.
[Validation and reproduction](dated_log_origin_20261114.md).

## Single-term dated joins (2026-11-14)

Use the normalized join directly for dated DTL and DTLX cherries. The 12
independent fixed-tree results matched exactly. Dated DTL CPU decreased by
9.2% at 48 species and 17.8% at 96 species. Both dated CLI and both ordinary
search controls matched. Release/reference passed 102/102, targeted
ASan/UBSan passed 2/2, and all 560 standing runs passed with exact native
scientific outputs and input digests in 336 runs.
[Validation and reproduction](dated_single_term_20261114.md).

## Release dated inside buffers after their last use (2026-11-14)

Release child grids after their parent uses them for DTL, or after their last
X1 use for DTLX. All 12 independent fixed-tree conditions and two dated CLI
controls matched exactly. At 96 species, peak RSS fell from 597.5 to 31.7 MiB
for DTL and from 735.5 to 118.8 MiB for DTLX. The panel used a 0.0025 step limit
after both builds rejected the same 96-species DTLX input at 0.01. Ordinary
search outputs matched. Release/reference passed 102/102, targeted ASan/UBSan
passed 2/2, and all 560 fresh standing runs passed with matching scientific
outputs and input hashes in all 336 native runs.
[Validation and reproduction](dated_inside_lifetime_20261114.md).

## Dated inside interpolation workspace (2026-11-14)

Reuse the interpolation buffers across derivative calls within each dated
inside calculation. All 12 independent fixed-tree DTL/DTLX cases matched
likelihoods, extinction checksums, ascertainment, and grid diagnostics exactly.
CPU decreased by 38.0% at 24 species and 29.1% at 48 species, with peak RSS
within 0.2%. Both dated CLI and both ordinary search pairs matched. Release and
reference passed 102/102, targeted ASan/UBSan passed 2/2, and all 560 standing runs
passed with identical scientific outputs and input hashes in 336 native runs.
[Validation and reproduction](dated_inside_workspace_20261114.md).

## Numeric locale in representative history JSON (2026-11-14)

Use the existing JSON double formatter for representative history documents.
All 96 independent DL/DLX/DTL/DTLX documents matched the classic baseline
bytes under both tested locales. The prior decimal-comma locale broke parsing
for all 96. The panel exercised duplication, transfer and X1 output. Explicit
nonfinite rejection remained identical. Both ordinary search replays matched.
Release/reference passed 102/102, targeted ASan/UBSan passed 3/3, and the
560 fresh standing runs passed with matching science and digests for all
336 native runs.
[Validation and reproduction](history_number_format_20261114.md).

## Dated root stem below crown resolution (2026-11-14)

Keep an explicit integration interval when adding a positive stem to the
crown rounds to the crown itself. The solver retains the older-side crown
state and integrates the stem for the uniform branch-time origin. The
zero-rate analytic reference matched 144/144 cases and 24 control outputs
matched the baseline. Both ordinary search replays matched. Release/reference
passed 102/102 and targeted ASan/UBSan passed 2/2. All 560 fresh standing runs
passed with identical scientific results and input digests for the 336 native
runs.
[Validation and reproduction](dated_rounded_stem_20261114.md).

## Extreme scales in undated branch exposures (2026-11-14)

Normalize on a unit scale when the non-root substitution-length mean
overflows or reaches the subnormal range. The rational reference matched
all 450 scaled inputs from 150 independent trees and all three controls.
Before the fix, 223 extreme inputs disagreed. All 150 ordinary-scale results
matched the baseline exactly. Fixed DTL returned the same scores and gene
tree across the three scales. Both ordinary searches matched. Release/reference
passed 102/102 and targeted ASan/UBSan passed 2/2. All 560 fresh standing runs
passed and scientific outputs and input hashes matched on all 336 native runs.
[Validation and reproduction](scaled_exposure_normalization_20261114.md).

## Dated species tree path validation (2026-11-14)

Check the full spread of descendant path lengths at each node and use the
longest path for crown height. This makes the crown, default stem and time
normalization independent of Newick child order. A Decimal path enumeration
matched all 480 inputs from 120 independent trees; the previous version had
126 discrepancies. Explicit node ages and zero crown with an explicit stem
still work. Both ordinary search controls matched exactly. Release/reference
passed 102/102, targeted ASan/UBSan passed 2/2, and all 560 fresh standing
runs passed with exact science and input hashes for the 336 native runs.
[Validation and reproduction](dated_ultrametric_range_20261114.md).

## JSON number formatting (2026-11-14)

Format finite doubles with locale-independent general formatting at 17 digits.
All 252,400 finite values matched the prior classic bytes and round-tripped
exactly under both tested locales. Two independent serialization probes used
80.1% and 53.9% less CPU. Ordinary search pairs matched. Release/reference passed
102/102, targeted ASan/UBSan passed 4/4, and all 560 fresh standing runs passed
with exact scientific outputs and input digests in the 336 native runs.
[Measurements and reproduction](json_number_format_20261114.md).

## SHA-256 hexadecimal output (2026-11-14)

Write the canonical 64 lowercase hex digits directly from the digest words.
Both memory and file hashing matched Python SHA-256 on all 127 independent
inputs with classic and grouped locales. Short and mixed hash inputs used
48.1% and 35.0% less CPU. Ordinary search pairs were exact. Release/reference
passed 102/102, targeted ASan/UBSan passed 3/3, and all 560 fresh standing runs
passed with exact scientific outputs and input digests in 336 native runs.
[Measurements and reproduction](sha256_hex_20261114.md).

## Clade ID memory use (2026-11-14)

Merge sorted leaf label views and release child lists after the parent uses
them. Use completed ID views to check collisions. Independent 4096- and
8192-tip trees used 48.3% and 59.4% less peak RSS in the ID probe. All 27,627
IDs matched the baseline and Python SHA-256. Both ordinary searches matched.
Release/reference passed 102/102, targeted ASan/UBSan passed 5/5, and all
560 standing runs succeeded with exact science and digests in 336 native runs.
[Measurements and reproduction](clade_id_memory_20261114.md).

## Newick serialization for history state (2026-11-14)

Append saved Newick to one string in the original child order. State construction
used 28.8% and 27.1% less CPU on two independent 4096- and 8192-tip trees.
The corresponding fixed-DL command controls used 5.2% and 4.6% less CPU.
Saved state bytes and digests matched. Two ordinary searches matched as well.
Release/reference passed 102/102 and targeted ASan/UBSan passed 4/4. All
560 fresh standing runs passed with exact scientific outputs in all 336 native runs.
[Measurements and reproduction](history_newick_serialization_20261114.md).

## FreeRate edge exponent overflow (2026-11-14)

Combine branch length and category rate first when eigenvalue times length
overflows and the rate is below one. The fixed edge score and derivative score
matched independent pruning on all 90 extreme cases, with maximum error
1.42e-13 nat. Relative slopes passed all 60 finite-difference comparisons.
All four ordinary pairs matched. Release/reference passed 102/102,
ASan/UBSan passed 3/3, and all 560 standing runs succeeded with all native
scientific fields and digests exact.
[Design and evidence](free_rate_edge_overflow_20261114.md).

## JSON literal parsing (2026-11-14)

Read true, false and null directly from the input instead of allocating a
temporary vector for each unquoted primitive. Independent numeric and status
documents used 22.4% and 17.6% less CPU in the parser probe. All 310 corpus
outcomes, four full serialized documents and two ordinary searches matched.
Release/reference passed 102/102 and ASan/UBSan passed 4/4. All 560 fresh standing
runs succeeded with exact science and digests in all 336 native runs.
[Measurements and reproduction](json_literal_parsing_20261114.md).

## Fixed GTR near the largest representable exchangeabilities (2026-11-14)

Halve the common scale before constructing Q when the largest rate exceeds
half the binary64 maximum. The independent matrix-exponential/pruning
comparison completed 100/100 fixed conditions, up from 98/100. Both recovered
log likelihoods agreed within 2.28e-13 nat. Two ordinary searches were exact.
Release/reference passed 102/102 and targeted ASan/UBSan passed 3/3. The
standing comparison passed 560/560 with all native science and digests exact.
[Design and evidence](gtr_large_exchangeabilities_20261114.md).

## Gene-to-species mapping input (2026-11-14)

Build the mapping directly from TSV cell views on valid input. The independent
120,000-row reader/parse/checksum probe used 36.6% less CPU and 59.4% less
peak RSS. All 400 validation outcomes and both ordinary inferences matched.
Release/reference passed 102/102 and targeted ASan/UBSan passed 2/2.
All 560 fresh standing runs passed, with exact scientific results and input
digests in all 336 native runs and checked inventories for all 560 runs.
[Measurements and reproduction](mapping_tsv_20261114.md).

## Conditional root support edge identity (2026-11-14)

Mark the returned root from the unrooted edge's endpoint IDs. The fixed-DL
command with root support used 30.4% and 39.7% less CPU at 256 and 512 tips.
The complete root distributions and all scientific fields matched in 18
paired benchmark runs, the singleton and MAD checks, and two ordinary
inferences. Release/reference passed 102/102, targeted ASan/UBSan passed
4/4, and 560 fresh standing runs completed with the same scientific fields
and digests in all 336 native runs.
[Measurements](conditional_root_edge_identity_20261114.md).

## Short-branch uniformization setup (2026-11-14)

The first term uses a scalar identity product. The matrix comparison
matched all 593,600 entries. Paired CPU ratios were .775 for LG, .779 for
WAG and .859 for GTR at short lengths. Four ordinary-search pairs matched
exactly. Reference-enabled Release passed 102/102, targeted ASan/UBSan
passed 3/3, and the standing comparison completed all 560 fresh runs with
exact native science and input hashes in all 336 native slots.
[Measurements](short_transition_20261114.md).

## Fixed GTR with tiny exchangeabilities (2026-11-14)

Lift the common scale before constructing Q when all six rates are near the
subnormal range. In the 45-case independent matrix-exponential pruning check,
the old build failed in six cases and the revised build completed all 45,
with a maximum log likelihood error of 1.71e-13 nat. The exact power-of-two
regression, 102 reference-enabled Release tests, three ASan/UBSan tests and
560 fresh standing runs passed. All 336 native standing outputs retained
the same scores, trees, reconciliation, traces and input hashes.
[Design and evidence](gtr_small_exchangeabilities_20261114.md).

## Buffered UTF-8 input reads (2026-11-14)

Input text now uses buffered reads and a capped initial size hint for regular
files. The no-hint prototype exceeded the prespecified DNA RSS limit and was
discarded. The accepted version's independent DNA/AA paired CPU ratios were
.167/.168 and peak RSS ratios were .348/.451 in the read-only probe. Regular,
invalid, missing and FIFO input checks passed. Both paired ordinary searches
matched. Reference-enabled Release passed 102/102, targeted ASan/UBSan passed
6/6, and the standing suite succeeded in all 560 fresh runs with exact native
science in all 336 slots. [Measurements](buffered_text_read_20261114.md).

## FASTA line scanning without an input copy (2026-11-14)

FASTA parsing traverses views of input lines and retains the current sequence
value. All 241 corpus results and both paired ordinary-search results matched
the previous build. The isolated paired process CPU ratios were .695 for
small AA, .909 for large DNA and .694 for large AA. Reference-enabled Release
tests passed 102/102, targeted ASan/UBSan passed 6/6, and the standing comparison
passed 560/560 with exact native scientific outputs in all 336 slots.
[Measurements and replay](fasta_lines_20261114.md).

## Exact Gamma quantile termination (2026-11-14)

Log-space bisection stops when its rounded midpoint cannot change the selected
bound. The before/after category rates matched bit for bit across 599,697
values, and all four ordinary Gamma inference pairs returned identical
scientific outputs and search traces. The LG model-construction CPU ratios
were 0.616 for G4, 0.591 for G32 and 0.618 for G1024. Reference-enabled
Release CTest passed 102/102, and targeted ASan/UBSan passed 3/3 on macOS.
The standing comparison succeeded in all 560 fresh runs and preserved the
native science in all 336 rows. [Measurements](gamma_quantile_20261114.md).

## Family-specific amino-acid frequencies screen (2026-11-14)

All 48 fixed-tree development conditions produced finite held-out scores.
Using family-specific frequencies improved the mean by 0.237 nat/site
under family composition shifts and reduced it by 0.053 nat/site under
ordinary WAG. The ordinary WAG loss exceeded the registered 0.03 limit.
The candidate stopped at the development screen.
[Design, results and replay](aa_family_frequencies_20261114.md).

## Streaming SHA-256 for input provenance (2026-11-14)

Input hashing now uses a fixed 64 KiB buffer. The 144 paired-process
measurements matched the system SHA-256 utility. At 128 MiB, the median
hashing process peak RSS fell from 386 MiB to 1.69 MiB and the paired
CPU ratio was .730. Reference-enabled Release CTest passed 102/102,
and the targeted ASan/UBSan tests passed 3/3 on macOS with leak detection
disabled. The final binary completed 560/560 fresh standing five-method
runs, with identical scores, trees, reconciliations, traces and digests
in all 336 native rows. [Measurements](streaming_input_hashes_20261114.md).

## Byte-exact legacy history restoration (2026-11-14 sprint)

Legacy DTL and DTLX records now verify the same raw input bytes as the
writer. The text parser still accepts a leading UTF-8 BOM. On the 0.1.33-dev
baseline, a valid legacy DTL record with BOM-prefixed inputs failed with
exit 2. The new contract verifies the recorded digests with CMake, restores
DTL and DTLX with the same events and latent tree as self-contained records,
and rejects input byte changes even when parsing would give the same text.
Release CTest with independent references passed 102/102. The macOS
ASan/UBSan history restoration, transaction fault and model tests passed
3/3 with leak detection disabled. All 21 original specification hashes matched.
The standing five-method comparison completed 560/560 fresh runs. All 336
native rows retained scores, trees, reconciliation states, search traces
and input digests. [Comparison](five_method_comparison.md).

## Candidate and history diagnostic delivery (0.1.33-dev, 2026-11-13)

The release packages the shared candidate comparison, fixed-root transfer
history audit and X1 decoding experiment. The software version fields advance
to 0.1.33-dev. The three study reports identify their 0.1.32-dev baseline.
The delivery entrypoint passed 81/81 native Release tests, 102/102 tests with
references enabled, the installed version contract and 81/81 macOS ASan/UBSan
tests. LeakSanitizer was disabled on macOS. All 21 original specification
hashes matched. The standing five-method benchmark completed 560 fresh runs.
The scientific output matched the previous release build, with the version
field accounted for in the search trace.
[Delivery record](validation/aioi-0.1.33-delivery-20261113/delivery.json).

## X1 evidence rule for representative decoding (2026-11-13)

The benchmark prototype required a twofold local DTL weight gain before
allowing X1 to replace an observed daughter split. All 576 family-parameter
pairs completed in the 48 development and 240 independent families.
The independent control matched native representative weights within
2e-9 nat. Four native history and reference tests passed. The candidate
missed the development gate and lowered directional T2 F1 and X recall
in the independent fitted-parameter comparison.
[Design, results and figures](x1_split_evidence_20261113.md).

## Fixed-root transfer history diagnostic (2026-11-13)

The 0.1.32-dev delivery binary completed all fitted and generating parameter
conditions for 240 independent families on the generating rooted G.
The fitted representative recovered 30/100 directed T2 events. Of the 70
misses, 39 had exactly zero conditional mass. The most likely competing
derivation omitted the target latent daughter split in 43 misses.
The development scorer matched native summed and maximum log weights.
[Protocol, ablations and figures](transfer_history_diagnostics_20261113.md).

## Joint candidate diagnostic (2026-11-13)

The delivered 0.1.32-dev binary and IQ-TREE 2.4.0 completed the candidate
diagnostic on 48 development families, 240 independent AA simulations and two
natural protein transfer families. Both experimental ranking rules missed the
development gate. The true unrooted topology was present in all confirmation
pools. Its best reconciliation recovered 135/240 roots and 24/100 directed T2
events. The added code is benchmark tooling. The five-method delivery record
below applies to the binary used in this study.
[Protocol, outcomes and figures](joint_candidate_diagnostics_20261113.md).

## FreeRate and native likelihood delivery (0.1.32-dev, 2026-11-13)

The delivery entrypoint passed 81/81 native Release tests, 102/102 tests with
development references enabled, and 81/81 ASan/UBSan tests on macOS. The
installed CLI, JSON, history and trace version contract passed. All 21
original specification hashes matched. LeakSanitizer was disabled on macOS.
The published build completed all 560 fresh standing comparison runs.
Trees, RF and the native scientific state and trace matched the pre-version
build, accounting for the trace's version field.
[Delivery receipt](validation/aioi-0.1.32-delivery-20261113/delivery.json) ·
[Standing comparison](five_method_comparison.md).

## Sequence and branch likelihood efficiency (2026-11-13)

Single-category DNA uses a direct four-state branch likelihood when the
mixture scale is one and the site probability is above the numerical guard.
LG and WAG reuse exact transition matrices and reversible frequency factors.
Native partial buffers skip clearing rows that are completely overwritten.
Release/reference CTest passed 92/92 and five targeted ASan/UBSan checks passed.
The standing five-method comparison passed 560/560 with identical scientific
results, and all 24 large-workload pairs returned identical checksums.
[Measurements and rejected candidate](general_speed.md).

## FreeRate search efficiency (2026-11-13)

The FreeRate ML search checks the existing branch-refined candidates before
repeating a round after a continuous improvement of at most 0.001 nat.
It retains the best evaluated state and reports a specific stop reason when
the candidate check finds no further improvement. FreeRate also reuses exact
transition matrices, reversible frequency factors and zero-rate edge probabilities.
The Release/reference suite passed 92/92. The targeted ASan/UBSan branch and
1000-tip workspace tests and the independent FreeRate oracle passed. The
standing five-method audit verified 560/560 with identical scientific output.
[Paired FreeRate results and scope](free_rate_speed.md).

## FreeRate sequence likelihood (2026-11-13)

`+Rk` and `+Rk+I` support fixed and ML analysis for JC/HKY/GTR and LG/WAG,
including the existing branch, root and topology search. FreeRate is opt-in.
The Release CTest suite passed all 92 cases after updating the two former
unsupported-option expectations and rerunning the affected tests. The
ASan/UBSan build passed 81/81 and separately passed the FreeRate Python
oracle. The original specification bundle's 21 hashes matched. Fixed-model
comparison with IQ-TREE 2.4.0 agreed to the reported precision; the independent
pruning oracle's largest absolute error was 1.88e-9. The standing 560-case
comparison passed with unchanged trees, RF, fitted reconciliation and scores.
[Scope, independent panel and reproducibility](free_rate_benchmark.md).

## Transfer split support (2026-11-13)

The opt-in event sampler reports how often each sampled T2 daughter split
appears as transfer, duplication, speciation or is absent. Existing directed
counts give the conditional direction support for that split. Release CTest
passed 91/91 including the independent split indicator. The targeted
ASan/UBSan checks passed 2/2. The actual new binary passed the standing
560-case comparison. The benchmark thresholds failed independent adoption
criteria. [Results and reproducibility](transfer_event_support_20261113.md).

## Family-wise selection against rare transfers (2026-11-13)

A benchmark prototype compares two ordinary searches for each family, with
and without transfer. Both fits must finish under their allocated budgets.
The prespecified development screen found no eligible threshold. A locked
2-nat diagnostic reduced false positives on 240 transfer-free simulations
and 100 dodder controls, and lost directional true positives in both
rare-transfer simulation cohorts. The prototype remains in the benchmark
workflow. All 9,070 component and baseline fits succeeded. The existing
binary and full inventories also passed the standing 560-case audit.
[Design, results and figures](rare_transfer_gate_20261113.md).

## MAD and native likelihood integration (0.1.31-dev, 2026-11-13)

The integrated source retains optional MAD rooting and its safeguarded Newton
default with Brent fallback, alongside compact tip partials and the subsequent
likelihood and reconciliation fixes. The Release build with mathematical
references passed 91/91 tests. The macOS ASan/UBSan build passed 81/81 tests.
The macOS runtime lacks LeakSanitizer support. Installed CLI version and CPU
BEAGLE discovery passed, and all 21 original specification hashes matched.

The MAD replay reproduced the root, directed T2 calls, representative H and R,
and completion status on 123 registered cases. The 117 normal runs succeeded.
The six budget-limited controls remained partial and used the expected Brent
fallback. The largest absolute objective difference was 4.55e-12. The standing
MAD-off comparison passed 560/560 and matched the pre-integration scientific
output on every case.
[MAD replay](validation/aioi-0.1.31-delivery-20261113/mad-replay.json) ·
[Standing comparison](five_method_comparison.md).

## Directional transfer sensitivity on known histories (0.1.30-dev)

All 2,160 normal searches succeeded across 120 DL, 120 DTL, and 120 DTLX
simulations. The new DTLX cohort used independent forward X1 draws. aioi
DTLX reduced the DL cohort's family T2 false positives from 33 to 29. Its
paired directional T2 F1 estimates were 1.35 points lower in DTL-generated
families and 1.97 points lower in DTLX-generated families, with intervals
spanning zero. Of 14 true T2 events recovered only by aioi DTL, 11 had a
fitted DTLX eta of one. All estimates used the existing search and models.
[Counts, figures and audit](accuracy_sprint_20261112.md#17-方向付き転移の真値がある場合の感度).

The fixed-state follow-up recovered 10 of those 14 transfers by setting eta
to zero at the returned DTLX gene tree and D/T/L rates. Among the 11 lost
events with eta one, nine recovered. Changing only the tree or only the
rates recovered none. The crossed analysis reproduced all 480 original
directional T2 lists.
[Crossed states and diagnoses](accuracy_sprint_20261112.md#18-正解t2の見逃しをη樹dtl率に切り分ける).

A separate endpoint-only transfer report passed its development screen and
failed the prespecified false-positive gate on 360 newly generated families.
It raised DTLX-generated T2 F1 by 3.52 points, with a paired interval of
0.21–7.31 points, and increased the transfer-free cohort from 23 to 24
false-positive families. The zero-eta replay was feasible for 38 of 41
endpoint fits. The alternate report was not adopted.
[Prospective comparison](accuracy_sprint_20261112.md#19-η1での別の条件付き転移リストを検証する).

Likelihood cost did not separate alternative reports that recovered true
T2 events. The independent AUC was 0.443 with a 95% interval of 0.237–0.652.
[Discrimination analysis](accuracy_sprint_20261112.md#20-目的値差から代替転移リストの有効性を予測できるか).

## Exact amino-acid sibling-tip outside messages (0.1.30-dev)

The portable native likelihood uses the corresponding transition column
when an amino-acid sibling tip has a single observed state. The 120 full
inference pairs on Cuscuta LG+G4 and independent yeast WAG inputs had exact
scientific and search outputs. Median paired CPU reductions were 3.14% and
2.89%, respectively. Reference CTest passed 89/89 and relevant ASan/UBSan
tests passed 4/4. All 560 standing DNA slots succeeded with identical trees
and RF. All 336 native slots also retained the same scores, search traces
and reconciliation states. These timings were measured on Apple Silicon.
[Performance and verification](accuracy_sprint_20261112.md#15-アミノ酸の枝尤度で一意に観測された姉妹葉を使う).

The separate one-hot edge projection trial had identical outputs in 24
paired Cuscuta runs. Its 0.37% median paired CPU saving missed the 3% gate,
and the prototype was reverted.
[Trial results](accuracy_sprint_20261112.md#16-一意な末端状態から枝尤度の右側射影を求める).

## Held-out plant vertical-inheritance comparison (0.1.30-dev)

All 804 normal searches succeeded across 34 grass and 100 Cuscuta controls.
In the Cuscuta panel, 16 aioi DTL and 4 aioi DTLX families had predicted
transfer. The corresponding GeneRax DTL count was 16. All 12 discordant
aioi pairs were DTL-only. The paired reduction was 12 percentage points
with a conservative 95% interval of 1.47–21.23 points. The analysis used
the existing models and held-out controls. The five directional positive
blocks are recorded in the earlier comparison. A follow-up crossed 1,072
fixed states. All 268 diagonal states reproduced their original scores and
transfers. At DTL rates, the DTLX tree and fitted eta removed all transfers in
the 13 discordant controls. For nine controls the unrooted topology was shared,
and the root and eta changes were both required in the tested states.
[Design, audit and figures](accuracy_sprint_20261112.md#12-独立した植物の垂直継承対照).

The root eta endpoint reuse trial ended before a native edit. Across six
plant controls, the entire root eta profile took at most 0.155% of wall
time, below the registered 2% improvement gate.
[Profile data](accuracy_sprint_20261112.md#14-根ごとのη探索で端点評価を再利用する案).

## Singleton conditional root support (0.1.30-dev)

Conditional root support reports the sole root of a one-tip gene tree with
weight one and entropy zero. Four CLI combinations of dated/undated and
evaluate/infer now succeed with default root support. Turning support off
produces identical fitted scores. Reference CTest passed 89/89, and the
affected CLI check passed under ASan/UBSan. The standing comparison returned
the same scientific and search outputs across all 560 successful slots.
[Matched CLI cases and verification](accuracy_sprint_20261112.md#10-1葉の遺伝子樹での根支持).

## Dated ascertainment with rare detection (0.1.30-dev)

For a preliminary dated nonempty probability below 1e−6, integrate the
complementary ODE directly on the existing epoch grid with the same origin
measure. The 24 fixed CLI conditions included 17 conditioned failures on the
baseline and all passed after the repair. Against independently integrated
DOP853 values the largest relative normalizer error was 4.34e−11. Ordinary
control values were identical. Reference CTest passed 89/89 and the affected
dated ASan/UBSan checks passed 2/2. The standing comparison passed 560/560
with identical scientific and search outputs in the shared conditions.
[Design and evidence](accuracy_sprint_20261112.md#9-時間付きdtlで検出確率が小さいときの条件付き尤度).

## Stable very-short-branch substitution likelihood (0.1.30-dev)

The transition matrix and branch-profile objective use nonnegative
uniformization for positive effective distances up to 1e−8 with at most
1e−6 expected uniformization steps. The CLI now returns the finite analytic
JC mismatch likelihood at branch lengths 1e−20 and 1e−200. Reference CTest
passed 89/89 and ASan/UBSan CTest passed 74/74. The final GTR regression
passed in both builds. The standing five-method comparison completed all
560 slots for each binary. All trees and RF values matched, as did aioi
objectives, event outputs, and search traces in all 336 native slots.
[Numerical scope and evidence](accuracy_sprint_20261112.md#8-極短い正の枝に対する置換確率).

## Local fixed-tree rate refit trial (0.1.30-dev)

One additional local topology and rate refit improved the objective for
four of ten verified yeast counterexamples. The independent 240-family
comparison completed across both aioi arms and GeneRax DTL. The added
refit changed zero final outputs and increased median paired CPU cost
by 23.9%. No production change was adopted.
[Design and results](accuracy_sprint_20261112.md).

## Conditional event root-scoring reuse trial (0.1.30-dev)

All 72 paired event outputs matched byte for byte after eliminating a
duplicate root scoring pass. Profiled reconciliation calls fell from 1,338
to 704, with 1.00% median CPU savings on the synthetic cases. The registered
5% CPU gate was unmet and the native prototype was reverted.
[Measurements and evidence](accuracy_sprint_20261112.md).

## DTL final-state neighborhood diagnostic (0.1.30-dev)

Across 158 archived yeast families, the actual NNI/SPR generators produced
11,646 scored proposals. Every one of the ten verified T=0 objective
counterexamples was already represented by its unrooted DL topology in the
ordinary shortlist at the returned DTL state. The extra T=0 shortlist
contributed zero such topologies. [Design and evidence](accuracy_sprint_20261112.md).

## Crossed tree/rate/eta diagnostic (0.1.30-dev)

The 158 yeast families yielded 1,149 valid evaluations and 115 infeasible
fixed states across eight DTLX arms. Substituting DL rates while retaining the
DTLX tree and eta restored four labeled copy pairs and added five false
positives. The overall WGD pair F1 did not improve on those matched families.
[Matched denominators and all outcomes](accuracy_sprint_20261112.md#4-重複の見逃しを樹形率ηに切り分ける).

## Duplication placement support diagnostic (0.1.30-dev)

All 158 conditional DTLX decodes succeeded. Across nine missed WGD copy
pairs, no individual duplication split exceeded 6/2,048 draws after pooling
its species placements. Five misses had an exactly zero fitted duplication
rate. The result did not justify a projected-loss decoder trial.
[Design and evidence](accuracy_sprint_20261112.md#3-重複の支持が種枝に分散するか).

## Branch-bound objective reuse trial (0.1.30-dev)

On 12 real yeast families, all 144 before/after pairs retained identical
likelihoods, trees, history and search traces. Actual branch-profile calls
decreased by 8.04%. The median paired whole-run CPU decrease was 1.16%, below
the registered 2% gate. The prototype was reverted.
[Design and evidence](accuracy_sprint_20261112.md#2-枝長探索での端点再評価).

## DTL zero-transfer initialization trial (0.1.30-dev)

Ten yeast cases confirmed an exact feasible T=0 state with higher joint
likelihood than ordinary DTL returned. A two-stage development prototype
recovered all ten cases and raised WGD copy-pair F1 from 83.58% to 86.11%.
Its median paired CPU ratio was 1.622, above the registered 1.25 gate.
No native changes were adopted. [Design and evidence](accuracy_sprint_20261112.md).

## Teleost copy-assignment diagnosis

The six ordinary searches completed all 720 fits on 120 teleost families.
Every method retained all 105 neighborhood-supported unrooted quartets in the
65 informative families. WGD copy assignment differs across reconciliation
models even though their unrooted agreement with the atlas is similar. The
atlas is an external comparison reference for this selected cohort.
[Design, outcomes and figure](synteny_sprint_20261113.md#14-魚類の通常探索で失われる近傍支持)

## Real-yeast LOCUSKIT follow-up (0.1.30-dev)

The existing native binary completed the six-method comparison on 158 YGOB
families outside the 23-family pilot. All 948 ordinary searches and all 474
fixed-tree probes completed. The audit verified input, tree and history hashes,
6,216 pair scores and the restored evidence archive. The DL, DTL and DTLX
synteny arms each matched the corresponding neutral D splits in all 158
families. The prototype remains experimental.
[Protocol, audit and figures](locuskit_synteny_real_yeast_20261112.md).

## LOCUSKIT context benchmark (0.1.30-dev)

A development-only bridge extracted strand-aware neighborhoods with LOCUSKIT
and supplied at most one anchor to the existing fixed-G decoder. All 996
ordinary searches and 166 combined probes completed. Held-out D F1 improved
by 1.55 percentage points in the 120-family simulation, with a paired 95%
interval of 0.00 to 5.29 points. A single family changed its duplication splits.
The yeast pilot showed zero changes. The registered adoption criterion was
unmet. A follow-up extended the experimental decoder to constant undated DL and
DTL, with zero X rate in both. All 332 new replays completed. DL had no D split
changes and DTL changed two simulated families. All 166 DTLX outputs matched
their archived JSON. [Protocol, audit, and figures](locuskit_synteny_benchmark_20261112.md).

## External synteny anchor prototype (0.1.30-dev)

The standalone decoder tested one uncertain pair-level anchor in a matched
fixed-tree comparison. All 120 ordinary fits and 143 probe inputs completed.
The masked yeast pilot recovered zero duplications. All 22 supplied positive
anchors had finite D alternatives, with a median 9.75-nat gap against the
best non-D explanation for that pair. The prototype remains experimental.
[Design, results and evidence](synteny_anchor_trial_20261112.md).

## DCS history reranking trial (0.1.30-dev)

The standalone benchmark reused the native sampler and replay. It completed
166/166 reranks with zero changes to representative histories and 23/23
masked-yeast constrained-maximum diagnostics. The DCS reranker did not pass
the registered precision gate. [Design, diagnosis and evidence](duplication_dcs_trial_20261111.md).

## Yeast WGD duplication pilot (0.1.30-dev)

The existing release binary and GeneRax 2.1.3 completed all 276 ordinary
searches across six methods, 23 synteny-phased families and two observation
conditions. The audit verifies input and output inventories, likelihoods,
resource limits and all 322 scores, including the species-overlap control.
The pilot measures recovery of ancestral WGD copy groups.
[Design, results and evidence](yeast_duplication_20261111.md).

## Natural plant HGT pilot (0.1.30-dev)

The existing release binary completed 636/636 matched evaluations across six
methods, 53 families and two search conditions. Output leaf mappings, fixed
rooted topologies, emitted transfer endpoints and evaluation ceilings passed
validation. The pilot uses five directional positives and 48 syntenic controls.
[Benchmark and limits](natural_hgt_benchmark_20261111.md).

## Compact tip partials in the shared native workspace (0.1.30-dev)

With the default memory policy, shared native likelihood workspaces for
alignments of at least 1,000 sequences and multiple rate categories store one
partial per tip and site. The paired Release benchmark matched all 42 root
and edge-profile outputs bit for bit. The five large multi-rate conditions
reduced peak RSS by 30–42%. The versioned CLI passed the 1,000-tip budget-limited
comparison, 99 Release checks with references, five Linux ARM64 sanitizer
checks, and the installed version contract with an empty PATH.
[Measurements and verification](native_tip_compaction_20261111.md).

<!-- BEGIN MAD PUBLICATION 20261110 -->
## MAD rootingとNewtonの配布検証（0.1.29-dev、2026-11-10）

公開候補はMADの変更を分離したRelease。独立108家族の既定Newton、明示Brentの9家族、
自動フォールバックの6家族を再実行し、全123件で根・方向付きT2・H/R・目的関数値が一致した。
比較コホートは公開用スクリプトからバイト単位で再生成できた。計時は研究時の記録を保存した。
Release 81/81、参照込み101/101、スカラー81/81、macOS ASan/UBSan 81/81。
Releaseとスカラーのインストール版バージョン契約が通過。常設5手法は新規560/560件成功。
[独立比較・図・配布チェック](mad_newton_independent_20261110.md)。
<!-- END MAD PUBLICATION 20261110 -->

<!-- BEGIN DEFAULT MAD NEWTON 20261110 -->
## MADのNewtonを既定化（2026-11-10）

定数枝のundated reconciliationで `infer --mad-rooting` はNewtonを既定にする。
Brentへの自動フォールバックを維持し、`--mad-branch-brent` を追加した。
独立108家族で8–39遺伝子・JC/GTR+G4/WAG+G4を比較。根73/108と方向付きT2 F1 .435に加え、
根と転移呼び出しが全家族で一致した。Newtonの対応wallは14.9%短縮し、本番432件全件成功。
65–75遺伝子の6対照でBrent使用と科学出力・探索ログの一致を確認した。切替後の再実行33/33一致。
Release 93/94（既存のスキーマSHA不一致1件）、MADのASan/UBSan 2/2、
[常設5法](five_method_comparison.md)560/560。元仕様21ファイルとmanifest照合済み。
[設計・可視化・採否・検証記録](mad_newton_independent_20261110.md)。
<!-- END DEFAULT MAD NEWTON 20261110 -->

<!-- BEGIN MAD NEWTON 20261110 -->
## MADの解析微分とNewton枝長探索（2026-11-10）

`infer --mad-rooting --mad-branch-newton` を追加した。定数枝のundatedモデルでMADと配列尤度を
微分し、曲率・境界・Brentの最初の内部点を確認する。全尤度で候補を検証し、必要に応じてBrentに戻る。
同じ120家族でBrent内部試行の家族中央値26,294.5→273、MAD ONの対応wall16.7%短縮、
根97/120と方向付きT2 F1 .458が一致した。比較1,800件・計器付き240件すべて成功。
有限差分80座標と端点切替、MADのASan/UBSan 2/2、Release 93/94（既存のスキーマSHA不一致1件）、
[常設5法](five_method_comparison.md)560/560。元仕様21ファイルとmanifestは照合済み。
既定はBrent。[数式・計測・精度比較・図](mad_newton_20261110.md)。
<!-- END MAD NEWTON 20261110 -->

<!-- BEGIN MAD BRENT SPEED 20261110 -->
## Brentの両端再利用（2026-11-10）

枝長の境界をBrentが再訪したとき、同じ枝で採点済みの目的関数値を再利用する。
評価上限と論理試行数、採用候補の全尤度による再検証を維持した。上限途中終了10条件が前版と一致した。
同じ120家族の本番1,800件が成功し、根97/120・方向付きT2 F1 .458を含め、aioi 1,080件の
run文書の科学状態と探索ログが一致した。MAD ONの対応wallが4.4%減、ON/OFF比は1.30。
Release 93/94（既存の `document_contract_reference` のみ失敗）、MADのASan/UBSan 2/2。
元仕様21ファイルとmanifest照合済み。
[常設5法](five_method_comparison.md)560/560件成功、樹・目的関数・精度指標が一致した。
[プロファイルの内訳・比較図・検証記録](mad_brent_speed_20261110.md)。
<!-- END MAD BRENT SPEED 20261110 -->

<!-- BEGIN MAD ROOTING SPEED 20261110 -->
## MADの枝長探索を高速化（2026-11-10）

aioiは枝長試行ごとにMADを含む目的関数を評価する。GeneRax 2.1.3は樹初期化時のMAD重みを
根採点に使い、枝長最適化は配列尤度側で行う。aioiの枝長試行から全枝のマップ構築と不要な
走査を除き、64 tip以下で樹の走査順とバッファを再利用する。重みの式、Brent探索、予算は同じ。

同じ120家族で1,800/1,800件成功。高速化後のMAD ONは対応wall中央値27.8%減（.234→.170秒）。
ON/OFF比1.89→1.34、GeneRaxは1.00。根97/120と方向付きT2 F1 .458が一致し、aioiの
run文書・探索ログ1,080件の科学状態も一致した。partial・failed・timeout・missingは各0件。
Release 93/94（既存の `document_contract_reference` SHA不一致のみ）、MADのASan/UBSan 2/2。
元仕様21ファイルとmanifest不変。最終バイナリで[常設5法](five_method_comparison.md)560/560成功。
[原因・検証記録・図](mad_rooting_speed_20261110.md)。
<!-- END MAD ROOTING SPEED 20261110 -->

<!-- BEGIN MAD ROOTING 20261110 -->
## MADによる根の重み付け（2026-11-10）

`infer` と `evaluate` に `--mad-rooting` を追加した。GeneRax 2.1.3の式で
平均1の枝重みを求め、`infer` の根・樹形・枝長の探索と条件付き根支持に適用する。
`evaluate` は入力の根を採点する。run JSONの `scores.log_mad_root_weight` に
目的関数への寄与を記録する。使用条件と計算量は[モデル説明](model.md)に記載した。

全tip対を直接列挙する参照計算と31根で一致した。4遺伝子のCLI検査では、MAD指定により
根が `d` 側の枝から `(a,b)|(c,d)` に切り替わった。枝長・率・ηの更新、予算停止後の
履歴復元、根付きと非根付きの入力を検証した。7条件の固定根評価と2条件の根探索で
run schema、目的関数の加算、根支持の正規化を確認した。ASan/UBSanのMAD検査は2/2通過した。

Release CTestは93/94通過した。`document_contract_reference` は、今回の編集前からあった
`reconciliation_document.schema.json` と共有契約manifestのSHA不一致で失敗した。
元仕様21ファイルとmanifestのSHAは照合済み。常設比較は[5手法の共通比較](five_method_comparison.md)を参照。
<!-- END MAD ROOTING 20261110 -->

<!-- BEGIN BENCHMARK EVIDENCE PUBLICATION 20261029 -->
## Comparative benchmark evidence published as 0.1.28-dev (2026-10-29)

[Publication scope and checks](benchmark_evidence_publication_20261029.md) preserve
0.1.24-dev simulation/real-yeast results and the T/X follow-up alongside current
main. Native behavior matches pinned 0.1.27-dev apart from version metadata.
Release79/79, reference-enabled99/99, scalar79/79, macOS ASan/UBSan79/79,
installed empty-PATH contracts and18 benchmark tests pass. Source/artifact,
original-bundle and615 local-link checks pass. Hosted Linux/LSan CI is separate;
no new optimizer improvement, current-version timing or new cohort is claimed.
[Receipt and compressed logs](validation/benchmark-publication-20261029/summary.json).
<!-- END BENCHMARK EVIDENCE PUBLICATION 20261029 -->

<!-- BEGIN EFFICIENCY PUBLICATION 20261029 -->
## 件数上限判定修正の公開検査（0.1.27-dev、2026-10-29）

Release native79、reference有効99、scalar79、macOS ASan/UBSan79とinstalled空PATH版契約が通過。
最終実行物で常設全5手法560/560成功・reuse0、前日の修正版と336 native科学出力/樹/trace一致。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1749 |
| GeneRax_DTL | 112/112 | 0.1816 |
| aioi_DL | 112/112 | 0.2863 |
| aioi_DTL | 112/112 | 0.2927 |
| aioi_DTLX | 112/112 | 0.8987 |

[条件・限界・検査](efficiency_publication_20261029.md) · [証拠](validation/efficiency-publication-20261029/summary.json)。Linux CIはpush後に別確認する。
<!-- END EFFICIENCY PUBLICATION 20261029 -->

<!-- BEGIN EFFICIENCY THREE 20261028 -->
## 追加効率化3案の検証（2026-10-28）

部分木保持・選択的転送先平均・観測利用率によるRAM再配分を個別に検証し、3案の既定採用は見送った。
件数だけ増えたinside cacheを拡張予算と扱わない不備を修正。50種/100配列/100DNA sitesの独立確認でDTL約5.5倍、DTLX約2.8倍、出力・探索履歴一致。
全体推論、固定評価数prefix、2000×5000AA配列評価、打切り試験を分けて記録した。
各候補の実binaryで常設112入力/20family・全5手法を更新し、全inventory/source/科学出力/RSSを独立監査。
[結果・母数・限界](efficiency_three_20261028.md) · [監査](validation/efficiency-three-20261028/summary.json)。
<!-- END EFFICIENCY THREE 20261028 -->

<!-- BEGIN MEMORY BUDGET FINAL 20261027 -->
## RAM予算・workspace再利用・均等な末尾block（0.1.26-dev）

Release native79、reference20、ASan/UBSan79、installed empty-PATH契約が通過。
最終AAのDTL/DTLX完全推論16/16success・8/8科学比較exact。対応wall比はDTL0.8581 / DTLX0.8573。
最終実行物の常設560/560success・reuse0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1710 |
| GeneRax_DTL | 112/112 | 0.1771 |
| aioi_DL | 112/112 | 0.2854 |
| aioi_DTL | 112/112 | 0.2933 |
| aioi_DTLX | 112/112 | 0.8987 |

[修正・比較・RAM・全状態と限界](memory_budget_uniform_tail_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。
<!-- END MEMORY BUDGET FINAL 20261027 -->

<!-- BEGIN MEMORY BUDGET AUDIT 20261027 -->
## RAM制御・block再利用の初回候補（0.1.26-dev）

Release native79、reference20、ASan/UBSan79、installed empty-PATH契約を通過。
対応256実行は244success/12partial、128/128科学比較exact。partialは固定予算のprefixである。
常設5手法560/560success・reuse0、partial/failed/timeout/missing/unavailable/late-output/cache-error各0。

| 手法 | 成功/予定 | family平均wall秒 |
|---|---:|---:|
| GeneRax_DL | 112/112 | 0.1732 |
| GeneRax_DTL | 112/112 | 0.1807 |
| aioi_DL | 112/112 | 0.2896 |
| aioi_DTL | 112/112 | 0.2965 |
| aioi_DTLX | 112/112 | 0.9110 |

[修正・速度・RAM・全状態と限界](memory_budget_audit_20261027.md)。共通wall ceilingと同一消費時間/評価数を区別する。
<!-- END MEMORY BUDGET AUDIT 20261027 -->

<!-- BEGIN DP REUSE CACHE 20261027 -->
## M6: DP再計算・cacheのwhole-inference検証（2026-10-27）

既存ソースを固定し、DTL/DTLXの全体時間を比較。初回280/280成功・出力一致。独立確認と大規模8枠の打切りを全て保持。
製品へのprototype採用はなく、既定設定は維持。native71/71、全inventory/科学出力監査と既存112入力・20family・全5手法の新規比較を実行。

| 方法 | 状態 | family平均wall秒 |
|---|---|---:|
| GeneRax_DL | {'success': 112} / 112 | 0.1757 |
| GeneRax_DTL | {'success': 112} / 112 | 0.1830 |
| aioi_DL | {'success': 112} / 112 | 0.2880 |
| aioi_DTL | {'success': 112} / 112 | 0.2943 |
| aioi_DTLX | {'success': 112} / 112 | 0.9055 |

[候補別・独立確認・全状態・限界](dp_reuse_cache_20261027.md) · [機械可読の監査](validation/dp-reuse-cache-20261027/summary.json)。
<!-- END DP REUSE CACHE 20261027 -->

<!-- BEGIN LARGE RUNTIME 20261027 -->
## 大きい入力のGeneRax比較（2026-10-27）

M6の合成size-stressを新たに登録し、前回検証済みinstalled7fa4ae40…を実行。
DNA JC100 sites/100 patterns、共通balanced初期樹、ML、seed0、1worker、60秒wall。
native評価上限10^9、100rounds/SPR5/K24、cache既定128/64MiB。
50種/100geneの3反復中央値はGeneRax DTL1.563秒、aioi DTL2.342秒、DTLX8.204秒。
対応時間比中央値はaioi DTL/GeneRax DTL1.480、DTLX/GeneRax DTL5.411。
200/500と1000/10000はこれら3手法全てtimeoutのため完了時間比は未確定。
全5手法25枠は16success/9timeout、partial/failed/missing/late/unavailable/cache-error/output-error0、reuse0。
GeneRax DLだけ200/500で49.662秒success、1000/10000は全5手法timeout。
全25key/inventory/resources、独立RF32、外部契約7、native JC/schema/final-DTL9を監査済み。
各サイズ1入力、50/100のみ3反復で、生物学的精度cohortや最大規模ML完遂ではない。
初回のquoted-label不受理と500000評価partialの全25枠を保全し、共通入力表記と予算を記録後に全件再実行した。
製品コードの追加変更なし。先行LRU修正53f1ab6、検証記録b01f55cをlocal commit、pushなし。

[時間・状態・条件と限界](large_runtime_comparison_20261027.md) ·
[登録suite](../benchmarks/large_runtime_20261027/README.md) ·
[集計・監査](validation/large-runtime-20261027/summary.json)。
<!-- END LARGE RUNTIME 20261027 -->

<!-- BEGIN DTLX SPEED VALIDATION 20261027 -->
## DTLX高速化の検証とLRU確保失敗時の復元（2026-10-27）

M6の隔離検証。候補木の再確認省略、hash索引、LRU age内蔵を現行作業ソースと比較した。
固定8条件は各系列128/128正常・64/64数値/評価数/cache counter一致。
age内蔵案は2系列でwall比0.9402/0.9355だが、6条件の完了DTLX推論は96/96正常・48/48科学出力一致、
全体wall比0.988601で事前3%改善基準未達。高速化3案は未採用、独立の完了推論確認はgate後未実施。
既存cache128/64→512/256MiBは固定1000種/1000gene NNI32で9.078→0.424秒、
1000種/10000gene根4本で9.366→2.254秒。ただし根16本の別条件は1.46%遅延、NNIのRSSは2.10倍。
既定値を変えず、固定候補の倍率を最大規模ML完遂へ外挿しない。

採用は既存map型LRUの例外時rollbackのみ。age/list確保失敗時に先行挿入とbyte計上を戻し、
正常時のcontainers/計算/探索順を維持する。基準版の異常終了を再現し、最終版は504/504確保失敗から復元。
Release native71/71、開発参照12件（初回環境不備7件を修正後再試験）、assert有効Debug-O1 ASan/UBSan71/71、
空PATHのinstalled DNA/AA DTLX evaluate/inferが通過。LSanはMacで無効。
最終map型修正版の全bit/counter照合・budget縮小/無効化/復元が通過。
実installed binaryの常設5手法は560/560正常、112入力/20family、reuse/import0、
partial/failed/timeout/missing/unavailable/late-output/cache-error各0、独立監査通過。
原本22ファイル不変。Linux/x86、clean OS、最大規模MLの完遂や一般的な速度優位の証明ではない。
M3/M4の失敗復元と局所M6/T-B02/B05/B07の証拠で、全milestoneの完成ではない。検証後の依頼により最小修正をlocal commit53f1ab6（単独HEAD+fixで1032/1032復元も確認）。pushなし。

[全条件・不採用理由・コマンド](dtlx_speed_validation_20261027.md) ·
[比較5行](five_method_comparison.md) ·
[証拠](validation/dtlx-speed-validation-20261027/summary.json)。
<!-- END DTLX SPEED VALIDATION 20261027 -->

# Implementation status

<!-- REAL YEAST DIAGNOSIS 20261028 -->
## History-target diagnosis and fixed-boundary audit (2026-10-28 JST)

Completed the [post hoc200-family diagnosis and improvement plan](real_yeast_diagnosis_20261027.md).
New development-only helpers stream cold TAR members into compressed SQLite,
evaluate H/G and reported S-event orthology separately, compare original train
and fixed-test scores, and independently verify pair classifications and plots.
Native C++171 source hashes and all13 original timing-pipeline hashes match the
sealed study; no default ML/model or optimizer implementation was changed.

Seven Python boundary/decoder tests and24 pilot format integrations pass.
Independent validation covers6200 pair-count groups,1400 original common-G
family-method rows,1200 independently reconstructed S-event histories,149 paired
intervals,36 scalar box groups,1400 fold aggregations and66800 BLOB hashes.
All three scientific figures were visually inspected. Reference S-event F1
increases with T/X here, while precision/recall tradeoffs and the held-out
deficit remain explicit. This does not establish true T/X event accuracy.

174/1200 DTL fits lose to a feasible DL boundary.194 fixed states (all174 losses
and20 deterministic controls),388 stdout-only evaluate calls, all exit0:
DL/DTL T=0 objective differences are exactly0; maximum original replay error
3.64e-12. Retaining the achieved DL incumbent is proposed, not implemented.
DLX and DTLX already retain the achieved non-X boundary in every fit here.

Shirokane jobs130684199 and130685055 used one CPU and verified node-local xfs
TMPDIR. The first read66800 members without extracting any files; the second
created no evaluate output files. Shared storage held two SQLite databases plus
scripts/registrations/logs,13 regular files before final delivery packaging.
Both jobs exited0. Existing71/71 native and91/91 reference results are inherited;
no new native build/full CTest was needed for these development-only changes.

<!-- REAL YEAST 20261027 -->
## Registered real-data evaluation, unchanged 0.1.24-dev (2026-10-27 JST)

Completed the [separate200-family yeast study](real_yeast_benchmark_20261027.md)
with GeneRax DL/DTL, aioi DL/DLX/DTL/DTLX and IQ-TREE ML. New development-only
Python/SGE helpers acquire/QC/freeze common inputs, execute exact-key receipts,
audit all outputs, score held-out sites, independently validate evidence and
generate six point/box figures. Native inference and the original spec bundle
are unchanged. Same published binary and171 native source hashes; existing
Linux71/71 native and91/91 reference tests are inherited, not rerun here.

Evidence:15400/15400 inference commands succeeded;347600 output files and all
keys verified. Strict held-out checks passed6991/7000; nine fixed-branch IO
rounding mismatches of at most4e-10 remain errors in the unchanged sealed check.
Primary prediction uses198 common families; synteny agreement200, final-G DCS
the100 common multi-copy families, and reported-D DCS43 common D-positive
families. All14000 train/test processes succeeded. A separate200-family
precision sensitivity is identified in the report. Initial pilot quote-format
failures, amended evaluator, canceled untimed serial merge, and IO-parallel
equivalence proofs are preserved.

Independent postorder tree/pair reconstruction passed1400 trees; direct
resampling passed343 marginal intervals, six corrected primary contrasts and
six block contrasts; scalar quartiles passed121 box groups. All15400 parsed
tree byte hashes match inventories, all1400 method-family repeated topologies
agree, and200 allocation records confirm one CPU and maximum24 concurrent
families on node-895a5. All six figures were visually reviewed. Formal event recall,
whole-event FPR and ILS detection accuracy remain unavailable from these real
data; X retains its cause-unspecified discordance meaning.

<!-- RF POWER 20261027 -->
## Independent 120-family RF confirmation, 0.1.24-dev (2026-10-27 JST)

The [registered six-method study](rf_power_benchmark_20261027.md) compares GeneRax DL/DTL and aioi DL/DLX/DTL/DTLX on120 new independent families. Both50/100-site profiles have120/120 common successful families. The profiles are paired, not240 independent families. Difficulty was chosen using only NJ trees from24 separate pilot families. Exactly one standard ML DTLX configuration; penalty0, companion off.

Fresh Linux results for all six methods:4320/4320 measured commands and1440/1440 warmups succeeded. Partial/failed/timeout/late-output/output-error/missing are all0. One warmup+3 measured repetitions; accuracy uses prespecified repetition0 and runtime the family median of3 attempts. Shirokane Grid Engine array130654448 ran at most24 families concurrently on one EPYC9654 host; each family used one allocated/pinned CPU with six methods serially. Both binaries use GCC13.2 Release.120s whole-command ceilings do not match consumed CPU or likelihood counts. Native allowance10000000 evaluations/1000 rounds/K24/SPR5/seed0.

| Method · challenging50 sites | mean nRF ↓ | T2 micro F1 ↑ | D recall ↑ | X recall ↑ | family-median wall s ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 0.14534 | 0.0000 | 0.5836 | 0.0000 | 0.2893 |
| GeneRax_DTL | 0.10762 | 0.2165 | 0.5985 | 0.0000 | 0.2982 |
| aioi_DL | 0.13800 | 0.0000 | 0.6134 | 0.0000 | 0.3617 |
| aioi_DLX | 0.11129 | 0.0000 | 0.5985 | 0.2867 | 1.2602 |
| aioi_DTL | 0.10793 | 0.2340 | 0.6468 | 0.0000 | 0.6732 |
| aioi_DTLX | 0.09492 | 0.2561 | 0.6468 | 0.2238 | 3.4025 |

Paired stratified family bootstrap10000 draws: DTLX−DTL mean nRF−0.01300,98.75% interval[−0.02242,−0.00442]; DLX−DL−0.02671,[−0.04049,−0.01447]. These are the preregistered four-contrast Bonferroni intervals. aioi DTL−GeneRax DTL0.00031,[−0.01330,0.01364]. Event recall denominators: D72,T34,T2 31,Lobs74,X58 common truth-positive families; micro counts also retain truth-zero families. Mean DCS, X recall and runtime remain distinct readouts.

Independent verification:5760 exact inventories/keys,2880 rooted/unrooted RF checks,960 native likelihood states; max absolute sequence error7.96e−13 and reconciliation error1.71e−13. All repeated scientific states agree. Linux delivery passed native71/71, reference-enabled91/91, install/version. Three initial reference tests failed at the macOS identity collector; an explicit GNU collector connection repaired the benchmark helper and the full reference suite passed. Native source171 hashes still match published0.1.24.

This new16-species/12–24-gene suite is separate from the historical112-input/20-family standing regression and prior48-family refresh. Model origins/recipients/search/stopping rules differ across tools; shared-node load remains. All statuses, source/engine/input receipts, full event metrics and linear, whisker-range boxplots are linked in the readout.
Presentation-only update: the [mean-DCS readout](rf_power_mean_dcs_20261027.md) replaces relative removal selectivity in the main point and box plots. The mean within each reported-D-positive family is averaged over the common all-six subset (64/67 families); no-D is undefined. Separate final-G species-overlap means use the same75 multi-copy families and each reported reconciliation root. All120-family D counts/precision/recall accompany support. DCS is not accuracy. All1440 outputs and3437 reported-D scores were checked, and96 family-bootstrap intervals independently reproduced. Original inference, timing and registered RF contrasts are unchanged.

<!-- END RF POWER 20261027 -->

<!-- PREVIOUS SIX REFRESH 20261027 -->
## Previous six-model event benchmark, 0.1.24-dev (2026-10-27 JST)

The current [six-model readout and boxplots](dtlx_event_stability_20261027_n48.md)
replace the prior multi-variant entrypoint. GeneRax DL/DTL reuse288 exact verified
historical measured rows; aioi DL/DLX/DTL/DTLX contribute576 fresh measured rows.
One standard ML DTLX configuration (penalty0, companion off), no variant selection.
The unchanged48-family cohort has IID24/stress24; common complete families
48/48. This explicit extension is distinct from
the inherited112-input/20-family standing panel, whose historical records remain.
One warmup+3 repeats; family-level timing medians;1 worker;60s whole-command
ceiling; native10000000 evaluations/1000rounds/SPR5/seed0. Equal ceilings do not
match consumed CPU or likelihood counts. Cached GeneRax timings are not a new
contemporaneous speed control. All statuses/denominators and independent checks
are linked in the readout. Existing inputs are reused; no new independent cohort
or product inference change is claimed.
<!-- END PREVIOUS SIX REFRESH 20261027 -->

## Reconciliation viewer and figures, 0.1.23-dev (2026-10-27 JST)

Published-source preparation is based on refreshed main
`0679e371452af5c076409202ac16a80616798a66`. Native source changes are software-version
literals only; the inference/optimizer code normalizes byte-identically to that
parent. Display schema 0.2.0 retains legacy views; scientific document 0.1.0 and
all 21 original specification-bundle files are unchanged.

The NWKIT 0.45.2 default X1 scene draws one exact G with compatible D/T/L,
fresh transfer arrivals, opposite-arm S/D forks, centered uniform turns and
square, equal-width sibling species corridors. X-replaced source records remain
in JSON/HTML details. Both README figures and the curated complex example are
regenerated one-page vector PDFs with 8 pt text. Seven source documents remain
byte-identical; the complex example retains all 48 source events (36 visible,
12 in X details), five transfer arrows and exact observed G.

Actual native conditional inference at the pure-X fixture's fixed S/G/rates
selects H=((a,b),c), one X1 block and zero explicit D/T/L markers. Independent
replay difference is zero. This is a partially marginalized representative,
not full-R MAP, marginal-H MAP or new joint ML from biological sequences.

Delivery: native CTest 75/75, reference-enabled CTest 95/95, install and installed
version contract pass. The reference retry followed installation of missing
DendroPy 5.0.8; the earlier version-literal failure and its correction are recorded.
NWKIT full release: 5,484 passed, 130 skipped, 86.21% branch coverage; static,
security, maintainability and reproducible distribution checks pass. No new
inference/performance/five-method benchmark or local Linux/x86 sanitizer result
is claimed for this drawing and version-metadata publication.

[Scope, figures, native check and exact validation receipts](reconciliation_viewer_20261027.md).

## DLX and experimental event inference, 0.1.22-dev (2026-10-27 JST)

Native DLX fixes transfer at zero while estimating D/L/X1. Explicit opt-in event
inference adds shared-parameter root mixtures, conditional D/T2/X supports,
fixed-topology marginal refitting, sampled legal histories, corrected X signatures
and optional separate D/T posterior-support constraints. Primary ML and saved-state
restoration retain their semantics. Experimental adoption guards remain unmet;
the companion stays off by default, and low-confidence D selectivity is unresolved.

Integrated onto published 0.1.21-dev base `370df6000a0785f8dc518eab8b8e63021b914abf`:
Release 75/75, reference-enabled 95/95, SIMD-OFF 75/75 and macOS Debug O1
ASan/UBSan 75/75 pass; both installs/version contracts pass. Installed DLX sampled
inference works with PATH=/nonexistent. Parent legacy scientific pairs32/32 are
exact, independent DLX checks5/5 pass; the original bundle21/21 is unchanged.
Final CMake-only whitespace normalization rebuilds to the same measured binary;
the explicit source-closure proof distinguishes it from full test reruns. Strict
Linux LSan/x86 checks were not run locally.

Fresh required five-method panel with the actual 0.1.22 binary: success560/560,
common/all-success112/112 inputs, 20 families, reuse/import0, every other status0.
One repeat; one worker; 60s whole-command ceiling; native500000 evaluations;
100rounds/K24/SPR5/seed0. Equal ceilings do not imply equal consumed time or
likelihood counts. The event companion is off. Historical independent event
studies retain frozen0.1.8-dev labels and are not current-version accuracy reruns.

[Publication checks, source closure, all-method values and limits](event_inference_publication_20261027.md).


<!-- BEGIN TRAVERSAL LOCALITY 20261026 -->
## Traversal locality 0.1.20-dev (2026-10-26 JST)

Four loop interchanges align sequence message/profile traversal with existing site/category/state storage. Against published base `2d65b50f211d09d337326bb9383f6f226c685f3b`, the best fixed branch-profile workload (GTR+G4+I, 64 leaves/512 sites, balanced) has wall/CPU ratios 0.91929/0.91932, 8.07% shorter wall time. JC local kernels can regress by 3.13%. Complete standing inference timings remain descriptive; general or maximum-scale inference speedup is not established.

Release native 66/66, reference-enabled 81/81 (including 15 development references), SIMD-OFF 66/66, Debug-O1 ASan/UBSan 66/66 pass. macOS LeakSanitizer is unavailable; Linux/x86 safety and timing are separate. Install/version contracts pass. All 21 original bundle files and the manifest match the publication predecessor byte-for-byte.

The actual 0.1.20-dev executable refreshes all five methods: 560/560 success, 112/112 common inputs, 20 existing families, reuse/import0. Status denominators: `{'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}`. All methods were fixed before outcomes. The panel has one repeat and 60s whole-command ceilings, 500000 native evaluations, 100 rounds/K24/SPR5/seed0. Family means receive equal weight. Equal wall ceilings do not match consumed CPU or evaluation counts and tool-specific stopping rules remain distinct. No cross-tool speed superiority or new accuracy cohort is claimed.

[Detailed conditions, tradeoffs and evidence](traversal_locality_20261026.md).
<!-- END TRAVERSAL LOCALITY 20261026 -->

## Candidate prefix ranking (0.1.19-dev, 2026-10-26)

Native refinement/rescue use exact bounded prefix ranking with inherited tie keys; ordered union, exploration, and the separate local-MSC stable-sort path remain unchanged. NaN candidate scores return numerical error exit 4 before indices change. The portable regression covers 5,762 ordered-prefix/union comparisons plus 180 NaN checks.

Delivered against predecessor `4d037f7f52777900b8e9d5dc4838647b144e23b8`: release/native-tests: 66/66 passed; release/reference-tests: 81/81 passed; safety/native-tests: 65/65 passed; scalar/native-tests: 66/66 passed; release/scalar installation contracts and strict Linux sanitizer checks passed. All 24 fresh paired CLI controls, including warmups, preserved scientific records, trees, and search transcripts. Historical isolated-kernel reduction was 50.6–97.8%; this is not a whole-inference speedup claim.

This version also fixes two sequence-fitting best-state retention conditions and adds a regression for a strict likelihood gain below `1e-8`; bounds, stopping/update-count tolerances, and budgets remain unchanged. Paired timing uses published 0.1.18-dev plus the same CPU-factory and retention repairs on both sides ([control record](validation/candidate-selection-20261026/control-repairs.json)). Earlier A/B/C18 failures and C19's failed analysis-import preflight are [excluded history](validation/candidate-selection-20261026/validation-history.json), not passed checks. The successful final audits use the repaired auditor recorded in the report.

Fresh standing panel: success=560, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0; 112/112 common pairs, 0 reused rows. Existing AA controls: success=10, partial=0, failed=0, timeout=0, missing=0, unavailable=0, late-output=0, output-error=0, cache-error=0; 2/2 common pairs, 0 reused rows. All ten AA slots are retained. The [report](candidate_selection_performance_20261026.md) contains actual paired ratios, full five-method tables, evidence, budgets, and limits.

<!-- BEGIN AA TRANSITION TRIAL 20261026 -->
## AA遷移行列の候補検証と0.1.18-dev公開検証（2026-10-26）

測定時のmain `989f37b2` に対するAA共通積再利用候補は**不採用**。
AA全体実行の短縮は最大約0.6%で、登録済みの5%基準を全4系列・モデル条件で満たさなかった。
160/160コマンド成功、80/80組の科学出力一致と独立尤度検査は通過した。
候補は未適用パッチと全測定記録として保存し、本番の計算処理・テストは変更しない。

最終公開0.1.18-devはmain `21363d8a0d8a49a7aef728fe1dadfbe8c12fe782` を基準とし、
製品ソースの差分は版表記だけ。通常64/64、参照込み79/79、インストール後の版契約を通過。
原仕様bundle21ファイルのSHA-256も一致。最終バイナリの5手法比較は560/560正常、
共通完走112/112入力・20family、再利用/import 0。失敗・partial・timeout・missing・その他は各0。
最終版ではRelease検証と5手法比較を再実行し、scalar/ASan/UBSanは候補だけの検証として区別する。
新たなLinux/LSanの結果は主張しない。

[候補・不採用理由・中断履歴](aa_transition_optimization_20261026.md) ·
[候補の完全な測定値](validation/aa-transition-delivery-20261026/trial.json) ·
[最終公開検証](validation/aa-transition-delivery-20261026/final-publication.json) ·
[5手法比較](five_method_comparison.md)
<!-- END AA TRANSITION TRIAL 20261026 -->

<!-- BEGIN SEQUENCE PERFORMANCE 20261026 -->
## 配列尤度の反復計算削減、0.1.17-dev（2026-10-26）

モデルの固有基底を更新tokenで再利用し、距離0の枝評価を単位行列の対角和で計算する。
微分と正距離のcancellation処理は維持。backendごとに配列6400 bytesと8-byte tokenを追加する。
公開前main989f37b2を基準とした関連6条件の完了推定は、独立2系列それぞれ
96/96、96/96正常、科学出力・探索trace・評価回数が一致。
確認系列のwall比幾何平均0.858874、約14.1%短縮。最大規模・x86・全般的な精度優位は未検証。

既存delivery entrypointのRelease native64/64、reference有効79/79、
SIMD-OFF64/64、install/version contractが通過。macOS Debug-O1 ASan/UBSan64/64も通過した。
macOS非対応のLSanは無効で、Linux ASan/UBSan/LSanはpush後の既存CI対象。
移設したinstalled nativeの空PATH下version/resources/DNA/AA推定も通過。
元bundleとmanifestは公開前mainとbyte一致。通常native buildはreference Pythonを無効にする。
実バイナリによる共通5手法は560/560正常、112/112共通入力・20family、reuse/import0。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは各0。計時は各1反復、
共通60秒wall上限で、消費CPU・評価回数を揃えた比較ではない。

[実装・対応計時](sequence_performance_20261026.md) ·
[5手法と限界](five_method_comparison.md) ·
[公開前検証receipt](validation/sequence-performance-20261026/delivery.json)。
<!-- END SEQUENCE PERFORMANCE 20261026 -->

<!-- BEGIN CSUBST PERFORMANCE 20261026 -->
## Portable AA publication,0.1.16-dev (2026-10-26)

Ported only the selected fixed20-state propagation/projection loops to published
main 44c2fed7a494, preserving its x86 kernels, leaf specialization,
caches and APIs. Release native 64/64, additional development-only
references 10/10, full Debug-O1 ASan/UBSan 64/64 and the installed
CLI/JSON/trace/history version contract pass on macOS arm64. Leak detection is off;
Linux remains a CI check. All21 original-bundle hashes match. The first standing
launch failed before inference on symlink path validation; exact input copies
repair the fixture, and only that stage is retried. Its failure log is retained.
Sixteen complete-profile comparisons (8,861,832 values) are bit-identical
to the published-base control. Two prespecified AA sizes each have five new paired
process measurements; the detailed report preserves every ratio and limitation.
The actual publication binary refreshes all560 standing all-five rows with reuse0;
statuses are {'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}. [Publication evidence](csubst_performance_20261026/publication/receipt.json)
and [report](csubst_performance_20261026.md) distinguish this epoch from the original
worktree experiment retained below. No original whole-inference speed percentage
is reassigned to this later base.

### Original frozen-workspace study (separate historical epoch)

## CSUBST layout optimization (2026-10-26 JST)

Adopted fixed20-state propagation and projection loops after three generic trials
failed their preregistered gates. Original/follow-up experiments retain288 paired
fixed-work measurements, all exact. The complete-profile comparison covers
53,170,992 values across eight DNA/AA models, two tree shapes, cache/model/release
and zero/denormal boundaries. Independent nine-pair confirmation reduces AA
edge-profile workload wall time11.54%/10.52%; DNA ratios are1.011–1.022.

Actual Release native52/52 and all10 reference tests pass: the first run was61/62;
its document reference failed solely because the snapshot omitted the preserved
bundle. An unchanged22-file validation copy in both snapshots repairs that test;
only the failed1/1 was rerun. Focused ASan/UBSan4/4 pass, leak detection off on Mac.
Native product build/runtime retain no Python dependency; reference Python is
explicitly development-only.

Complete JC controls finish216/216 commands,90 measured plus18 warmup exact pairs.
A separately registered existing AA8/256 family finishes48/48 commands,15 measured
plus3 warmup native exact pairs and12 GeneRax runs. Five paired repeats show
DL/DTL/DTLX whole-command wall reductions8.72%/7.26%/7.36%, with repeat intervals
below1; model, tree, trace and work remain exact. Independent Pade AA pruning
max error3.18e-12 and Gamma/I4.44e-16. One family is not population replication.
JC median slowdowns reach4.09%; both3%-review cells and their wide intervals are
retained. This is an explicit tradeoff, not a universal DNA speed improvement.

Actual frozen candidate SHA256792f3fca…ff9231 completes the standing five-method
panel560/560,112 inputs/20 families, reuse0 and all incomplete/failure statuses0.
Audits verify560 keys/inventories/resources,1120 independent RF,224 GeneRax and
336 native JC/schema/final-DTL contracts; max independent JC error1.18e-11.
The paired engines share a concurrent transition optimization; only our two
likelihood changes differ. All541×2 source hashes and22×2 validation assets pass.
Later concurrent working-tree changes are outside this specific timing epoch.
Linux, multiworker scaling and maximum-size families are untested here.

[Full report, conditions and all rejected cells](csubst_performance_20261026.md) ·
[Final evidence](csubst_performance_20261026/evidence/final-summary.json) ·
[Standing five methods](five_method_comparison.md).
<!-- END CSUBST PERFORMANCE 20261026 -->

## Test contract reduction (2026-10-26 JST)

Removed 15 assertion sites across seven native test files. Internal recipient and
linear-solver helpers no longer have tests that fabricate aliased outputs, corrupt
layout counts, wrong RHS dimensions or an invalid tolerance: their callers supply
the immutable context, separate output storage and correctly sized numeric inputs.
Removed exact legacy cache-hit/eviction/build-counter comparisons and the fixed
LU tile-width assertion. Numerical results, cache bounds and exercised reuse remain
checked. Also removed heap-allocated cache-budget scopes destroyed out of order
(production uses lexical scopes) and a fabricated six-state substitution model
outside the implemented DNA/AA models.

Input/CLI validation, public mutations and expired candidate views, numerical
failure recovery, independent dense/pruning comparisons and all 10,000 inside
move/rollback sequences remain covered. Nested budget scopes and exception
unwinding are retained. All existing native CTest registrations remain active.

Initial local-worktree evidence: isolated macOS Release configure/build succeeded;
native CTest
passed **52/52 before and 52/52 after** with reference tests and benchmarks disabled.
All 96 pre-task production/configuration/schema/original-bundle hashes match,
including all 21 preserved bundle files. Existing unrelated edits are preserved.
[Commands, before/after assertions and full CTest logs](validation/test-policy-reduction-20261026.log).
Push validation on remote main `6d0c03f20374d9f92b4316e7dfd90c3fac114cb8`
uses **0.1.15-dev**: the existing release delivery entrypoint passes native CTest
**64/64**, reference-enabled CTest **79/79**, installation and the installed
version contract on macOS arm64. All 21 bundle hashes match. The initial attempt
caught incomplete version metadata (63/64); all ten native version literals were
updated and the full entrypoint passed in a fresh output directory. Product
source differences are limited to those version strings. Linux sanitizer,
SIMD-OFF and inference benchmark phases were not rerun for this test/metadata
change. [Push receipt](validation/test-policy-push-20261026.json) ·
[Full CTest logs](validation/test-policy-push-20261026.log).

## Final large-AA integration,0.1.14-dev (2026-10-26)

Selected structural-class retention and guarded nativeAVX20 are separate
commits07c7527/cfebc80, integrated with mainba7e678. All183 compiled/product/test/
schema/bundle files match the measured installed GNU binary43d1990b.. .
Release63/63, references78/78, strict Debug-O1 ASan/UBSan/LSan63/63,
SIMD-OFF63/63,18large-AA ON/OFF bit phases, FMA-enabled compile and both
empty-PATH installed contracts pass. No new Mac/pre-AVX measurement is claimed.

Actual all-five refresh: standing560/560normal,112/112 complete common inputs/
20families; AA controls9normal/1timeout, common1/2(AA8only), reuse/import0.
AA16DTLX stays timeout at the unchanged60s wall ceiling; no final metrics are
extracted. Independent audit rechecks570keys/seals,1138RF,341native schema/
trace/finalDTL/fresh,336JC and5AA/Gamma-I checks. Original21607719audit-import
failure is retained;21608214 on originalm02passes after packaging5verbatim
oraclefunctions. No successful inference/build is repeated. Report-only fixes
preserve all inference functions/keys/aggregates, with11Linuxmodel and16cache
tests passing. Raw16735file/archive SHA and all570localcache inventories pass.

Old large baseline39/40 and historical experimental new40/40 remain audited;
23/24 large native pairs match. User-cancelled oldLG1000DTLX finalscience and
pair equivalence remain unknown. Historical0.1.7large timings differ in source
from this final integration. Common60s wall limits and single-repeat shared
node timings are not matched consumed CPU/evaluations or a causal speed claim.

[All-five values and limits](five_method_comparison.md) ·
[Source/check/retained-failure proof](validation/large-aa-delivery-20261026.json) ·
[User gate amendment](validation/large-aa-user-cancellation-20261026.json).


## Large-AA adoption after explicit user resource stop (2026-10-26)

OldLG1000DTLX21585200 and its unstarted audit21585201 are CANCELLED at the
user’s explicit request. Old39/40 and experimental new40/40 are normally complete
and independently audited. The unchanged v4 comparator verifies23/24 native
pairs exactly; only old34 lacks a normal result. Its final science and final
equivalence remain unknown. No partial/timeout output becomes a normal result;
all failed/resource attempts remain. The user authorized proceeding with this
explicit limitation. Two selected patches are separately committed onto main
throughba7e678;0.1.14-dev final integrated checks and actual-binary all-five
refresh complete with the retained21607719audit-import failure and successful21608214audit resume. Historical0.1.7 results
are not source-identical final-product evidence.

[Gate amendment and cancellation proof](validation/large-aa-user-cancellation-20261026.json) ·
[Full study](large_aa_full_performance_20261023.md).

## Experimental large-AA all40 normal/audited (2026-10-25)

The selected-two experimental0.1.7-dev GNU binary completes its LG1000 DTLX
resource23 retry normally at2026-10-25 13:29JST:71017.79s,1CPU,945.48MiB,
514rounds/94,253,372counted evaluations, no-improving-tested-move and no exhausted
budget. Audit21575578 passes exact key/inventory/command/original entire ELF,
independent RF/AA/Gamma-I/schema/trace/finalDTL/fresh fixed-state replay;
maximum AA/Gamma differences3.49e-10/8.88e-16, fresh difference0, finalDTL9.09e-13.
The wrapper rechecks39 prior normal result/audit seals without unmatched/failures.
New40/40 distinct analyses are normal/audited, all-five common inputs8/8.
The original39normal/1timeout plus1normal retry remain41 recorded attempts;
the original12h timeout still has null scientific results.

On the one synthetic LG scale input, GeneRax/aioi DL both have normalized
unrooted RF0; both DTL have.001003; aioi DTLX has.002006. All roots are wrong.
Shared-node single-repeat runtime/RAM observations retain their own resource
epochs and exact ELF contexts, not causal speed ratios. The generating-tree
initialization fixture is separate from Fig.5 families/accuracy means.
Baseline remains39/40 normal/audited with oldDTLX72h21585200 running;
native pairs23/24 and final comparatorv4 NOTRUN. All40baseline normal/audit,
final equivalence/source/delivery gates remain before product adoption/push.
No native source change or successful test/inference/audit repetition was made.
Checkpoint18 archives98 locally hash-verified files.
[Completion and comparison evidence](validation/large-aa-full-20261025-new-lg-dtlx-complete.json),
[all-five readout](five_method_comparison.md).

## Historical simulation wins/losses reviewed (2026-10-24)

An existing-data-only readout reaggregates3120 registered rows from the historical
100-family AA, two current20-family DNA panels, and historical complex-DNA study.
All five methods remain explicit; version/cohort/timing scopes are separate.
The99-family common AA cohort favors aioi on mean RF, but LG DTLX versus GeneRax
DTL has27better/44equal/28worse families; WAG DTL has32/52/15. The largest3WAG
families favor GeneRax DTL in all3cases, including in the historical cohort.
Known DNA candidate-profile/transfer-model diagnostics and unsuccessful boundary,
penalty and perturbation controls motivate AA-specific candidate profiling;
the current scale profile motivates reconciliation/native-prepare work.
No inference/model/default change, new timing or production adoption is made.
The aggregation reproduces80 prior mean cells within1e-12 and preserves original
failures plus separately labeled AA repairs. Native tests and1130inference slots
are not repeated. [Detailed review](simulation_comparison_review_20261024.md),
[readout and checks](validation/simulation-history-20261024.json).

## Large-AA full inference: baseline and external probes (2026-10-23/24)

At2026-10-25 04:36JST, frozen LG1000 DTLX34 has also timed out at its23h
process ceiling (82740.28s,exit-9,no final science). All original attempts and
sealed inventories remain. Resource-only recovery21585200 is running on m03,
1CPU/8GiB/72h; registration and actual-resource/original-entire-ELF/input/argv
guards pass. Dependent audit21585201 retains the unchanged numerical checks,
with only normal72h directory selection added. Prepared comparatorv4 handles
this recovery and the independent new23h retry; it has not run. Final23h audit
subsets recheck32/33 on m01 and skip both unmatched cases on a049; they never
validate incomplete34. Baseline/new remain39/40normal/audited,23/24native pairs
exact. NewDTLX21575577 continues; all40normal/audit/source/final24pair gates
remain before adoption/push. No product code or prior successful tests change.
[Failure retention and72h recovery evidence](validation/large-aa-full-20261025-baseline-dtlx-resource72.json).

At2026-10-24 20:02JST, frozen LG1000 DTL33 is normal and independently audited:
51699.24s,1CPU,889.84MiB,437rounds/78,808,489counted evaluations. Audit21578868
uses the unchanged auditor and exact original ELF environment; independent
RF/AA/Gamma/schema/trace/finalDTL/fresh checks pass. Model/scores/search/parameter
diagnostics/tree and version-normalized scientific trace/work match new33 exactly.
Old/new run on m02/a026, with different bundled CPU plugin hashes and uncontrolled
shared load, so the two wall values are descriptive. Baseline and new variants
are each39/40normal/audited;23/24native pairs are exact. Remaining LG1000 DTLX
attempts are still running; no production optimization or push is adopted.
[Baseline LG DTL completion and equivalence](validation/large-aa-full-20261024-baseline-lg-dtl.json).

The2026-10-24T07:06Z completed-input readout rechecks all40 execution/input/output
inventories and39 normal result/audit seals. All five methods share7/8 completed
inputs:3Fig.5families×2models plus a separate synthetic WAG scale input. The LG
scale input remains4normal/1timeout and is excluded uniformly. Family-weighted
Fig.5 RF favors DTLX on LG (.17736 vs GeneRax DTL.19702, paired1better/1equal/1worse)
and GeneRax DTL on WAG (.08155 vs DTLX.13010, all3families favor GeneRax).
Runtime tables use actual new-binary completions, one CPU/one repetition, and
remain descriptive shared-node timings. No inference or prior successful tests
are repeated. [Matched all-five completed readout](five_method_comparison.md),
[validation](validation/large-aa-completed-five-20261024.json).

At2026-10-24T07:17Z the frozen LG1000 DL resource23 retry is normal and
independently audited:42467.13s,1CPU,886.24MiB,366rounds/64,615,462counted
evaluations. All scientific model/scores/search/parameter diagnostics, tree,
trace and work match the external new32 exactly. This is22/24normal native
pairs confirmed, with the full24-pair gate still pending. Both runs are on m02
with equal host/system-library records. Bundled CPU plugin hashes differ;
shared load/start times are uncontrolled, so wall observations are descriptive only.
Baseline completion is38/40normal/audited, with DTL/DTLX still running.
[Baseline LG DL and exact new-source equivalence](validation/large-aa-full-20261024-baseline-lg-dl.json).

At2026-10-24T07:17Z the experimental first-two GNU source has39/40 normal,
independently audited outputs. Its1000-gene/256-site LG+G4+I DL fit completes in
30591.65s, one CPU and884.11MiB peak RSS, with normal stopping after366 rounds.
Exact engine/key/command/inventory, schema/trace, independent RF/AA/Gamma and
fresh fixed-state replay pass; maximum AA/fresh differences are3.78e-10/2.91e-11.
The LG DTL case also completes normally:35823.10s, one CPU,908.70MiB peak,
437 rounds and78,808,489 counted evaluations. Exact-engine independent auditing
passes, including AA/Gamma-I/fresh/final-DTL maxima4.37e-10/3.55e-15/2.91e-11/2.73e-12;
all38 prior result/output seals are rechecked. The new LG DTLX first attempt
reaches its43140s external watchdog (timeout/exit-9, no final science extraction).
All40 original attempts are collected:39 normal/audited and1 timeout. The two
frozen-baseline LG DTL/DTLX cases remain running. Resource-only DTLX retry21575577
and post-run independent audit21575578 are queued: same1CPU/8GiB, exact source,
binary, inputs and inference argv; only external limits/timing scope become
82740s/23h. Registration preflight passes; actual allocated resource/ELF checks
precede inference. Three final original audit batches recheck all39 sealed normal
rows, without treating the timeout as validated.
Baseline38/40 and experimental39/40 completion counts are separate; no partial
output fills the missing rows or passes either full40 gate. No production
optimization or push has been adopted.
[DL completion and audit](validation/large-aa-full-20261024-first-lg-native.json),
[DTL completion and audit](validation/large-aa-full-20261024-lg-dtl-native.json),
[resource amendment and attempts](validation/large-aa-full-20261024-resource23-retry.json).

The new full-study concurrency annotation8 was not an enforced global limit:
three arrays permit4 tasks each (potential12), and accounting across all40
primary allocations shows a peak of10, one CPU each. Original execution keys,
protocols and seals remain unchanged with an explicit timing-scope correction;
these observations must not be reused as eight-worker or causal timings.
A corrected producer declaration/future epoch is prepared but not run. The
separate paired fixed-work gates and scientific results are unaffected.
[Accounting correction](validation/large-aa-full-20261024-concurrency-erratum.json).

The registered40-analysis AA follow-up retains all5methods,3size-selected Fig.5
families and one1000-tip scale input, each under LG+G4+I/WAG. Baseline0.1.6-dev
GNU references67/67 and all5separate canaries pass. At the15:01UTC checkpoint,
37/40distinct outputs are normal and independently audited: all30Fig.5 cases,
both large GeneRax LG cases and all5large WAG cases. Three1000-tip native LG
analyses reached the21540s external watchdog. Unstarted3-day/16GiB requests
were cancelled after resource-only23h/82740s/8GiB preflight; those attempts are
now running, and source/input/
inference arguments and normal-completion criteria remain unchanged;
the full40comparison and adoption are pending. GeneRax's
quoted-Newick input failures are preserved; an explicit adapter proves full
parsed-tree equivalence and records actual/original input hashes. Linux26harness
tests and Mac70/70CMake/CTest pass; the native development generator matches
frozen GNU bytes on Mac. Native AA pruning/fresh-state maxima are3.20e-10/2.91e-11.
Under prospective sequencing amendment10, completed35-row independent baseline
evidence permits paired fixed-work timing while the remaining3full fits continue.
All100processes are normal, with exact scientific/work equality: structural-class
retention has affected-LG geometric wall ratio.93940, native AVX.82631 across4cells,
and their combination.79832, all registered speed/RSS guards passing. These are
1000/10000-gene256-site fixed operations, not complete inference speed claims.
A third external certified-candidate-frontier prototype passes490independent
checks, original3360profile hashes and8native regressions, including in the
three-candidate combination; its standalone/incremental paired geometric wall
ratios.96212/.97050 fail the.95 gate and that sequence-frontier candidate is rejected.
A separate eager-reconciliation plan candidate passes7843 functional checks each
at999/1000 genes plus8 existing regressions. Its208/208 timing processes match
exactly and geometric wall ratio.87794 passes, but one large SPR/DTLX-like cell
regresses to1.06453 and fails the1.05 guard; this candidate is rejected too.
External first-two integration passes Mac71/GNU70 Release/reference tests;
including the reconciliation candidate passes Mac73/GNU72. A CI-sized test
variant with identical production sources passes Mac73. Those reconciliation
variants are excluded. The selected first-two source passes GNU55/55 strict
ASan/UBSan/LSan and55/55 scalar-only tests plus corrected installed fixed-state
validation; a missing mandatory rate-file argument in the first harness command
is preserved. Actual SIMD-on/off GNU builds match18 large-AA profile digests.
The new1000WAGDL canary is normal970.888s with exact scientific/tree/trace/work
equality to its baseline, and39 other new-binary tasks are dispatched. Small
five-method final-binary panels independently audit1130 rows:1129success and
one explicit AA timeout. All341normal native outputs on matching default/AA
inputs exactly match0.1.6 scientific state/tree/trace/work; the ineligible native
row stays unextracted. Large normal-completion gates remain pending. A metadata-only
Python path-type failure is retained; the clean v2 build saves and verifies source
hashes before/after. No production C++ optimization or push is adopted by these
external probes. The completed new1000WAGDL diagnostic retains exact scientific/work equality;
reconciliation preparation/recurrence/aggregation occupy53.4% and native preparation
31.6% of976.955s. This identifies a remaining bottleneck without overriding the
failed eager-plan gate. [Scope, limits and evidence](large_aa_full_performance_20261023.md).
<!-- BEGIN NATIVE AA LEAF PUBLICATION 0.1.13 -->
## Native AA leaf publication,0.1.13-dev (2026-10-26)

The requested publication includes the measured AA-only native projection and its
782400-coefficient dense-reference test. The final versioned product/test source
matches the Intel-measured V3 source after only version-string normalization.
Required delivery entrypoint `benchmarks/accuracy_12_20261025/delivery.py` passes:
macOS Release63/63, reference-enabled76/76 (13 development references), installed
CLI/JSON/history/trace version contract, Debug-O1 ASan/UBSan63/63 (leaks off).
Prior actual Intel Release62/62 and GCC15 x86-64-v3 ASan/UBSan/LSan6/6 remain
explicitly historical0.1.12 evidence. Hosted CI for this publication is separate.

Actual0.1.13 five-method refresh:560/560 success, reuse/import0, common112/112,
20families, no partial/timeout/failed/missing/other rows. Independent560 inventories,
1120 RF and336 fresh native final states pass;336 version-normalized native
scientific JSON/tree/trace/work pairs match the original measured candidate.
New timing is Mac M2 Max/CPU1 science regression, not Intel performance evidence.
Historical AA2-input panel retains9success/1timeout, with its0.1.12 source/date.
Original specification payloads and manifest are unchanged. No workflow change.

[Delivery commands/evidence](validation/intel-native-leaf-push-20261026.json),
[all-five readout](five_method_comparison.md),
[Intel measurements and limits](intel_native_leaf_20261026.md).
<!-- END NATIVE AA LEAF PUBLICATION 0.1.13 -->

<!-- BEGIN NATIVE AA LEAF 20261026 -->
## Additional native AA leaf projection, included in0.1.13-dev (2026-10-26)

Published baseline `b3469e4` has all4 hosted CI jobs passing. Intel measurements
use0.1.12-dev; the0.1.13-dev product differs only in version metadata. Restrict exact one-hot right-basis
projection to20-state AA on the existing x86 path; preserve left sum order and
signed zero, with dense ambiguity/internal/DNA behavior. No new cache/worker/ISA,
public model, file format or budget changes. Before the publication version bump, ARM engine bytes remain identical.

Intel Xeon6966P-C/GCC13.2/CPU1:32 fixed conditions,384/384 success,160 measured
pairs, checksum/work differences0. Inner ratio0.9441 (AA0.8935, DNA0.9976),
whole-process ratio0.9755; worst cell inner1.0055, RSS1.0002. Complete inference
60/60 success,25 measured pairs plus5 warmup pairs, identical scientific JSON,
tree, trace and evaluation counts. AA8/16 DL wall ratios0.9790/0.9876;
DNA DL/DTL/DTLX1.0003/0.9776/0.9619. These are small registered controls,
not general speed/GeneRax-parity claims. Memory is materially unchanged.

Original textual deep-ladder warmup failure is retained:384 planned,52 success,
2 failed,330 not-run; whole60 not-run. Parser limit512 is preserved. V2 keeps
all32 cases with direct synthetic Tree construction and completes384+60 runs,
but DNA overhead motivates AA-only V3; no cases/methods removed and no ratios
from different source epochs multiplied. Shared0.1.12 compiler repair is on both
engines and receives no credit for the native-shortcut improvement.

Candidate validation: Intel Release62/62; Mac native63/63 plus reference13/13,
installed contracts; GCC15 x86-64-v3 Debug-O1 ASan/UBSan/LSan affected6/6.
782400 dense-reference coefficients match bits across model/topology/NodeId/
workspace changes. No repeat full Mac sanitizer for a compiled-out path; real
x86 checks above cover the new code. The pre-publication product/test hashes
match the measured V3 archive; the publication differs only in version strings.
Baseline numerical source matches the published commit.

Standing five-method560 success, exact-key/inventory reuse560 from fresh same-
study2026-10-26 Mac V2 timings after V3 executable/libraries prove byte-identical.
Existing AA controls:10 fresh rows,9 success/1 AA16-DTLX60s timeout, reuse0.
All570 keys/inventories,1138 RF and341 fresh final states pass independent audit.
Mac results are scientific regression only. Equal wall ceilings differ from
matched consumed work; original bundle21 hashes and baseline2037 files persist.

[Report and limits](intel_native_leaf_20261026.md),
[evidence](validation/intel-native-leaf-20261026.json),
[all-five readout](five_method_comparison.md#native-aa-leaf-20261026),
[registered workflow](../benchmarks/intel_native_leaf_20261025/README.md).
<!-- END NATIVE AA LEAF 20261026 -->

<!-- BEGIN GCC15 REPAIR 0.1.12 -->
## GCC15/FMA baseline compatibility repair, 0.1.12-dev (2026-10-26)

Published0.1.11 CI fails while compiling AVX with GCC15. The same target mismatch
is reproduced using GCC15.2 with an FMA-enabled x86-64-v3 baseline. Default
GCC15.2 without that baseline still compiles. Use target(avx) and explicitly
disable FP contraction on x86 BEAGLE/core and their numerical reference
consumers, retaining separate multiply/add without disabling an ISA feature
required by inline headers. No global AVX, model fallback or workflow change.
ARM arithmetic is unchanged. Version metadata is consistently0.1.12-dev.

Actual checks: Mac Release62/62, with references75/75, full Debug-O1 ASan/UBSan
62/62 (leaks off), installed version/history/trace contracts; GCC15.2 v3
Linux Release61/61 and affected ASan/UBSan/LSan13/13 (leaks on). Fresh standing
five-method560/560 success, all112 inputs/20families, reuse/import0; failed
initial path-relocation attempt is preserved. Equal wall ceilings are distinct
from equal consumed work. Native-leaf optimization remains separate work.
[Repair and limits](beagle_gcc15_repair_20261026.md),
[evidence](validation/beagle-gcc15-repair-20261026.json).
<!-- END GCC15 REPAIR 0.1.12 -->

<!-- BEGIN INTEL COMPACT DELIVERY 0.1.11 -->
## Intel compact/AVX integration delivery, 0.1.11-dev (2026-10-25)

Latest main `13b0270` and its0.1.10-dev fixes are preserved. Product/version
metadata is consistently0.1.11-dev. The repository delivery entrypoint passes
native Release62/62, Release with development references75/75, full Debug-O1
ASan/UBSan62/62 (macOS, leaks off), installed CLI/JSON/history/trace version
contracts, and fresh standing five-method560/560 with no reuse/import.
All112 inputs/20families and five methods are retained. The first delivery's
input-relocation failure is preserved; verified input copies fix the cause and
the same required entrypoint passes on retry. Original specification hashes
and the fixed-source manifest are intact.

Historical13% fixed-work/3–4% AA Intel savings belong to standalone0.1.8 source;
this integrated source has separate validation and does not inherit those exact
speed estimates. Supplemental AA/audit follow-up is recorded separately.
[Delivery evidence](validation/intel-beagle-push-20261025.json),
[updated all-five readout](five_method_comparison.md).
<!-- END INTEL COMPACT DELIVERY 0.1.11 -->

<!-- BEGIN INTEL COMPACT 20261025 -->
## 2026-10-25 Intel compact tips and exact AVX state/partial (0.1.8-dev)

Implemented in an isolated worktree from `0ac8c26f4b2db20b79852f0f8eee50ebf7823f6f`:
compact BEAGLE tips for fully unambiguous observations, safe singleton-root
materialization, allocation-failure/replacement ownership repair, and the
runtime-guarded20-state AVX state/partial kernel with unchanged even/odd sum
order and no FMA. Ambiguous tips retain partials. The CPU plugin now owns its
thread linkage; the verified RHEL8 prerequisite is applied to both timing engines.
`AIOI_ENABLE_COMPACT_TIPS=OFF` preserves the old tip representation. No public
model/default, candidate order or evaluation budget changes. No commit/push.

Actual Intel Xeon6966P-C/GCC13.2/CPU1 evidence: fixed24 conditions,288/288
success,120 measured pairs with exact work/numeric checks, inner time ratio
0.8698 and whole-process ratio0.9113. Every condition median improves; max
median RSS ratio1.0. The compact-only predecessor is rejected and preserved
(288 success but inner ratio1.1143). Complete inference60/60 success,25 measured
pairs plus5 warmup pairs, identical scientific JSON/tree/trace/work. AA8/16 DL
wall ratios0.9699/0.9610 and RSS ratios0.8872/0.8688; DNA DL/DTL/DTLX
0.9938/1.0022/1.0129 gives no material whole-inference improvement. These small
registered controls do not establish general AA/large-family or GeneRax parity.
Native outside remains24–32% in separate single-run AA diagnostics.

Validation: Intel Release58/58, Intel compact-OFF/SIMD-OFF Release53/53,
macOS Release plus development references72/72, auxiliary Ubuntu x86_64
ASan+UBSan+LSan13/13 with active assertions/leak detection. The Intel sanitizer
job is explicitly interrupted (SGE virtual-shadow limit, accounting exit152),
not a pass. macOS relocated empty-PATH likelihood evaluation passes. Native
builds do not require Python; Intel relocated packaging and physical pre-AVX
hardware remain unverified. Original bundle21 hashes and baseline2037 files
are preserved. The standalone measurement source matches its recorded checkpoint hashes;
the subsequent main integration has a separate delivery manifest.

Fresh actual-candidate five-method scientific regression on macOS: standing112
inputs/20families,560 success; existing AA2 controls,9 success and1 AA16-DTLX
60s timeout. Reuse/import0; all570 keys/inventories,1138 independent RF and341
fresh final-state checks pass. Equal wall limits are distinct from equal
consumed CPU/evaluation counts. macOS timings are not Intel forecasts.

[Implementation and measured limits](intel_beagle_compact_20261025.md),
[machine-readable evidence](validation/intel-beagle-compact-20261025.json),
[all-five-method readout](five_method_comparison.md#intel-compact-20261025),
[registered reproduction workflow](../benchmarks/intel_beagle_compact_20261025/README.md).
<!-- END INTEL COMPACT 20261025 -->

<!-- BEGIN CI REPAIR 20261025 -->
## 0.1.10-dev CI follow-up (2026-10-25)

The0.1.9 hosted native macOS/Ubuntu and reference jobs pass; Linux safety is
57/58, with only the GTR regression stopped by its60.07-second process timeout
under Debug-O0. Preserve that failure and its2479.39-second CTest log. Safety
now uses assert-enabled `-g -O1`; ASan/UBSan, Linux leak detection, all tests,
60-second process/45-minute job ceilings, hosted runners, events and permissions
are retained. Parsed workflow equality and an independent review pass.

All33 numerical-source files match0.1.9 after version-string normalization;
headers/tests are unchanged. Actual0.1.10 Mac native59/59, reference-inclusive72/72,
full Debug-O1 ASan/UBSan59/59 and installed empty-PATH contracts pass. The GTR
contract completes in7.30 seconds. Fresh actual-binary all-five refresh560/560,
reused0, all other statuses0,112 inputs/20 families. Independent RF1120 and
native336 pruning/fixed-state checks pass; RF/objective/work deltas are zero.
The17/18 kernel panels remain actual0.1.9 measurements, separately preserved.
Mac leak detection is off; hosted post-push results remain a separate record.

[CI follow-up evidence](accuracy_12_20261025/ci_repair_evidence.json) ·
[Actual0.1.10 five methods](accuracy_12_20261025/ci_repair_five_method_comparison.md) ·
[Preserved0.1.9 CI failure](accuracy_12_20261025/ci_0.1.9_result.json)
<!-- END CI REPAIR 20261025 -->

<!-- BEGIN COMBINED DELIVERY 20261025 -->
## Combined 0.1.9-dev delivery (2026-10-25)

Preserve fixed main `0ac8c26` and integrate the separately reviewed runtime
P02/P11/P12, RAM04/06/09/11 and reproduced HKY/GTR bounded-log repair.
The experimental adjacent-branch NNI change is excluded after fresh-family RF
regression. External bounds, models, public formats and schemas are preserved.
CLI version now derives from CMake PROJECT_VERSION after a preserved initial
58/59 metadata-contract failure; no numerical code was changed for that retry.

Actual final-source Release native59/59, mathematical-reference plus native72/72,
assert-enabled Debug-O1 full core/BEAGLE/CPU-plugin ASan+UBSan59/59, installed
version/JSON/history/trace and empty-PATH contracts pass. macOS leak detection
is off. The 17-cell runtime gate and 18-cell/216-process RAM gate pass with
exact scientific outputs; these are kernel benefits, not general whole-inference
runtime or process-peak guarantees. Original bundle21 hashes match.

Actual final-binary standing five-method refresh: 112 inputs/20 families,
560 success, reused0, all partial/failed/timeout/missing/late/unavailable0.
Independent key/inventory560, RF1120 and native336 pruning/fixed-state audits
pass. Compared with the standalone repair, all560 RF pairs and native336
objectives/evaluation counts match exactly. GTR/HKY recovery is independently
verified again. Common60-second ceilings do not match consumed time/CPU/work;
no general RF improvement is established. Baseline-archive setup failure and
superseded missing workflows remain separately documented.

[Final evidence and provenance](accuracy_12_20261025/integrated_evidence.json) ·
[Five methods](accuracy_12_20261025/integrated_five_method_comparison.md) ·
[Twelve accuracy decisions](accuracy_12_20261025/report.md) ·
[Runtime decisions](performance_12_20261025/report.md) ·
[RAM decisions](ram_20261025/report.md)
<!-- END COMBINED DELIVERY 20261025 -->

<!-- BEGIN ACCURACY TWELVE 20261025 -->
## Twelve inference-accuracy proposals (2026-10-25)

Twelve distinct subagents assessed the proposals against published main
`2814e62` (0.1.6-dev). Adopt only the reproduced HKY/GTR internal-bound repair:
`exp(log(upper))` can round outside the strict declared domain and make the next
estimator reject its own fitted state. Internal setters now retain the declared
bounds; external input validation and the probability model are unchanged.
The known GTR+G4/auto-DTLX failure changes from exit2 to verified exit0.
The new HKY producer/reconstruction regression fails before and passes after
the repair, retaining independent pruning and strict invalid-input rejection.

The local-branch NNI proposal is not adopted. Its 336-case local probe improves
266 likelihoods but worsens30; the fresh20-family/112-input paired panel worsens
aioi-DTL family RF .043478→.049247, with DL/DTLX means unchanged. More local
likelihood work is not demonstrated general tree-accuracy improvement.

Standalone-repair checks before the concurrent main integration: baseline Release55/55;
repair Release57/57; development mathematical
references plus native70/70; full-core and BEAGLE Debug ASan/UBSan57/57; installed
version/output contracts pass. macOS leak detection is off. The actual0.1.7-dev
standalone binary completes the standing112-input/20-family five-method refresh560/560,
reused0. Fresh baseline and experimental panels each retain560/560 success;
224 exact external keys/inventories are reused only within the current fresh
study. All1680 planned slots are explicit; failures/partials/timeouts/missing0.
Common60s ceilings do not match consumed time, CPU or evaluation counts.

This repair establishes no general RF accuracy or speed advantage. Native builds remain
independent of Python/Rust/nwkit; all21 original bundle manifest checks pass.
The original checkout's unrelated changes and historical runs are preserved.
[Twelve decisions, evidence and limits](accuracy_12_20261025/report.md) ·
[Protocol](accuracy_12_20261025/protocol.md) ·
[Five methods](five_method_comparison.md)
<!-- END ACCURACY TWELVE 20261025 -->

<!-- BEGIN TREE SEARCH KERNELS 20261025 -->
## 2026-10-25 樹形探索12案の選別（0.1.8-dev）

公開済みmain `3d825c9b5753b2a47c93d69879f5966c7b5d1ee8`（0.1.7-dev）を比較元に、12サブエージェント案から5案を採用した。SPRの不要BFS省略、再利用FIFO、最大6 IDのundo、元順を保つ局所target列挙、rootの固定children配列。候補順・tree/科学JSON/trace・評価回数を維持し、1000葉平衡木のSPR半径2・4096候補で時間比0.4751（52.49%短縮）、全root候補で5.16〜6.61%短縮した。実CLI3モデルの比は1.0061/1.0132/1.0050で、今回の小規模入力では全推論の高速化は示せていない。有限半径先頭候補の小幅悪化と追加O(N)領域も記録した。

clean exportのRelease CTest 69/69（native56＋reference13）、assert有効Debug-O1 ASAN/UBSAN 56/56、installed空PATHとversion契約、Apple leaks 0、原仕様21 SHA一致。macOS arm64で実行し、Linuxはローカル未実施。既存未コミット変更は公開差分から除外した。候補生成kernelの測定であり、完全な大規模推論やM4/M6全体の完了を主張しない。

実installed 0.1.8-devで既存112入力/20familyの五手法560枠を再実行し全success、partial/failed/timeout/missing/unavailable/late-output各0、再利用0。独立RF1120、JC336、fixed-state再評価336、全execution key/inventory監査が通過。共通60秒wall上限は同じ消費CPU/評価回数ではない。

[全12案・採否・反復値・制限](tree_search_kernels_20261025/report.md)、[検証記録](tree_search_kernels_20261025/evidence/provenance.json)、[五手法readout](tree_search_kernels_20261025/evidence/five-comparison.md)。
<!-- END TREE SEARCH KERNELS 20261025 -->
<!-- BEGIN RAM 20261025 -->
## RAM adoption gate (2026-10-25)

Twelve individual reviews selected four RAM changes. Native 52/52;18 cells,90 measured pairs (108 including warmups),216 successful attempts, exact scientific outputs and the registered RAM/CPU gates pass. This is a setup/kernel comparison against3d825c9, not a new full-inference or maximum-scale claim. Common merged-source verification and its actual-binary five-method comparison are pending; historical panels below remain unchanged. RQ-09/M6 remains partial.

[Report](ram_20261025/report.md) · [Evidence](ram_20261025/evidence.json)
<!-- END RAM 20261025 -->

<!-- BEGIN PERFORMANCE ROUND2 PUSH 20261023 -->
## Performance round2 delivery, 0.1.6-dev (2026-10-23)

The three selected improvements and regression test are integrated with remote
main `41d856ada6c819c54025641c26eb06ae231f63c2`. The upstream broader exception
recovery guard supersedes the local inner key-clearing catch. All unrelated
uncommitted work remains outside the published commit.

Actual merged-source checks: native Release **55/55**, Release with
reference oracles **68/68**, full Debug ASan+UBSan **55/55**,
and installed version/JSON/history/trace contracts all pass. These are macOS
checks with leak detection off; hosted Linux checks follow the push.

Fresh five-method panels use the actual 0.1.6-dev binary: standing 560
rows / 112 inputs / 20 families, statuses
`{"success": 560}`; AA 10 rows / 2 inputs / 2
families, statuses `{"success": 9, "timeout": 1}`. Reused/imported rows are zero. Every scheduled
method, missing/failure/timeout count, common-set denominator and observed
resource metric is retained in the [delivery report](performance_round2_20261023/push_report.md)
and [evidence](performance_round2_20261023/push_evidence.json).

The 60-second wall ceiling and 500,000-counted-evaluation native ceiling are
separate limits; one fresh repetition is descriptive. This integrated source
includes newer remote optimizations and is not a controlled before/after timing
comparison. Kernel savings do not establish whole-inference speedup.
<!-- END PERFORMANCE ROUND2 PUSH 20261023 -->

<!-- BEGIN PERFORMANCE ROUND2 20261023 -->
## Ten-proposal performance selection (2026-10-23)

Three of ten independently assessed proposals pass the registered gates: fixed DTLX mixture/owner storage, canonical Newick construction, and finite-difference trial-vector reuse.
The independent BEAGLE cache transaction repair clears certification keys after interrupted updates. Its new native regression fails on the original archive and recovers 432 injected interruptions with the repair.

Actual evidence: frozen baseline 57/57 native CTests; integrated Release 70/70 including development-only references; consistent full-core/BEAGLE ASan+UBSan 15/15.
The commit-only clean export initially passes 57/58. Its one historical hardcoded reference-binary path failure passes the isolated 1/1 replay against the same validated binary using a documented alias. Frozen source is unchanged; the preceding fixture fix stays outside this commit.
The native build has no Python dependency; sanitizer leak detection is off on this Mac.

The integrated comparison completes 64/64 processes with 28/28 exact measured scientific/tree/trace/work pairs. All four paired wall medians meet the 3% regression ceiling.
Confirmed kernel benefits are 24–49% for no-length canonicalization, 24–35% for affected finite-difference kernels, and two allocations saved per uncached internal mixture (tiny-DL confirmation 7.20%; larger mixture cells flat).
No whole-inference speed or process-memory saving is established; AA RSS variation is retained in the report.

The actual new binary's five-method refresh records 570 slots: standing 112 inputs/20 families, 560 success; existing AA controls, 2 inputs/2 families, 9 success and one AA-16 aioi-DTLX 60-second timeout. No old timings are reused.
All 570 keys/inventories, 1,138 independent RF checks and 341 completed native fresh-state replays pass. Equal wall ceilings do not match consumed time/CPU/evaluations.
The working-source AA/experimental extensions predate this study and remain outside the selected commit; no inference-model/default scope is added.
The original 21-file specification bundle and the 500-file baseline snapshot remain intact.

[Ten decisions and validation limits](performance_round2_20261023/report.md) · [Durable evidence](performance_round2_20261023/evidence.json) · [Five-method readout](five_method_comparison.md)
<!-- END PERFORMANCE ROUND2 20261023 -->

## Contextual shared root/edge workspace: final integration (2026-10-23)

The CLI opts into one native scaled root/edge workspace only for cached,
branch-optimized inference with at least1000 alignment taxa. Standalone evaluate,
nonbranching inference and the original three-argument C++ constructor retain
BEAGLE whole-tree evaluation. An additive opt-in constructor preserves the old
constructor symbols and public-data layout. Backend/branch-verifier labels reflect
the actual selection. Fresh uncached full BEAGLE final verification remains
mandatory with the same absolute1e-7 bound; no model/on-error fallback is added.

The actual final0.1.5-dev GNU executable9975feddf14916e7236732f0d836524ffc475750f21a8ed61b6747a206d56440
passes four1,000-species/10,000-sequence inference-prefix conditions:32/32 partial
exits6 plus8/8 canary partials, zero failed/timeout/missing. All sampled final
verified objectives, rooted topologies and evaluation counts agree. Wall
geometric ratio0.426066 (57.4% shorter), worst cell median0.650636, maximum cell
median peak-RSS ratio0.645833. These are two tree seeds and fixed-parameter,
sequence-only prefixes, not completed giant-family ML/DTL inference. The long
AA1000 cell retains its registered15000 cap; the other cells retain60000.

The size-only prototype's16/16 successful standalone evaluations exposed AA
wall ratio1.234407, so that route is superseded. Context selection restores
standalone DNA/AA ratios0.996945/0.991670 with16/16 successes and exact scientific
output. Same-work final replay completes12/12 processes, preserves all16-edit/
root/profile/derivative schedules, and gives median marginal sharing ratios
0.548780 DNA/0.600035 AA versus the primitive-combined control. Maximum numeric
differences are1.70e-8/1.63e-9, below the unchanged full-score bound. No speed is
attributed merely to fewer search evaluations.

Final Mac Release+references67/67,7/7 affected ASan/UBSan checks after the parent
arithmetic snapshot's full54/54; final GNU Release+references66/66, full strict
ASan/UBSan/LeakSanitizer53/53 and SIMD-OFF48/48 pass. Mac does not claim LSan.
The boundary/API regression has40 independent comparisons; both platforms retain
3360 small native-profile/48phase hashes. Native-only build/install, actual Mac
relocation and empty-tool-PATH DNA/AA plus10,000-tip shared inference pass.
132 runtime/header/test/reference/CMake files match the frozen tested source.
905 exported remote evidence files match their independent SHA-256 manifest.

Final Mac binaryec631eaf8c61b34ee43d76511ccfb8e5706b1d17fc38fd25dcd9d0cc57447872
freshly completes both distinct112-input/20-family standing all-five DNA panels:
1120/1120 success, no partial/failed/timeout/missing/cache-error, reuse/import0.
Every per-row RF/quartet/root metric agrees with the prior primitive candidate,
which agrees with0.1.4-dev. Each560-row independent inventory/RF/schema/sequence/
reconciliation/replay audit passes; original bundle21 hashes match. The same
two-family AA inputs are relocated byte-for-byte to Mac:64/64 complete runs,
exact scientific/tree/trace/work equality after version normalization, inference
ratio0.993711, worst inference cell1.020708 and max RSS1.011461. All64 independent
AA Pade/schema checks pass, maximum error2.00e-11. Historical GNU small timings
are separate, not pooled across architectures or dates.

The external coraxlib experiment is never linked/copied into the product.
Threshold1000 is not a calibrated crossover; intermediate-size throughput,
ARM giant-AA throughput and completed maximum-size ML/DTL remain uncertified.
No new whole-AA GeneRax speed/accuracy claim is made. See
[performance, negative prototypes and limits](native_workspace_performance_20261023.md),
[structured evidence](validation/native-workspace-20261023-results.json), and
[the final all-five comparison](five_method_comparison.md).

## Exact subtree repeat reuse: individual integration (2026-10-23)

AA alignments with at least64 global patterns reuse exact descendant-pattern
classes. Structural keys depend on tip masks and child-class generations, so
branch-length changes reuse the table; numeric partials/scales still invalidate
on their original model/branch/tree keys. Hash collisions use full-key equality.
DNA and shorter alignments retain the original arithmetic. Original first-site
representatives copy values/scales exactly; this is not approximate clustering.

The table-reuse candidate gives64/64 complete small-cohort successes with exact
scientific records/tree/trace and32/32 huge partial exits6 with no failed/timeout/
missing rows. Huge wall geometric ratio0.938955, max cell median1.032700, peak RSS
ratio1.004619. Thus one AA cell is3.27% slower while the aggregate is6.1% shorter.
Combined with branch-row kernels, ratio0.841496 (15.9% shorter), max cell median
0.962978 and peak RSS ratio1.004604; every sampled scientific output/work matches.
The first repeat-table prototype regressed DNA and remains unadopted.

The permanent216-check regression compares independent scaled pruning and finite
differences through repeated descendant patterns, branch/model changes, NNI,
rollback, release, relabeling and NodeId reuse. Allocation-failure AA inputs now
retain160 global patterns to exercise repeat-map failures. Combined candidate
Mac Release+references66/66, full ASan/UBSan53/53 (no macOS LSan), GNU Release+
references65/65, full strict ASan/UBSan/LSan52/52 and SIMD-OFF native47/47 pass.
Both platforms match3,360 native profiles/48phase hashes. Software version and
standing-five audit evidence are finalized separately before publication.

## Native branch-row kernels: individual integration (2026-10-23)

The x86 fixed4/20-state inside/outside kernels reorder independent output-state
work while retaining each input-state sum, scaling and normalization order.
ARM retains the original arithmetic because the initial ARM20-state prototype
changed floating-point bits. Generic custom-state behavior remains available.
GNU native51/51 and3,360 profile/48phase hashes match baseline exactly; the
portable ARM path also matches the frozen baseline hashes. Two complete AA
families/model pairs give64/64 successful native processes with exact records,
trees and traces. Four huge inference-prefix conditions give32/32 partial exits6,
zero failed/timeout/missing, wall geometric ratio0.887865, each cell median<=0.980232
and peak RSS ratio<=1.000092. These are two tree seeds/three AA conditions, not
four independent biological families or converged maximum-scale ML inference.
The registered AA1000 condition uses15000 evaluations, other conditions60000;
work is identical within each pair. Public integration delivery checks continue
separately on the combined0.1.5-dev candidate; no push is claimed at this stage.

## Delivery0.1.4-dev: sequence kernels and huge-data confirmation (2026-10-23)

The guarded20-state AVX kernel and exact identity-category shortcut are integrated
in separate commits f813e28/b5e3049. CPU dispatch preserves the baseline ISA and
scalar sum order; ARM and SIMD-OFF retain the generic path. Allocation-recovery
initialization and a pinned BEAGLE partition-scratch leak are fixed at the root
cause. No likelihood, model, optimizer/search work, public format or schema changes.
Software metadata advances to0.1.4-dev; specification0.3.0/schema0.1.0 stay fixed.
Final runtime source is821330a, Mac binary9bd98ddf/GNU8d6138f8.

The user's maximum-scale priority is prospectively registered:1,000species/
10,000gene sequences, DNA JC100 and independently simulated LG+G4+I256sites.
Actual-final one-warmup/three alternating-pair confirmation completes32/32
processes:16 evaluations succeed,16 inference prefixes are partial at the same
60,000evaluation cap (exit6); failed/timeout/missing0. Scientific records, tree,
trace and evaluation work match after only software_version normalization.
AA inference paired median ratio0.732090 (26.8% shorter); combined DNA/AA
inference geometric ratio0.850130 (15.0% shorter), max added RSS1.05MiB. Auxiliary
DNA fixed evaluation ratio1.065615 (~0.02s slower) is retained. This is a
sequence-only fixed-parameter prefix, not completed giant-family ML/DTL inference.
The small two-family complete-DTL panel has96/96success and ratio0.589758
(41.0% shorter), measured before the unused cold partition fix; final canaries
and numeric/source equivalence cover the active path. Projection-cache reuse
misses the large-data rescue gate and is not adopted.

Final Mac Release+benchmarks+independent references65/65, full ASan/UBSan52/52
(macOS detect_leaks=0); GNU Release+references64/64, SIMD-OFF native46/46,
and four affected strict ASan/UBSan/LeakSanitizer tests pass. Original GNU full
sanitizer50/51 exposed792,288 leaked bytes/96allocations in setPatternPartitions;
all18,864,000 kernel values still matched. The scratch-ownership fix and repeated
partition changes pass the affected checks; a fresh full GNU51/51 is not claimed.
Native profile/derivative hashes match3,360 profiles/48phases on each platform.
Independent AA audit96rows passes (max error1.82e-11). ISA audit, native-only
build/relocated installation and compiler/Python/Rust/nwkit-free runtime PATH
checks pass on Mac/GNU. Original bundle21 hashes match. No physical pre-AVX host,
Windows or fresh OS image was tested; fallback and ISA checks are explicit evidence.

Both standing112-input/20-family all-five DNA panels are freshly measured using
the actual post-fix binary:1120/1120success, no partial/failed/timeout/missing/
cache errors, reuse/import0. Each560-row independent audit passes execution keys,
inventories/commands,1120 RF checks,336 native sequence/schema/trace/final-DTL
checks and336 fixed-state replays. These single-repetition panel times are
separate from paired kernel performance. See [the comparison](five_method_comparison.md).
A fresh one-family GeneRax LG+G4+I DTL comparison remains89.709s versus23.544s
(3.81x slower aioi; tool-native work). Final diagnostic sequence evaluation36.415s
and edge preparation36.312s remain the main bottlenecks. No new100-family accuracy
or giant-family GeneRax speed claim is made.

[Protocol, results, commands, failures and limits](sequence_kernel_performance_20261023.md)
and [structured final-source evidence](validation/sequence-kernels-20261023-results.json)
distinguish local/NIG checks from subsequent GitHub CI.

## GeneRax runtime attribution, unchanged0.1.3-dev (2026-10-23)

A diagnostic of the existing HBG284212_sim AA family compares the frozen A3 engine
with GeneRax on the same inputs and CPU, one warmup plus three alternating pairs.
NIG/a026 (one CPU/2 GiB) LG+G4+I DTL wall medians are195.820s versus23.653s;
Mac LG+G4+I132.634s versus75.848s and WAG28.072s versus22.240s.
These are one-family, method-native search/stopping comparisons, not a refreshed
100-family accuracy result or equal likelihood-evaluation work.
All36 baseline/profile/diagnostic inference processes complete normally with
within-tool scientific output equivalence;216 GeneRax checkpoint/rate/result
file comparisons also pass. Original source/engine/library hashes are unchanged.
Separate nested phase counters locate95.6% of the NIG wall difference in sequence
and branch work: sequence evaluation143.652s versus13.459s and additional branch
work44.828s versus9.004s. BEAGLE partial updates alone cost135.246s.
The generic-only BEAGLE build, GeneRax AVX2/site-repeat runtime flags, five versus
four gamma/invariant categories and different candidate work are recorded; their
individual causal speedups have not been measured. No production implementation
changed or broad CTest suite was rerun. The report also retains the previously
refreshed all-five-method DNA112-input comparison and marks unrun AA methods.
See [runtime attribution](generax_runtime_attribution_20261023.md) and
[structured evidence](validation/generax-runtime-attribution-20261023.json).

## Delivery0.1.3-dev: audited invariant-category optimization (2026-10-23)

A3 alone passes the prospectively registered full-CMake comparison:96/96 normal
completions, exact scientific records/tree/trace/evaluation counts, inference wall
geometric ratio0.9654373, maximum condition median wall/RSS ratios1.0216/1.00011
(rounded), within the registered1.05/1.1 limits.
Both builds use the same compiler/flags/BEAGLE source; only likelihood.cpp differs.
Earlier mixed-construction failures, the diagnostic calibration and all four
unadopted proposals remain in the [performance report](joint_inference_performance.md).
This is a shared-host two-family AA result, not a universal speed or accuracy claim.

The final runtime source matches the audited A3 engine: Release with benchmarks
and independent references64/64, Debug ASan/UBSan51/51 (macOS detect_leaks=0),
and GNU13.3 Release native51/51. The two permanent scalar regression fixtures
are byte-identical to those compiled in that snapshot, and their final native
CTest target is rerun after integration. Broad native/profile/derivative checks
compare12,966,720 floating-point results on each of Mac/GNU with zero mismatches;
the permanent regression contains48,384 checks. AA correctness has3,752 checks,
including legacy aggregate initializers. Fault injection exercises421 real
allocation failures with zero incorrect recoveries. The AA CLI oracle passes
six joint inferences, six fixed-state replays and two history restorations on
both Mac and GNU; maximum independent Pade error1.42e-14. Native-only relocated
installation runs LG/WAG without Python/Rust/nwkit/compiler on PATH and explicitly
rejects JTT/codon. The original bundle's21 file hashes remain unchanged.
[Final-source checks](validation/edge-speed-final-checks.json) distinguish executed
local/GNU checks from the subsequent GitHub CI result.

The published and README-default112-input/20-family cohorts are distinct. Both
are refreshed with actual final enginee39a5ea1 and all five methods:1120/1120success,
no imports or timing reuse. Each panel audits560keys/inventories/commands,1120RF,
336native independent sequence/schema/trace/final-DTL checks and336fixed replays.
All per-row accuracy metrics match the separately frozen fix-only engine.
See [the comparison](five_method_comparison.md). CLI/saved metadata report0.1.3-dev;
specification0.3.0 and schema0.1.0 remain unchanged. Missing original input paths
are handled only through the verified byte-identical relocation, without new
simulations or result-based selection. Windows and maximum-scale AA inference
were not tested by this study; macOS sanitizer results do not claim Linux LSan.

## Consistent0.1.3-dev metadata and catalogue contracts (2026-10-22)

Publishing requires a software version increment. CLI/help, models/resources,
validation, inference, search traces and reconciliation documents now report
0.1.3-dev; specification0.3.0 and schema0.1.0 are unchanged. A native contract
checks seven CLI surfaces, saved traces/history/documents and LG/WAG catalogue entries.
The first integrated reference run passed60/61; its old three-model catalogue
expectation was updated to the five actually implemented models, retaining exact
name/order checks. Final versioned-binary evidence is recorded above.

## Sequence allocation-failure recovery (2026-10-22)

Fault injection found premature BEAGLE dependency-key publication: retrying the
interrupted tree after bad_alloc could reuse stale partials. The unmodified
serial baseline returned incorrect scores in168 of421 injected retries. An
unwinding guard now releases numeric workspaces on evaluate, edge preparation
and model-update errors. The same421 retries pass; the provisional transition
cache variant also passes393/393. Normal arithmetic, search and verification
are unchanged. The regression retries the interrupted tree before restoring the
old tree, which otherwise hides the stale-key defect.

## Dense subcritical certificate repair (2026-10-22)

Large positive certificate vectors can fail a cancellation-sensitive absolute
unit-RHS LU residual while still certifying the original subcritical domain.
DenseLu now proposes h and verifies the positive weighted inequality with
outward rounding; ordinary likelihood residuals and final independent scoring
checks stay unchanged. The 307-check regression includes both formerly rejected
fits, dense/structured/batched equivalence and critical/supercritical rejection.
The earlier NIG reruns both completed; final integrated validation follows below.

## Serial LG/WAG likelihood prerequisites (2026-10-22)

The previously developed AA implementation is isolated from experimental search,
recipient and threading changes for publication. Fixed empirical LG/WAG Q,
Gamma/I fitting, 20-state native/BEAGLE pruning and edge likelihood derivatives
are implemented; JTT/+F/+FO/codon likelihoods still reject explicitly. Numerical
data provenance and the BSD-2-Clause notice are installed. The added empirical-table metadata is appended after the legacy aggregate
fields, preserving existing positional C++ initializers. The model catalogue
now lists the implemented LG/WAG likelihoods. The initial focused AA regression contained
3,720 checks against independent uniformization/pruning, finite differences,
model fitting, zero branches and workspace recreation. Final integrated checks
and the required five-method refresh are recorded above.

## CI efficiency and Linux ownership fixes — 0.1.2-dev (2026-10-18)

Preserved all native/macOS, sanitizer and mathematical reference coverage while
adding bounded two-test scheduling, role/compiler-scoped ccache and explicit
job timeouts. Fixed the Linux long-double workspace assertion, missing-plugin
ownership and two BEAGLE pointer-array leaks in audited generated overlays,
missing reference DendroPy and the eta verifier's hardcoded replay binary.
Native/reference tests pass58/58; focused Linux LSan/ASan/UBSan pass4/4 with
leak detection and halt-on-error retained. The same58 checks in three alternating
trials per mode took median47.23s serial versus26.68s at concurrency2 (43.5%).
These are local test scheduling measurements; the GitHub matrix is separate.
No scientific equation, model, search setting, saved schema or original bundle
changed. [Commands, ownership regressions and measurement limits](ci-efficiency.md).

## Main integration, policy enrollment and0.1.1-dev delivery (2026-10-17 08:06 JST)

Merged f0bac81 into existing main f7a7dac, preserving README figures, dated/scaled
models and SPR public copy/move/collision behavior. Generic and concrete-undated
backend owners coexist with candidate DP/progress/history APIs. An auto-merged
NNI source/constructor mismatch was caught by tests and corrected to in-place
rollback on the one owned candidate. Dated CLI options/metadata were retained;
unimplemented combined traceback/analytic modes reject explicitly.

Native45/45, ASan/UBSan40/40 plus10 final CLI contract rechecks passed
(detect_leaks=0/no LSan claim). Reference-enabled57 passed53 initially and4 NumPy
ABI import failures passed4/4 after selecting compatible CPython3.14 packages;
all12 independent reference cases are covered.48 frozen CLI comparisons and
48 Decimal80 replay/state restorations pass. Model_id constant metadata and
software version are explicit changes; memory byte accounting is separate.
Standing560success (336fresh native/224 exact historical GeneRax reuse), scale
2timeout/3partial, both independent audits and339 integrated-schema checks pass.
No new causal speed or full-ML convergence claim. Prior RSS regression unresolved.

Applied canonical kf-agent-policy v10 and3 managed skills with the synchronizer;
enrolled aioi in the policy source manifest (f2728a7). Policy delivery/sync checks
pass. Original bundle/inputs/main assets and current ML artifacts are preserved.
No ML stop/restart, recurring automation, settings/protection change, new remote,
tag/release/PR. Main direct push is explicitly requested by the user; unrelated
untracked assets remain untouched. Linux/remote CI is separate from local checks.

[Integration evidence](main_delivery_20261017.md),
[manifest](validation/main-delivery-20261017.json),
[all five methods](five_method_comparison.md).

## READMEの4シナリオ図とモデル比較図（2026-12-05）

4パネルで種系統樹の形と枝幅が一致し、遺伝子系統が幹の左端から始まることを座標で検証した。
元データのイベント・末端の数、AからCへの転移、X1でaとcが姉妹になることも確認した。
PDF上で転移の曲線矢印の両端のx座標が一致し、Cの新しいコピーが矢印の先から続くことを確認した。
DL・DTL・DTLXの比較図では、消滅側枝（E）に必要な損失を4シナリオ図と同じ赤い×で示した。
PDFで×はDLのA・B・Cに各1個、DTLのCに1個、DTLXに0個。両図の凡例およびXパネルの樹形は画素単位で一致した。
見出しのD/T/L/X合計を元の履歴と照合した。完全検出の条件でDLは最低4回、DTLは最低2回を要し、DTLXの例はX1ブロック1回である。
両図とも独立に2回生成したPNG・PDFのSHA-256は一致した。各1ページのPDFを幅900 pxで目視確認した。
図版のみの変更のため、ネイティブ試験と五手法ベンチマークは対象外。[図版と生成手順](../assets/readme/README.md)。

## README reconciliation illustrations (2026-10-16)

Documentation only: README now displays the four event scenarios and the
fixed-input DL/DTL/DTLX comparison, with links to both original vector PDFs in
`assets/readme/` and PNG previews. The scenario sheet omits a standalone species
tree; the comparison shows the shared S and G once each. X1 remains
cause-unspecified (RQ-06); the figures add no inference or CLI support claim.
All four copied assets match their finalized source SHA-256 hashes, README
asset links resolve, and both PDFs retain one page with Helvetica 8 pt.
Native builds, CTest and five-method benchmarks were not rerun: no native,
optimizer, model or performance code changed. The original specification bundle
is untouched.

## Streaming SPR generation and compact ranked candidates (2026-10-15)

M4/M6 progress, RQ-10/12/17/18/20/21: `SprCandidates` generates the exact legacy
prune/target order lazily, restores at most six nodes in one owned tree, uses
bounded BFS/generation stamps for finite radii and stores compact SPR moves
in search. Exact signed differences of interval clades resolve all fingerprint
hits; hash equality alone never removes a topology. Duplicate-label native API
trees retain canonical-string deduplication. The unchanged materialized
`spr_neighbors()`/native search control remain reference paths. Likelihoods,
branch arithmetic, ties, root/fit/refinement/rescue policies and scientific
budget accounting are unchanged; opt-in generation counters count the actual
prefix rather than an eagerly generated unvisited suffix.

Fresh Release CTest **30/30** and ASan/UBSan + optional references **29/29**
(25 native + four Python mathematical oracles) pass. The expanded SPR unit was
also rebuilt/retested under both builds: **2,082,249 checks**, 35,237 ordered
proposals, all 105 rooted five-tip trees, 1000 randomized six-tip/layout/length
sequences, forced hash collisions, duplicate labels, ownership/copy/move and
1000-tip prefix. Forty-eight paired searches include JC/GTR+G4, none/DL/DTL/
DTLX, fixed/all roots, radii 0/2/5, six caps, branch/refinement controls, actual
flat-fit callbacks and separate MSC guides. They exercise 14 fit calls, 290 root
candidates, 71 rescue candidates and 4 MSC selection rounds with exact trees,
scores/traces/counters and MSC diagnostics. Fresh native build/install without
Python/Rust/nwkit on PATH and installed fixed-DTLX SPR infer with empty PATH pass;
its sidecar records 58 generated SPR candidates. This is macOS arm64 PATH
isolation, not a clean OS image or cross-platform acceptance.

The prespecified 12-workload × 5 paired-repeat × 2-method generator study gives
**120/120 success**, zero failed/timeout/missing rows, matching complete ordered
node/optional-length checksums and counts. Full neighborhoods improve 6.49–15.76×
(including common checksum overhead); 64-tip balanced/unrestricted process peak
RSS is 179.17→3.33 MiB; 128-tip balanced/radius5 is 145.22→2.59 MiB. Prefix ratios
compare one demanded proposal with the old eager whole-neighborhood generation,
not equal generated work. Uncontrolled host load/temperature and all workload
rows are retained; these are not full-inference or maximum-scale claims.

Standing comparison with actual `build-spr-stream/aioi`, SHA-256
`dad9131154511e9a7dcf4de0c2c5f05a49775db0278b66800dc748c18952c3b2`, is refreshed:
**560/560 success**, 112 per method, zero partial/failed/timeout/late/missing/
unavailable/cache-error. All 560 timings are fresh, 15 Oct 15:20:57–15:25:39 JST,
with no timing reuse. GeneRax DL/DTL and aioi DL/DTL/DTLX retain all 112 inputs/
20 families, 60s wall ceilings, 500000 native allowance, 100 rounds/K24/all roots/
SPR5/one worker. Shared ceilings do not mean equal consumed work/time. Independent
checks pass 560 keys/inventories/RSS/commands, 224 GeneRax contracts, 336 native
schemas/budgets/traces, 1120 RF and five family means. **All 336 native old/new
scientific records, final tree files, search traces, metrics and counts match
exactly** after 672 inventory checks. Runtime/RSS/paths/git/profile seconds are
excluded explicitly. Previous 15 Oct 14:51–14:56 timings/readout remain preserved.

See [SPR implementation/proof, all measurements and limits](spr_streaming.md),
[standing five methods](five_method_comparison.md), and
`validation/spr-stream-*` build/unit/CTest/protocol/equivalence/freeze records.
The initial missing-brace compile failure is archived separately from final
success. Original 21 manifest and 22 ZIP checks pass unchanged. Unrestricted
neighborhood size, duplicate-label canonical storage, root/solver/sequence memory
and full 1000/10000 acceptance remain limited/unverified as documented. No new
biological/model scope, default likelihood change, publication, remote creation
or push. Existing README image candidates remain untouched. Prior sections
below are historical evidence for their recorded implementations.

## Repository efficiency audit and native optimizations (2026-10-15)

M4/M6 progress (RQ-10/12/17/18/20/21): remove whole-tree copying between NNI
proposals with an owned inverse/rollback snapshot; hoist FASTA/taxon lookups,
reuse pattern/pruning buffers, avoid per-pattern four-state heap arrays and
repeated matrix exponentials. CMake retains generated BEAGLE timestamps when
bytes are unchanged. Models, candidate order, stopping/budget policy and
independent verification remain unchanged. The repository-wide source audit
also records remaining SPR, root, recipient/dense solver, dated-grid storage,
large-alignment, hashing and research/tooling costs with implementation limits.

Fresh baseline Release CTest **28/28**, changed Release **29/29** (optional
research benchmarks included); ASan/UBSan plus four reference oracles **28/28**
(24 native, four optional Python). Sequence preparation checks 25,107 and
recipient/NNI checks 481,188 include independent recomputation, layout/label/
model invalidation, exact ordered moves, duplicate labels, iterator copying and
rollback. The initial new-test failure rejected matching exact-zero log masses;
that assertion was corrected and the final complete suite passes. Initial and
final logs remain preserved. Fresh native-only build/install without Python,
Rust or nwkit on PATH and installed CPU DNA DTLX evaluation with empty PATH pass
on macOS arm64; this is not a clean OS-image or other-platform acceptance claim.
Three unchanged reconfigurations preserve all 24 monitored native/generated
artifacts with zero recompilations/relinks. Original 21 manifest/22 ZIP checks pass.

Twelve fixed-work kernels × five paired repeats × two builds are **120/120**
successful, with exact checksum/count agreement. Pattern compression improves
5.13–14.52× and NNI generation 25.54–268.69× on these workloads; edge preparation
is only 1.04–1.12×. These are measured kernels, not full-inference speedups.
Existing unrelated CPU load and uncontrolled temperature are recorded.

Standing five methods are refreshed with actual `build-efficiency/aioi` SHA
`0c4526b7f53a321f070d4efa2c08f351decd3aa0c1ec727d8a1d07991628595e`:
**560/560 success**, 112 per method, zero partial/failed/timeout/late/missing/
unavailable/cache-error. All 560 timings are fresh, 15 Oct 14:51:16–14:56:59 JST,
with no historical reuse. The same 112-input/20-family suite, 60s ceilings, 500000 native
allowance, 100 rounds/K24/all roots/SPR5 and one worker remain. Consumption differs
by method; no matched-consumed-time/evaluation claim. Independent audit passes
560 key/inventory/RSS/commands,336 native schemas/budgets/traces,224 GeneRax
contracts,1120 RF and five family means. All336 old/new native scientific
records, tree files, search traces, metrics and counted evaluations match exactly;
672 inventories across both sessions are verified. Runtime/RSS/paths are excluded explicitly.

See [repository audit, all measurements and remaining work](repository_efficiency.md),
[current five-method comparison](five_method_comparison.md), and
`validation/efficiency-*` logs/protocols/verification/artifact freezes. Previous
five-method timing provenance/readout and all raw runs are preserved. No new
cohort, implicit model fallback, full M6/max-scale acceptance, new dated benefit
or end-to-end speed guarantee is claimed. No publication/remote creation/push;
existing README image candidates remain untouched. Earlier reports below are
historical evidence for their recorded implementations.

## Dated/exposure investigation closed at checkpoint (2026-10-14)

At the user's direction, ordinary constant-undated DL/DTL/DTLX and the standing
GeneRax DL/DTL + aioi DL/DTL/DTLX comparison remain the baseline. Dated inference
and scaled species-branch exposure stay implemented experimental features;
their native code/options/tests and historical studies are retained. Defaults
are unchanged. The investigation is closed here, without closing ordinary
undated development or treating experimental inference as unimplemented syntax.

The72-family1944-run ladder established that more evaluations can improve
operational termination and some DTLX RF results. It did not establish stable
additional accuracy/cost benefit for dated or scaled over ordinary undated.
Dated missing outputs/numerical failures and costs remain material; scaled's
incremental RF/root effects vary by model, species count and input error.
The saved cross-budget DTLX regressions also require optimizer investigation.
See the [recorded conclusion and restart conditions](dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14):
targeted dated numerical/reference-grid validation, DTLX allocation/incumbent
checks and exposure rate/length-error counterexamples precede a new registered
comparison with independent families and retained failure denominators.
Experimental restart and default adoption are separate decisions.

This closeout changes documentation only: no new native implementation,
rebuild, CTest or inference run. The frozen39 native-source hashes and archived
validation remain the basis of the measured evidence below. The standing
five-method560/560-success readout remains unchanged, including14 Oct10:58 JST
historical timing provenance and exact-key/inventory reuse. The original
bundle/manifest, protocols, raw outputs and prior readouts are preserved.
[Documentation checks](validation/dated-exposure-closeout.json) verify local
links,39 unchanged native-source hashes, the measured binary/libraries,
original bundle hashes and preserved five-method numerical tables.

## Correct-input budget ladder (2026-10-14)

The registered `dated-budget-ladder-v1` reuses all72 existing independent
families (32/32/8 at8/16/32 species,4–52 copies), correct inputs only,
without outcome selection or new family draws. All nine dated/constant/scaled
× DL/DTL/DTLX settings run at6000/20000/60000 counted ceilings, each with
300s whole-command wall and200 rounds per search start, NNI/K4/all-root
eligibility, ML,1 worker, sequence-seed/root-eta-profile/support off.
All1944 commands are newly measured; no old20s/40-round timings are reused.
Independent restarts and cyclic27-condition order are recorded before runs.

All1944 measured:957 success,876 partial,108 failed,3 timeout,0 late/missing.
Normal termination by cap is32/648,344/648,581/648 (4.9%,53.1%,89.7%).
Status S/P/F/T is32/591/25/0,344/262/42/0,581/23/41/3.
Whole-command wall sums26.95/78.90/103.55min,total209.40min (3.49h),
measured14 Oct15:12:47–18:45:12 JST; CPU total3.45h. Memory maximum per cap
747.02/958.77/935.75MiB. One repeat; unrelated host load/temperature are
not controlled, and start load averages are saved. Equal ceilings do not
mean equal consumed work. Native39 sources and executable/libraries match
the frozen implementation; no native edit/rebuild/new CTest in this study.
Archived Release23/23 and ASan/UBSan/reference27/27 remain prior evidence.

Six-thousand evaluations were insufficient for operational termination,
especially at16 species (0/288 normal,90/288 at20k,264/288 at60k).
Accuracy is not monotonic:6k→60k constant/scaled DTLX RF differences are
−0.01003/−0.01107 across72 pairs (exploratory95% intervals exclude0),
but root differences are−1/72 and0. Dated DTLX RF improves−0.02867 on
44 both-output pairs, while coverage shrinks60→46→44 of72; its full-cohort
missing-RF delta range[−0.19440,+0.36115] does not determine a sign.
At20k→60k dated DTL has58 unchanged RF/root pairs, and dated DTLX improves
RF in2/44 with unchanged roots. Normal termination is not global convergence.

DTLX-s16-06 exposes a cross-budget regression:constant/scaled DTLX at60k
returns lower joint objective by4.95421/1.58158 and higher RF by.11538/.03846
than20k; all four results are partial. Fixed-final replay reproduces them
within9.09e-13. DTLX's3/4 boundary allocation and independent starts change
the search path; the lower-cap result is not carried forward. No optimizer
policy was changed midway. All108 failures are dated (103 negative/nonfinite
inside,5 final-score verification), as are three300s timeouts onDTLX-s32-01.
No lower-cap result/fine-grid fallback replaces failed or killed commands.

All1944 keys/commands/inventories/RSS and all1833 returned schemas/models/
budgets/monotone within-run traces pass. Independent DendroPy rooted/unrooted
RF and root partitions agree for all1833; scaled weights agree for648.
81 fixed-final replay samples have max4.55e-13; these are not independent
all-output ODE certification. No emitted dated case has internal hazard>=10,
but the known configured-half identical-grid limitation remains. Parameter
diagnostics count the final estimator; DTLX earlier-boundary fitting must
be read from its trace/initialization records, not inferred from final trial0.
617 old/new both-output6000 fingerprints match; eight old20s timeouts become
six partial/two failed under300s. Original input bytes and source history stay
preserved; original21 manifest/22 ZIP checks are retained/rechecked.

Standing five-method comparison is refreshed with actual `build-dated/aioi`
SHA4dbbe69b7749a2ca54cffeb39e317b84bba821ebc97e1b595901adbcbd200f6d:
560/560 success,560 exact-key/inventory reuse from14 Oct10:58 JST,
0 partial/failed/timeout/late/missing. GeneRax DL/DTL + aioi DL/DTL/DTLX
remain on all112 inputs/20 families. 560 inventory/RSS/command,336 native
schema/budget/trace,224 GeneRax contract,1120 RF and5 family-mean checks pass.
This separate standing suite does not add GeneRax to the72-family ladder.

See [budget findings](dated_budget_ladder_evaluation.md),
[overview](dated_budget_ladder_overview.md),[full tables](dated_budget_ladder_tables.md),
and `validation/dated-budget-{protocol,provenance,analysis,verification,
objective-decrease-probe,five-method-verification,readout-QA,artifact-freeze,
preserved-spec}.json`. Larger-budget input-error sensitivity, independent
new-cohort confirmation, numeric fixes/full-domain certification, global ML,
event-history accuracy and1000/10000 acceptance remain unestablished.
No publication/remote creation/push. Previous readouts remain below.

## Expanded dated/exposure validation (2026-10-14)

The four-family pilot is now supplemented by a frozen **72-independent-family**
study:32 at8 species,32 at16,8 at32; DL/DTL/DTLX/MSC generation,
392 inputs and all nine dated/constant/scaled × DL/DTL/DTLX configurations.
Core8/16 has8 families per regime/size and six paired input-error conditions.
The32-species stress panel has2 per regime and correct inputs only.
All surviving draws are retained without copy-count/accuracy filtering
(actual4–52 copies); extinct redraw histories remain archived.
The prospective metadata-selected chronology supplement uses16 existing
families,144 additional runs and **0 additional independent families**.
13/16 inputs reverse76 incomparable-node age pairs while retaining ancestral
order and ultrametricity. All methods run on every admitted input.

Primary **3528/3528 measured**: success156, partial3211, failed149, timeout12,
late/missing0. Supplement **144/144**: success6, partial133, failed5,
timeout/late/missing0. These use20s whole-command and6000-count shared ceilings,
NNI/all-root eligibility,40 rounds/K4, ML, sequence-seed/root-eta-profile/support off,1 worker.
Consumed work/time differs; returned counts1367–5999. All16-species returned
outputs are partial. Final-estimator parameter-fit trials are zero in1239/3367
primary outputs; DTLX resets that estimator after the boundary stage, so these
counts alone do not establish that all preceding stages lacked fitting;
there is no complete-ML or completed-all-roots assertion for partial rows.
The native source/binary is unchanged in this study:39 native source hashes
and measured executable/library bytes match the original freeze. Release23/23
and ASan/UBSan/reference27/27 remain archived evidence for that same implementation,
not newly run CTests. No build dependency on these development Python benchmarks.

Under these bounds, correct-input16-species dated DTLX worsens RF versus
constant by **+0.02021**, exploratory95%CI[0.00796,0.03511],29/32 matched
families,0/22/7 RF wins/ties/losses. Even best-case RF0 in the three missing
dated rows leaves this finite-cohort mean difference >=+0.01591. Correct8-species
dated DTL has20/27 correct roots (eligible32) versus constant18/32;
root gains do not imply uniform RF improvement. Scaled effects change sign
across models/sizes; no uniform improvement/default adoption is established.
Species-rate heterogeneity sigma1 causes two8-species scaled-DTLX RF losses
and root losses; young age power1.6 causes two16-species dated-DTL RF losses.
Other conditions have ties/improvements and exploratory intervals include zero.

Correct-input dated-DTLX returned RF/root outputs25/32,29/32,3/8 across8/16/32;
median whole-command wall6.189/6.666/18.958s and RSS62.51/122.20/372.05MiB,
including failed/timeout attempts. Primary peak **537.05MiB**. Constant/scaled
DTLX medians are .045–.095s and4.71–10.63MiB on this cohort. These are measured
resource costs under shared ceilings, not equal consumed work or asymptotic
scaling. The32-species accuracy denominator is small and incomplete.

All149 primary failures and12 timeouts are dated:143 inside nonfinite/negative,
6 final-score verification failures. Fixed balanced8-species D=.1/T=100/L=.2,
eta=.05 reproduces exit4 at configured steps.005/.0025/.00125 and succeeds
at.0001/.00005; returned joint difference2.27e-10. Single-axisD100/L100 succeed
on that calibration input. Actual grid ceiling is min(step,.025/internal hazard).
At hazard>=10, changing default.005 to final.0025 leaves the whole grid identical;
the half-step error check can be vacuous there. Primary emitted dated outputs
have0 cases in that same-ceiling domain, but the extreme probes expose it.
No rigorous grid error certificate/all-rate positivity is claimed. Fine-step
diagnostic successes never replace primary failures. Failure phase is not
instrumented for every primary row.

Audit passes:3528+144 exact keys/inventories/commands/RSS;3367+139 schemas,
actual model flags/caps/traces and independent DendroPy rooted/unrooted RF/root
checks. Fixed-final replay54+36 **samples** has max joint9.09e-13; this is not
an independent all-output ODE audit. Main1688 unused-input invariance pairs
and96 cross-panel controls agree exactly; scaled weights1224 independently
match supplied phylograms. Generator checks72 mapping/label sets,392
ultrametric inputs,25 contemporaneous simulated transfers;20000-draw analytic
Yule/Kingman limits have maximum absolute z1.19. Full multi-species DTL
normalization/joint DTL+MSC verification remains outside these checks.

Measurements14 Oct11:42–13:57 JST; an interrupted uncompleted command is
quarantined separately. Saved2359 exact-key/inventory measurements were reused
after restart, including saved failures, and remaining work completed. Frozen
protocol, input/source/native binaries, all outputs and historical runs are retained.
Original **21/21 manifest and22/22 ZIP bytes** rechecked unchanged.

Standing five-method regression is maintained separately at112 inputs/20 families:
**560/560 success**,0 partial/failed/timeout/late/missing,560 verified-key reuse
from14 Oct10:58 JST session, actual `build-dated/aioi` SHA
`4dbbe69b7749a2ca54cffeb39e317b84bba821ebc97e1b595901adbcbd200f6d`.
GeneRax DL/DTL and aioi DL/DTL/DTLX remain present on every input;560 inventory/
RSS/command,336 native schema/budget/trace,224 GeneRax contract and1120 RF checks
pass. Timings are historical same-condition observations, not remeasurements.
This does not add GeneRax to the new72-family cohort. Prior readouts are preserved.

See [expanded findings](dated_exposure_expanded_evaluation.md),
[all condition tables](dated_exposure_expanded_tables.md),
[chronology supplement](dated_chronology_evaluation.md),
[standing five methods](five_method_comparison.md), and
`validation/dated-expanded-{verification,chronology-verification,cross-audit,
sampler-audit,five-method-verification,artifact-freeze,preserved-spec}.json`.
The original pilot below remains historical evidence. Event-history accuracy,
time estimation, rigorous full parameter-domain certification, global ML,
1000/10000 target acceptance and general biological superiority remain unestablished.
README image candidates remain untouched. No publication, remote creation or push.

## Dated inference and experimental substitution exposure (2026-10-14)

M5 implementation now connects DNA dated DL/DTL/DTLX to fixed evaluation and
bounded rate/eta/root/NNI/SPR ML search. RQ-01/02/03/15/17/18/20 retained.
Validated full node ages, unit/source precedence, positive-duration epochs,
simultaneous/zero-length splits and finite stem survive into native ODE backends
and JSON. Rates use original time units and explicit crown/stem normalization.
No time estimation, implicit fallback or conversion from coalescent units.
Main changes: `src/reconciliation/dated.cpp`, `include/aioi/dated.hpp`,
`include/aioi/reconciliation.hpp`, `src/io/validation.cpp`, `src/search/parameters.cpp`,
`src/cli/{main,analysis}.cpp`, native/reference tests and the worktree run schema.
Typical build commands were CMake configure/build with Release or ASan/UBSan
plus references, followed by `ctest --test-dir build-dated --output-on-failure`
and the analogous `build-dated-check` run; exact restricted-tool commands are
in `validation/dated-native-environment.json`.

`DatedDtl` implements A.2 extinction, biological extinction and time-function
inside with RK4/cubic Hermite, species boundaries, uniform branch-time origin
or crown point origin, same-q ascertainment, factorial label scaling and raw
B/F X1 separation. Finite-time nonexplosive rates use their own domain, without
undated subcritical restrictions. A common `ReconciliationBackend` integrates
existing optimizer/root machinery while preserving undated numerical paths.
The final score uses a fresh half-step backend and uncached BEAGLE; comparison
failure >1e-7 exits4. The grid difference is empirical, not a rigorous error bound.

Explicit experimental `--species-units substitutions --undated-branch-model
scaled` uses non-root lengths divided by their arithmetic mean, root weight1,
zero exposure0, missing/nonpositive-mean rejection, local D/T/L propensity
renormalization, and the existing finite-process certificate. `constant` remains
the existing undated default. All weights1 exactly recover existing likelihoods.
No biological calibration or accuracy improvement is assumed.

Final Release native CTest **23/23**, ASan/UBSan plus optional references
**27/27**; the new dated/scaled native unit reports **4,635 checks**. Logs `validation/dated-{configure,build,ctest,check-configure,check-build,
check-ctest,check-reference-ctest,install}.log`. An early reference run lacked
SciPy because its PYTHONPATH was relative to CTest's build directory; the final
full run uses absolute development paths and passes. No product Python dependency.
Native checks include copy-count analytic pure-birth/birth-death/thinning,
rho0/.4/1, all labelled trees through5 copies, X1 all observed latent H through5
leaves/four eta values, unit invariance, strict-grid convergence, direct
noncontemporaneous transfer source exactly0, and simultaneous boundaries.
Independent simultaneous-clade DOP853/augmented-origin ODE and forward-X1
latent-H sums pass **96 conditions**, maximum log difference **3.13e-12**
([tracked verification](validation/dated-reference-verification.json)). This integrates unobserved
continuous histories rather than truncating their enumeration.

A dated DTLX ML infer example completes **17,454 search evaluations**, with
half-step log difference **5.68e-14**; the earlier5000 cap is preserved as partial.
Logs `validation/dated-ml-{example,complete,final}.{json,stderr}`. The final run
uses the frozen measured binary and repeats the same17,454-evaluation result. Relocated installed
DNA version/validate/evaluate/infer smoke passes with PATH=/nonexistent in/tmp;
the infer smoke correctly returns6. A fresh pinned-dependency configure/build/
**23/23 native CTest**/install also passes with a restricted PATH exposing no
Python/pip/Rust/Cargo/nwkit tools; `validation/dated-native-{configure,build,ctest,
install}.log` and `dated-native-environment.json` record the exact tool inventory. `validation/dated-relocated-runtime.json`
records actual outputs and binary hash. This is macOS arm64 smoke, not complete
T-B01..08/container/all-platform acceptance. Original bundle **21/21 manifest**
and **22/22 ZIP-byte** checks pass (`validation/dated-preserved-spec.json`).

[Model/extension contract](dated_and_exposure_models.md) records numerical and
biological limits. The common five-method suite is refreshed using the actual
`build-dated/aioi`; dated/exposure evaluation uses a separate frozen metadata
suite `dated-exposure-pilot-v1` (4 families/20 inputs/9 methods). Final standing regression comparison: **560/560 success**, 112 inputs/20 families,
five methods, one repetition, **0 reused/partial/failed/timeout/missing**. All 560
output inventories/RSS/commands, 336 native schema/budget/traces, 224 GeneRax
contracts and 1,120 independent RF checks pass; family means agree. The previous
three-repeat fresh-cohort report is preserved separately; its cohort differs,
so table-to-table RF changes are not implementation effects. See
[five-method readout](five_method_comparison.md) and
`validation/dated-five-method-{verification.json,verification.log}`.

The separate pilot has **180/180 success**, 20 inputs/4 families, nine methods,
with **0 partial/failed/timeout/missing**. All 180 minimum JSON schemas pass. Native fixed-final scores replay180/180
(max joint2.27e-13), independent rooted/unrooted RF360/360 and root checks180/180.
Actual total trials2,826–15,544 under a shared20,000 ceiling; dated samples303–1105,
stored states2121–7735, active states567–2066, max final half-step log difference
1.67e-9. Dated median command times1.04/1.86/5.73s and RSS17.0/18.9/25.9MiB for
DL/DTL/DTLX show the current time-function cost; no speed advantage is claimed.
All ordinary undated methods recover these unrooted trees; weighted exposure
has no RF gain and loses a DTLX-family root under heterogeneous species speeds.
Dated DL loses the MSC topology (mean RF.25); age perturbations show no RF change
in this small pilot. No general age-error robustness is established. See
[pilot evidence and all rows](dated_exposure_evaluation.md).
Older dated-pending statements below describe archived implementations and are
superseded by this section. No event traceback/posterior, resume, AA/codon/FreeRate, maximum target scaling,
per-trial rigorous numerical error bound or global optimum is claimed. Existing
README image candidate changes remain untouched. No publication, remote creation
or push was performed.
## Whole-inference sequence/branch/rate profiling and optimization (2026-10-16 23:46 JST)

Actual new executable is
`2310db79b83c2cd33870d69440566497d70bf09da2cf45bc48dd1b8fde12b064`, compared with actualed7472
fromcbc6d42 in separate Release/sanitizer builds. Branch-only updates inside
search_joint use a private RAII certificate, first full validation and dirty
edge-to-root postorder frontiers for native preparation/BEAGLE evaluation.
All accepted/rejected/budget rollback writes use the same private setter.
Public/mutated/interleaved trees, model/root/size changes and workspace release
invalidate the certificate. Transition exp is evaluated once per eigenvalue
per call while preserving element summation order. Independent fresh LU8
verification shares completed RHS loads across4 forward rows without changing
per-row j order, pivots, backward solve, independently recomputed residual or
tolerances. No objective/optimizer/candidate/acceptance/stopping-rule changes.
BEAGLE full scale accumulation and other whole-tree work remain.

Release41/41 (36 ordinary native+5 research benchmark tests), ASan/UBSan36/36
(detect_leaks=0/no LSan claim),48 frozen old/new CLI/816 scientific field groups,
48 new-binary Decimal80 wire replays and48 saved-state restorations passed.
The169 new checks include frozen transition bits, independent scaled pruning,
budgets1/13/2000, rollback, in-place public mutation/nonlocal invalid late tip,
model changes and post-release native/BEAGLE recreation. Saved preparation
rows48443. Existing LU scalar/legacy/residual tests retain exact old/new digest
3111526775499759017. after-v1 correctness used the byte-identical executable,
core and libraries to after-v2; v2 only expanded tests, then both full suites reran.

Actual whole-CLI measurements use5 serial alternating pairs plus1 full-process
warmup/engine/case; primary profiling/progress off, no concurrent own tests or
builds. Existing c824 full ML+finite sampler continue on the shared host.
Three fixed development cases complete the configured tested neighborhood,
including DTL rate fits and one GTR+G4 substitution fit; this is not a global ML
proof. The original1000x10000 case is20000-evaluation partial/max-evaluations
in initial branch fitting, before rate fits. It is not complete full-sized ML.
Medians (CPU, ranges and all paired ratios are in the detailed readout):

- 16species/32genes JC/DTLX: whole wall0.7489→0.7322s, median paired after/before0.9776, peak RSS9.66→10.12MiB
- 8species/16genes GTR+G4/DTLX: whole wall0.7343→0.6608s, median paired after/before0.9013, peak RSS7.83→7.94MiB
- 64species/256genes JC/DTL: whole wall0.7738→0.6619s, median paired after/before0.8565, peak RSS21.42→21.39MiB
- 1000species/10000genes JC/DTLX: whole wall24.6470→19.7520s, median paired after/before0.7953, peak RSS1617.75→1778.47MiB

All40 measured processes (30success/10partial) and8 warmups preserve all17
scientific field groups, fitted parameters, tree and trace in24 exact pairs.
All48 pass fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums.
Independent audit reconstructs commands/settings/input/engine, CPU/wait4 peak
RSS and output. Profiling separately confirms all preexisting counters exact.
DTL rate-fit additional savings are small; sequence/branch preparation and
independent final verification dominate this change. Inclusive phases overlap
and are never summed as exclusive total. New workspace is O(nodes), released
explicitly; its row counts exclude scale accumulation. Cache defaults128/64MiB
and large7168/1024MiB are unchanged and are not process RSS ceilings.
The large prefix RSS increase is reported explicitly; see the supplementary
RSS phase diagnosis and limitations in the readout rather than assuming that
row-count reduction reduces memory. No full-ML speed/convergence ETA extrapolation.
The approximately9.9% peak RSS regression remains unresolved at allocation level;
six supplementary runs locate its main growth after fresh verification during
parameter diagnostics. This change does not establish an RSS reduction.

Standing five-method comparison uses actual new binary:560/560success,
336 fresh aioi DL/DTL/DTLX +224 exact-reused GeneRax DL/DTL (2026-10-15 10:58
measurements). Scale remains2 GeneRax timeout/3 native partial, common0/1.
All metrics/scientific output/tree/trace match ed7472. Separately recorded
rate-cache peak accounting bytes also match in every native case; no differences
were discarded. Both independent inventory/RSS/command/schema/budget/RF audits
pass. Historical GeneRax timing dates/conditions are explicit, no causal method
speed ratio. Original21 bundle files,6 full inputs, old/new sources/headers/
core/libraries and current c824/historical b787 artifacts are verified unchanged.

At 2026-10-16 23:46:00 JST, unchanged c824 remains in
dtlx_eta0_boundary/candidate_root_refinement, search1/round20,
31063380 total evaluations, incumbent likelihood-513193.15297572373,
current sampled RSS1564295168bytes, native observed peak so far
1730314240bytes, snapshot age0.006335041s.
These are intermediate observations, not final score/process peak/convergence.
Full-sized ML completion/final fitted-state independent rescore remain pending.
No existing ML stop/restart/signals, no push/publication/new remote; recurring
automation remains deleted and was not resumed.

Details: [whole inference performance](joint_inference_performance.md),
[frozen evidence](validation/joint-inference-20261016.json),
[all five methods/statuses](five_method_comparison.md).

## Compact structured-solver traversals and dead scratch reuse (2026-10-16 22:57 JST)

The actual frozen executable is
`ed7472df0639af44a667147c45752fe25119bd780e90a4ebc8a3f4deb629e363`, compared with actual759dda57
from2b31e14. Setup validation/certification still uses the original checked order;
repeated solves use compact leaf IDs/postorder internal forks, once-rounded
immutable incoming multipliers and two fewer long-double scratch arrays.
Each row's arithmetic and left/right sum order remain unchanged. Norm/residual
max and finite checks cover all rows; residual sums are recomputed from returned
doubles independently of elimination incoming values. Failure restores the
original RHS before the same-equation fallback. No reciprocal approximation,
score/cache/search/acceptance/tolerance/stopping-rule change.

Final Release40/40 (35 ordinary native+5 research benchmark tests), ASan/UBSan35/35
(detect_leaks=0/no LSan claim), 48 old/new CLI cases/816 scientific field groups,
48 new-binary Decimal80 wire replays and48 saved-state restorations passed.
7226 archived-solver comparisons include665 actual residual failures, bit-exact
RHS restoration/retry, invalid shape, signed/extreme/nonfinite RHS, balanced and
ladder selected sizes1..1000 and reversed node IDs. A first deep-ladder test
incorrectly exceeded the512-level CLI parser limit; preserved v1 failure/source
is fixed by directly constructing native Tree parent/child links, without
relaxing the parser. v2 is pre-hoist; v3 contains the final exactness evidence.

Unchanged1000-species/10000-gene fixed input,8 conditions×3 serial alternating
pairs, fresh-backend warmup1+measured1:48 processes success/24 exact pairs,
68067 scalar score/eta comparisons and
68133 measured logical evaluations/engine.
Primary covers reconciliation candidate DP/actual eta profiling and input
validation; sequence/branch/rate-fitting performance is outside this scope.
Whole-process wall includes input+warmup:
two-root eta profiling 21.402→19.863s (median paired after/before0.9281);
positive eta.3 roots64 2.494→2.342s (median paired after/before0.9401);
NNI256 5.021→4.715s (median paired after/before0.9382);
SPR256 4.944→4.593s (median paired after/before0.9314);
ordinary-cache positive roots64 30.595→28.090s (median paired after/before0.9212).
See the readout for all ranges, eta0 controls, CPU and RSS. These are shared-host
fixed-work observations; no whole-ML speed/convergence ETA extrapolation.
Profiling is off for primary; no build/test/oracle overlaps primary.
The existing c824 full ML and finite sampler continue without signals/restart.

Solver retained bytes fall304712→256264 per1000-species backend (48448bytes,
15.90%); allocation-only counts remain128/2046976bytes per128 owned solves,
with identical checksum10360012523844502915. This is not another allocation
reduction or a process-RSS percentage. Constructor temporary layouts and
allocator/host variability remain; process peaks are reported separately.
Root128/inside64MiB defaults, large7168/1024MiB and rate-backend accounting cap
are maintained and are not process RSS limits. Old/new numeric-cache operations
and all preexisting counters are exact across the measured workloads.

All6 full-sized fixed-parameter CLI diagnostics are feasible exit6 partial/
max-evaluations, preserving scientific output/tree/search trace and passing
fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums. Caps are not
convergence. The final executable's standing five-method panel is560/560 success,
336 fresh aioi DL/DTL/DTLX plus224 exact-reused GeneRax DL/DTL (2026-10-15 10:58
timings); all scores/accuracy/tree/trace/counters match759dda57, with only
explicitly recorded memory-accounting bytes allowed separately. Scale remains
2 GeneRax timeout/3 native partial, common0/1. Independent inventory/RSS/command/
schema/budget/RF audits pass for both panels. Dates/conditions differ, so these
method tables do not establish a causal speed ratio.
The separately checked rate-cache peak byte field also matches in every CLI and
five-method native case; no observed field differences were discarded.

At 2026-10-16 22:56:59 JST the unchanged c824 full ML is in dtlx_eta0_boundary/spr_scan,
search1/round18/27719530 total evaluations,
incumbent likelihood-513201.70929140813, current RSS1717829632bytes,
native observed peak so far1725546496bytes, snapshot age0.006745292s.
These intermediate observations are not convergence/final score/final process
peak. Current/historical binary/core/library,6 frozen inputs, original21 bundle
files and baseline headers are reverified unchanged. No push/publication/new
remote creation. Recurring automation remains deleted at the user's request.
Full ML completion/final fitted-state independent rescoring remain pending.

Details: [solver performance](solver_traversal_performance.md),
[frozen evidence](validation/solver-traversal-20261016.json),
[all five methods/statuses](five_method_comparison.md).

## Owned numeric RHS and paired recipient aggregation (2026-10-16)

The adopted executable is
`759dda57b666f7cdc531a1bcf9e77f18bb9a6706e41698c43313959381857b56`,
measured against the frozen actual afa66 executable/core/headers/libraries from
7d2b66e. Separate builds preserve the running c824 ML and all historical work.
Leaf/join transfers its owned RHS into the structured solver and returns that
buffer as the solution. Dead postorder scratch holds an exact contiguous RHS
snapshot; failure restores it before the same-equation Neumann/LU fallback.
Original scalar passes, arithmetic order, returned-double positive-sibling
residual checks and tolerances remain unchanged. Large optimized joins process
two independent recipient lanes over shared immutable layout, preserving each
lane's scalar sum/cancellation/positive-exception order. Scratch is overwritten
between calls and fully included in backend memory accounting. Original logical
timing counters remain exact; an additive paired-call counter distinguishes
shared kernels. No cache, search, acceptance or stopping condition is relaxed.

Release40/40 (35 ordinary native +5 research benchmark tests) and ASan/UBSan35/35
passed, detect_leaks=0/no LSan claim. Frozen legacy-solver comparisons make3367
checks including306 actual residual failures with bit-exact RHS restoration;
paired-recipient tests make71151 checks against frozen scalar and independent
positive-sum oracles. 48 old/new CLI cases have816 exact scientific field groups,
excluding only the recorded byte-accounting field (12 cases, +24bytes). Separate
new-binary Decimal80 wire replay48 and saved-state restoration48 passed, maximum
error3.552713678800501e-15. These small fixtures are not a full10000-gene traceback.

Eight unchanged1000-species/10000-gene fixed workloads, three serial alternating
pairs each, fresh-backend warmup1+measured1, produce48 success/24 exact pairs,
68067 scalar score/eta comparisons and68133 measured logical evaluations per
engine. Existing numeric-cache and timing counters are exact. Positive eta.3
whole-process wall medians (input+warmup included) improve:64 roots2.734→2.505s,
NNI2565.530→4.967s, SPR2565.383→4.956s; ordinary-cache64 roots33.867→31.158s.
Median paired ratios are.9177/.8981/.9206/.9167 respectively. All three pairs
improve in these conditions. Actual two-root eta profiling23.623→22.584s has
median paired ratio.9560 but one slower pair; a stable universal multiplier is
not established. Separate profiling shows recipient aggregation34..37% shorter;
tree solve changes little and remains the largest positive-eta numerical cost.
An allocation-only diagnostic counts384→128 allocations/128 solves (input
creation included), with exact checksum and unchanged304712-byte solver scratch.
This does not measure whole-ML allocations or a threefold RSS reduction.

Large-backend scratch increases96496bytes (about94.23KiB); observed process peak
RSS medians remain broadly similar, with increases as well as decreases of a
few MiB. Root128/inside64MiB defaults, large7168/1024MiB cache configuration and
the rate-backend accounting cap are unchanged; these are not process RSS limits.
Primary measurements have profiling off and no overlapping build/test/oracle;
the existing full ML/sampler continue on the shared host. No full-ML speed/RSS
or convergence-time extrapolation follows. A slower initial fused-residual
prototype and an intermediate timing-test failure are preserved and rejected.

Six full-size old/new fixed-parameter CLI processes preserve17 field groups,
tree and search trace exactly. All are feasible exit6 partial/max-evaluations;
all6 pass `fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums`.
The actual final executable's standing five-method refresh has560/560 success,
336 fresh aioi DL/DTL/DTLX and224 exact-reused GeneRax DL/DTL (2026-10-15 10:58
timings). All accuracy/likelihood/search/tree/trace/counters match afa66; native
rate-cache peak accounting rises24bytes and is recorded separately. Scale keeps
2 GeneRax timeout/3 native partial, common0/1, all51 native field groups and byte
accounting exact. Both independent inventory/RSS/command/schema/budget/RF audits
pass. Historical GeneRax/shared-host native times are not causal speed ratios.

At2026-10-16 21:39:28 JST the unchanged c824 full ML is in
dtlx_eta0_boundary/candidate_root_refinement, search1/round14/evaluations22175924,
incumbent likelihood-513219.26471963694, current RSS1563688960bytes and sampled
native peak so far1723170816bytes, snapshot age.0306s. It remains unconverged;
these are intermediate observations, not final values or process-termination
resources. Executable/core/libraries, six inputs and original21-file bundle
hashes are verified unchanged; no existing job is stopped/restarted or replaced.
No push/publication/new remote creation. Full ML completion and independent
rescoring of its actual fitted state remain pending, as do general public/
fallback/sequence full traversals and further structured-solve optimization.

Details: [numeric workspace performance](numeric_workspace_performance.md),
[frozen evidence](validation/numeric-workspace-20261016.json),
[five methods including every status](five_method_comparison.md).


## Candidate/root DP frontier reuse (2026-10-16)

The frozen new executable is
`afa66a207a70413a2e197c854f7cb55e9386485f79250bc2cf87b2ab735bc217`.
Separate Release/ASan builds preserve the running c824 binary/core/libraries.
Native producers certify an immutable, revision-scoped edit frontier; large lazy
inside plans update changed ancestors, repeated eta trials reuse metadata, root
orientation follows only the old-root path, SPR shape interning follows the same
changed postorder, and per-call memo resets only visited owners. Public/first/
skipped/interleaved inputs keep the checked path. Numeric equations, summation
order, cache tokens/eviction/GC cadence, candidates and acceptance rules are unchanged.

Release33/33 and ASan/UBSan33/33 passed (detect_leaks=0, no LSan claim).
The new native test makes7843 checks including independent uncached batched dense
LU replay, cache off/tiny/default/large, eta0/.3/1, skipped/repeated views, late
invalid public tips, rate clones, degree-three roots and copy/move/destruction.
48 old/new CLI cases preserve scientific output except the explicitly recorded
working-memory byte field (12 cases). Independent Decimal80 replay48 and saved
state restoration48 passed, maximum error3.552713678800501e-15; this oracle uses
the new binary for trace on/off and old/new output is checked separately.

On the unchanged1000-species/10000-gene JC100 quality/rate input, eight fixed
workloads with3 serial alternating pairs, each process fresh-backend warmup1+
measured1, yielded48 success/24 exact pairs/126198 scalar score+eta comparisons.
Numeric cache counters and evaluations are exact. Whole-process wall medians
include input+warmup: all19997 roots eta0 ordinary128/64MiB33.989→11.019s,
7168/1024MiB26.874→6.566s; NNI10242.701→2.266s, SPR10242.995→2.256s.
CPU agrees with the wall improvement. Positive eta short prefixes and two-root
actual eta profiling show no clear gain (profile24.749→25.134s). RSS is broadly
unchanged; all-root medians221.41→217.17MiB/696.00→693.05MiB, with allocator
variation. Backend memo scratch accounting increases about.37..43MiB; numeric
cache byte use remains exact. These are fixed workloads on a shared host with
one full ML/sampler continuing; no complete-ML speed/RSS/ETA claim follows.

Six additional real full-sized fixed-parameter CLI processes are all feasible
exit6 partial:25000 fixed-root NNI/SPR,45000 all-root+NNI/SPR and64 positive-eta
root evaluations, one old/new pair each. All17 field groups/tree/trace are exact;
all6 confirm `fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums`.
Caps are not convergence. An independent measurement audit reconstructs commands,
input/helper/core/library hashes, wait4 RSS/CPU and phase-exclusive sums.
The optional CMake benchmark target also builds successfully.

The actual new executable passed the standing five-method refresh:560/560
success,336 fresh aioi DL/DTL/DTLX and224 exact-reused GeneRax DL/DTL (2026-10-15
10:58 timings). All metrics/scores/search/tree/trace/counters match c824; each
native rate-cache peak accounting value increases216bytes and is reported
separately. Scale remains2 GeneRax timeout/3 native partial, common0/1,51 native
field groups/tree/trace/metrics exact including that byte field. Both independent
inventory/resource/command/schema/budget/RF audits passed. Shared-host new native
timings and historical GeneRax timings are not causal speed ratios.

The existing c824 full ML continues unchanged. At17:58:24 JST its flushed progress
is eta0-boundary/candidate-root-refinement, round4/evaluations6187247,
incumbent likelihood-517369.06270321744, current/peak so far1687863296bytes;
ps30s later observes1525612544bytes. These are distinct observations, not final
RSS/likelihood or convergence. Parent/executable hash/output prefix, current
binary/core/libraries, all6 inputs and original21-file bundle are reverified.
No existing job signals/restart, push/publication or new remote creation.

Remaining: positive-eta numerical solve/aggregation, sequence/public/fallback
full traversals, tree-shape generalization, full ML convergence and independent
rescoring of its actual final fitted state. Details and reproducible helper:
[DP performance](dp_reuse_performance.md),
[validation](validation/dp-reuse-20261016.json),
[five methods and all statuses](five_method_comparison.md).

## Full ML recovery after host reboot (2026-10-16 16:31 JST)

The host rebooted at07:31:35 UTC, after the last complete native samples at
07:29:23/07:29:36 UTC. Both old b787 target and f4 reference, their time wrappers,
controllers and finite sample monitors disappeared. No result.json/run JSON,
final tree/trace/timing or wait4 resources were left. They are **interrupted,
not converged**; exit codes/final scores/process peak RSS are unknown. Last
sample CPU/RSS are retained as observations, not final resources. The local
ResetCounter report contains `btn_rst,finger_reset force_off`; this records a
reset fault, not an established software/RSS cause. Original run bytes and
binary/core/libraries are preserved and reverified.

The current target is resolved from evidence-root/current-target.json:
`full-convergence-progress-20261016/`, started16:37:23 JST, using frozen c824
SHA-256 `c824efd87a08610c64d05b37c2809f7133d3beca1b0696a04bbd7edaab39a04a`.
This is a fresh run from the same6 frozen inputs, with exactly the same science
arguments as b787:JC100/DTLX ML/eta auto/all roots/SPR5/K24/threads1/seed0,
root7168MiB/inside1024MiB,1e12 trials/100000 rounds, no external deadline.
Only the executable, output locations and30s progress JSONL differ. No old
counters/parameters/work are carried over; checkpoint/resume remains unimplemented.
The old reference is preserved without launching another duplicate.

At16:39:54 JST, new progress reports round1/evaluations580079, eta0-boundary
SPR scan, incumbent log likelihood-517393.99420463026; current RSS1138196480,
peak so far1187905536 bytes, snapshot age0.100s. This is current progress,
not convergence. Native7913 has wrapper7912/runner7908; identity checks also
validate binary hash/prefix/boot, not PID alone. A finite monitor is active.
live_status.py now distinguishes reboot interruption from finishing, reads
current-target.json and tails only complete progress records. Its prior source
is preserved. The hourly heartbeat was updated to this target and kept ACTIVE.

Original21-file bundle, all6 inputs, old inventories and binary/core/libraries,
new binary/core/libraries and unchanged science arguments are reverified.
No product change or rebuild: existing c82432/32 native,7/7 ASan/UBSan,
48+24 CLI,48 Decimal80/restoration and audited560success/scale2timeout3partial
evidence remains applicable; tests/five methods were not rerun for this recovery.
[Recovery evidence](validation/full10k-reboot-recovery-20261016.json), raw
`reboot-interruption-20261016/` and `full-convergence-recovery-design-20261016.json`.
Independent final rescoring and full convergence remain pending.

## Optional live inference progress (2026-10-16)

`infer --progress-log PATH --progress-interval 30` adds flushed JSONL with
stage/search ID, local round/evaluations, cumulative search evaluations,
committed incumbent likelihood/objective, within-scope gains and current/peak
process RSS. A separate writer owns snapshots; long numerical evaluations
continue emitting time/RSS with an explicit snapshot age. Logging is opt-in,
does not change normal outputs/trace or convergence rules, and write failure
warns once and disables the observer while inference continues. See
[field semantics and limits](inference_progress.md).

The frozen new binary SHA-256 is
`c824efd87a08610c64d05b37c2809f7133d3beca1b0696a04bbd7edaab39a04a`.
Separate Release/ASan build directories preserve the libraries of both ongoing
full ML runs. Release32/32 and ASan/UBSan7/7 passed (detect_leaks=0; no LSan
claim). Tests cover live flushing during an idle/long evaluation, snapshot
age, scoped gains/totals, nested observer restoration, completion/unwind,
injected write failure, invalid options and protected output/input paths.
Five real inference conditions compare on/off scientific fields, trees and
search traces exactly, including DTLX eta0/main, sequence seed, guide counts
and partial exit6. An additional48 frozen CLI cases plus24 logged infer cases
preserve17 scientific fields each (1224 checks); logged final scores/counters
match returned results. Independent48 Decimal80 wire replays and48 saved-state
restorations passed; maximum replay difference3.552713678800501e-15.

Raw evidence is under
`validation/full10k-ml-20261015/progress-logging-20261016/` in the viewer worktree,
including the actual binary/core/library hashes, sources, commands and initial
test failures. Initial test assumptions used an unsupported `nni+spr` spelling,
an absent report field and treated repeated periodic actions as unique events;
these tests were corrected before the final passing runs.
The original21-file bundle and fixed6 full-ML input hashes remain intact.
The actual new binary also passed the standing five-method refresh:560/560
success,336 fresh native/224 exact-reused GeneRax (2026-10-15 10:58 timings).
All5712 native scientific fields/trees/traces and560 metrics match b787.
The separate1000/10000 panel retains2 GeneRax timeout/3 native partial,
common0/1; its51 native fields/trees/traces/metrics also match. Both independent
cache/inventory/resource/command/schema/RF audits passed. Full jobs and monitors
continued during measurements, so these new timings are not causal speed ratios.
All statuses, denominators, actual suites and timing dates appear in
[the five-method readout](five_method_comparison.md).

A distinct full-input20000-trial diagnostic (not a checkpoint of the ongoing
ML) emits122 flushed records including107 periodic rows at0.25s. Its17 fields,
tree and trace match frozen b787; final evaluation count20000/round0/exit6 and
objective-527202.1629975081 agree with the returned result. Long finalization
work keeps emitting RSS with snapshot age up to18.879s. Recorded process peaks
are1743585280 bytes (old) and1910718464 (logged); this single shared-host pair
does not establish logger memory overhead or a performance/RSS improvement.
Summary evidence: [progress-logging-20261016.json](validation/progress-logging-20261016.json).

During logging validation the b787 full ML and f4 reference continued with the
same processes and frozen libraries. They were later interrupted by the host
reboot above. New progress logging cannot retrofit their old scores/counters.

## 1000-species/10000-gene full ML investigation (in progress, 2026-10-15)

2026-10-16 11:25 JST: old100million-cap f4 reference moved from eta0 boundary
to main DTLX between10:30:23 and10:31:19 sampled timestamps. Caller+58360 maps
to analysis.cpp:252 using an independently rechecked exact127848-byte code
section. Boundary/current sample hashes match the event inventory. A stage
transition does not prove boundary convergence: its75000000-trial allocation
can stop at the cap. Actual counters/reason/objective await output. The target
b7871e12 run still samples eta0-boundary caller+57380 (CPU1093:54.19,
RSS1721974784 bytes). Both remain active without stop/restart. Evidence:
[reference phase transition](validation/full10k-reference-phase-transition-20261016.json).
No product change; prior tests/five-method audits remain applicable.

2026-10-16 13:24 JST: target b787 remains at eta0 boundary, RSS1582907392
bytes. Reference f4 now samples root eta profiling/Brent/DTL evaluation.
Its last60min64 hash-verified snapshots span RSS1577730048..6930939904 bytes;
latest6223151104. Last5min6 samples stay6222970880..6223151104 bytes.
Growth coincides with root-eta work; no live cache/allocation decomposition or
leak-free claim is available. Host memory_pressure reports71% free. Retain
the existing cache settings and both active runs without stop/restart.
Evidence: [reference root-eta RSS](validation/full10k-reference-root-eta-rss-20261016.json).
This is an observation update only; no repeated test or benchmark runs.

The pre-reboot frozen b787699c run used the immutable1000-species/10000-gene JC100 input
with DTLX ML/all roots/SPR5/K24/threads1,7168MiB root+1024MiB inside, explicit
1e12 evaluation cap/100000 rounds, no external deadline. **Full convergence is
still unverified.** The advanced f4 reference retains its old100million cap;
baseline/f869 jobs were interrupted/not-converged with wait4 resources preserved.

Transactional inside-plan updates only above64MiB preserve old/new shape
lifetimes/order/accounting and roll back late invalid tips. Matched1024SPR/3
pairs:6150 exact scores/all counters, CPU median3.35→3.21s; no whole-ML speed
claim. A million-trial actual488a prefix preserves17 fields/tree/trace/all
counters exactly vs f869. Large ASan/UBSan2050 scores/counters/metadata exact to
Release, native30/30, sanitizer5/5. The final b787 inference core has27 identical
object members to488a; only CLI explicit evaluation ceiling changes to1e12 with
overflow-safe DTLX budget allocation checked natively. Final native30/30,
CLI/analysis sanitizer2/2,48 exact CLI cases. Actual b787 standing560success and
scale2timeout/3partial independently audited, all5712+51 native fields/trees/
traces/metrics exact. Alternative total8GiB cache allocation gained little while
increasing RSS, so root7GiB/inside1GiB is retained. Full evidence and historical
attempts/limits: docs/full10k_ml_20261015.md. Earlier stage evidence follows.

At21:11 JST,268 latest/422 reference statistical snapshots remain in eta0
initialization. A separately compiled debug object has identical64572-byte
search text; sampled callers identify NNI/SPR scoring and candidate-specific
all-root refinement. This verifies sampled work locations, not progress
fractions, full-runtime CPU shares or convergence; running code is unchanged.
At22:44 JST the latest native remains active (CPU340:39.61/current RSS1617313792
bytes), still in eta0 initialization. Hourly continuation on this same thread
will inspect completion/errors and finish independent rescoring/documentation;
native jobs and finite sample monitors remain active. This is pending work,
not convergence evidence. The continuation is stopped after verified completion.

2026-10-16 09:34 JST non-stopping progress review:1061 hash-verified snapshots
show at least42 distinct scan-to-candidate-root-refinement round entries and41
completed refinement phases. Validated10000 unique tips/19996 enumerated NNIs/
19997 root edges/K24 imply a conservative21356755 logical-evaluation lower bound,
excluding all SPR/branch/rate trials. These are code-derived observation lower
bounds, not live SearchResult counters. Median observed cycle cost1397.90CPU s;
last6h sampled stack occupancy58.85% NNI/SPR and35.87% candidate-root refinement.
The process remains in full eta0-boundary ML, after the5-round fixed-rate warmup;
main DTLX eta profiling is pending. Exact current objective/gain and counters
are unavailable because trace is buffered until exit; a non-suspending,
non-attaching, non-writing Mach read probe failed with KERN_FAILURE. No target was paused.
RSS medians4–8/8–12/12–16h are1.4538/1.4560/1.4547GiB; sampled peak1.6183GiB,
latest1.44GiB. No monotone RSS growth observed; not a leak-free proof.
Unknown remaining rounds/gains prevent a convergence ETA. Conditional further
10/50 eta0 rounds cost about3.9/19.4CPU h at the observed median, before the
main DTLX stage; these are scenarios, not remaining-time predictions. Details
and reproducible diagnostics: docs/full10k_ml_20261015.md and raw
progress-observation-20261016/. Product code/binary/settings remain unchanged.

A fresh JC100-site input/seed2026101505 is frozen before measurement. Earlier archived
old/new binaries ran full configured DTLX ML (all roots/SPR5/K24/rates/eta/
branches,100million existing CLI cap,100000 rounds). **Convergence is not yet
verified.** Caps/timeouts are incomplete. Root metadata/graph allocation and
independent-verifier lifetime changes pass native30/30 and48 exact CLI cases.
RSS controls separate live heap from allocator retention. The1964aedc native
increment passes30/30 Release,7/7 ASan/UBSan before the slab change and3/3 affected
checks after it,48 exact CLI/Decimal cases and1500 Fraction histories. Three
capped-ML scales/5 pairs return30 partial measurements+6 warmups, all15 measured
and3 warmup pairs exact across17 fields/tree/trace.1000/10000 paired wall ratio
.973603, peak RSS median1264484352→1201864704 bytes; eta0 root-prefix ratio.753867.
Fixed-positive eta.3 also passes independent full dense verification with exact
old/new17 fields. First-positive-root timing shows no stable speed gain.
The112-input standing five-method refresh has560 successes (336 fresh native,
224 exact-verified same-day GeneRax reuse), all prior metrics/native fields/tree/
trace unchanged. Separate1000/10000 all-five stress has2 timeout/3 partial,
common0/1; quoted-input2 failed/3 partial is preserved, with lossless unquoting
recorded separately. Neither panel establishes large ML convergence. The explicit `infer --root-cache-mib` option is now tested; default128MiB is
unchanged. Actual7aaec641 binary passes Release30/30, ASan/UBSan8/8 and48 exact
CLI/Decimal80 cases. Three alternating128/8192MiB pairs give144 bit-exact scores,
root-phase paired wall ratio.128699, RSS median535166976→621690880 bytes; this is
a memory tradeoff for a fixed root phase, not whole-ML convergence/speed. Latest
five-method refresh has560 success/336 fresh native/224 exact GeneRax reuse,
with all metrics/5712 native fields/tree/trace unchanged and independent audit.
The user-approved8192MiB full run is in progress; no convergence claim is made.
Latest209a4c0a adds explicit inside/raw budgets (default64MiB unchanged) and
amortizes weak-metadata scans only above64MiB. Native30/30, ASan/UBSan6/6 plus
2/2 affected checks and2050 actual1000/10000 SPR scores pass; all2050 scores and
counters match Release. Default48 CLI records retain all17 scientific fields.
Three paired fixed-SPR runs give capacity64→1024MiB wall ratio.026261 (RSS
median537837568→645496832 bytes), while GC alone at the same1024MiB gives.955056
with6150 exact scores/all counters. These are phase measurements, not full-ML
speed/convergence claims. Latest five-method560 success and large2timeout/3partial
are independently audited; prior metrics/5712 native fields/tree/trace are exact.
At1000000 search evaluations, old4ffc/root8GiB7aa/current209a agree on likelihood,
model/search/tree/trace/diagnostics after19997 roots/243115 topology candidates;
all are partial, eta0, no completed positive-eta root profiling. The current split
case peaks at2469462016 RSS bytes, an explicit capacity tradeoff. Full1000/10000
ML continues with root7168+inside1024MiB, target8GiB cache accounting, separate
from RSS. Full convergence is still unverified.
Currentf4a1dc80 also replaces public postorder type erasure with direct recursion,
retaining child order/bounds checks/vector growth. Eighteen traversal/capacity
cases through10000 tips and invalid-index exceptions are exact vs209a. Native30/30,
ASan/UBSan6/6,48 CLI cases and6150 fixed-SPR scores/all numeric counters pass.
Paired wall ratio.987874 is small/noisy; no strong overall gain claimed.
Its1M prefix retains all17 scientific fields/tree/trace/global profile counters,
but is still partial; observed RSS2633498624 bytes is not a matched-RSS comparison.
Both standing560success and stress2timeout/3partial are refreshed with actualf4a1;
metrics/5712 standing and51 stress native fields/tree/trace match209a, independently
verified. At that stage baseline/f4a1/f869 ran; baseline/f869 were later retired at final
consolidation.209a was subsequently
interrupted as incomplete with resources preserved. The superseded
slab-only job is archived as interrupted/nonconverged with CPU/RSS. Periodic
owned-PID stack sampling covers the remaining current run; recorded SIGSTOP
intervals exclude causal interpretation of its full wall phase profile.
See [current evidence and explicit outstanding work](full10k_ml_20261015.md).

The f869f2e2 increment shares eta-independent cherry F tokens only with inside
budgets>64MiB. Actual public root-eta profiling,2 initial roots/3 paired repeats
plus1 warmup/engine, preserves selected eta/score/objective/evaluation count
exactly in all8 paired root profiles. Matched7168MiB root/1024MiB inside wall
ratio median.771831; peak RSS median2286141440→1988902912 bytes. This is a fixed
initial-state phase result, not full ML speed/convergence. The16-root diagnostic
remains4 complete/12 unfinished at180s; its concurrent timing is not causal.
Final source: Release30/30, ASan/UBSan5/5 (no LSan),48×17 exact CLI fields and
small dense/ordinary-cache actual-eta tests. Actual f869 standing560success and
scale2timeout/3partial, independently audited; all5712+51 native fields/trees/
traces and all metrics match f4a1. Full convergence remains unverified. Details,
parser-failure preservation and raw paths: docs/full10k_ml_20261015.md.

A normalized single-term prototype (299a9a6d) was rejected: matched actual-root
CPU13.97→14.05s and SPR CPU3.38→3.35s did not show stable meaningful gain.
Its30 native/5 sanitizer/48 CLI/6150 exact SPR scores/counters, actual-root and
560+5 five-method exact audits are preserved in separate single-* evidence and
explicit suites. Source is restored to c71468b; Release reproduces f869 SHA
exactly; adopted-source ASan/UBSan inside_reuse also passes1/1 (109.46s, no LSan).
Adopted f869 full ML started15:28:34 JST with7168+1024MiB caches and
same immutable input/options; baseline/f4a1 continue. Intermediate209a stopped
with SIGTERM/exit-15, wall7877.955s and wait4 resources preserved, not converged.
Full convergence remains unverified; no checkpoint/resume or publication.

## Large-input independent verifier performance increment (2026-10-15)

Fresh1000-species/1000-gene fixed32 DTLX profiling attributes11.226/12.042s
(93.2%) to independent final verification: dense residual/factorization/forward/
backward dominate. Dense LU now keeps each row's fixed multiplier, local RHS
accumulators and four independent residual rows. Per-element coefficient order,
pivots, tolerance, per-RHS certificates, independent numeric state, solver8 policy,
model/search/trials and heap accounting remain unchanged. No fast-math/runtime
dependency or reduced verification is introduced.

Prespecified6 synthetic scale inputs × all3 native models:108 measured processes
and36 warmups, all exit6 partial; success/failure/timeout/missing0. All54 measured
and18 warmup pairs exactly match17 scientific fields/tree/trace.1000/1000 wall
medians DL5.332→3.107s, DTL5.463→3.217s, DTLX11.300→7.243s; paired ratios
.586990/.588458/.640911 (41.30/41.15/35.91% shorter),3 serial alternating pairs.
Supplementary DTLX ML at60000 total trials:2 synthetic inputs,12 measured/4 warmup
processes, all exit6. All6 measured/2 warmup pairs exactly match.1000/1000 wall
8.613→6.021s (paired28.02% shorter), CPU8.43→6.00s.256/256 difference≈1.2% is
small; no stable benefit is claimed. ML peak RSS medians rise5.6%/19.0%; ranges
overlap and cause remains unresolved. No memory-reduction claim. Both ML cases
exhaust the cap during early work with0 accepted topology/root moves; full large
ML convergence and1000species/10000genes remain unverified.

Final native30/30, affected ASan/UBSan7/7, LU107012 checks with exactly matching
old/new solution bit digest and frozen scalar factorization; Fraction1500/1500;
CLI/Decimal80/fixed-state48/48. Empty-environment native ML runs feasible exit6
under80 trials; original21 hashes unchanged. Full sanitizer/LSan is not claimed.
Independent scaling audit validates all160 command/input/schema/budget/hash/RSS
records and all60 measured plus20 warmup pairs; all20 condition summaries pass.

Standing five-method refresh:560/560 fresh success,0 reused,112 inputs/20 families;
all other statuses0. All560 tree bytes/accuracy metrics and336 native scientific/
state/trace records exactly match the prior inference-speed run. Independent audit
passes. Shared60s ceilings/native500000 trials are not equal-consumed-time or
equal-evaluation-count across tools. Own build/test/profile/audit does not overlap
primary timing; existing work/jobs remain preserved. No push/publication.

Source7a9a539, binary4ffc29f4c56168d7fd13d56a497751bb1770aa71e5a6cdfee109cd13f29aed4e.
See [large-input evidence, RSS caveat and reproduction](large_inference_speed_20261015.md)
and [current five-method report](five_method_comparison.md).

## Whole-inference edge-profile performance increment (2026-10-15)

Current12 profiled inference cases attribute45–79% of time to branch fitting,
20–37% to edge preparation (nested). The sequence path now reads immutable
root-side messages directly during assembly, caches exact libm category logs,
and reuses owned edge-profile vector capacities across edges/sweeps. The old
returning API retains independent snapshots; a new prepare_edge_likelihood
method fills owned storage. Full-path overwrite clears mixture caches. Arithmetic,
candidate/tie order, Newton/Brent, BEAGLE acceptance, logical trials, model,
convergence and final verification are unchanged. A global postorder reserve
prototype was removed to preserve even the prior cache-capacity diagnostics.

Final native **30/30**, model **86,493 checks** including10k move/rollback/profile
comparisons, affected ASan/UBSan **6/6**, exact Fraction **1500/1500** and **48**
CLI/Decimal80/fixed-state cases pass. Final independent native infer succeeds with
empty environment/PATH=/nonexistent as feasible budget-exhausted exit6 under80
search trials; full convergence is not claimed. Original21 and62 frozen-source
hashes match. LeakSanitizer and a complete final sanitizer suite are not claimed.

Complete paired inference:20 families, metadata-first500-site input each, all
three native models,5 serial alternating pairs plus one warmup per engine/case.
**600 measured success/120 warmup success**, no partial/failure/timeout/missing.
All **300 pairs** agree exactly in17 scientific fields/tree/trace bytes, including
scores/search/solver/capacity diagnostics. Family geometric wall ratio **.927329**
(7.27% shorter), exploratory95% family interval **.922228–.932336** (6.77–7.78%
shorter); paired CPU median ratio.928286. Peak RSS median ratio1.003 has no
consistent improvement. Existing host jobs are preserved; own build/test/profile
does not overlap primary timings. The independent auditor checks all720 schema/
commands/budgets/hash/RSS,112 original input inventories and family bootstrap.

Fresh five-method regression **560/560 success,0 reused**; all statuses/112-input/
20-family denominators retained. Independent audit passes. All560 tree bytes/
accuracy metrics and all336 native scientific/fixed-state/trace outputs exactly
match prior history-speed runs. Shared60s ceilings and500000 native trials are
not equal-consumed-time/evaluation-count across tools. Performance evidence is
the paired study, not historical timing differences. JC500-site normal-cohort
speed does not establish1000species/10000genes or GTR/other-OS performance.

See [implementation, measured effect, audit and reproduction](inference_speed_20261015.md)
and [five-method readout](five_method_comparison.md). Native source c65b187, binary
6358fb8615cebeba2b679d8184b28724c380506b588922623e2f002755ac15ac.
Existing work and nwkit remain preserved; no push/publication.

## Native history performance increment (2026-10-15)

Traceback caches fixed libm event logs, species child order and E-recipient means;
immutable subtree cache entries are referenced rather than copied. Synchronous
hidden-path snapshots reuse storage. Score addition/candidate/tie order, model,
convergence, trial budgets, cell accounting and independent replay remain intact.
Native runtime remains independent of Python/Rust/nwkit; the new fixed-work
benchmark target is development-only behind AIOI_BUILD_BENCHMARKS.

Same-source/flags paired timing: **36 conditions, 360 serial processes, 5 pairs
per condition** with one warmup per process. All **18 history** conditions improve
by20.1–51.9%; 50-species/100-gene DTLX balanced208.202→102.488ms, ladder201.590→
97.014ms. **90 history document/replay pairs** and **90 summed-reference score
pairs** agree exactly. Reference summed speed is unchanged within observed noise;
default traceback-off inference is not claimed to be twice as fast. Peak RSS has
no consistent improvement. Existing host load is preserved; own builds/tests do
not overlap primary timings. No large-scale convergence/OS-wide speed guarantee.

Final Release **30/30**, affected ASan/UBSan **5/5**, exact Fraction **1500/1500**,
**48** CLI/Decimal80/fixed-state cases pass. Fresh five-method regression **560/560
success, 0 reused**, independently audited. All560 tree bytes/accuracy metrics
and336 native scientific/fixed-state records match audit II. Restoring336 previous
saved runs gives byte-identical documents/events/latent trees;224 GeneRax histories
remain explicitly missing with their trees retained. Viewer verifies112 manifests/
560 source documents. Original21 bundle hashes and61 frozen source hashes match;
native reconstruction succeeds in an empty environment with PATH=/nonexistent.

See [workload, timings, verification and reproduction](history_speed_20261015.md)
and [five-method readout](five_method_comparison.md). Native source commit34b8014;
binary SHA-256 e35bd568c6dc04fb542fc3e63124d9c4935170d325d29e77ec4ef962a5b75e05.
Existing work, historical runs/builds/readouts and nwkit code are preserved.
No push/publication.

## Numerical, transaction and rendering audit II (2026-10-15)

Finite near-critical DL/DTL histories now pass an independently constructed and
checked mean-process witness. Weighted replay residuals are converted to absolute
bounds; fixed-state serialization validates trees before indexed traversal.
Pure-observation tiny conditioning avoids cancellation (single-lineage detection
1e-14: incorrect log probability+0.000799597430194865 corrected to0). Nontrivial
Z<1e-10 is refused with numerical exit4 when estimated relative precision cannot
be verified. This guard is limited to that domain, not a global accuracy proof.
Normal 48 CLI cases and the frozen benchmark scientific outputs remain exact.

Final Release **30/30**, affected ASan/UBSan **5/5**, independent exact Fraction
**1500/1500**, **48** CLI/Decimal80/restoration cases pass. Added **300** uneven-tree,
heterogeneous/zero-detection and rate/X1 conditions have maximum replay difference
9.23706e-14. Darwin test-only faults verify install rollback, backup preservation
after rollback failure, and a committed bundle after cleanup failure. Twenty
two-writer trials verify20 success/20 resource refusals and20 complete inventories.
Final source/binary hashes and original21 bundle hashes match; native restoration
also succeeds with an empty environment and PATH=/nonexistent.

nwkit branch-only X1 highlighting preserves biological event/legend meanings;
selected upper context and collapsed descendants retain correct displayed-event
coordinates. Iterative serialization round-trips deep recPhyloXML and opaque
metadata without changing global recursion settings. Affected **492** checks,
Ruff, mypy **273 sources**, maintainability and distribution reproducibility pass.

Five methods: **560/560 fresh success, 0 reused**, independently audited. All560
tree bytes/accuracy metrics and all336 native scientific records/fixed states
match the first audit. Restored336 native histories, retained224 explicit missing
GeneRax histories and their inferred trees; final viewer verifies112 manifests/
560 source documents. Existing host load was preserved; no speed claim.

See [audit II fixes, evidence and limits](history_audit2_20261015.md). General tiny
nontrivial normalization, arbitrary OS/power-failure recovery, full optional/live
backend coverage, dated/posterior/checkpoint features remain outside the verified
scope. Previous evidence below is historical and preserved. No push/publication.

## History and generic drawing audit (2026-10-15)

Confirmed run/state score/unit contradictions and dangling-output-symlink
replacement are fixed. History export now validates indices and finite JSON,
reads saved runs within a 32MiB bound and hashes exact bytes, rechecks output
preconditions under its lock and preserves backups on failed rollback. Cleanup
failure after completion cannot remove an already committed bundle. Viewer fixes
scope panel/tree identity, retain expandable HTML geometry and nested canvas width,
validate full X1/identity transformations and use one verified source-byte snapshot.
The file-only five-method wrapper retains all failure classes and verifies source
cache identity/inventory instead of trusting row relabeling or redirected trees.

Final Release native29/29, affected ASan/UBSan4/4, exact reference1500/1500 and
48 CLI/Decimal80/reconstruction cases pass. Native runtime succeeds without a
Python PATH. Original bundle21 SHA-256 entries remain unchanged. nwkit affected
487 tests, Ruff/mypy272 sources and distribution reproducibility checks pass;
this is not a whole-repository or live optional-backend claim. Native leak
sanitization is unavailable on this macOS platform and was not claimed.

New five-method regression: **560/560 fresh success, 0 reused**, with all560 tree
bytes/accuracy metrics and all336 native scores/model/search/solver/output/fixed
states identical to prior A2–A4. Independent inventory/command/RSS/schema/RF audit
passes. All336 native fixed histories restore; all224 GeneRax histories remain
explicitly missing because inference disabled history output, with224 trees
retained. All112 manifests/560 sources load through the strengthened viewer.
Existing host jobs were preserved; timings make no idle-host or speed claim.

See [audit scope and remaining limits](history_audit_20261015.md),
[final source/binary freeze](validation/history-audit-20261015-source-freeze.json),
[CLI invariance](validation/history-audit-20261015-cli-invariance-final.json),
[exact reference](validation/history-audit-20261015-native-exact-final.json),
[Release log](validation/history-audit-20261015-native-final.log),
[sanitizer log](validation/history-audit-20261015-sanitize-final.log),
[five-method audit](validation/history-audit-20261015-five-method.json) and
[scientific equality/all-history export](validation/history-audit-20261015-all-history.json).
No push/publication; primary checkouts and previous evidence preserved.

## Representative history stages A2–A4 (2026-10-14)

Native undated DTL/X1 representative derivations, independently replayed common
S/H/G documents, and exact fixed-state `aioi reconcile --run ... --prefix ...`
are implemented. Default traceback remains off; no likelihood/optimizer/search
model is replaced. New runs preserve hashed effective detection/mapping/final
parameters and lossless tree state; legacy records require original input hashes.
History bundles stage/roll back related outputs and install a checked inventory
marker last. That marker does not claim checkpoint/resume or the full inference
output contract. See [implemented behavior and limits](history_restoration.md).

Release **29/29**, ASan/UBSan **29/29** plus **4/4** affected final-source checks,
and the selected development references **3/3** pass. Native testing covers
**16,176** positive conditions; exact forward H/X1 enumeration covers **1,500**
conditions, including **219** impossible histories rejected by native traceback.
All **48** CLI old/new pairs preserve scientific scores, search/solver counts;
all **48** Decimal80 wire replays and saved-state restorations pass. Shared
schemas are byte-identical to nwkit; the preserved original bundle passes
**21/21** checks. File-only nwkit consumption preserves native runtime independence. nwkit N3/N4
comparison/HTML/PDF and recorded three-layer nesting pass **495** selected
regression tests, maintainability checks and reproducible packaging. Browser
view/PDF downloads and wheel-only export are verified separately.

The frozen five-method inference comparison passes **560/560 success**, with
no reused/partial/failed/timeout/missing rows, using the final actual binary and
recorded `fair_history_A2_A4_suite.json`. All five full-precision family RF means
equal A1. Other pre-existing jobs were preserved on the host; elapsed timings
are load-dependent and establish no speed advantage. Separate saved-state restoration yields **336/336 aioi histories**;
**224 GeneRax histories remain missing** and their inferred trees are retained. No push, publication or original-bundle
mutation is authorized or performed. Older A0/A1 sections below are historical.


## A1 native DL representative derivations (2026-10-14)

Implementation `8239af0`, isolated on the locally preserved A0 `4aacd58`.
Opt-in `--traceback-mode viterbi_derivation` implements undated DL max-product
backpointers after final verified fitting/search. Nonobserved side trees remain
integrated in E, ordered D/S assignments retain one inverse-binomial factor,
origin is selected before ascertainment, and H has no substitution lengths.
This is the A0 partially marginalized derivation, not full R MAP, H marginal
MAP or posterior sampling. DTL/DTLX/dating remain explicit unsupported modes.

Fresh native Release **26/26**, ASan/UBSan **26/26**, A0/contract refs **2/2** pass.
**13,500** native cases/**69,673** assertions preserve summed scores bit-for-bit;
**29,700** independent enumerated cycle-free histories check the maximum.
Native analytic event replay differs by at most **9.23706e-14**.
**48** old/new DL/DTL/DTLX fixed/ML evaluate/infer pairs retain exact scores,
models, search state/counters and outputs. **16** emitted DL JSON derivations
pass schema plus independent Decimal80 replay (max **3.55272e-15**).
Native empty-environment/PATH=/nonexistent trace works with no Python/Rust/nwkit.
A 1000-copy/one-species log-space underflow test passes; large-species performance
is not established. Table ceiling is8million cells, not a total RSS guarantee.

Standing five methods refreshed on the same frozen112-input/20-family cohort,
one new repetition, **560/560 success**, reuse0. All five family RF values match
the prior three-repetition table; no accuracy or speed improvement is claimed.
Traceback is off and GeneRax `--do-not-reconcile` remains; this is not a history
quality/cost comparison. Independent audit checks560 inventories/RSS/commands,
1120 RF and336 native schema/count/trace outputs. Historical tables and copied
427 input hashes are preserved. See [five methods](five_method_comparison.md).

Run output embeds the selected DL trace and separate verification/timing data;
it does not produce a full-run completed marker or A4 standalone/common export.
Next gates are A2 DTL paths, A3 H/G/X1 traceback and A4 exact saved-state
restoration/self-contained output with rollback/resource checks. The original
bundle, A0 evidence, main's dated work and historical benchmark inputs remain
preserved. No pushes/publication. See [A1 evidence](dl_representative_derivation.md)
for measurement, exact commands/logs, initial failures and remaining limits.

## Reconciliation document contract and A0 reference (2026-10-14)

Isolated on `4a68cd8bd04d2a33f19b6a44759b44a2c19ce1a9`, preserving the primary
checkout's concurrent dated work. The common file contract is version **0.1.0**.
Its three schema copies match nwkit byte-for-byte with recorded SHA-256; view
and comparison schemas are reserved for later stages, not implemented commands.
The synthetic display fixture is not an aioi inference output.

A0 defines a maximum-weight partially marginalized derivation: ordered label
assignments and one surviving event/X1 path, with nonobserved side histories
integrated in E. It is not full physical R MAP or H marginal MAP. The exact
reference separately checks sum/max recurrences, simple hidden paths under
certified subcriticality, origins, binomial factors and nonoverlapping X1 blocks.
**60 rational process/size/eta conditions and 1,500 topology conditions pass**
for 1–5 labelled leaves in three undated configurations. This is development
mathematics; numerical native traceback and large-scale runtime remain pending.

A fresh native C++20 Release configure/build with
`AIOI_ENABLE_REFERENCE_TESTS=OFF` passes **24/24 CTests**. Normal configuration
contains no Python discovery or nwkit dependency. AppleClang 21.0.0 retains
baseline conversion/shadow/initializer warnings; no native source was changed.
The new opt-in `document_contract_reference` and
`representative_derivation_reference` pass **2/2** with Python 3.14.7 and
jsonschema 4.26.0. The entire optional reference suite and sanitizers were not
rerun for this reference/schema-only increment. Original bundle hashes pass
**21/21** inventory checks, and no bundled original file or manifest changed.

No production inference, optimizer, performance or result-schema behavior
changed; `latent_tree` and `representative_reconciliation` remain null.
Accordingly the standing five-method measurements were not rerun or relabelled
as new measurements. The existing table's GeneRax `--do-not-reconcile` condition
still supplies no representative history. Missing histories must remain missing.

Next native gates: **A1 DL** event decomposition/backpointers with independently
re-scored emitted derivations; **A2 DTL** explicit ordered donor/recipient paths;
**A3 DTLX** latent H and verified X1 mappings to G; **A4** saved-run restoration,
file-only common-document output and transactional output tests. nwkit's generic
reader/layout/PDF does not reconstruct or refit these histories.

Evidence: [A0 definition and proof](representative_derivation.md),
[exact reference result](validation/representative-derivation-A0.json),
[contract and preserved inventory](validation/reconciliation-contract-check.json),
[native tests](validation/reconciliation-native-ctest.log),
[new reference tests](validation/reconciliation-reference-ctest.log).
No pushes, publication or remote repository creation.

## Fixed-topology diagnosis, bounded LRU and explicit analytic ML (2026-10-14)

M3/M4/M6 increment on055c7a7. RQ-12/17/18/20 and native C++20/CMake contracts
retained. Development-only truth-vs-estimate conditional ML on18 inputs/36 trees
preserves unrooted topology, fits JC branches from3 starts, and all roots with
eta0/.2/.5/1 and coupled native rate multistarts. All36 reach configured
stationarity; estimated-tree refit gain<=3.3903e-8. Six discordant MSC inputs
prefer the estimated tree under joint likelihood. MSC03/100 truth−estimate
is−26.1540 joint,+11.5011 sequence,−37.6552 reconciliation. This supports finite
sequence/model-objective effects, not a demonstrated omission of the true tree;
no global optimum or sole cause is certified. Former2026122301 heldout data are
now development data; truth never enters product inference.

`evaluate_gradient` differentiates observed extinction implicitly and each
hidden solve byM dx=db−dM x, including raw B/X1 nonoverlap weights, eta endpoints,
label scaling, origin and ascertainment. `--rate-optimizer analytic` explicitly
uses projected analytic BFGS plus the original starts/Brent boundaries and
verified incumbent. It changes optimizer trajectories, not the ML model. Legacy
stays default: development equal200-trial16/64-species fits can have lower joint
with analytic, and1000/1000 conditional fits both timeout60s. Gradient score's
bilinear-operation field is uninstrumented0; real linear solves are recorded.

Default>=32species/>=64genes inside/raw cache uses bounded LRU rather than full
clear at4096entries/64MiB, including128byte metadata accounting per entry. Root
direction128MiB/8192entry bounds and exact eta/rate keys remain. In-place branch
verification/rollback removes full tree copies; sequence buffers reuse exact
validated tip dependencies. No tested candidate, radius, root, shortlist,
warmup, tolerance, likelihood correction or verifier is removed.

Release/reference **37/37**, reference-off normal native **24/24**, ASan/UBSan
native **24/24** pass. **296** independent dense finite-difference gradient
checks(max scaled error1.73873e-5), **12** analytic optimizer budget/boundary/
penalty/incumbent/dense checks, **240** actual LRU/root/eta operations with
dense scores and cache ceilings. Initial one-sided FD h1e-5 truncation failure
is retained;h1e-6 passes at the original assertion threshold. Dev SciPy/path
setup failures are retained; SciPy1.18.1 and absolute dev PYTHONPATH repair
reference tests. Normal configure searches no Python/Rust/nwkit.
Empty-environment/PATH=/nonexistent native DTLX fixed evaluation also passes
independent final verification/schema after supplying the required rates JSON.

After **215** source/binary/library freeze, fresh seed2026122401 yields20unused
families/112inputs. Each of baseline/default-new/explicit-analytic completes
**112/112** under60s/500000 ceilings; all failure/partial/timeout/missing statuses0.
Default paired112 actual counts/model/search/tree/trace/final scores are exact,
as are3 large equal-work pairs(max final/diagnostic difference0). Family RF
**.0388038901** and etaMAE **.1787672105** are unchanged; known native D/T/L MAE
**.04984082/.03143873/.07084302**, unchanged(16families/104inputs, MSC excluded).
Default family wall **.802856→.796365s**, geometric ratio **1.000322** CI
**[.988173,1.017209]**: no small-scale speed gain. RSS **7.780859→7.969824MiB**.
Analytic RF is same112/112, final joint delta about±1.3e-8, etaMAE.17876754,
wall.723729s; geometric ratio.868255 CI[.842753,.894206]. Actual counts agree0/112,
mean trials87791.857→90465.813; equal physical work is not claimed. This fresh
readout does not tune defaults or choose models.

**1000species/1000leaves modulo7 all-parameter ML60s remains unmet:** baseline,
default new and analytic each **0/3 converged,3/3 timeout**, no verified tree/
accuracy/count invented. Timeout RSS201.541667/215.651042/215.375MiB reflects
unmatched progress. Same60000 allowance has actual59996/59995/59996 each,
**3/3 partial and0/3 ML completion**; mean **9.323045→8.062512s**, RSS
**344.625→359.869792MiB**. Counts/fit/search/tree/trace/final score exact but
root/topology/rounds0 and eta0/initial DTL rates: initial branches only. Separate
fixed-rate eta.3 branch-off1997-root/1999-trial panel is3/3 partial each, exact
final score/tree/trace/state;14.235844→14.105856s,346.968750→346.802083MiB.
Three large seeds are one topology/mapping's alignment replicates.

Standing five-method comparison uses actual `build-ml-gradient/aioi`, explicit
new suite,20families/112inputs×3: **1680/1680success**, reuse0. Family RF GeneRax
DL/DTL and aioi DL/DTL/DTLX **.0810/.0461/.0753/.0488/.0388**. DTLX is lower in
this cohort, but baseline returns the same.0388; not an implementation accuracy
improvement. All statuses/denominators/shared ceilings and historical prior
table retained. Independent audit verifies351 native inventories/RSS/commands,
342 emitted schemas/counts,336DendroPy RF,9 missing timeout accuracies,36 fixed
topologies,original21manifest/22ZIP,215snapshot and2829past files. Five-method
audit independently verifies1680inventories/RSS/commands,3360RF,1008native
schema/count/trace and5family aggregates.

See [diagnosis and scaling](ml_gradient_scaling.md),
[five methods](five_method_comparison.md),
[independent audit](validation/ml-gradient-independent-verification.json),
[five-method audit](validation/ml-gradient-five-verification.json).
Source/work is isolated in the attached worktree; main's concurrent dated work
and originals/historical measurements are preserved. No remote publication.


## Tree elimination, streamed SPR and full ML scaling (2026-10-14)

M3/M4/M6 increment on3939dc0; RQ-12/17/18/20 contracts retained. Exact hierarchical
elimination of the same uniform-incomparable-transfer linear system usesO(S)
factor/RHS scratch for>=32 species. Independent residual checks and original
same-equation Neumann/LU retry remain. Interval-certified non-subcritical rate
proposals can be rejected before dense factorization. Extinction iteration, X1,
origin/detection/ascertainment, fit tolerances and search schedule are retained.
Large gene caches skip descendants of cached F and request X1 grandchildren
explicitly. SPR streams one candidate with<=6-node rollback and exact interned
canonical topology dedup; NNI rolls back by its inverse. No search candidate,
radius, shortlist, root/eta scan, fit phase or evaluation charge is reduced.

Release/reference **36/36**, normal native **23/23**, ASan/UBSan **23/23** pass.
Tree-transfer **15775** independent matrix/score/rate checks: maximum scaled
matrix error **1.98882e-15**,64species/64tip full root/NNI/SPR log-score error
**3.41061e-13** against eager/scalar dense. Streamed SPR **1001926** checks preserve
order/layout/lengths/dedup/search states. Additional6 ML JC/GTR+G4×DL/DTL/DTLX
conditional-root pairs have exact counts, states, trees/traces and final scores.
Reference-off build searches no Python/Rust/nwkit, and an empty-environment,
PATH=/nonexistent DTLX evaluation passes independent final verification/schema.

New seed2026122301 after208-source-file/binary/library freeze:20 unused families,
112 inputs, paired60s/500000-ceiling auto-DTLX ML runs. **224/224 success**, each
version **112/112 converged** under the configured local stopping rule. All112
actual counts/fitted states/tree/trace bytes agree; final score difference **0**.
Family RF **0.092307→0.092307**, etaMAE **0.197615→0.197615** (16 known-eta families).
Known native generating-rate MAE D/T/L **.045539/.017858/.090206**, unchanged.
Family mean wall **.826460→.821214s**, geometric ratio **1.001398**,
exploratory95%CI **[.994223,1.009265]**; no small-input speed gain established.
RSS family mean **7.866504→7.560840MiB**.

1000species/1000tips balanced modulo7/JC100/quality.75+.03*(i%8),3 fresh alignment
replicates on one topology/mapping: total60000 allowance gives **3/3 partial**
in each version, actual totals59996/59995/59996 match. Mean **51.050829→9.631256s**,
RSS **424.083333→339.182292MiB**; exact fitted/search state, branch/tree bytes and
final scores. Diagnostic conditional log-likelihood differs by at most
**1.81899e-12**: primary bit assertion failed and is preserved. A declared,
hashed report-only amendment compares only these likelihood scalars at existing
final-score1e-7; native tolerances/raw outputs remain unchanged. This relaxes the
diagnostic bit requirement explicitly; other fitted/counter/coordinate fields
remain exact. These partials stop in initial branches: rounds/root/topology0,
eta0/initial DTL rates, so they are not complete all-parameter ML.

**Full auto-eta/rates/branches/root-all/SPR5/K24/100rounds ML with5million trial
safety ceiling still times out at60s: both versions0/3 converged.** No large full
ML accuracy/count is invented for missing verified output. Timeout peak mean
**8249.359375→200.526042MiB** is a shared-wall-ceiling observation with different
progress/verification, not matched work. Separate fixedD=.02/T=.01/L=.3/eta=.3,
branch-off1997-root tests return3/3 in each,1999 counted trials and exact tree/state/
final score: mean **31.234544→13.536117s**, RSS **349.708333→354.526042MiB**. Memory
does not improve in every panel. Three large seeds are not independent families.

Standing five methods use actual `build-tree-transfer/aioi`, explicit new suite,
20 families/112 inputs×3: **1680/1680 success**, timing reuse0. Family RF GeneRax
DL/DTL, aioi DL/DTL/DTLX **.0875/.0810/.0882/.0878/.0923**. Whole-cohort DTLX−DTL
RF delta+.0045, exploratoryCI[-.0058,.0173]; no general DTLX superiority claimed.
Independent checks cover1680 output inventories/RSS/commands,3360 DendroPy RF,
1008 native schema/count/trace and5 family aggregates. Primary audit verifies236
native measurements,230 emitted schemas/counts,6 explicit timeouts, original
manifest21/ZIP22,208 snapshot members,2770 new files and historical inventories.

The original bundle and all historical raw measurements are preserved. Source
changes/benchmarks/docs live in the attached `full-ml-60s/aioi` worktree because
dated development owns overlapping uncommitted files in the primary checkout.
Evidence is for the3939dc0-based undated topology model, not concurrent dated
changes. Remaining limits include **1000/1000 full ML convergence within60s**,
1000species/10000gene acceptance, O(S²) recipient/reference storage, O(GS) inside,
deep>512 CLI parsing and native wall/memory/checkpoint-resume. No publication,
remote creation or push. See [full ML evidence](full_ml_scaling.md),
[five-method table](five_method_comparison.md) and linked raw validation.

## Recipient aggregation and streamed NNI (2026-10-14)

M3/M4/M6 increment; RQ-12/17/18/20 scientific and native-build contracts retained.
Large-species exceptional recipient rows use positive disjoint sibling sums after
unchanged initialization. NNI candidates are generated in legacy order and
unrefined candidates retain move/score descriptors. Candidate-by-candidate tree
copying, materialized SPR, O(S²) recipient/dense storage and O(GS) inside remain.
Independent fresh uncached positive-recipient LU8 final verification is retained.

Inherited Release/reference **34/34**, ASan/UBSan native **21/21**, **348584** checks,
12 extra scientific pairs and native no-Python/empty-environment smoke logs remain
valid for SHA-verified unchanged product binaries. This chat completed actual
measurements, independent RF/schema/RSS checks and documentation. Supplementary
NNI benchmark corrected to use NniCandidates; runner **16/16** tests rerun.
Two benchmark/report-only corrections have a separate freeze/amendment; the
primary source snapshot/protocol and excluded old isolation binary are preserved.

Fresh seed2026122101: 16 families/104 inputs, 208 shared60000-allowance runs
**partial 38, success 170**, no failure/timeout. All104 actual counts, fitted/search states,
tree/trace bytes and scores agree; maximum score difference **0**. Only explicitly
recorded rate-cache owned-byte accounting is excluded from scientific equality.
Small-input family geometric wall ratio **1.010666**, exploratory95%CI
**[1.002548,1.018637]**; no small-input speed gain.

Same2s:416/416 portfolios returned, recorded overrun0. Family etaMAE
**0.275239→0.275239**, RF
**0.064151→0.064151**, deltaCIs[0,0].
Whole-portfolio RSS **7.865845→7.775635MiB**;
small-cohort memory reduction is not a large-run general guarantee.

Balanced1000species/1000tips modulo7 mapping, JC100sites, fixedD=.02/T=.01/L=.3,
eta=.3, branch/support off: all1997 roots plus independent final verification
**new3/3 partial in31.266–31.830s versus old0/3 timeout at60s**. Exactly1999 counted
trials. Full-scan new RSS340–355MiB; timeout baseline stops earlier, so its RSS is
not a matched-work memory comparison. Prefix32 returns3/3 in both (old55–57s,
new17–18s); fixed evaluate3/3 in both; capped1024 ML1/1 partial in both.
Three alignment seeds share topology/mapping, not three independent families.
Separate180s baseline full-root diagnostic also timed out and never replaces60s
timeouts; full1997-root old/new state agreement remains unverified. No
automatic-eta/branch/topology ML convergence claim.

Standing five-method comparison uses actual `build-recipient-nni/aioi`, explicit
fresh DL/pure-X1/DTLX/MSC suite,20 families/112 inputs/3 repetitions,
**1680 executions: success 1680**, historical timing reuse0.
GeneRax DL/DTL and aioi DL/DTL/DTLX family RF **0.0841/0.0599/0.0901/0.0619/0.0518**.
Shared60s ceilings differ from consumed work/time;3 cyclic repetitions do not
balance all5 positions. Historical results remain preserved. See
[recipient/NNI evidence](dtlx_recipient_nni.md) and [five-method table](five_method_comparison.md).

Specification-wide support remains partial: transactional NNI rollback, deep>512
parsing, native time/memory limits/checkpoint-resume,1000/1000 ML convergence and
1000species/10000gene acceptance remain unresolved. No fallback, publication,
remote creation or push. The original bundle and SHA manifest remain unchanged.

## Directional inside reuse across root candidates (2026-10-14)

M3/M4/M6 performance increment. `RootInsideReuse` retains only evaluated directed
components of one suppressed-root gene graph, keyed by the excluded neighbor and
exact eta bits (eta-independent tips). The existing canonical cache has precedence;
scoped F values survive its whole-cache eviction. FIFO 128 MiB / 8192 entry accounting,
graph/mapped-tip invalidation, rate-generation isolation and scope destruction bound
and release retention. Ordered joins, X1 terms/denominators, solver tolerance,
candidate order and evaluation charges remain unchanged. Fresh sequence plus
uncached batched dense final verification is independent of these values.

Release/reference **33/33**, ASan/UBSan native **20/20** pass. New 31,644 checks and
1,366,972 retained hits compare full root streams against scalar dense recomputation
at eta 0/.2/.3/.5/1, repeated species, zero/nonzero transfer, origins/detection,
branch changes, rates/topology/mapped-tip changes and early scope destruction.
Additional 12 CLI scientific pairs cover DL/DTL/DTLX,JC/GTR+G4,rooted/unrooted and
conditional roots. Native test/reference/benchmark-off build finds no Python;
cleared environment/PATH unavailable; 80 trials of auto-DTLX returns verified partial6.

Fresh frozen seed 2026122001: 16 families / 104 inputs, pure-X1/DTLX/MSC metadata-only
admission,100/500 sites. The same ceiling of 60,000 total trials gives 184 success / 24 partial in
208 runs; all 104 actual evaluation counts, fit/search states, tree/trace bytes and
final scores agree (maximum difference 0). Only the explicitly recorded resource
peak-accounting field is excluded from scientific-state equality. Small-input
family geometric wall ratio 1.028102, exploratory 95% CI[1.020317,1.036173]: about 2.8%
slower. Same 2 s / 416 portfolios all return, recorded overrun 0; family eta MAE .276015
and RF .075070 unchanged. Peak RSS 7.826355→7.894653 MiB; no memory reduction shown.

1000 species / 1000 tips, balanced native-generator layout/mapping, JC 100 sites,
fixed D=.02/T=.01/L=.3/eta=.3, branch/support off: all 1997 root candidates plus
independent verification return **3/3 in 29.21–30.07 s**, versus old **0/3 timeout**
at 60 s. Exit 6 follows the ceiling of 1998 search trials before a scored NNI; it does not
certify automatic-eta/branch/topology convergence. The 32 trial prefix returns 3/3
in 16.72–17.17 s versus 0/3; an 86.874945 s diagnostic-only old replay confirms the
same 33 total counts, tree/trace/score (difference 0), without changing 60 s statuses.
Fixed evaluate returns 3/3 in both; capped 1024 ML returns 1/1 partial in both, during
initial branches, with no root/eta/topology trials. These panels are not pooled.

Full-root CLI peak RSS is about 760–773 MiB, including materialized NNI candidates
generated after the root scan before the budget check. Scoped retention is 3994
entries / 81,126,128 bytes (~77.4MiB), evictions 0. A different modulo7 mapping root-only
all 1997 diagnostic remains a 60 s timeout: large-tree return is not guaranteed across
mappings. The 512 parser depth restriction still rejects 1000 tip ladders.

Standing five-method regression: actual `build-directional-root/aioi`, fresh
serial epoch `directional-root-serial-20261014-2026122001`,560/560 success with no
historical timing reuse. GeneRax DL/DTL and aioi DL/DTL/DTLX RF remain
.1300/.0981/.1336/.1046/.0866. The first epoch overlapped an audit; all its 560 rows
are preserved and excluded from primary timings, and the complete five-method
suite was rerun. Shared 60 s ceilings differ from matched consumed time/trial counts.
See [directional root evidence](dtlx_directional_root.md) and
[five-method comparison](five_method_comparison.md). No remote/push/publication
was performed; the original bundle and all historical measurements are preserved.

## Batched independent dense verification (2026-10-14)

M3/M4/M6 performance increment; RQ-12/17/18/20 contracts remain in effect.
Independent final verification now schedules fresh uncached F/B dependencies in
bounded8-node frontiers and8-RHS LU tiles. Basic/inner B sources precede dependent
outer B; ordered operands, X1 mixture order/latent-child denominators and labelled
copy coefficients are preserved. No optimized plan/cache/dedup/warm start is used.
Scalar LU remains the native API default/oracle. Pivot/factorization order,
extinction/certificates/hidden matrix and positive recipient initialization are
unchanged. Each RHS retains its own1e-10*max(norm,1e-100) residual threshold.
Logical leaf/join/solve counts match; padded lanes' actual work is charged in time.
Owned tile capacity is counted; O(GS) full F and O(S²) dense storage remain.

Release/reference **32/32**, ASan/UBSan native **19/19** pass. New **54,391**
direct matrix/recurrence checks cover pivots, signed/zero/extreme RHS, empty/single/
partial/multiple tiles, independently accumulated residuals, scratch ownership,
matrix/shape errors and rate/eta/origin/ascertainment/balanced/ladder cases;
maximum scalar-positive vs batch-positive log-score difference **0**. Actual DTL
plus forward X1 enumeration is additionally checked across1..6leaves/4etas/4280
topology conditions (native model suite86434checks). Extra12scientific pairs/
24CLI runs cover DL/DTL/DTLX,JC/GTR+G4,rooted/unrooted,conditional support.
Native test/reference/benchmark-off build finds no Python; cleared environment/
PATH unavailable80-trial auto-DTLX returns verified expected partial6. Logs are
`validation/lu-batch-{configure,build-final,ctest-final,sanitize-build-final,
sanitize-ctest,native-configure,native-build}.log` and native-smoke JSON.

Frozen source/binary before fresh seed2026121901:16families/104inputs,metadata-only
admission,NJ/one-worker settings,known eta with MSC truth undefined.208 shared60000
counted-allowance runs **152success/56partial**,no failures/timeouts. All104 actual
count/fit/search/diagnostic/score/tree/trace pairs match,score difference **0**;
only rate-cache owned-byte accounting is explicitly excluded and separately saved.
Wall median new/old **1.003243**,family geometric **1.002581**,exploratory95%CI
**[.997644,1.007762]**: small-input whole-run speed superiority not established.

Same2s portfolios **416/416** returned,overrun0; selected143success/273partial,
2176children342success/1760partial/74timeout,all retained/charged. Family etaMAE
**.219233→.219233**,RF **.071620→.071620**,delta CIs[0,0]. RSS **8.133362→
8.189575MiB**,deltaCI[-.014160,.136108]. No accuracy or memory superiority.
Restart portfolios compare ceilings, not equal consumed time/evaluations or native
deadline/resume. Scale11cases×2:18partial/2parser failures/2timeouts;9returned pairs
match. Fixed32trials+1verification500species/100genes wall **1.778992→.907968s**,
1000species/100genes **8.533139→5.154961s** with RSS **189.703→192.031MiB**.

Same-new-core scalar-positive/batch-positive kernels18/18pairs match score/joins/
logical solves.1000species/100genes internal median **6.975950→3.485796s**.
Separate complete paired profile **7.370794→3.570377s**; forward/backward/residual
sum **4.537754→.789215s** (~82.6% lower). Factorization now71.6% of batch kernel;
83tiles/591RHS/maxwidth8. Actual new CLI fixed-prefix final verification is
**3.405820/5.046472s**(67.5%). Independent kernel approximately halves at this
condition; profiles do not describe incomplete ML/1000gene timeouts.

Separate balanced1000species/1000genes60s panel: fixed-tree evaluation **3/3success
in both**,old49.423–51.931s/new13.807–14.779s; capped1024 ML **1/1partial in both**,
56.603896→46.294694s; fixed32-root prefix **0/3 in both**(timeout). Return rates
unchanged.3alignment seeds share topology/mapping,not independent families.
ML has77branch updates/994search evaluations/1019total counted,no root/topology/
root-eta trials or rounds; no eta/topology recovery or convergence claim.
Evaluation RSS271.906–302.625old/293.031–307.234new MiB; ML400.016→411.344MiB.
All14commands/status/RSS/8finite schema outputs and4returned old/new pairs audited.
Two separate180s frozen explicit-dense replays agree exactly,without replacing
primary output/timeouts or entering primary timing. Large memory reduction unproven.

Standing five-method actual `build-lu-batch/aioi` refresh:112inputs/20families,
**560success**,224 exact verified GeneRax reuse,336 new native runs. All336 native
fit/state/score/tree/trace pairs match previous positive-scalar version,score delta0.
RF .1300/.0981/.1336/.1046/.0866 unchanged; walls .1847/.1917/.2969/.2983/.9142s.
GeneRax original2026-10-13 17:18–17:19JST, native2026-10-14 06:23–06:26JST,
same recorded M2Max/macOS27.0.1/one-worker/collector conditions; load/temperature
equivalence not guaranteed. Cache rerun560/560reused,zero inference,unchanged keys/
status/metrics/wall/RSS. Independent RF1120/native336/GeneRax224/inventory560 audit.
Shared60s ceilings,not same consumed work/time or fresh all-method superiority.

Original21manifest/22ZIP members,previous19627root/14000five-cache/19878solver/
20101positive-study files remain unchanged. New20256file inventory saved; frozen
186source/10binary/464input/23original hashes and raw aggregates/Markdown tables
checked. See [LU batch report](dtlx_lu_batch.md),[five-method table](five_method_comparison.md)
and `validation/lu-batch-delivery-verification.json` for commands/provenance/limits.
Native full-spec support remains partial:1000species/1000genes ML convergence,
10000gene acceptance,deep>512 parsing,time/memory limits/checkpoint-resume remain
unresolved. Dense factorization/directional root reuse are proposals. No fallback,
publication,remote creation or push. Historical sections retain original scope.

## Independent final-verifier aggregation and handoff (2026-10-14)

M3/M4/M6 performance increment: the CLI's fresh uncached dense final verifier
now uses an independent positive sibling-subtree recipient operator for join
sources. Its own species traversal/counts do not use optimized inside plans,
numeric state or caches. Extinction, subcritical certificates and dense matrix
initialization retain the former explicit sums/order; pivoted LU, residual
checks and tolerances are unchanged. Explicit dense aggregation remains the
native API default and comparison oracle. Opt-in profiles separately record
verification setup/scoring, LU factorization/pivots/forward/backward/residual
and explicit/positive recipient sums. O(S) owned scratch is accounted; O(S²)
dense storage remains. The run JSON identifies the final-verifier policy.

Inherited implementation evidence: Release/reference **31/31**, ASan/UBSan
native **18/18**, **93,715** new native checks, **12** extra exact scientific
state pairs/**24** CLI runs (DL/DTL/DTLX, JC/GTR+G4, roots and conditional
support). Maximum explicit/positive log-score difference **1.42109e-14**.
Reference/benchmark/test-off native build finds no Python; empty environment
and unavailable PATH return expected partial6 on an80-trial auto-DTLX smoke.
The same Release/reference binary rerun on2026-10-14 passes **31/31**. Initial
handoff execution lacked the development PYTHONPATH and failed3 SciPy reference
imports; corrected-environment rerun passes, with both logs retained. No native
dependency or scientific tolerance changed to repair that environment.

Frozen fresh seed2026121801:16 independent families/104 inputs, pure-X1/DTLX/MSC,
metadata-only admission, identical NJ/one-worker settings. **208** same60000
counted-allowance runs:180success/28partial, no failures/timeouts. All104 actual
count/fit/search/diagnostic/tree/trace pairs agree; final scores103bit-exact,
one difference1.42109e-14 within the declared1e-7. Resource cache-accounting bytes
are explicitly excluded from scientific equality and retained separately.
New/old wall median **1.002189**, family geometric **1.007041**, exploratory
95%CI **[.998425,1.020990]**: no small-input speed superiority established.

**416** same2s portfolios,2124 child runs, all portfolios return verified output
with recorded overrun0. Selected outputs184success/232partial; children396success/
1708partial/20timeout are all retained. Family etaMAE **.269603→.269603** and RF
**.071646→.071646**, both paired delta CIs[0,0]: no accuracy improvement.
Whole-portfolio RSS **7.895569→7.724548MiB**, deltaCI[-.270325,-.078674]MiB.
Early convergence means ceilings differ from consumed time; this is an external
restart portfolio, not implemented native deadline/resume support.

Scale11cases×2:18partial/2parser failures/2timeouts; all9 returned pairs agree.
Fixed-rate32-trial+1verification balanced500species/100genes wall **2.605585→
1.783065s**,1000species/100genes **11.979581→8.572394s**, latter peak
**189.8125MiB** in both. Same-core uncached verifier kernels18/18 pairs match
scores/joins/solves. Separate complete1000species/100genes profile gives
explicit10.291711s→positive6.895445s; LU factorization/substitution/residual
checks now occupy96.9% of the positive kernel. Actual new CLI final verification
is6.900209/8.526456s(80.9%). The planned half-time target is **not achieved**;
observed independent verification improvement is about33%.

Separate1000species/1000genes balanced60s return panel: fixed-tree evaluation
**old0/3→new3/3success**(49.785–49.842s), capped1024-counted ML **old0/1→
new1/1partial**(56.429s), fixed32-root prefix **0/3 in both**. All14 executions,
including timeout RSS, are audited. The3 alignment seeds share topology/mapping;
they are not independent evolutionary families. ML exhausts its allowance during
initial branch updates, so no eta/topology convergence or accuracy improvement
is demonstrated. New evaluation RSS272.219–288.016MiB; ML395.766MiB.
Two old-explicit diagnostic replays agree with the returned evaluate-0/ML-0
scores exactly under a separate180s watchdog; they do not replace primary60s
timeouts. Fixed-tree evaluation success is distinct from full inference acceptance.

Standing five-method fixed112input/20family report refreshed using actual
`build-final-aggregation/aioi`: **560success**,224 exact GeneRax cache hits,
336 new native runs, all336 scientific state/tree/trace pairs agree with the
prior implementation; maxscore difference1.42109e-14. RF unchanged
.1300/.0981/.1336/.1046/.0866; walls .1847/.1917/.2981/.3000/.9172s.
GeneRax timings are retained from2026-10-13 17:18–17:19JST; native measured
21:42–21:45JST, same recorded M2Max/macOS27.0.1/one-worker/collector settings,
without a guarantee of equal thermal/load conditions. Cache rerun560/560reused,
zero new inference; independent RF1120/native schema336/GeneRax224/inventory560
audit passes. This is shared wall ceilings, not equal consumed time/work or a
fresh all-method superiority claim. Historical studies/results remain preserved.

Original21manifest/22ZIP members are unchanged. Frozen179source/10binary/
464input/23original hashes, prior19627root/14000five-cache/19878solver files
and new20101study inventory are checked again at handoff. Raw tables and
consequential calculations are independently recomputed without new inference.
See [final-verifier report](dtlx_final_aggregation.md),
[five-method comparison](five_method_comparison.md),
`validation/final-aggregation-handoff-{ctest.log,verification.json}` and other
`validation/final-aggregation-*` logs/JSON for actual commands and limits.

LU right-hand-side batching and directional root reuse remain proposals.
1000species/1000genes ML convergence,1000species/10000genes acceptance, native
time/memory limits/checkpoint-resume and deep>512 input parsing remain unresolved.
No model fallback, publication, remote creation or push. Full specification
support remains partial; historical implementation sections below retain their
original measurement scope.

## Iterative solver and recipient layout reuse (2026-10-13)

The native optimized backend now shares immutable contiguous species forks,
child arrays and recipient counts across rate generations, and reuses per-backend
next/means/join buffers. Original child and arithmetic order, cancellation fallback,
weighted Neumann certificates, iteration/residual tolerances, LU fallback and the
independent dense final verifier remain intact. Owned scratch capacity is included
in rate-cache accounting; this adds O(S) retained storage, not a memory reduction.
Opt-in profiles distinguish aggregation, linear/iterative/dense solve and residual
checks and count all iterations/explicit recipient sums/fallbacks across generations.

Release/reference **30/30**, ASan/UBSan native **17/17**, additional **22085**
native checks pass. Native reference/benchmark/test-off build finds no Python;
empty-environment/unavailable-PATH80-trial auto-DTLX returns expected partial6.
Extra12 exact pairs/24 CLI runs cover DL/DTL/DTLX,JC/GTR+G4,rooted/unrooted,
conditional-root JSON. The original extreme synthetic oracle discrepancy was also
reproduced identically in frozen old/new cores (288 bit-identical joins; maximum
inside difference from dense6.12e-10); no production tolerance was weakened.
Original21manifest/22ZIP members and previous19627 study/report files plus14000
five-cache files retain their hashes. Initial configure/test/input-generation
failures and interrupted preliminary results are preserved separately.

Fresh16 independent families/104 inputs (seed2026121701) under60000 total counted
trials give208 runs:176success/32partial. All104 scientific states, fitted parameters,
scores, tree/trace bytes agree; only resource diagnostic
DTL_rate_cache_peak_accounted_bytes changes and is explicitly excluded from the
scientific comparator while raw bytes/RSS remain reported. Same-work median new/old
wall ratio **.951724**; family geometric ratio **.926656**,95%CI[.901310,.952021].
Same2s portfolios416/416 return without recorded overrun: family etaMAE
**.232010→.230762**,RF **.063417→.061056**; both difference CIs include0, so no
accuracy superiority established. Peak portfolio RSS **7.495911→7.807312MiB**
(+.311401MiB,95%CI[.169617,.472168]); speed has a small memory cost.

All6 fixed-work old/new kernel pairs have identical score-bit checksums, logical
work and solve counters. Scale CLI11cases×2:18partial/2parser failures/2timeouts;
all9 returned pairs match. Fixed32-search-trial plus1 dense verification balanced
50species/100,500,1000gene peaks new8.125/20.641/34.250MiB; old8.016/20.312/33.891.
1000species/100genes returns verified partial in12.009s(old12.063),189.766MiB.
1000species/1000genes remains60s timeout in both,196.844MiB new/196.688old.
Deep1000ladder still exceeds512parser depth. These are fixed-rate prefixes, not
eta estimation, converged1000-tip search or maximum1000species/10000gene acceptance.

Complete separate CLI profile of1000species/100genes attributes10.220/11.865s
(**86.1%**) to independent final verification;500species/100genes gives88.3%.
These are observed fixed-rate32-trial cases, not percentages of incomplete ML or
1000gene timeout runs. Next priority is accelerating independent final verification
while retaining numerical independence/residual checks, then directional root reuse.
Dense certificate setup/explicit reference sums and native time/memory limits/resume
remain unresolved. No model substitution, MSC regularization, publication or push.

Standing five-method112input/20family report refreshed with the actual new binary:
560success,224exact GeneRax reuse,336new native runs. All336 native scientific
states/tree/trace equal previous results except resource bytes. RF unchanged
.1300/.0981/.1336/.1046/.0866; walls .1847/.1917/.2941/.2949/.9069s. Historical
GeneRax timing is retained with its date/conditions; this is shared60s ceilings,
not equal consumed time/work or a fresh all-method superiority claim. Independent
RF1120/schema336/GeneRax224/inventory560 audit passes. Cache rerun560/560reused,
zero new inference and identical keys/metrics/timing/RSS. Raw old/new sessions remain.

See [implementation, evidence and reproduction](dtlx_solver_layout.md),
[five-method comparison](five_method_comparison.md) and solver-layout validation
JSON/logs. Native product dependency and original specification constraints remain.


## Sequential root candidates and1000-tip memory (2026-10-13)

M3/M4/M6 native `RootCandidates` snapshots the undirected edges and reuses one
oriented tree/stack. Legacy edge/child order, NodeIds and branch addition/split
arithmetic stay unchanged. Only improved incumbents are copied. Unique CLI gene
labels imply unique root bipartitions, removing canonical-string dedup storage;
duplicate-label native development cases retain exact legacy string dedup and
do not have a linear-storage guarantee. Materialized API remains an independent
reference. Search/refinement/stall scans,unrooted starts,optional-start topology
keys and conditional support stream roots. Support re-generates output roots
without repeating likelihoods; its all-Newick JSON and NNI/SPR candidate storage
can still be quadratic. No probability/optimizer/budget/model fallback change.

Release/reference **29/29**,ASan/UBSan native(test/reference/benchmark-off
configuration) **16/16** pass. New **706119checks/18471ordered roots/2000
NNI-SPR-root-reparse sequences** compare node layout/length/order/dedup and
source snapshot ownership with legacy;1000-tip prefix generates only visited
roots. Initial mixed-auto declaration build error repaired,logs retained.
**12 extra exact pairs/24 CLI runs** cover DL/DTL/DTLX,JC/GTR+G4,rooted/
unrooted,conditional-root JSON. Native test/reference/benchmark-off build finds
no Python; cleared environment/PATH unavailable80trial DTLX smoke returns
expected exit6. Original21manifest files/22ZIP entries unchanged.

Frozen native source/binary/dependencies before fresh seed2026121601;
16independent families/104inputs,pure-X1/DTLX/MSC controls,knownη0/.15/.3/.6,
100/500sites,same NJ,MSC guidance off,CPU1 worker,serial alternating order.
**208 same60000-counted-allowance runs** (156success/52partial) give **104
exact model/fit/score/search/diagnostic/tree/trace pairs**. Wall median ratio
**.984627**,family geometric **.994065**,95%CI **[.976163,1.020304]**;
uniform small-input speed superiority is not established.

**416 same2s portfolios/2120 children**,all return completed verified states,
recorded overrun0. Identical ascending counted-cap restarts charge startup,
all fits/search,verification,diagnostics/output,restarts and killed work.
Eta family MAE **.258330→.254438**,delta95%CI **[-.013814,.002137]**;
RF **.090845→.090101**,CI **[-.002232,0]**. No confirmed accuracy superiority.
Whole-portfolio peak family means **8.145→7.925MiB**,deltaCI
**[-.340759,-.100464]MiB**. This is development portfolio comparison,not native
deadline/resume or extraction of incomplete incumbents.

100/500/1000-tip roots:12common-core generation pairs,balanced/ladder,
first32/all roots,1warmup/3repeats;all exact Node checksums/visited counts.
Allocator retention affects whole-process peak,not just theoretical storage.
Actual50species root-only fixed32 prefix(+1 independent dense final):
balanced100 **11.594→8.109MiB**,500 **111.219→20.422MiB**,1000
**398.594→34.375MiB** (~91.4% lower);1000wall **.560→.240s**.
8species/1000tips **394.547→30.047MiB**, **.369→.052s**.
All6returned scale pairs/12outputs are exact and partial with32root candidates.
1000deep ladder retains512input-depth failures in both versions; native-only
generation tests bypass that parser,not product acceptance.

1000species/1000tips balanced root-only:both60s timeout,peak **502.750→
196.484MiB**. Separate actual stack probes(old/new fixed-root-only,new normal
ML),9samples at1/20/50s,all3 timeout. Fixed20/50s stacks show root scoring→
optimized reconciliation→linear solve/recipient aggregation. NormalML20/50s
shows run_analysis→score_tree→evaluate_legacy→dense LU solve,matching the
independent final_dtl(optimized=false) verification. Root-tree storage is no
longer the whole explanation; sampled windows are not complete phase accounting
or primary timing. No1000species full output/convergence/10000gene acceptance.
Root-specific reconciliation,recipient aggregation and independent verification
cost remain targets; no shortcut weakened numerical checks.

Standing five-method table updated:112regression inputs,**560success**,
**224 unchanged GeneRax cache hits**,336 newly measured native runs at500000
cap;all **336 native states/tree/trace agree exactly with prior implementation**.
RF stays .1300/.0981/.1336/.1046/.0866 (GeneRaxDL/DTL,aioiDL/DTL/DTLX),
family wall means .1847/.1917/.3004/.3166/1.0500s. Historical cached timings
and fixed regression cohort do not establish held-out/all-condition superiority.
Previous reports/cohorts/builds retained; explicit new binary required.

Post-timing independent audit:2260schema/budget/monotonic traces,1248DendroPy
RF,2368exact process RSS including interrupted children,416portfolio maxima,
12large prefix contracts;164source/10binary/428input/23original hashes.
Five-method audit separately checks1120RF/336native/224GeneRax/560inventories.
See [implementation/results/reproduction](dtlx_root_stream.md),
[five-method readout](five_method_comparison.md) and root-stream validation JSON.
No publication,remote creation or push.

## Reusable five-method benchmark (2026-10-13)

Development-only `benchmarks/generax/fair_compare.py`/`fair_suite.json` now
produce GeneRax DL/DTL and aioi DL/DTL/DTLX on every input, with immutable
execution cache, normalized command/input/binary/library/host/environment/
collector/repetition/epoch keys and complete output hash inventories. Exact
cache hits reuse inference; metrics are recomputed from output and truth.
Missing/unavailable/failed/partial/timeout/late/cache-error remain explicit,
without fallback or fabricated accuracy. Concurrent/interrupted/corrupt entries
are refused/preserved. Explicit aioi binary is required to avoid selecting a
historical build after implementation changes. Standing repository instructions
require refreshing this five-method readout for future inference changes.

Frozen regression cohort: **112 inputs/20 independent families**, all104
inside-reuse inputs plus metadata-selected first4 DL families/both lengths.
All methods share species/alignment/map/NJ start/JC/ML/seed0/one worker/SPR5,
initialD=.1/L=.2/T=.1(DL T0),60s deadline. Default aioi500000 total allowance
(499971 search+<=28 diagnostics+1 dense final),100 rounds/K24; GeneRax retains
its own stopping/trial definition. GeneRax post-search history traceback and
aioi root support are off. ML DTL likelihood/rate fitting remains on.
This is a shared wall-ceiling comparison, not equal consumed work/time or
equal probability models. Whole process wall/RSS includes mandatory outputs.

**560/560 success**, all-five common and all-five-success denominators112.
Family-weighted normalizedRF: GeneRaxDL **.129993**, GeneRaxDTL **.098071**,
aioiDL **.133551**, aioiDTL **.104577**, aioiDTLX **.086614** (rounded table
values; exact estimates in summary). Family-weighted wall means approximately
.185/.192/.334/.347/1.130s respectively. DTLX etaMAE **.1716**, MSC truth
undefined. The fixed regression cohort/one timing repetition does not establish
held-out or universal superiority; recorded conditions do not control historical
load/temperature. Fresh timing epochs and5 serial rotating repetitions are
available. No1000-tip acceptance claim and no comparison of raw tool LLs.

Default filling run reused224 GeneRax results from this measurement session and
executed336 native commands at500000 cap. **Exact rerun:560/560 cache hits,
zero inference launches**, metrics/status/keys/timings unchanged. Native-only
cap changes correctly preserve GeneRax keys. A separate60000-cap panel imports
104 exactly matching archived DTLX runs, retaining55 partials; those results
are not reused for500000 cap. Earlier default GeneRax history-output timings,
preflight and all session/source/protocol snapshots remain preserved.

**15/15 cache/fairness regression tests** pass (initial aliasing bug and
subprocess-mock fixture failure repaired, logs retained). Post-timing independent
audit: **1120 DendroPy RF**,336 native schema/budget/monotonic trace,224 GeneRax
model/rate contracts,560 complete output inventories/commands/exact process RSS,
5 independent family means. Same audit checks the60000 panel separately.
Generated GeneRax family-file bodies are included in keys;224 early same-study
entries were copied into extended keys only after exact configuration bytes,
commands and full inventories matched, preserving the original entries.
Live32MiB killed-child monitor fixture retains RSS without killing its time
wrapper; actual missing/unavailable fixtures each retain all5 rows and no
inference. Native inference/build configuration and frozen binaries unchanged;
the previous native test evidence remains applicable, not claimed rerun here.
Native code/runtime never calls Python/GeneRax. The new runner uses Python stdlib,
with DendroPy/jsonschema only for optional development audit, validated macOS
monitor and JC protocol. Original21manifest files/22ZIP members unchanged.
See [standing report](five_method_comparison.md), [workflow](../benchmarks/generax/README.md#reusable-five-method-report)
and `docs/validation/fair-*.json`. No publication, remote creation or push.

## Root/inside topology plans and immutable state reuse (2026-10-13)

M3/M4/M6 replace repeated mapped-clade strings with exact interned structural
IDs and reuse postorder/layout dependencies across eta/length changes. Ordered
numerical operands remain unchanged; unordered clade identity matches the old
canonical key. Immutable shared F/raw B values and borrowed NNI terms avoid
vector copies, including across cache clear. Weak shape interning retains live
child identity and sweeps expired metadata above8192entries; that is a cleanup
threshold, not a live-metadata/RSS limit. Numeric4096entry/64MiB eviction uses
the legacy serialized-key charge to preserve floating operand provenance.
Plan/metadata accounting joins working_memory_bytes. Legacy optimized string/
copy and independent dense/full paths remain native; no CLI/model fallback.

Final Release/reference **28/28**, ASan/UBSan native **20/20** pass. Added
**160,300 checks/10,000 move-root-SPR-rollback sequences** compare exact
likelihood, operations/hits/clears/entries/bytes with legacy optimized path,
plus dense replay, eta/rates/detection/origin, lengths/reparse/label dependencies,
escaping/clones/lifetimes.29,313plan builds/10,787reuses/64clears observed.
Native reference/benchmark/test-off build finds no Python; cleared environment/
unavailable PATH80trial auto-DTLX returns expected exit6. Original21-file
manifest/22ZIP entries unchanged. No complete deployment/T-B01..08 audit claim.

Frozen47a3695, fresh seed2026121501,16independent families/104inputs. **208
equal60000-counted-allowance runs** (154success/54partial); **104science state/
tree/score/logical diagnostics/trace pairs exact**. Wall median ratio **.955933**
(~4.41% shorter); family geometric ratio **.953700**,95%CI **[.944216,.962804]**.
Same model/optimizer/shortlists/charges, MSC off, single Apple M2 Max/1thread/
serial primary. Operational backend/cache counters excluded from state equality.

**416equal2s portfolios/2138children** all return verified emitted states,
overrun0. Common predefined restart caps; startup/fits/search/final verification/
diagnostics/output/restarts/killed work charged, early convergence allowed.
Eta MAE **.241021→.239601**,95%delta CI **[-.003965,0]**. All-family normalized
RF **.116185→.116415**,CI **[0,.000689]**. Objective4/208improve,eta2/192improve,
RF1/208worse; others tied. Accuracy superiority is not established. Development
portfolio is not native graceful time-limit/resume; killed progress unavailable.
Same-count peak medians **6.477→6.984MiB**, same-time **6.406→6.930MiB**;
family mean increases.868/.833MiB with positive95%CIs. Metadata costs small-family
RSS; additional retired4MiB accounting excludes incumbent/active/context/transient.

38fixed kernels×2engines:68success/8timeout,all34common completed checksum/
fit counts/scientific diagnostics/root-eta states exact. Inside8species/1000tips
shortens~42%; root-profile50/1000balanced .912→.831s,peak521.328→420.797MiB.
Inside1000/1000balanced **10.102→10.921s** (slower),peak207.906→186.734MiB.
Root-profile512balanced grows193.188→221.766MiB. Root-profile512ladder,
1000balanced/ladder and inside1000ladder both30s timeout. No uniform large-scale
speed/memory advantage; larger cases have one measured sample after warmup.

1000tip CLI24processes:8verified partials/4timeouts/12depth-input failures.
Balanced8/50species fixed/ML return32search-trial states,all4pairs exact, but
branch updates consume the allowance and root_candidates=0. After recording
that limit, an up-front-frozen branch-off/fixed-rate root-only supplement6runs
returns4partials/2timeouts.8/50species root-candidate count32/root move1,
total33including dense final verification;both2pairs exact. Wall .437→.418s /
.697→.601s,peak396.141→395.203MiB /402.344→399.359MiB. Full root candidate
materialization still dominates memory.1000species/1000tips fixed/ML and
root-only both60s timeout. All deep1000ladders hit existing512Newick depth limit;
native kernels bypass it only as development input generation. Full inference
convergence,1000species/10000gene acceptance and native resource limits remain
unmet. Streaming root candidates,dependency updates,certification and independent
dense final verification remain scalability targets; timeout phase not measured.

Independent audit:2268contracts/budgets/monotonic traces,416selections,1248
DendroPy RF comparisons,118unique-state SciPy/archived dense-raw replays;max
errors1.18e-11(sequence)/1.82e-12(dense score).2452exact process RSS checks
including timeouts,416portfolio maxima,no missing;12returned1000tip contracts /
6exact large-state pairs.143source/12binary-library/416input/23original hashes
and286source snapshot members verified. Pre-scale null-diagnostic collector
fix preserves original protocol/snapshot and patch; engines/primary work unchanged.
Serial12extra profiles match unprofiled states; median root-eta ratio.7627,
root-scoring.6928,reconciliation.8798. See [results/reproduction](dtlx_inside_reuse.md).
No publication, remote creation or push.

## Exact DTL rate-trial reuse and memory (2026-10-13)

M4 retains the active trial backend and adds up to3 retired exact-rate backends
under a4MiB accounting cap. Up to512 non-incumbent scalar scores survive only
the same ordered mapped topology; branch/Q changes recompute sequence/prior.
No rate rounding, warm starts, optimizer/likelihood changes, skipped logical
trial charges or MSC regularization. M3 reuses recipient/extinction/Neumann
scratch and lazily builds the original dense hidden system only when required;
the same dense fallback remains. New rates still require dense certification.
The4MiB bound excludes the existing active/incumbent, shared context, transient
construction and allocator overhead, and is not a total-RSS bound.

Final Release/reference CTest **27/27**, ASan/UBSan native **19/19** pass.
New rate suite **1,026 checks/48 paired configurations** checks exact fitted
rates/eta/scores/evaluations/partial states, DL/DTLX, detection/origin/prior,
different-root replay, actual byte eviction, lazy dense and dense fallback.
Observed109 scalar hits/24 retired hits/9,779 evictions. Initial compile error
in a const/mutable pointer initializer list repaired; initial/final logs retained.
Reference/benchmark/test-off native build finds no Python, cleared environment/
unavailable-PATH80trial auto-DTLX returns expected exit6. Original21-file
manifest and22ZIP entries unchanged. No deployment/T-B01..08 completion claim.

Frozen de4797f baseline, fresh seed2026121401,16 independent families/104inputs:
**208 equal60000-counted-allowance runs** (180success/28partial), all **104
scientific state/tree/score/logical diagnostics/trace pairs exactly agree**.
Operational backend/cache counters change by design. Wall median ratio
**.949491** (~5.05% shorter); family geometric ratio **.951684**,95%CI
**[.938802,.966264]**. Single host Apple M2 Max/1thread/serial primary.

**416 equal2s portfolios/2119children** all return verified incumbents, overrun0.
Startup/initialization/fits/search/final verification/diagnostics/output/restarts/
killed work charged. Predefined common ascending checkpoint caps, early
convergence allowed. Eta family MAE **.279365→.278671**,95%delta CI
**[-.002083,0]**; all-family normalized RF **.054969→.054969**,CI[0,0].
Only1/208objective pair and1/192eta-error pair improve; RF all tied. Accuracy
superiority is not established. This remains a development emitted-result
portfolio, not native graceful time-limit/resume; killed intermediate state lost.
MSC controls have no eta truth and MSC regularization remains off.

20fixed kernels×2engines:38success/2timeout; all19common completed checksum/
fit-count/scientific diagnostic pairs exact. Actual rate-fit8cases shorten by
3.5..12.2%; cold-new-rate kernels have mixed speed results.1000balanced
rates13.748→14.091s;1000ladder both30s timeout. Native generator bypasses
existing512parser-depth limit; these are fixed workloads, not full1000-leaf
inference or1000species/10000gene acceptance. One supplemental native smoke
overlapped a128ladder kernel; both members remeasured serially, originals
preserved, extra2processes. Primary accuracy/speed runs unaffected.

External wait4 peak RSS includes every timed-out child; portfolio maximum is
over all attempts. Same-count medians **6.359→6.281MiB**, same-time medians
**6.320→6.281MiB**, family difference CIs include0.32balanced rate-fit grows
**5.813→7.750MiB** with saved backends;1000balanced cold rates falls
**264.844→203.141MiB** from lazy dense storage/copy elimination. Cache storage
can increase RSS despite its additional-byte cap. Memory missing0.

Independent audit:2300contracts/budgets/monotonic traces,416selections,1248
DendroPy RF comparisons,110unique-state SciPy/archived dense-raw replays;
max errors5.46e-12(sequence)/9.09e-13(dense scores),2367process RSS checks,
416portfolio maxima and1150retired-cap records.141source/12binary-library/
380input/23original hashes verified. Serial metadata-selected12extra profiles
match unprofiled states; median rate-fit ratio.9121,backend.8806,certificate.9880.
1000balanced kernel still spends37.11% in certificate and62.75% in inside
evaluation; small-family certificate1.30%,inside30.61%. Large certification
and root/inside reuse remain next targets, with native interrupted-state saving.
See [implementation/results/reproduction](dtlx_rate_reuse.md). No remote action.

## Sequence root-side and dependency reuse (2026-10-13)

M6 replaces serialized subtree keys with exact ordered child-token/branch-bit
tuples and non-recycled generations, and lazily retains root-side incoming/
sibling messages. Model changes invalidate numerical state; BEAGLE buffer-layout
changes invalidate its partials. Original complete root-path calculation remains
behind incremental=false. Normalization/operation order, M2 sequence math,
M3 DTL/X1 model and M4 optimizer/shortlists/evaluation charges are unchanged.
Metadata is linear in nodes; lazy numerical messages are O(nodes*patterns*cats).
Per-call linear dependency and depth path checks remain; no total-RSS limit.

Release/reference CTest **26/26**, ASan/UBSan native **18/18** pass; model suite
**77,874 checks**, including10,000 bit-exact root-side profile comparisons across
SPR/root/length/Q/ASRV/rollback, and targeted size/ID/label/sibling/endpoint
invalidation and observed reuse. Additional test's initial stale NodeId after
reparse was repaired; initial/final logs retained. Reference-off/benchmark-off/
test-off native build finds no Python; cleared environment/unavailable PATH
80-search-trial auto-DTLX returns expected exit6. Original21-file manifest and
22ZIP entries match. No new full deployment/T-B01..08 audit is claimed.

Frozen6b0ce77 baseline versus new build, new seed2026121301:16 independent
families/104 inputs (12 known-X1-eta families,4 MSC controls; NJ,100/500 sites).
**208 equal-counted-allowance runs (60000 total, incl final+diagnostics)** return
160success/48partial. **All104 tree/model/score/search/diagnostic/trace pairs
exactly agree**. Wall median ratio **.782989** (~21.7% shorter), family geometric
ratio **.742364**,95%CI **[.668611,.791598]**, single host/1thread/serial order.

**416 equal2s portfolios/2120 children**,2 timing replicates, all return verified
incumbents within allowance; recorded overrun0. Same predefined ascending trial
caps, initialization/final verification/diagnostics/output/restarts/killed work
charged to wall time. Known-eta family MAE **.260142→.248977**; all-family RF
**.094078→.093033**. Difference95%CIs **[-.025748,0] / [-.002833,0]** include0;
accuracy superiority is not established. Joint objective improves15/208 pairs,
eta error10/192,RF3/208; remainder tied. This is a common development CLI
portfolio retaining emitted results, not native graceful --time-limit/resume;
unemitted progress from killed children is unavailable. MSC has no eta truth.

36 fixed-work cases×2engines:68success/4baseline30s timeouts. All36 reuse cases
finish;32 common completed checksums/edge errors exactly match, tolerance1e-7.
1000balanced JC coordinate work **2.745→.632s**;1000ladder baseline times out,
reuse sample2.931s. Direct native trees bypass existing512 input-depth limit only
in the development generator. These are sequence kernels, not full1000-leaf
inference. Message storage can increase peak RSS (50/100balanced GTR+G4 fixed
work36.9→64.3MiB), while512ladder JC coordinate removes long strings and drops
73.8→22.1MiB. Streaming/memory limits/root-DTL/large dense setup remain pending.

Independent audit checks2251record contracts,416portfolio selections,1248
DendroPy RF comparisons and126unique-state SciPy/dense-archived replays;
max errors9.09e-12(sequence)/9.09e-13(dense score), plus139source/12binary-library/
380input/23original hashes. Serial metadata-selected additional12profiles match
unprofiled state/trace; outside ratio.258,native prepare.707. Initial contended
additional profiling is preserved and excluded. All raw outputs/failed setup/
timeouts remain. See [results/design/reproduction](dtlx_sequence_reuse.md).
MSC regularization stays off; no publication, remote creation or push.

## Opt-in timing and scale benchmarks (2026-10-13)

`infer`/`evaluate --profile-timing JSON_PATH` adds a separate opt-in steady-clock
wall profile. Nested inclusive/exclusive times, unwind counts and all-generation
backend/solve/cache/edge-path/matrix/partial/candidate counters never affect
likelihoods, ordering, convergence or trial charges. Default off. Protected
input/output collisions are rejected; existing sidecars require --force.
The CLI window includes normal output but excludes startup/exit, final teardown
and sidecar IO; external process wall includes them. No change to M2/M3 math,
M4 optimizer/search or MSC defaults. Native runtime remains C++20/BEAGLE/system.

Final Release/reference CTest **26/26**, ASan/UBSan native **18/18** pass.
Tests check disabled instrumentation, nested exclusive partition, exception
unwind, destroyed generation counters, unchanged likelihood, infer/evaluate
state/trace equality and path collisions. The first sanitizer attempt used
unsupported macOS leak detection; its log is retained, and supported
halt-on-error ASan/UBSan reruns pass after fixing a CMake string-policy issue in
the expanded evaluate contract. Reference-off/benchmark-off/test-off build
finds no Python; empty-environment/unavailable-PATH80-trial auto-DTLX returns
expected exit6 and a profile. Original21-file manifest and ZIP still match.

Frozen087d5fd versus current timing off/on completes **448 serial processes**:
84 archived metadata-selected inputs/30 families and20 scale inputs,3 methods
(312 CLI), plus68 fixed-work kernel cases,on/off(136). Source/binary/library/
input/original hashes and source snapshot are fixed before inference. CLI primary
has240 success/12 partial. Scale CLI has48 partial/6 depth-limit failures/6
30s timeouts, all retained. Deep1000-leaf ladders hit the existing512 nesting
limit; native kernels construct trees directly, without changing the parser.
The interrupted setup is preserved and65 common regenerated files byte-match.

**All100 returned input triplets have exactly equal trees/models/scores/search/
parameter diagnostics/traces**:300 returned outputs,200 directed pair checks.
Normal-family mean branch optimization time is **47.27%**, DTL/eta fit **21.81%**;
branch-minus-rate95% family bootstrap is **18.96..31.75 percentage points**.
Edge preparation occupies27.95%(outside18.28%,native preparation7.71%); global
finite-process certification is1.25% in this primary subset. Prioritize branch
outside/dependency reuse for usual workloads. Descriptive median disabled/old
wall ratio1.002595 and enabled/disabled1.008142 show small profiling costs.

Kernel124 success/12 timeout yields **62/68 exact checksum pairs** and full-edge
likelihood checks(max1.08e-9 versus BEAGLE,tolerance unchanged1e-7). At1000/1000
balanced, fixed branch work takes~.978s and initial+3backend rebuilds/3scores
~14.737s; the latter's certification share38.56% makes dense setup important
for large species trees. Workloads differ, and this is not complete inference.
Deep1000-leaf branch/rate/evaluate workloads can exceed the60s process cap;
the1000/1000 balanced CLI exceeds30s. Capped512 results may stop earlier than
256 results, so CLI timing is not a convergence/scaling-complexity proof.
Independent audits verify300 run contracts,100 windows/all-generation counters,
62 kernel counts and58 source/9 binary-library/328input/23original hashes.
No new SciPy full-score campaign or large-size acceptance is claimed. Memory
limits, deep parser support, root/DTL scaling, calibrated uncertainty, other
datatypes, checkpoint/resume and1000species/10000gene acceptance remain pending.
See [measurement/results/reproduction](dtlx_timing_scaling.md). No publication,
remote creation or push.

## DTLX computation reuse and speed (2026-10-13)

MSC regularization is on hold; local-MSC selection/guidance and eta penalties
are off in this comparison. M3's DTL/X1 probability kernel, copy factorial
convention, observation/ascertainment model, objective and M4's optimizer,
shortlists and trial accounting stay unchanged. M6 adds immutable shared species/
mapping/detection/origin/recipient/postorder configuration across rate backends,
DFS ancestry intervals, eta-independent leaf reuse and a separate dependency-
token cache for raw B versus channel-applied F. Operand order is retained.
Rate-dependent extinction/certificates/solvers/inside states are not shared.
F/raw caches are limited to4096 entries and64MiB accounted storage, with unique
tokens across eviction; this is not a total-RSS or --memory-limit guarantee.

The first prototype was correct but gave no clear inference speed advantage:
264 matched pairs had exactly equal trees/models/scores, paired wall median
.989758 and family geometric ratio.989050,95%CI[.976200,1.002010]; one pair used
one fewer evaluation. Its frozen source/binary/input/results and verification
are retained. Then redundant raw-cache work at eta0 was removed; exact libm
log-factorials are reused in the fixed context, and species-disjoint count
coefficients are exactly zero. Counts exceeding the observed mapping retain
original lgamma evaluation. This refinement changed neither model nor search.

Final Release/reference CTest **24/24**, ASan/UBSan native **16/16** pass.
The new test exercises38880 cache/dense score comparisons across54 rate
contexts, eta endpoints, roots/topologies/lengths/rollback, multi-copy detection,
origin, parent destruction and eviction, plus19 repeated one-species joins up
to20 copies beyond the lookup table. It observes104405 raw hits and54 clears.
Existing10k move tests and mathematical X1/DTL enumeration checks remain.
A separate reference-off native build compiles without finding Python and runs
80-evaluation auto-DTLX with cleared environment/unavailable PATH, returning
expected exit6. Native links remain BEAGLE/C++/system, with no Python/Rust/nwkit.
No new install/container or full T-B01..08 distribution audit is claimed.

The final engine/protocol/analysis/binaries/libraries are frozen before new
seed2026110101. **30 independent families,264 inputs,528 runs**, with archived
**d70679f** baseline versus `build-dtlx-reuse-final`, use identical total200000
counted evaluations including final dense verification and parameter diagnostics,
60s/1thread,SPR5/K24/all roots/100 rounds per started search. All cache-hit trials
are still charged. Serial method order rotates. **448 success/80 partial**, with
224/40 per method, no failures/timeouts/missing pairs; all partials remain in the
primary analysis. Max counted199999, max wall20.092s. A prior generation stopped
on a relative development-dependency path error; its archive is retained and the
same protocol/seed was regenerated before inference, using absolute paths.

**All264 pairs have exactly identical returned tree text, model, scores and
counted evaluations.** Known-X1 eta family MAE **.245258527 -> .245258527**,
RMSE.350875214 unchanged; all-family unrooted RF **.133409348 -> .133409348**.
MSC/joint has no defined native eta truth and is not assigned an artificial zero.
**Inference wall paired median ratio.964588** (~3.5% shorter), family geometric
ratio.958716 with95%CI[.940911,.977275] (~4.1%,CI2.3..5.9% shorter), CPU paired
median ratio.958261. Total wall650.573 ->618.761s. Peak RSS median6.20 ->6.79MB;
max23.95 ->24.76MB. This is a modest measured speed gain with preserved accuracy,
not improved eta identifiability or a claim that further ML search improves RF.

Fixed-work reconciliation-only8/32/50/128-species benchmarks use10 samples per
method/case with reversed order: time ratios.889/.703/.837/.860, exact checksum
match, peak RSS28.23 ->32.46MB. These are not128/1000-leaf complete inference.
Final independent validation passes **528** archived dense raw-score replays
(max3.64e-12),528 SciPy sequence checks(8.19e-12),1056 DendroPy RF checks,
schema/traces/budgets/MSC-off and all frozen hashes. Original21-file bundle,
22 ZIP entries, earlier studies and both optimization iterations are preserved.
No publication, remote creation or push. Dense finite-process certification,
whole-root scans, tree copies and sequence costs remain;1000-leaf inference,
calibrated eta/T/root uncertainty, dated/AA/codon/FreeRate/resume/traceback remain
unmet. See [implementation/results/reproduction](dtlx_computation_reuse.md),
`validation/dtlx-reuse-*.log` and final/prototype JSON records.

## Local MSC assistance for eta estimation (2026-10-13)

The requested next stage is implemented and compared under equal per-input
budgets. Native `--msc-eta proposal|regularized` is opt-in, DNA JC auto-DTLX ML
infer only. Unknown quartet coalescent lengths use the existing Exp(mean1)
prior; no numerical species length or ground truth enters inference. A
sequence-profile residual over the MSC discordance prior supplies an eta
anchor through a single-edge symmetric NNI approximation. It is explicitly
not an exact projection of family-rooted X1, an ILS rate, or an event posterior.

M3's probability kernel is unchanged. M4 adds an eta/rate optimizer start and
root/eta profile point, deduplicating identical D/T/L/eta states. Proposal mode
preserves ML. Regularized mode adds an explicit data-dependent quadratic term
`-strength*mean_sequence_information*surrogate_slope^2*(eta-anchor)^2` to all
tree/branch/root/parameter/seed/verification paths. Correlated window count does
not multiply precision. It reports a penalized criterion and separates the
term; it is not a complete Bayesian MAP or MSC likelihood integration.
Candidate shortlists retain the existing DTLX rules. Unsupported combinations
return3; partial results remain exit6. Default off keeps prior behavior.

Release/reference CTest passes **23/23**, ASan/UBSan native **15/15** on final
`build-msc-eta-v2`/`build-msc-eta-v2-sanitize`. Tests include an analytic exact-X1
quadratic-penalty optimum, interrupted fit/profile state restoration, duplicate
start evaluation-count equivalence, input invariance and zero precision with
uninformative data. Independent oracle checks36 JC profiles and6 raw archived
DTLX replays (max2.27e-13), hint/precision/penalty formulas, and the exact rooted
X1 versus unrooted NNI projection counterexample. Off mode exactly matches
archived d758f49 scores/model/tree/counts in X1/MSC/joint cases. Native eta
inference/profile/final replay works with cleared environment/unavailable PATH
and yields its expected80-evaluation partial. Links are native only; ordinary
reference-off configure does not find Python. No new install/container/full
T-B01..08 distribution audit; development references require archived baseline.

Development calibration has4 families/32 inputs/160 runs, strengths0/4/16/64,
and a prespecified eta-MAE/RF guard. Strength64 is frozen before new generation.
Offline calibration costs201.73s and is reported separately from per-family
inference. An initial prototype's identical optimizer start was found in code
review before heldout accuracy analysis. Its source/binary/interrupted cohort
are retained; the duplicate was fixed without changing prior/selection rules,
then calibration repeated and a new independent primary seed2026102301 used.

M6's comparison gives both methods200,000 total counted evaluations including
guide/search/final verification/parameter diagnostics, plus the same60s/1thread
allowance. **30 independent families,264 inputs,792 runs** all emit trees:
664 success/128 evaluation-capped partial, no failures/timeouts/missing pairs.
Partials are retained. All observed totals<=199,998. Baseline/proposal/regularized
success counts are219/221/224. Serial method order rotates across inputs.

Known-X1 truth in12 pure-X1/DTLX families gives family eta MAE
**.252718 -> .252994**, paired delta+.000277 with95% interval
[-.034515,+.036870], and virtually equal RMSE. Pure-X1 MAE improves
.203889 -> .164028, while DTLX worsens .277132 -> .297478. At true eta0,
MAE .083333 -> .142171; at eta.6 bias -.064441 -> -.331471.
**No general eta accuracy advantage is established**. Across264 inputs,
regularized RF improves5/ties253/worsens6; family mean RF .159351 -> .155241,
delta interval[-.014713,+.003391] includes0. Proposal has equal known-eta errors
and0 RF wins/261 ties/3 losses. Paired wall ratio medians1.025/1.027 for
regularized/proposal: no speed gain. MSC/joint eta is descriptive, not scored
against an invented ILS/X truth. Descriptive transfer/root changes show that
regularizing eta may move other parameters; they are not event-detection rates.

Fresh independent validation passes **792** dense archived raw-DTLX replays
(max1.82e-12),792 SciPy sequence checks(6.37e-12),1,584 DendroPy RF checks,
10,128 local JC profiles(4.10e-12), hint/precision/penalty/truth checks, schema,
monotone traces and all source/binary/library/input hashes. Original bundle21/21,
ZIP22/22 and four earlier frozen studies are preserved; prototype source
snapshots and binaries remain intact. External GPL MLMSC-II and Python are
development-only; no Python/Rust/nwkit/GPL native integration, publication,
remote repository or push. Full DTL+MSC inference, demographic estimation,
calibrated biological ILS/X separation, event traceback, other substitution
guidance, dated/AA/codon/FreeRate/resume and1000-leaf inference remain unmet.
See [implementation/results/reproduction](msc_eta_assistance.md),
`validation/msc-eta-*.log` and corresponding versioned JSON records.

## Local MSC diagnostics and candidate selection (2026-10-13)

The requested first stage is implemented: optional native **DNA JC DTLX** local
diagnostics (`--local-msc diagnostic`) and candidate selection (`select`), with
default `off`. Effective quartet coalescent lengths are unknown and integrated
under an explicit Exp(mean1) prior; numerical input species lengths are unused.
Sequence likelihoods are locally profiled on each of three unrooted quartets.
Normalized guide weights are not event or topology posteriors. Multi-copy
species use a recorded single representative; pure MSC is only a proxy there.

The global M3 likelihood/X1 kernel is unchanged. The M4 heuristic replaces the
exploratory four branch-refinement proposals with guide-ranked four, retaining
joint/sequence/reconciliation proposals and stall rescue. All acceptance and
final verification use the existing DTLX objective. Profiles count inside the
shared cap; no accuracy-preserving shortcut or MSC objective is claimed.
Main changes: `include/aioi/local_msc.hpp`, `src/research/local_msc.cpp`,
`src/search/nni.cpp`, and the CLI, plus native/oracle tests and study scripts.

Release/reference CTest passes **21/21**; ASan/UBSan native CTest **14/14**.
Independent exponential quadrature and 27 JC profile checks pass (max5.12e-13).
Off-mode scores, trees, model parameters and evaluation counts exactly match
archived DTLX on X1/MSC/MLMSC-II examples. Diagnostic mode preserves its search
result and objective. Unsupported combinations explicitly return3; small shared
caps preserve partial outputs. A cleared environment with unavailable PATH
runs native diagnostics; links contain only native BEAGLE/C++/system libraries.
Reference-off configure does not find Python. This tests current native
build/runtime independence, not a new full install/container/T-B01–08 audit.

Frozen source/binary/library records precede fresh seed2026101701 generation.
**26 independent families, 136 paired inputs, 272 runs** produce 229 success and
43 evaluation-capped partials, no failures/timeouts/missing trees. Main analysis
retains partials. Mean normalized unrooted RF, DTLX -> local selection:
X1 .042708 -> .042708; MSC .206001 -> .207438; MLMSC-II .175397 -> .175397.
Across inputs: **0 improvements / 134 ties / 2 losses**. The MSC paired family
delta .001437 has a 95% bootstrap interval [0,.003592]. Paired wall ratio median
1.006 overall (MSC1.018); **no accuracy or speed advantage is established**.
X1 eta MAE is unchanged at .223304. Guide selection is active: 2,431 additional
proposals over 2,240 rounds. It remains opt-in; diagnostic values do not calibrate
eta or separate biological ILS and transfer.

All272 returned scores pass fresh dense archived-DTLX replay (max1.82e-12),
272 independent SciPy sequence checks (1.46e-11), 544 DendroPy RF checks, and
2,664 local JC profile checks (3.64e-12). Priors, guide normalization, shared
caps, monotone traces, and frozen source/binary/input hashes pass. Post-hoc
audits retain the primary comparison: both32-leaf RF losses are capped; granting
the 4,560 profile evaluations in addition restores baseline RF and objective in
those two cases. It does not establish a selection benefit at equal cost.

M6 diagnostic-only scaling at32/128/1000 leaves and100/500 sites completes18
runs. At1000 leaves,16 windows/500 sites take median .0721s, maximum RSS13.5MB;
288 additional independent local profiles pass. Global1000-leaf DTLX inference,
all-window scaling, population inference, multiple-copy coalescent likelihood,
HKY/GTR/ASRV guidance and calibrated eta estimation remain unverified/unimplemented.
M5 and other previously unsupported production commands remain unmet.

Builds use new `build-local-msc`/`build-local-msc-sanitize` prefixes. Original
bundle21/21, ZIP22/22 and prior frozen studies/binaries remain preserved;
Python and external GPL MLMSC-II are isolated development tools. No Python,
Rust, nwkit or GPL code is added to native runtime; no remote creation or push.
See [scope, commands, comparison and reproduction](local_msc_guidance.md),
`validation/local-msc-*.log` and corresponding versioned JSON summaries.

## Unknown branches and joint coalescent research extension (2026-10-12)

The authorized sequence of research stages is implemented and validated:
unknown-coalescent-edge MSC, then DL+MSC, then DTL+MSC. These are separate,
development-only C++20 targets, not a completed production milestone or a
replacement of the original DTLX specification. Original bundle/ZIP preserved.

Unknown-edge MSC discards input lengths and integrates a normalized finite
16-point branch prior, with prespecified exponential means .1/1/10. A fresh
48-genealogy/192-input cohort completes **960/960 runs**. At eight species/100
sites, mean1 reduces RF .3000 -> .2333, but its paired pooled interval includes
zero; mean.1 gives .2417 with an interval below zero in that condition. At 500
sites the unknown-prior differences all include zero. Effects depend on prior;
no demographic inference or general superiority is established. Independent
dense prior calculations pass108 rooted scores (maximum log error2.31e-13).
True-length removal invariance passes. Canonical child ordering adds Newick
serialization invariance without changing any of the 48 archived prior vectors.

`aioi_coalescent_model` evaluates rooted genealogies in population trees,
including multiple/empty samples and joint nested founder conditioning.
`aioi_locus_coalescent_model` couples it to founded-locus D/L/T histories. DL is
the exact T=0 restriction; D=T=L=0 recovers MSC. Complete detection, fixed dated
species times, fixed population-size scale and fixed locus rates are explicit.
No copy-number hemiplasy or gene-time/sequence integration is claimed.

An exact finite event-stopped lattice provides a reference. The continuous
backend samples exponential histories without an event-count cap, integrates
gene topologies/labels per history, and reports Monte Carlo error. Resource
overflow aborts the whole calculation; no history/sample is censored. An
unrepresented numerator fails exit5 rather than asserting true zero likelihood.
Continuous scoring permits 2..8 species/<=8 genes, subject to resource limits;
inference enumerates all rooted topologies for <=4 genes and fits JC branches
locally. Unsupported configurations return3. Nonzero root stems are unsupported.
Research output records fixed parameters, input hashes, count mass and event
expectations, with existing-output protection. It is not the production run
schema or checkpoint/resume contract. Main `aioi` dated inference remains
unsupported; M5 and general large-scale product integration are still unmet.

Independent dense founder checks pass51 gene topologies (maximum probability
error4.44e-16). Finite DL and DTL each normalize56 gene topologies to independent
count Markov calculations (errors2.78e-17/6.94e-17); T=0, no-event MSC, transfer
recipient/repopulation, labels and extinction/lattice convergence pass.
Continuous analytic birth/death tests include32,768 draws. A separately written
simulator verifies **80,000 histories** across DL/DTL × two/three species;
maximum combined count/topology deviations are3.36/1.43 standard errors.
Twelve generated inference inputs pass independent sequence/reconciliation
replays (sequence error2.27e-13); four-gene examples enumerate all15 rooted
topologies. These are model/CLI validations, not superiority studies.

Release/reference CTest passes **18/18**, final ASan/UBSan native CTest **12/12**.
Native builds/reference-off configure do not search for Python. New DTL+MSC
scoring runs with cleared environment/unavailable PATH and native-only links.
Python NumPy/SciPy/msprime remain optional development oracles/study tools,
behind `AIOI_ENABLE_REFERENCE_TESTS` for CTest. No Python/Rust/nwkit native
dependency, external GPL/AGPL code integration, remote creation or push.

Archived source/binary/input/result records are verified against their frozen
Git versions, with 51,370 expanded-study and530 unknown-study hash entries.
Original bundle21/21 and ZIP22/22 byte checks pass. Current joint-validation
full source/binary/library/input hashes pass. Unknown-demography joint DL/DTL,
rate estimation, incomplete detection, larger searches and fair DTLX accuracy
comparison remain pending. See [results and reproduction](coalescent_integration_evaluation.md),
[model](coalescent_integration_spec.md), and `validation/locus-msc-*.log`.

## Expanded comparison completed (2026-10-12)

The next research task is complete: a prespecified fresh cohort increases each
shape/interval cell from 2 to 10 independent genealogies. On **120 genealogies,
480 inputs, six methods**, all **2,880 executions** produced verified outputs:
2,863 success and 17 evaluation-capped partial results, with no failure/timeout.
Partials remain in the main estimates; completion-only sensitivity is separate.
The production likelihood and search code were unchanged.

MSC sum lowers eight-tip normalized unrooted RF versus the matched sequence
control: **0.2817 → 0.1817** at 100 sites and **0.1517 → 0.0967** at 500 sites.
Pooled paired genealogy CIs exclude zero for those differences. Four-tip
improvement versus sequence-only is not reproduced. The eight-tip 500-site
DTLX comparison includes zero, and root maximization/summation have small
differences; uniform superiority is not established. Only MSC knows the true
coalescent branches, so this is not an unknown-demography benchmark.

Independent validation checks **5,760** rooted/unrooted RF distances, **960**
fixed-final-parameter aioi reevaluations (maximum error 9.10e-13), **480** GeneRax
JC scores, and **120** dense MSC probabilities (maximum log error 4.32e-13).
All input/source/binary hashes, traces, roots, and budgets are verified.
The external GeneRax 2.1.3 source remains isolated, rebuilt with optimized C/C++
kernels and assertions; no external code is linked or shipped in aioi.

A post-study fixed-parameter audit tests 2,880 alternative returned trees. Five
input/model fits miss higher-scoring candidates, all with the same unrooted RF;
this does not establish global optimality or completely separate search from
model preference. Positive fitted transfer propensities remain common under
true T=0 and are not called transfer-event detection.

[Full results, figures, evidence and limits](msc_expanded_comparison.md).
At this checkpoint, alternative-candidate parameter profiles and dependence on
known coalescent lengths were open. The newer section above records the
unknown-edge study and initial joint coalescent research implementation.

## Resumed work at the repository root (2026-10-12)

The implementation now lives in `/opt/benchmark/user/repos/aioi` under local Git management.
The source import and unchanged 21-file specification bundle were verified; the
original workspace remains intact. See [handoff](development_handoff.md) and
[migration record](validation/repository-handoff.json).

Development-only CMake targets build the independent MSC probability and search
tools with `AIOI_BUILD_BENCHMARKS=ON`. A matched sequence-only control, explicit
evaluation/time caps, and output preservation were added. The targets are neither
installed nor invoked by the production CLI. Native builds still need no Python,
Rust, or nwkit. Release and ASan/UBSan CTest each pass **8/8**; the new native
contract checks analytic triplet root probabilities, the control, partial results,
overwrite rejection, and unsupported copies.

The interrupted four/eight-species comparison is complete: 24 independent
genealogies, 96 inputs, **288 successful executions**, no partial results.
Source/binary/input hashes and objective/root/budget invariants were checked.
Independent dense MSC calculations agree on all 24 fresh genealogies within
1.96e-14 in log probability; analytic/normalization and 20,000-draw sampling
checks also pass. [Full comparison and limits](msc_search_evaluation.md).

Known-coalescent MSC reduces mean unrooted RF in the sampled eight-tip conditions;
root maximization and summation return identical unrooted topologies here. Pooled
family-bootstrap sensitivity intervals include zero; general superiority is not
established. This is a single-copy topology prior with known demography, not a
gene-time-integrated sequence likelihood or a DTL+MSC product. Additional families
and matched DTL/DTLX/GeneRax comparisons remain required for adoption.

## Previously verified implementation

As of 2026-10-12. Specification v0.3.0, software 0.1.0-dev. The first **DNA,
undated, 50-species/100-sequence CPU baseline** is implemented and measured.
The follow-up adds continuous branch optimization, SPR/all-edge root search,
and an actual independent DL/DTL accuracy comparison against GeneRax 2.1.3.
The ML follow-up estimates DNA/ASRV, shared DTL and X1 parameters and adds
verified single-edge branch likelihoods, transition reuse and broader candidate
refinement. An additional native sequence-only internal start retains the input
result and its parameter state, with a shared evaluation cap. The final separate
frozen held-out comparison is complete: 64 independent families, 1152/1152 runs.
An expanded frozen study adds 122 histories/338 inputs/1068 runs; it exposes
GTR/ASRV, sampling and scaling weaknesses, including six size-condition timeouts.
The optimization revision adds dependency-keyed sequence and reconciliation
reuse, exact zero-transfer postorder solves, certified tree-operator iteration
with same-equation dense fallback, analytic branch derivatives, coupled DNA
optimization, cached Gamma mixtures and adaptive secondary-start work. The final
source/binary were frozen before generating a fresh comparison cohort (seed
20261047): 68 histories, 140 inputs, 618 commands; 613 success and five archived-
version timeouts. All 140 optimized primary inputs succeeded, including four
50-species inputs. GTR/Gamma runtime improves; short-sequence accuracy and
32/50-species runtime versus GeneRax still prevent a general superiority claim.
This does not complete all milestones or the full specification. The downloaded
original bundle's 21 SHA-256 entries remain unchanged.

| Milestone | Actual status and limits |
|---|---|
| M0 | Local C++20/CMake, input validation, docs and tests done; remote CI pending. |
| M1 | DNA JC/HKY/GTR, Gamma/+I, CPU BEAGLE and independent pruning verified. Native local ML estimates applicable DNA/ASRV parameters, with GTR scale anchor, explicit bounds and boundary flags. Single-edge spectral branch trials match full BEAGLE and the two-tip JC analytic maximum. AA/codon, FreeRate and global optimality remain pending. |
| M2 | Undated DTL core, sampling, origin, ascertainment and label scaling locally verified. Dense reference retained; linear recipient aggregation, exact DL postorder and checked Neumann/dense DTL solvers verified locally, including 50-species cases. |
| M3 | Native inverse X1 with actual undated DTL agrees with all-latent-tree oracle through 6 leaves. Production never enumerates H. Dated X1 integration and all-H checks through five leaves are recorded in the 2026-10-14 section. |
| M4 | NNI/SPR, bounded branches, all-edge roots and per-family ML D/L/T/eta implemented, including coupled T/eta simplex, eta-only backend reuse and an explicitly budgeted eta=0 incumbent plus positive-eta input start; fixed-model warmup then alternating ML. Bounded simplex/Brent and several starts address correlated rates. Joint/sequence/reconciliation/exploratory candidate union and candidate root scans are heuristic. Dependency-keyed BEAGLE/native partials and bounded reconciliation F caches are now verified against full recomputation in 10,000 moves/rollbacks. Coupled DNA BFGS, initial DNA fitting and post-convergence stall refinement are implemented. A fixed-phi probe skips redundant secondary topology basins; optional full starts with less remaining work than the primary needed are explicitly skipped if the probe has no gain. Conditional slices are not optimized profiles or confidence intervals. In-place move logs, traceback and full output/checkpoint contract pending. |
| M5 | DNA dated DL/DTL/DTLX evaluate and bounded ML infer implemented; ODE, full node ages, finite stem, time normalization, epochs and half-step final verification. Native/reference evidence and numerical/scaling limits are in the 2026-10-14 dated section; no general calibration or maximum-size claim. |
| M6 | Historical 50/100 timing retained. Pilot, first ML and final multistart studies completed; 64-family final study improves aggregate DL/DTL accuracy/runtime. Expanded 122-history/338-input/1068-run study covers sites/rates/starts/GTR/Gamma/sampling/16–50 species: 1061 success, one partial, six size timeouts. GTR/ASRV/sampling accuracy and large-scale runtime weaknesses prevent a general superiority claim. DTLX superiority, maximum target sizes, other datatypes, parallelism, maximum-size scaling and resume remain unestablished/pending; the optimized solver/cache revision has separate current correctness and frozen comparison evidence below. Its 140 primary inputs all succeed; universal precision/runtime superiority remains unestablished. |
| M7 | Local relocatable DNA evaluate/infer smoke passed with cleared environment/PATH. Clean OS, other platforms, all models, full commands and distribution acceptance pending. |

| Requirement | Evidence / limitation |
|---|---|
| RQ-01/02 | Exactly one fixed rooted species tree and one initial gene tree; species tree is never optimized. |
| RQ-03/04 | Full alignment/tree/mapping consistency; paralogs permitted and factorial label scaling tested. |
| RQ-05 | Actual D/T/L undated and finite-time dated summed likelihoods. |
| RQ-06 | Normalized nonoverlapping X1 only, not a causal/full ILS claim. |
| RQ-07 | Quality priority/BUSCO input validation, exact rho=0/1, actual sampling and E/E_ext implemented. No loss posterior/traceback output yet. |
| RQ-08 | DNA numerical models only; AA/codon syntax does not imply likelihood support. |
| RQ-09 | Typical 50/100 CPU baseline measured; 1000/10000 goal unverified. |
| RQ-10/12 | Native C++20, aioi/aioi_core and audited BEAGLE CPU subset. Local macOS arm64 only. |
| RQ-11 | NNI/SPR, continuous branches, all-edge roots and local ML model parameters. Three largest first-pilot same-model counterexamples are matched/exceeded by the new fixed search; global optimality is not established. Held-out search diagnostics are separate. |
| RQ-13 | MIT project/CPU subset; provenance-noted upstream resource benchmark excluded. Other-target audits pending. |
| RQ-14 | CLI evaluate/infer and minimum JSON schema available, explicitly baseline-partial. No fake traceback or completed marker. Resume/quality subcommand pending. |
| RQ-15 | Explicit dated time normalization with original-unit rates; no coalescent-to-time conversion. Constant and experimental substitution-exposure undated models are distinct explicit choices. |
| RQ-16/17 | Objective is log_sequence+log_summed_reconciliation, including ascertainment exactly once; no surrogate weight or dummy score. |
| RQ-18 | At most 9 raw B calls per observed internal node; virtual clade scaling and latent denominator tests pass. Dense reference is retained; exact DL and certified Neumann/tree-operator DTL accelerations are tested through 50 species, not the maximum target. |
| RQ-19/20 | No nwkit/binding/product Python/Rust. Development oracles opt-in only. Local installation is not full T-B03/04 acceptance. |
| RQ-21 | aioi/aioi_core, include/aioi/, namespace aioi, AIOI_ options, separate software/spec/schema versions. No stable external SDK. |

## Optimization revision: current correctness evidence

- Native Release build, **67,535 numerical checks** and CTest **7/7 passed** ([check count](validation/optimized-final-model-tests.log)): [build](validation/optimized-final-build.log), [tests](validation/optimized-final-ctest.log).
- 10,000 deterministic SPR/root/length changes and rollbacks compare cached versus full BEAGLE, cached native edge profiles versus full BEAGLE, and cached X1 F values versus dense uncached recurrence. Q/Gamma changes and node-ID/buffer reassignments are included; matching negative infinity is checked as zero probability.
- Analytic edge gradients/Hessians agree with central finite differences. Coupled BFGS reaches correlated/bounded analytic optima; 80 interrupted DNA fits restore independently re-evaluable Q/Gamma/I and respect the cap.
- Fifty-species tests compare certified Neumann solves with pivoted dense LU, including a conservative-bound dense-fallback case and tiny crown-origin probabilities. The normalized probability model and ML bounds are preserved.
- Cached Gamma mixtures match full log-sum-exp, including finite probabilities below linear floating-point range and explicit derivative-free fallback. Every command performs a fresh **uncached** final BEAGLE and dense reconciliation verification. [Numerical policy](model.md#exact-numerical-accelerations-2026-10-11).
- Sanitizer and Python-oracle follow-up logs: [ASan/UBSan](validation/optimized-final-sanitize-ctest.log), [optional reference tests](validation/optimized-final-reference-ctest.log). ASan/UBSan **7/7 passed** with halt-on-error; optional mathematical reference CTest **8/8 passed**. All precede the final performance freeze.
- Local relocation with cleared environment and `PATH=/nonexistent`: [record](validation/optimized-final-relocation.json), [actual infer](validation/optimized-final-relocated-infer.json). This remains local smoke, not full clean-OS acceptance.
- Original package: [21 manifest and 22 ZIP-byte checks](validation/optimized-final-preserved-spec.json). The old frozen binary and previous studies are preserved.


## Final frozen optimization comparison

[Full condition report](accuracy_generax_optimized.md), seed **20261047**, frozen
before data generation: **68 independent histories, 140 inputs, 618 serial
commands; 613 success, five timeout, zero partial/ordinary failures**. All five
timeouts belong to the archived version. The optimized primary implementation
succeeds on **140/140 inputs**, including **4/4 50-species inputs in 17.9–24.1 s**;
the archived version times out on all four of those plus one 32-species input.

GTR and GTR+G4 RF means match both comparison tools on these six-family strata.
Paired wall ratios optimized/archived are **0.2390/0.2813**, and optimized/GeneRax
are **0.5418/0.8055**. Thirty-two-species optimized/archived ratio is **0.1963**
on the three complete pairs; the old timeout is separately retained. New/Gen
ratios are **1.2961/1.5093** at 32/50 species, so those remain slower than GeneRax.
Short 50-site scale-.3 RF means **0.1633 vs 0.1233** favor GeneRax. Eleven inputs
lose unrooted accuracy; no universal precision advantage is established.

Independent evidence: **1226 RF checks**, **441 fixed-parameter re-evaluations**
(max joint-score difference **7.28e-12**), **313 SciPy sequence checks** (max
**8.74e-11**), schemas and monotone traces pass, repeated tree bytes match.
There are **0** better GeneRax trees under native fixed final phi across the
checked candidates; fourteen zero-probability candidates remain explicit. This
does not prove a global optimum or show that other parameter/branch fits cannot
improve. Sampling, X and optional-start ablations retain unfavorable results.
Additional-start overhead and one-family rate/root identifiability remain limits.

The intermediate optimization study (seed 20261031) is preserved in
`generax-optimized-heldout/`: 610 success/four optional-start partial/four old
version timeout. It was development evidence for the finalized Gamma kernel and
optional-start budget policy, and is not reused as an unseen test for this binary.
The older expanded cohort was also used for development regressions. The final
cohort was not tuned after inspecting its inference outputs.

Logs: [freeze](validation/generax/optimized-final-freeze.log),
[generation](validation/generax/optimized-final-generation.log),
[serial comparison](validation/generax/optimized-final-comparison.log),
[independent verification](validation/generax/optimized-final-verification.log),
[analysis](validation/generax/optimized-final-analysis.log).
Frozen binary: `install-optimized-final/bin/aioi`, SHA-256
`62a9812e180cdbce5370123a987f7a848c0b2ee33888829198aa3296c9e3674c`.
Inputs, full simulation/rejection histories, source snapshot, raw commands,
results, allocation diagnostics and SHA manifests are in
`benchmarks/results/generax-optimized-final-heldout/`.

## Archived baseline checks

The following checks describe the earlier frozen multistart implementation;
current optimized-code evidence is above.


Local host: Apple M2 Max, macOS arm64, AppleClang 21.0.0, CMake 3.31.8.
CPU BEAGLE 4.1.0 PRE-RELEASE, immutable source commit
615c85312953c7febffc0d79b213d060e5302412, generic CPU double, effective threads=1.

- Release CTest **7/7 passed**: numerical model/search/ML tests (**15,825 checks**),
  input tests, three syntax fixtures and CLI/analysis contracts.
  Logs: [final ML build](validation/ml-multistart-build.log),
  [CTest](validation/ml-multistart-ctest.log),
  [numeric checks](validation/ml-multistart-model-tests.log). Earlier checks remain historical evidence.
- ASan+UBSan instrument both aioi and BEAGLE targets; **7/7 passed**, no reported
  sanitizer errors under `UBSAN_OPTIONS=halt_on_error=1` and
  `ASAN_OPTIONS=halt_on_error=1`. [Final ML log](validation/ml-multistart-sanitize-ctest.log).
  The follow-up exposed and fixed a signed-shift UB in the generated BEAGLE
  resource-flag mask; previous recoverable runs alone did not establish absence
  of hidden sanitizer diagnostics.
- Native sequence tests: Q/P conventions, uniformization/analytic JC exponential,
  conditional-mean Gamma including shape boundaries, +I weighted mean, ambiguity,
  compression, repeat scalers, re-root invariance and independent scaled pruning.
- Actual DTL tests: one-species labelled pure-birth mass through 6 copies,
  supercritical rejection, minimal extinction fixed point, sampling monotonicity,
  at-least-one mass across copy counts with an analytic geometric tail bound,
  zero-DTL analytic cases and X1 three-leaf probabilities.
- Native inverse DTLX vs independent forward K and all latent H: 1–6 leaves,
  4 eta values including 0/1, paralog/species mappings and incomplete detection.
  These are small-tree checks, not all parameter/scale acceptance tests.
- NNI/SPR neighbors preserve labels/connectivity/parents and match full pruning;
  all 2n-3 root positions preserve reversible sequence likelihood, unrooted
  input edge lengths are retained, and joint root search recovers an analytic
  species-concordant case. Continuous branch coordinates match the two-tip JC
  maximum within the objective tolerance. Budgets 1–120 retain the actual best
  returned score without regression; distant six-tip SPR cases preserve binary
  connectivity. Output overwrite remains explicit.
  This archived build had no partial/reconciliation cache; the optimization revision now tests those caches on copied-tree moves and rollback.
- ML checks: single-species conditioned three-copy likelihood reaches its analytic
  maximum; nucleotide frequencies reach the multinomial maximum; actual estimated
  GTR/Gamma/+I scores match independent pruning. Correlated-quadratic simplex,
  scalar endpoint/interior optima and interrupted fits are tested. Budgets 1–80
  preserve a matching best parameter/model/score state. Transition invalidation
  across Q, ASRV, roots and branch lengths is independently checked. One-tip CPU
  BEAGLE allocation now reserves the required extra internal buffer (tested with
  assertions and sanitizers enabled). No model-identifiability guarantee follows.
- Internal sequence-start contract: input-start objective exactly matches the
  off-mode result; the returned state never regresses and the total trial cap is
  shared. Full final fixed-parameter re-evaluation separately checks restoration
  of the selected start's model. Warmup is capped at five rounds to avoid delaying
  parameter updates on slowly improving branch coordinates. Short sequence-start
  budget exhaustion is diagnostic; an incomplete joint start returns 6.
- Optional Python Fraction oracle separately passes **4,280** abstract channel
  cases. [Log](validation/baseline-reference-ctest.log). Native builds keep
  AIOI_ENABLE_REFERENCE_TESTS=OFF and do not search for Python.
- Pinned compiled BEAGLE source closure: 20 upstream files checked against the
  archive plus generated overlays; provenance-noted benchmark code/API excluded.
  [Current manifest](validation/beagle-search-built-files.json),
  [linkage](validation/baseline-linkage.log). No -march=native or GPU plugin.
- Installed libraries load from a changed /private/tmp prefix under env -i and
  PATH=/nonexistent. DNA evaluate and nontrivial infer succeed. This is a local
  relocation smoke, not a machine without developer tools or full T-B03/04.
  New search also installs under `install-search` and runs from a changed prefix
  under PATH=/nonexistent, with libraries loaded from that prefix; see
  [new infer](validation/search-relocated-infer.json) and
  [new loaded libraries](validation/search-relocated-libraries.log).
  [Evaluate](validation/baseline-relocated-evaluate.json),
  [infer](validation/baseline-relocated-infer.json),
  [actual loaded libraries](validation/baseline-relocated-libraries.log).
- Final multistart ML also runs after relocation with PATH=/nonexistent and only
  the installed libraries. It performs actual rate estimation and selects an
  improving alternate start: [record](validation/ml-multistart-relocation.json),
  [inference](validation/ml-multistart-relocated-infer.json),
  [loaded libraries](validation/ml-multistart-relocated-libraries.log).
- [Original specification hashes](validation/ml-multistart-preserved-spec.json): 21/21
  match. Earlier M0 evidence remains under validation/m0-result.json and related
  logs; it describes that earlier validator-only build, not the current backend.

## First performance evaluation

See [measured results, method and limits](performance_first.md) and the immutable
workload/result files under benchmarks/results/first-50x100-final/. This first
baseline uses DNA JC+G4, fixed D/T/L/eta, 1000 sites, compressed pattern count
reported from the real input, 1 effective CPU thread, and full recomputation.
This is historical evidence for the earlier coarse-NNI/fixed-root implementation,
not a timing measurement of the new search. No AA/codon/dated/large-scale speed
claim is made.

## First GeneRax accuracy comparison

See [full results and limitations](accuracy_generax_first.md). Independent
AsymmeTree 2.3.2 generates 24 families (12 DL/12 DTL), each with 8 species and
6–24 observed genes, with complete D/T/L and species histories. Identical NJ
initial trees and 100/500-site JC alignments go to all tools. aioi DL/DTL/DTLX
(fixed eta=.1) and GeneRax DL/DTL fixed/ML produce **336/336 successful runs**,
no failed/partial result exclusion. GeneRax source is unchanged, tag 2.1.3 and
recursive submodules fixed, assertions enabled (-O3), MPI disabled.

DendroPy independently agrees on **768 RF comparisons**. All 144 aioi final
trees re-evaluate within **1.82e-12**; run schemas and monotone traces pass.
96 GeneRax fixed-rate records match settings. Bootstrap intervals are calculated
per condition over 12 independent families, without treating paired lengths as
independent. Quartets/root errors are also saved. Model definitions/searches
differ; raw scores never rank accuracy.

Results vary by condition. On DTL/100 sites, mean normalized unrooted RF is
0.114 for aioi DTL versus 0.151 for GeneRax DTL ML; on DTL/500 sites, it is
0.069 versus 0.064 (GeneRax fixed DTL is 0.012). No general superiority is
established. Same-aioi-model cross-evaluation identifies **20 of 144** aioi runs
with a better GeneRax candidate, maximum objective improvement 7.312, confirming
remaining search/branch-optimization gaps. Event precision/recall, sampling/ILS,
AA/codon, larger scales and full model estimation are not validated by this pilot.

Logs: [comparison](validation/generax/comparison.log),
[verification](validation/generax/verification.log). Data, commands, dependencies,
binary/source checksums and source snapshot are under
`benchmarks/results/generax-first/`; reproduction scripts are
`benchmarks/generax/`. GeneRax/AsymmeTree and all benchmark dependencies are
external development tools under `.bench-deps`, never product dependencies.

## Archived frozen ML/multistart comparison

See [results and fair-comparison limits](accuracy_generax_ml_multistart.md).
The first frozen ML experiment (seed 20261015, 64 families, 1920 runs) showed
2.29x aggregate speed but no accuracy advantage, and 10 same-aioi-model candidate
counterexamples. It is preserved in `generax-ml-heldout/` and was then used for
development diagnostics, not as final evidence for the changed implementation.
The native internal sequence start improved both primary search-loss examples.

The changed implementation and protocol were frozen before a second independent
64-family cohort (seed 20261017). Same input files and one CPU worker, nominal
SPR radius 5, and all three method orders are used in three repeated timings.
Both tools estimate shared per-family D/L/T; JC has no substitution parameters.
On the prespecified regime-matched DL/DTL comparison, mean normalized unrooted RF
is **0.03961 vs 0.04636** for GeneRax, paired difference **-0.00675**
[95% exploratory family-bootstrap interval **-0.01406, -0.00042**].
The paired geometric mean wall ratio is **0.74154** [**0.68836, 0.79898**],
about **1.35x faster** overall. Individual cases still lose; the DTL/100-site
timing interval includes parity. This is not a general-platform or all-model claim.

DTLX RF difference is -0.00102 [-0.01022, +0.00798], without demonstrated accuracy
advantage, and wall ratio 1.09247 [1.00312, 1.19057], about 9% slower overall.
In particular, DL/100 sites is worse with DTLX. The CLI keeps explicit model
selection; it does not silently substitute DL/DTL for DTLX to claim a win.

Final **1152/1152** runs succeed, with no partial/failed exclusions. Independent
DendroPy agrees on **2304 RF comparisons**; **768** fixed-final-parameter output
re-evaluations agree within **9.10e-13**. All schemas and monotone best-state traces
pass; all repeated tree bytes match. Scoring 256 GeneRax trees under the same final
aioi parameters finds **0** better external candidates (two zero-probability
candidates retained explicitly). This limited candidate set does not certify a
global optimum. DTL recipient definitions differ between tools; models, domains,
solver/search budgets and stopping criteria are documented, and raw cross-tool
joint LLs do not rank accuracy. No ILS/X1 simulation, incomplete detection,
AA/codon, dated or larger-scale biological comparison was performed in that cohort.

Logs: [final comparison](validation/generax/ml-multistart-heldout-comparison.log),
[verification](validation/generax/ml-multistart-heldout-verification.log),
[analysis](validation/generax/ml-multistart-heldout-analysis.log). Complete raw
inputs/histories, commands, pinned environment, binaries/source hashes, source
snapshot and results are in `benchmarks/results/generax-ml-multistart-heldout/`.

## Archived expanded frozen comparison (2026-10-11)

That expanded study used the unchanged multistart frozen binary
`install-ml-multistart/bin/aioi` (SHA-256 `5be493774476d49a43326b70c22457685697ef36db8d1eb1f80dd77f3af62d55`).
New development-only benchmark drivers evaluate **122 independent histories,
338 inputs, 1068 serial commands**: 1061 successful, one evaluation-budget partial,
six aioi timeouts, no ordinary failures. Both primary tools receive the same inputs,
regime-matched DL/DTL ML, one effective CPU worker, SPR radius 5 and a 60-second
whole-command limit. Baseline NJ inputs have four balanced timing repetitions;
other stress inputs have one timing measurement. All incomplete cases remain in
the inventory, with completion/output denominators and right-censoring reported.

New conditions: JC 50/250/2000 sites at scales .05/.3/1.2; six D/L/T-rate profiles;
random starts and sequence-start/DTLX ablations; JC+G4, GTR and GTR+G4; 16/32/50
species; Bernoulli rho=.6 copy detection. The primary missing-detection comparison
withholds rho from both tools. A separate aioi known-rho diagnostic supplies extra
information and is not included in claims against GeneRax. GTR sequences use
AsymmeTree's unmodified CUSTOM/PAML parser, because its dedicated 2.3.2 GTR
constructor has inconsistent arity/frequency handling; actual Q and parameters
are asserted and retained. Continuous Gamma(shape .4) is approximated by G4
conditional means in both tools; GeneRax uses explicit +FO for ML frequencies.

**Expanded conditions do not support universal superiority.** Baseline JC/250 sites
has mean normalized RF .03064 versus GeneRax .04634 and wall ratio .72678, but GTR
has .04381 versus .03339 / ratio 1.95728, and GTR+G4 .05397 versus .03611 / ratio
3.63349. High-transfer and missing-detection mean RF are also worse. These strata
are small and exploratory, with family-paired intervals and no multiple-testing
claim; DTL recipient definitions and optimizer bounds/stopping rules still differ.

At 32 species aioi completes 4/6 inputs; at 50 species (80–120 observed copies)
it completes **0/4** within 60 seconds. GeneRax completes all of these inputs;
50-species times are 10.8–20.7 seconds. Missing aioi final trees have no imputed RF.
Paired-completion RF/time statistics cannot establish overall size-condition
superiority. Maximum 1000-species/10000-copy operation remains untested.

The extra sequence start has identical RF to disabled starts on all 24 NJ and
24 random baseline inputs, with off/on wall ratios .612/.594; it still improves
joint objective on 3 NJ and 5 random inputs. DTLX adds cost without a demonstrated
accuracy advantage here; true X1/ILS was not simulated. Known rho changes root
accuracy in the eight missing-detection families but does not establish unrooted
RF benefit. Conditional rate slices remain diagnostic, not optimized profiles/CIs.

Independent verification: **2124** rooted/unrooted RF comparisons agree with
DendroPy; **652** emitted aioi output re-evaluations at all fixed final parameters
agree within **1.10e-11**; **436** independent SciPy matrix-exponential/Gamma
pruning checks agree within **7.28e-11**. All minimum schemas, monotone best-state
traces and repeated tree bytes pass. Frozen inputs, binaries/libraries, native
source and the original 21 specification files remain unchanged. No native code
was changed or rebuilt for that benchmark. Its archived native/sanitizer evidence
applies to the multistart binary; the current optimized binary has separate checks
and fresh comparison evidence above.

Fixed-final-parameter scoring of 664 truth/external candidates retains 11 exact
zero-reconciliation-probability cases. Eight GeneRax candidates have higher aioi
objective (maximum +36.51), all with different unrooted topology; this is evidence
of search omissions, not cross-tool likelihood ranking. Of 24 accuracy losses,
five have a better fixed-parameter external objective, while 19 do not; this limited
candidate test cannot certify a global optimum or isolate the causal mechanism.

Evidence and prioritized improvement proposals:
[expanded report](accuracy_generax_expanded.md),
`benchmarks/results/generax-expanded/{evaluation-protocol,protocol,datasets,results,summary,findings,verification}.json`,
raw commands/stdout/stderr/output trees, CSV, PNG/SVG, frozen source snapshot,
binary/input/result hashes. Logs: `validation/generax/expanded-{generation,comparison,verification,analysis}.log`.
Reproduction: [benchmark README](../benchmarks/generax/README.md).
Native runtime/build dependencies remain independent of this Python benchmark.

## Remaining work

Current performance/accuracy limits include the 32/50-species runtime gap to
GeneRax, additional-start overhead, short-sequence/event-rate/sampling accuracy,
and correlated one-family parameter/root inference. Instrument aggregate runtime
components and consider in-place move logs/root-outside reuse, generative
calibration and optimized parameter profiles before claiming those are solved.
Exact DL solves, recipient aggregation, partial caching, coupled DNA/ASRV fits,
adaptive secondary starts and broader stall refinement are already implemented
and validated above; do not treat them as still-pending baseline proposals.

Finish M1 AA/codon/FreeRate, representative latent-tree/DTL/X traceback, dated
solver, the full atomic output/checkpoint/resume contract, site streaming,
parallelism and maximum-target scaling benchmarks. Optimized parameter profiles,
per-tree support/bootstrap uncertainty and all-platform/native clean-target checks
are unperformed. The accuracy-cohort bootstrap intervals above are separate.
Unsupported commands/options return 3. No product publication, new remote
repository, push or release has been created. Existing upstream repositories were
cloned only into the independent benchmark environment.


## Current DTLX revision (2026-10-12)

The normalized X1 model is unchanged. Native parameter fitting couples D/T/L/eta
and reuses eta-independent DTL backend work. Auto-X search preserves an actual
eta=0 boundary incumbent within the same total evaluation cap, with an optional
positive-eta input-tree start and the existing sequence start. All selected
models retain DTLX identifiers; likelihood improvement does not guarantee RF or
root accuracy. Exact final full BEAGLE/dense verification remains mandatory.

Release native CTest passes 7/7, ASan/UBSan 7/7, optional mathematical-reference
CTest 8/8; native model tests report 67,561 checks. Logs:
`docs/validation/dtlx-{build,ctest,model-tests,sanitize-build,sanitize-ctest,reference-build,reference-ctest,install}.log`.
An independent forward sampler passes 70 conditions / 1,400,000 draws against
exact rational X1 distributions; independent msprime triplet MSC sampling
matches analytic probabilities in two haploid coalescent-length conditions
(20,000 draws). Development v2 has 62/62 successful runs, 124 independent RF
checks, 62 dense score replays and 62 SciPy sequence checks; maximum score
error 9.10e-13 and sequence error 4.10e-12. Eta=0 equals DTL exactly in all 22
checks. A relocated DTLX infer passes with PATH=/nonexistent; installed native
runtime does not require Python, Rust or a compiler.

Source and binary were frozen before fresh heldout generation (seed 20261057,
aioi SHA-256 eb1d7fe36580ec3811119ceb732b2b1c9eab8809bd067857562f3fe24cd44c8d).
The heldout study has 8 independent latent DTL histories and 8 independent MSC
genealogies, 224 inputs / 512 successful runs. A separate frozen-engine MLMSC-II
supplement adds 8 independent joint DTL+ILS families, 32 inputs / 64 successful
runs (seed 20261061). Independent replay passes 576 dense score checks, 576 SciPy
sequence checks and 1,152 RF comparisons; maximum joint error 1.10e-11 and
sequence error 7.28e-11. All 256 eta-zero nesting / incumbent / shared-cap checks
pass. Three locally reoptimized T/eta grids and two post-primary warm-DTL
diagnostics are separately verified, not substituted into heldout results.

DTLX has no general superiority: eta=0 unrooted RF ties DTL in 48/48 inputs;
positive-X conditions have 1 win / 136 ties / 7 losses. MSC high-ILS mean RF is
.375 -> .275 (low-ILS unchanged), and MLMSC-II c=1 mean RF is .3000 -> .2736,
but c=10 worsens .1084 -> .1292. Family intervals include zero. Primary wall
ratios are about 2.0-2.3; underlying native runtimes confirm the extra cost.
Budget allocation and possible low-information overfitting remain current limitations.
See [DTLX evaluation](dtlx_evaluation.md) for full conditions, denominators,
root metrics, frozen provenance and diagnostics.

The original MLMSC checkout fails in its transfer path; the affected cohort is
excluded. MLMSC-II d4b364521f1a3a67d02edda68a6209912afe6c9e runs unchanged through
an external TreeNode API-rename wrapper. Its zero-DTL MSC limit matches analytic
quartet probabilities in 10,000 draws; full joint-process normalization is not
certified by this audit. Both GPL simulators remain external development-only,
never copied or linked into the native product. Original bundle 21/21 manifest
and 22/22 ZIP byte checks are unchanged.

## DTLX cause diagnosis (2026-10-12, posthoc)

No native inference, CMake, public headers, native tests or frozen executable
prefixes changed for this investigation. New C++20 tools
`benchmarks/dtlx_causes.cpp` / `benchmarks/dtlx_counts_sample.cpp` link the existing
core archive and BEAGLE only as external development diagnostics; they are not
installed with aioi. Compile logs:
`validation/dtlx-causes-build.log`, `validation/dtlx-counts-sample-build.log`.
The preceding native CTest evidence applies to the same frozen implementation;
those suites were not rerun or counted as fresh tests for this documentation work.

All 105 unrooted / 945 rooted six-tip topologies were evaluated with 12 sequence
alignments, local branch/rate profiles, fixed-generating-rate controls and a
separate copy-count-selection diagnostic. Continuous global optima are not
certified. The main six RF regressions share one family: sequence penalties
.21-.38 are outweighed by reconciliation gains 2.18-3.47. Exact X1 factorization
confirms an alternative species-induced H at D=T=0, eta≈1/3; the true G has zero
support only at these chosen boundary parameters. Known generating D/T/L/eta
still prefer erroneous G at 100 sites in this case. At 500/2000 sites the locally
profiled X optimum recovers the unrooted truth, with eta=0. DTL profiles can also
prefer errors: further objective optimization alone cannot ensure RF recovery.

The previous aggregate T-zero statement is corrected: within 192 paired X1
inputs, six positive-to-zero and six zero-to-positive transitions cancel in the
totals. All six new T zeros match those six accuracy regressions. A fixed-rate
root/eta slice proves a simultaneous-move gain log(27/8)=1.2164, although the
better state retains the wrong unrooted tree. Three-candidate/all-root profiles
also cover the 22-copy X1 loss, the MSC benefit and the 9-copy MLMSC-II loss.
The last case has eta=0: extra X search finds a higher-scoring erroneous DTL
solution, rather than an error caused by a positive X channel.

Independent verification passes 37 dense frozen-CLI joint score replays (max
2.88e-13) and 37 SciPy sequence checks (max 4.55e-12). Count PGF agrees with
single-species analytic formulas and an independent million-draw branching
sampler (max bin deviation 2.172 standard deviations). Eight selected-profile
winners agree with independent full-PGF iteration plus native unconditional
scoring to 3.55e-15. Copy-count conditioning does not remove X regressions and
can drive L to 20 with selection probability ≈8.9e-17; no stable or unbiased
rate recovery is claimed. All native source/tests, frozen binaries, old inputs
and prior result archives are retained.

Known-rate conditional root weights on 32 true unrooted G draws retain weak
root identification; these are not parameter-integrated posteriors. Three of
eight MSC truths are outside the zero-DTL species-template X1 support, which
does not imply zero support of full positive-D/T DTLX. Existing longer-site
comparisons also have little improvement headroom (DTL RF=0 on 62/64 at 500
sites, 64/64 at 2000 sites). Proposed model-selection/regularization calibration,
root-candidate profiles, budget allocation and uncertainty reporting remain
unimplemented and need fresh fixed-protocol evaluation. No general DTLX
superiority or production fix is claimed.

See [cause report](dtlx_failure_causes.md),
`benchmarks/results/dtlx-cause-diagnostics/{protocol,diagnosis-summary,verification,selected-verification,final-provenance,result-sha256}.json`,
and `validation/dtlx-causes-*.log`. Original specification and previous heldout
results are checked without modification. No publication or push was performed.

## Implemented DTLX improvements and independent evaluation (2026-10-12)

Current native code adds fixed-D/T/L root-candidate eta profiles with exact
endpoints, grid/Brent trials and matching tree/eta/score retention under strict
shared caps. Auto-X now uses up to 3/4 of the cap for its eta-zero boundary,
including the sequence start. Optional basin admission uses a minimum pilot
rather than the entire previous basin's cost. Positive input starts are skipped
when a positive-eta basin already exists. This improves tested objective
coverage, not globally certified optimization or guaranteed RF accuracy.

`--x-penalty lambda` implements explicit -lambda*eta regularization consistently
in rate/eta, root, branch, DNA and final full scoring. Default 0 preserves ML;
positive values use the existing schema's `penalized_joint_tree` identifier and
separate `log_parameter_prior`, with normalization constant omitted. General
MAP remains unsupported. DTLX identifiers remain DTLX when eta=0: no implicit
fallback is introduced. `--root-support conditional` enumerates roots at fixed
fitted parameters, with normalized weights/entropy and separate diagnostic
counts. These are not bootstrap or parameter-integrated posterior support.

Release CTest passes **7/7**, ASan/UBSan plus optional exact reference **8/8**.
New tests cover the root/eta probability barrier, analytic penalized eta maximum,
budget-interrupted profile state restoration and coupled penalized fitting.
Fixed HKY+G4+I at fitted exact I=0 is also checked through its equivalent
four-category independent SciPy calculation (sequence difference 8.53e-14).
Builds/install use new `build-dtlx-improved`, `build-dtlx-improved-check` and
`install-dtlx-improved` prefixes; previous frozen executable/core prefixes
remain preserved. Logs: `validation/dtlx-improved-{configure,build,ctest,check-configure,check-build,check-ctest,install}.log`.

Conditional parametric JC sequence bootstrap of four fitted eta-zero DTL anchor
trees (20 draws) tested lambda=0/4/16/64. The prespecified positive-eta rule selects
64, without using RF, but that criterion is not a calibration of topology error
or unconditional false-positive risk. It remains experimental and is not the
default. Preliminary schema/budget-development archives and an entirely
uninferred earlier generated cohort are retained outside primary claims.

The final engine/protocol is frozen before new seed20261091 generation:
28 independent families, 208 inputs, **832 runs: 820 success, 12 exit6 partial**,
no timeouts/numerical failures, all best-so-far trees emitted. Both new-X partial
sets are retained in fixed-budget accuracy; DTL and old X each converge 208/208.
New X has 36 improved / 172 tied / 0 worse raw objectives versus old X at 1e-6;
unrooted RF has 3 improvements / 202 ties / 3 losses. General superiority is
not established. All-emitted mean RF: positive-X1 DTL .08335 -> X .06853,
MSC .12981 -> .14712, MLMSC-II .15826 -> .13594. Family intervals include zero.
The calibrated penalty worsens positive-X1 RF to .09025 and makes MSC/joint RF
tie DTL, removing gains as well as some harms. It is not an accuracy recommendation.
New X wall/DTL medians are about2.29-2.53, new/old X median1.11; no speed gain.

Fresh verification passes **832** dense score replays (max1.82e-12), **832**
independent SciPy sequence checks (9.10e-12), **1,664** DendroPy RF checks,
624 exact eta-zero/DTL nesting checks, and conditional root normalization on
28 independent families. Penalties, shared caps, monotone traces, boundary
incumbents and native source/binary/input hashes pass. The original frozen
reporting helper's DTL eta=null issue was repaired in a separate document-side
copy, without changing inference/source snapshots or resampling the cohort.
Converged-only and all-emitted paired summaries stay separate; the latter
preserves actual family input counts in cluster bootstrap.

Full-MSC/deep-discordance inference, integrated parameter/topology uncertainty,
event posterior/traceback, dated/AA/codon/FreeRate, and maximum-target scaling
remain pending. Native runtime/build remains independent of Python/Rust/nwkit.
See [implementation and results](dtlx_improvements.md),
`benchmarks/results/dtlx-improved-heldout/{evaluation-protocol,provenance,results,analysis,budget-analysis,verification,independent-RF-verification}.json`,
and calibration/regression records. No publication, remote creation or push.

### Adopted cherry million-prefix verification

採用f869の`million-prefix/cherry/`も1000000評価上限でexit6/partial。非採用299aに対して
17項目・樹・trace・全global counterが完全一致し、299aとf4a1の17項目/樹/trace一致へ接続した。
従ってf869もf4a1と同じobjective=-517384.5075508417、1 accepted NNI、19997根候補、243115樹形候補、
root η評価0を返す。独立uncached batched LU8の最終検証は通過した。未収束であり、η0探索の地点である。
全体counterのf4a1に対する差はjoins/structured solvesとも-14123、recipient calls-28246、
raw hits+10787、subtree hits+3336の5項目だけで、他は一致する。探索結果/solver snapshotは診断前に
保存され、その後の条件付きηスライスにη>0がある。f869と299aの全counter一致によって、
この差をcherry再利用と非採用の正規化省略から切り分けた。数値診断値も全て一致する。

rawは`cherry-million-{result,equality,protocol}.json`、`single-million-equality.json`。
最初の299a集計は樹ファイル名を誤っており、native自体はexit6で正常に上限へ到達した。
元ログ/スクリプトを保全し、出力を作り変えずgene_tree.nwkを照合した。全counter一致という
過剰な初期assertionも失敗記録を保全し、差の全5項目と上記の追加実行で原因を確認した。
f869のwall761.293秒/CPU585.87秒/peak2228453376 bytes、299aのwall1169.267秒（記録済み停止含む）/
CPU587.6秒/peak2292006912 bytesは並行診断で、因果的な速度/RSS比較には使わない。

### 実行中スタックの探索段階

`src/cli/analysis.cpp`を同じRelease flagsと-gline-tables-onlyで別objectへcompileし、
製品objectとの__text全127848 bytesのSHA-256一致を確認した（fe18a7f3807cee816c0fbe4a07d6afcbb3f588ce8d51013d0b76e0712031c263）。
run_analysis+57380をanalysis.cpp:245のeta0境界`search_joint`へ対応付けた。
f4a1の109標本、f869の30標本は全てこの呼出元で、当該採取時点では主DTLX段階へ未到達。
これは1秒の統計標本の呼出元確認で、全時間のCPU割合や進捗率ではない。
別object/debug情報は実行中binaryに読み込ませず、製品の命令・状態は変更しない。
rawは`phase-symbolization/`。全MLの完全停止は未確認である。


### 2026-10-25: certified sequence candidate frontiers

Native candidate edit frontiers are reused in sequence preparation. Candidate coverage, full joint scoring, refinement, acceptance, and evaluation budgets are preserved. Release native56/56, development reference13/13, and macOS Debug ASan/UBSan56/56 pass; installed no-PATH contracts and the original bundle hashes pass. The registered repeated kernel/native-search measurements pass the exact-output and performance gates. Both versions refresh the complete standing112-input20-family five-method comparison with fresh timings. See [research, measurements and limits](tree_search_20261025.md) and [evidence](validation/tree-search-20261025.json). No general joint-inference speed or accuracy gain, Linux/LSan result, or maximum-scale convergence is implied.

<!-- BEGIN WORKSPACE DELIVERY 0.1.21 -->
## Workspace reuse and scalar DNA4 (0.1.21)

[Changes, measurements and limits](workspace_performance_20261027.md).
The fixed comparison base is c555fc397ffe8c4fc795f820dd08e52e7941e2c5/0.1.20.
BFGS reuses the remaining trial/step/next-gradient capacity with empty analytic
callback output preserved. Scalar DNA4 keeps the zero-rate branch and exact
sum/normalization order. Existing workspace/SIMD/AA optimizations are common.
Two independent seven-pair panels cover all11 registered cells: optimizer CPU
7.4-29.4% lower on six synthetic cases; native DNA all-branch23.4-24.4% and
single-branch7.3-8.1% lower. Every affected cell wins7/7 in each panel; all352
processes match scientific/work digests, with no consistent>3% control regression.
CPU, wall, whole-process RSS and allocation counts remain separate.

Release native72/72, reference-enabled87/87, SIMD-OFF72/72, strict Linux arm64
ASan/UBSan/LSan68/68 and Darwin sanitizer recovery7/7 cumulatively pass.
An initial2784-byte/96-allocation interrupted-creation leak is retained and
fixed using scoped resource lists/pending instance ownership. Pointer-table
cleanup, aligned allocation errors and metadata retry are covered; no skipped
fault is counted as success. A missing Mac test executable was built and its
previously unstarted test rerun. The fixed dependency and original bundle stay
immutable.720 exact optimizer traces and105 append-gradient traces agree;
2058 boundary checks pass, with468 Linux/459 macOS recreation faults recovered.

Installed DL/DTL/DTLX each pass7 CLI pairs after warmup,48 commands total, same
scientific JSON/trace/work/status and tree bytes (float atol1e-8,rtol1e-11).
Wall medians on the one metadata-selected20-gene100-site input improve5.1/2.2/1.3%;
these descriptive single-input results are not broad inference speed claims.

The final installed0.1.21 binary refreshes the unchanged112-input/20-family suite:
GeneRax DL112/112, GeneRax DTL112/112, aioi DL112/112, aioi DTL112/112,
aioi DTLX112/112 success. All560 planned/success; partial/failed/timeout/missing/
other0; reused/imported0, fresh dates2026-10-27 JST. All five methods/inputs were
preselected. Independent audits verify560 keys/inventories,1120 RF,224 external
model/rate contracts,336 native schema/budget/trace/final DTL,336 JC,336 fresh
fixed-state replays and21 bundle files. Max errors JC1.19e-11/fresh1.82e-12.
[Full comparison](five_method_comparison.md). One worker/repetition,60-second
ceilings and native500000 evaluations do not imply matched consumed work/time.
No new accuracy cohort, x86 performance or maximum-scale completion is claimed.
<!-- END WORKSPACE DELIVERY 0.1.21 -->

<!-- BEGIN INTERACTION PUBLICATION 0.1.24 -->
## Fixed empirical AA basis and zero-transfer setup (0.1.24-dev)

LG/WAG の固定 eigensystem を不変 cache に再利用し、返却値の所有権・Gamma/I の計算を保持。
転送率ゼロの setup recipient means を省き、ゼロ境界の勾配演算は維持する。
公開親 61fd1e165fc91b26757927f1a9b8745033fd64a6 の他スレッドの最適化と統合した。
Release native75/75、reference-enabled95/95、SIMD-OFF75/75、macOS O1 ASan/UBSan75/75、
既存 install/version contract と empty-PATH installed6/6 が通過。
この macOS sanitizer は detect_leaks=0。今回 Linux/LSan は未実行。

固定12準備cellの192/192 timed processes と20の全ビット監査が通過し、各実装737196 doublesが一致。
既存6 CLI cell の独立2 series は各96/96成功、科学 JSON/tree/trace/work が厳密一致。
対応wall比の幾何平均は0.9607/0.9627、AA Gamma/I は確認で約6.1–7.8%短縮。
DNA・cold初回の速度改善や RSS 削減は主張しない。不変基底の追加保持は6720 bytesと4 vector。

最終0.1.24-dev binary で常設112入力/20 familyの5手法560/560を新規実行し全て成功。
partial/failed/timeout/missing/other0、再利用/import0。独立監査は560 keys/inventories/rows、
1120 RF、224外部契約、336 native schema/JC/final DTL、原仕様bundle21ファイルを確認。
2026-10-27 JST、各1反復・worker1・60秒・native総500000評価。消費時間や評価数は同一ではない。
小規模 timing fixture と既存 cohort の回帰確認であり、大規模推論や新たな精度優位を主張しない。
0.1.23候補の依存 import path 失敗・修復・並行公開による取り込み前の測定は別記録を保持。

[変更・全対応測定・制限](interaction_optimization_20261027.md)、
[5手法比較](five_method_comparison.md)、
[最終検証receipt](validation/interaction-publication-20261027/publication-receipt.json)。
<!-- END INTERACTION PUBLICATION 0.1.24 -->


<!-- BEGIN RECIPIENT MEANS CACHE 20261027 -->

公開記録：以下は0.1.8-dev表示の未公開snapshotに対する履歴であり、公開版0.1.25-devの新規計時ではない。
## 転送先平均キャッシュの試作検証（2026-10-27、未採用）

M6の隔離実験。公開Inside形式・尤度・探索契約を保って数値ownerに転送先平均を遅延保存した。
DTL固定8条件のwall比幾何平均は初回0.991028、独立確認0.989970で3%改善基準未達。
1000種では4.24%遅延・RSS46.36→78.02MiB。DTLX50種/100配列固定η対照は11.23%短縮。
製品への採用なし。別チャットのη共通処理/キャッシュ検索変更は含まない。
固定320/320、6条件CLI96/96、DL/DTL/DTLX補助CLI48/48成功、全ペアの科学出力一致。
Release native78/78、全5手法560/560（112入力/20family、reuse0、失敗/部分/timeout/欠損0）、独立監査通過。
原本22ファイル不変。新規sanitizer/reference全体/Linux/最大規模ML/install試験は未実施。
[全条件・採否・限界](recipient_means_cache_20261027.md) · [監査](validation/recipient-means-cache-20261027/audit.json)。
<!-- END RECIPIENT MEANS CACHE 20261027 -->


<!-- BEGIN RECURRENCE FASTPATHS 20261027 -->

公開記録：以下は0.1.8-dev表示の未公開snapshotに対する履歴であり、公開版0.1.25-devの新規計時ではない。
## 調停再帰4案の実装・検証（2026-10-27、未採用）

正確なT=0/η=0/全ρ=1の専用経路と、独立raw joinの複数右辺solverを隔離実装。
最終通常Releaseのnative＋reference85/85、ASan/UBSan73/73、bit transcript78132と
小規模dense1008が基準と一致した。完了推論15条件の独立2系列は各576/576成功・288/288ペア一致。
全体wall比0.972950/0.964892で採用gateを通過せず、既定製品ソースへ採用しない。
常設112入力/20family/全5手法は最終試作binaryで560/560成功、reuse/import0。
原本bundle22hash不変。最大10000配列ML完遂・Linux/x86・install検証は今回未実施。
[全結果・失敗・限界](recurrence_fastpaths_20261027.md) · [監査](validation/recurrence-fastpaths-20261027/audit.json)。
<!-- END RECURRENCE FASTPATHS 20261027 -->


<!-- BEGIN RECURRENCE PUBLICATION 0.1.25 -->
## 再帰高速化の未採用実験を記録（0.1.25-dev）

転送先平均cacheと4つの再帰高速化の履歴、再現コード、監査を公開用に保存。
計時は当時の0.1.8-dev表示の未公開snapshotのものであり、0.1.25-devの新規計時ではない。
製品コードの変更は版番号のみ。最新GitHub mainを基に、他の作業の未公開変更を混ぜず検証した。
既存release entrypointはnative 75/75、reference 95/95、
install/版情報契約を通過。旧版helpに起因する初回74/75の失敗と中断記録も保持。
原本bundle22hash不変。公開段階の新規ASan/速度優位の主張はしない。
[公開検証](validation/recurrence-publication-20261027/publication.json)。
<!-- END RECURRENCE PUBLICATION 0.1.25 -->

## Empirical ILS: ape quartets (2026-11-19)

Across 58 insertion-marker-supported loci in normal search, aioi DTL called T2 on 25, GeneRax DTL on 27, and aioi DTLX on none; DTLX produced a marker-matched X on 22/58. All three methods completed all scheduled runs (438 total). This externally labelled quartet diagnostic does not change inference defaults and does not identify ILS uniquely. [Inputs, matched-locus results and figure](empirical_ils_20261119.md)

## Avian insertion-marker replication (2026-11-19)

At 26 discordant avian loci, normal search called T2 on 4 with GeneRax DTL, 2 with aioi DTL and 0 with aioi DTLX. Both native DTL transfers became marker-matched X histories. Only these 2 of 26 discordances were recovered by a matching X in normal search, versus 26/26 on the supplied marker tree. At 85 concordant loci, DTLX called X on 5. All 411 reconciliation runs and 333 post-hoc sequence-only fits completed. [Study, figure and complete inventories](avian_ils_20261119.md)

## Real-data check of mixed-rate root defaults (2026-11-21)

A paired evaluation of 313 real families included 109 with DNA, translated protein and codon views of identical coding alignments. Of 531 planned family–datatype searches, 410 completed, 101 stopped at the round limit and 20 timed out. Adding nonreversible sequence evidence to +R4 final root weights changed yeast WGD-track agreement from 7 to 7 of 65 DNA families, 7 to 5 of 78 protein families, and 2 to 2 of 43 codon families. Directional recovery in the protein-native natural-transfer panel changed from 11 to 10 of 20. The comparison supports retaining automatic reconciliation weighting for +R4 and explicit joint scoring as an option. [Real-data results, completion and figures](real_matched_cds_20261121.md)

## Shared CDS and 61-state GeneRax codon comparison (2026-11-21)

The benchmark translated and losslessly re-encoded 300,300 sense codons from 120 independent families. GeneRax 2.1.3 accepted a constrained GY94 matrix through its multistate interface. On a four-tip fixture containing every sense codon, its sequence log likelihood was −1104.99, versus −1104.989919 in aioi on the same exported tree. The native GY94 parameter-fitting step in the fitted GeneRax workflow uses sequence-only aioi calibration on the shared starting tree. [Numerical fixture](validation/generax-matched-cds-20261121/capability.json) · [Six-method protocol](../benchmarks/generax_matched_cds_20261121/README.md)

The completed benchmark audited 4,320 inference records, including 2,160 common-parameter checks. All 960 independent sequence-likelihood comparisons on GeneRax's exported trees agreed within printed precision (maximum absolute difference 0.0050). For fitted models, 19 codon runs reached 180 seconds, with 110 of 120 families complete across every method and input view. [Results and resource measurements](generax_matched_cds_20261121.md)

## Gamma, FreeRate and invariant-site benchmark (2026-11-21)

The installed engines completed all 18 fixed-tree site-model/alphabet qualification comparisons. All 1,440 successful fitted GeneRax codon trees reproduced their sequence log likelihood in aioi within printed precision (maximum absolute difference 0.004995). On the paired DNA controls, the median invariant fraction recovered by aioi DTL with +I alone was 37.5% for truth 0% and 52.5% for truth 25%. With +G4+I the corresponding medians were 9.6% and 22.5%. All 9 partial +R4+I searches reproduced an evaluation-budget exit. [Numerical and search evidence](site_rates_matched_cds_20261121.md)

## コドン尤度と樹形探索の高速化（2026-11-21）

コドンMLでκ・ωと組成が同一の試行間で固有分解を再利用する。枝長とカテゴリ速度から決まる遷移行列の再利用、部分木の反復サイトと一意な末端コドンの処理も改善した。通常探索の完了した確認用4家族でwallの対応短縮率中央値14.1%、CPU時間14.2%、ピークRSSの対応差中央値+1.95 MiB。8条件の状態は両版とも成功5・部分終了2・180秒終了1。返却された全7組で科学出力と評価回数が完全に一致した。固定樹120家族と常設5法560枠の比較にも合格した。

Release・ASan/UBSanは独立数値参照と、曖昧なコドン、反復サイト、枝長・生成行列変更を含む新しい回帰検査を含め、いずれも96/96合格。元仕様の21ファイルはSHA-256一致。計測環境はmacOS arm64。[詳細・図・完了できなかった条件](asrv_search_speed_20261121.md) · [検証結果](validation/asrv-search-speed-20261121/checks.json)

The 0.1.40-dev delivery passed 82 native and 106 reference-enabled Release tests, 82 ASan/UBSan tests, the installed-version contract and the original 21-file specification checksum. All 560 fresh standing comparisons completed and passed independent verification. [Delivery receipt](validation/asrv-search-speed-20261121/delivery-040.json)
