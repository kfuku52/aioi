# FreeRate changes through ordinary stopping

December 11, 03:29 JST checkpoint.

The jobs use the published aioi `486674fe` (0.1.56-dev) as reference
and sealed experiment binaries from the same source and GCC/BEAGLE
configuration. Each pair shares its data, options and pinned cores.
The OG stage uses eight cores and auto-eta DTLX with adaptive radius-four
SPR and a practical stop gain of 1. Simulation B uses 16 cores,
GTR+R4 or LG+R4 with DTL, a fixed root, radius-four SPR and branch
optimization. Its simulated alignments have 768 DNA or 256 protein
columns. The separate 10,000-copy empirical Kew input has 472 protein
columns.
Elapsed time is the whole process as recorded by GNU time. RSS is
peak process resident memory. The runs use usual search stopping
with a 6,800-second search ceiling per arm.

| Change | Data, copies | Model | Stop, reference / trial | Process wall s | Peak RSS MiB | Scientific comparison | Job.task |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| Two model trials | Simulation B, 10000 | LG+R4 | time ceiling / retired | 6810.38 → — | 2580 → — | — | 135142445.0 |
| Two model trials | Simulation B, 10000 | GTR+R4 | time ceiling / retired | 6811.46 → — | 2045 → — | — | 135143027.0 |
| Scale-prefix experiment | OG0000057, 431 | LG+R4 | normal / normal | 1351.05 → 1388.72 | 1435 → 1433 | Exact, paired RF 0 | 135142825.10 |
| Parallel branch profiles | OG0000056, 434 | GTR+R4 | normal / normal | 6289.49 → 5128.35 | 1478 → 1468 | Exact, paired RF 0 | 135143170.15 |
| Positive-eta SPR | OG0000042, 502 | GTR+R4 | time ceiling / retired | 6803.26 → — | 572 → — | — | 135142937.1 |
| Positive-eta SPR | OG0000042, 502 | LG+R4 | normal / normal | 2032.55 → 1937.54 | 800 → 799 | Exact, paired RF 0 | 135142937.2 |

3/6 pairs completed at ordinary stops with exact
scientific outputs. The ordinary-stop equality check covers the
model, rooted tree with branch lengths, RF, component and joint
likelihoods, search trace and counted evaluations. RF is relative to
the simulated true tree when available. Empirical paired RF compares
the two returned tree topologies. The 434-copy branch-profile pair
matched joint log-likelihood −203,663.4488815119 with 26,543,737
evaluations. Its trial took 18.5% less wall time. The 502-copy LG+R4
family matched joint log-likelihood −80,258.4464814963 with 10,829,318
evaluations.

The long-budget jobs run when the earlier pair lacks two ordinary
endpoints. The 10,000-copy jobs allow 12 hours of search time per arm
(135150085 for LG+R4 and 135150086 for GTR+R4). The medium-tree jobs
allow six hours per arm (135150088.1 and 135150089.15). These jobs
retain the original input digests, parameters, and comparison order.
The Simulation B reference arms reached the short ceiling after
12,718,216 GTR+R4 evaluations (RF 48) and 10,617,946 LG+R4 evaluations
(RF 56). The 502-copy GTR+R4 reference reached the same ceiling after
33,893,025 evaluations. The output trees, traces and receipts were
checked and archived before retiring the remaining short-budget arms.
The extended Simulation B jobs were still searching at 08:54 JST.
The 434-copy extension checks the completed receipt and skips the rerun.
Job 135151486 verifies the output inventories, likelihood differences,
paired RF and timings after the jobs exit. It writes
`ordinary-stop-audit.json` and `ordinary-stop-table.md` to the Shirokane
study directory.

The extended 502-copy GTR+R4/DTLX pair (135150088.1) reached
ordinary stopping in both arms on eight pinned EPYC 9654 cores.
The 1,503-column Triphyophyllum alignment had 1,500 site patterns.
Both arms completed 61,245,977 evaluations and matched the full fitted
state, rooted tree with lengths, trace and RF. Joint log-likelihood was
−154285.66222691786 and paired RF was zero. The positive-η SPR trial
took 10,978.27 seconds against 11,557.61 seconds for the reference.
Process CPU time was 16,413.29 → 16,177.09 seconds and peak RSS
was 598.89 → 601.20 MiB.

## Integrated fixed-work control

The integrated executable was compared with `486674fe` using all ten
Triphyophyllum OGs (400–600 copies, 1,389–2,889 DNA or 463–963 protein
columns) and both substitution models at the 45,000-evaluation ceiling
(135146521). The experiment alternated execution order relative
to the initial comparison. 20/20 pairs reproduced the scientific
endpoint. Among the eligible 400–499-copy exact pairs, the median
wall reduction was 9.1% for DNA (7/7)
and 7.1% for protein (7/7).

Across all ten OGs, median wall time fell 6.2% for GTR+R4 and 5.1%
for LG+R4. Sixteen of the twenty pairs were faster. The largest
elapsed increase was 2.9%. Wall time and RSS show reference → integrated.

| OG | Copies | GTR+R4 wall s | LG+R4 wall s | GTR+R4 RSS MiB | LG+R4 RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OG0000042 | 502 | 22.18 → 22.83 | 46.54 → 44.31 | 398 → 398 | 627 → 627 |
| OG0000038 | 524 | 29.25 → 27.62 | 58.85 → 59.40 | 580 → 580 | 899 → 899 |
| OG0000035 | 600 | 5.14 → 5.09 | 26.33 → 26.84 | 325 → 325 | 698 → 696 |
| OG0000067 | 401 | 55.13 → 50.14 | 100.06 → 86.67 | 790 → 786 | 1188 → 1187 |
| OG0000057 | 431 | 27.77 → 26.95 | 61.25 → 60.88 | 672 → 668 | 1371 → 1369 |
| OG0000068 | 400 | 39.04 → 35.28 | 52.59 → 52.10 | 693 → 689 | 1099 → 1098 |
| OG0000065 | 407 | 38.16 → 38.58 | 89.97 → 81.72 | 688 → 684 | 1163 → 1161 |
| OG0000056 | 434 | 68.99 → 61.41 | 116.80 → 108.53 | 1413 → 1405 | 2111 → 2108 |
| OG0000043 | 493 | 46.14 → 43.01 | 105.54 → 99.84 | 1005 → 999 | 1521 → 1519 |
| OG0000050 | 457 | 140.92 → 126.62 | 125.57 → 112.41 | 1716 → 1706 | 2557 → 2553 |

## Additional fixed-work checks

- Branch-on default GTR+R4 (135145808.0, `fit-default`) took 106.77 → 82.49 seconds, 1483 → 1486 MiB with 122 trial dispatches and an exact endpoint.
- Branch-on default LG+R4 (135145122.0, `fit-default`) took 284.11 → 191.01 seconds, 1707 → 1706 MiB with 150 trial dispatches and an exact endpoint.
- 32-core fixed-branch GTR+R4 (135142099.0, `base:t4`) took 233.52 → 156.17 seconds, 2904 → 5819 MiB with 406 trial dispatches and an exact endpoint.
- 32-core fixed-branch GTR+R4 (135142099.0, `fit:t4`) took 233.52 → 149.59 seconds, 2904 → 5639 MiB with 406 trial dispatches and an exact endpoint.
- 32-core fixed-branch GTR+R4 (135142099.0, `fit:t2`) took 233.52 → 178.50 seconds, 2904 → 3084 MiB with 812 trial dispatches and an exact endpoint.
- 32-core fixed-branch LG+R4 (135142100.0, `base:t4`) took 369.31 → 263.03 seconds, 4866 → 11816 MiB with 123 trial dispatches and an exact endpoint.
- 32-core fixed-branch LG+R4 (135142100.0, `fit:t4`) took 369.31 → 272.09 seconds, 4866 → 11757 MiB with 123 trial dispatches and an exact endpoint.
- 32-core fixed-branch LG+R4 (135142100.0, `fit:t2`) took 369.31 → 300.26 seconds, 4866 → 5924 MiB with 246 trial dispatches and an exact endpoint.
- Kew sequence-only LG+R4 (135145323.0, `fit:t2`) took 778.05 → 670.51 seconds, 2841 → 2842 MiB with 156 trial dispatches and an exact endpoint.

The actual four-lane GTR+R4 default reproduced the reverse-order
800,000-evaluation endpoint at 184.28 → 117.55 seconds (135147811.0).
The LG+R4 default reproduced the odd 127-evaluation endpoint at
64.66 → 41.48 seconds (135148624.0).

Full per-task receipts and output archive inventories are under
`/opt/benchmark/user/local-benchmarks/aioi-next-performance.84rToAEE`.

## Fixed-topology polishing after the ordinary stop

Two 253-tip simulated DTLX analyses reached the existing two-small-SPR
stopping rule. The polishing variants used the same topology and
reconciliation fit, with optional updates to the branch lengths. All
eight runs kept RF 18 to the simulated tree. Each comparison used the
same eight pinned Shirokane cores and a matched starting tree.

| Job and model | Terminal fit | Joint log-likelihood gain | Total evaluations | Wall s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 135258901, GTR+R4 | Baseline | 0 | 3999221 | 439.79 | 864.22 | 457.54 |
| Same | One model pass | 0.02115533 | 4000110 | 436.56 | 882.49 | 457.26 |
| Same | Up to three model passes | 0.02115533 | 4000325 | 456.87 | 898.99 | 458.14 |
| Same | One model and branch pass | 0.03983454 | 4005921 | 446.20 | 894.79 | 455.87 |
| 135258906, LG+R4 | Baseline | 0 | 4164375 | 678.24 | 1129.01 | 607.45 |
| Same | One model pass | 0.06943411 | 4164640 | 699.05 | 1146.65 | 610.25 |
| Same | Up to three model passes | 0.06943411 | 4164728 | 679.41 | 1133.37 | 598.89 |
| Same | One model and branch pass | 0.13237140 | 4167875 | 719.94 | 1180.34 | 609.69 |

The model-only runs retained the branch-labelled tree byte for byte.
One pass achieved the entire model-only likelihood gain in both
simulations. Process CPU rose by 18.27 and 17.64 seconds for one pass.
Different competing activity explains part of the variation in whole
wall time. The polishing experiment remains outside the default path
while the empirical and shorter-budget controls run.

In the separate 500-tip simulated holdouts, both GTR+R4 arms stopped
normally after 19,012,157 evaluations and returned identical fitted
outputs at RF 42 (135254894.1). Both LG+R4 arms also stopped normally
and kept RF 50 (135254894.2). One extra branch and model pass increased
the LG joint log-likelihood by 0.04107383 with 12,518 additional
evaluations, 226.93 seconds of additional process CPU time and wall
3635.28 → 3819.51 seconds. Peak RSS was 968.00 → 967.79 MiB.
The two 545-tip holdouts hit the 6,800-second search ceiling at
different counts. Each pair returned the same fitted objective
and tree, with RF 38 and 32 respectively (135254894.3–4).

A separate sequence-only refit on the saved 253-tip GTR+R4 ordinary
endpoint gained 0.000514, 0.001468 and 0.011671 log-likelihood units
at budgets of 32, 64 and 128 evaluations, respectively (135271143).
The probe kept the archived topology, branch lengths and reconciliation
fit and independently rescored each endpoint. The 128-evaluation
probe took 1.36 seconds on one AArch64 core. Up to three joint model
passes recovered the same 0.02115533 units as the earlier full
sequence refit and left all reconciliation parameters unchanged.
These are fixed-tree fit results.

The matching 253-tip LG+R4 probe gained 0.007728, 0.012704 and
0.063053 units at the same budgets. The 128-evaluation run took
13.82 seconds on one AArch64 core (135271144). On the empirical
502-tip LG+R4 endpoint, 128 evaluations gained 0.00006453 units
with 21.92 seconds of process CPU time (135271145). Its full joint
refit gained 0.00007903 units and left the reconciliation rates and
eta unchanged. The extra fit remains experimental.

The 253-tip LG+R4 comparison also attained two ordinary stops on
Shirokane AArch64 (135268063). A model-only pass increased joint
log-likelihood by 0.06947228 with 265 more evaluations. The rooted
tree with branch lengths and RF 18 matched. Whole wall was
3614.63 → 3630.18 seconds and process CPU was 8630.81 → 8658.19.
Peak RSS was 613.62 → 616.75 MiB.

## Fixed-tree eta checks after a search deadline

The reconciliation backend replayed the final rooted trees and
fitted DTL rates from four capped 10,000-copy simulations and one
ordinary empirical fit. Branch lengths and the sequence score stayed
fixed. The 16-evaluation cap allowed every shown profile to finish.
A fresh dense reference evaluation agreed with the chosen reconciliation
score within 7.3 × 10⁻¹² log units.

| Job | Input | Fitted transfer | Eta before → after | Joint log-likelihood gain | Profile wall s | Additional reference check s |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135276270 | X1 B GTR+R4, 10,000 tips | 0 | 0 → 0.470726 | 358.443134 | 0.46 | 21.37 |
| 135276271 | X1 A LG+R4, 10,000 tips | 0 | 0 → 0.529483 | 332.714214 | 0.55 | 21.66 |
| 135276272 | Simulation B GTR+R4, 10,000 tips | 0 | 0 → 0.015062 | 0.298627 | 1.49 | 66.29 |
| 135276336 | Simulation B LG+R4, 10,000 tips | 0.1 | 0 → 0.042397 | 2.234583 | 194.33 | 26.70 |
| 135276337 | Triphyophyllum OG0000042 LG+R4, 502 tips | Positive | 0.343166 → 0.343192 | 0.0000000056 | 0.17 | 0.03 |

The same topology gives paired RF zero in all five profiles.
The additional verification column reports the cost of the frozen
replay's independent reconciliation check. Time-reserved whole
analyses are being measured separately, including their existing
final verification and parameter diagnostics.

### Reserve time only at zero transfer

The macOS X1 B GTR+R4 prototype reserved five seconds of
the 450-second wall budget for a final fixed-tree eta profile.
The profile used 12 trials and 0.17 seconds on the selected
incumbent. It moved eta from zero to 0.467914 and increased the
incumbent's joint objective by 348.39 units at zero transfer.
Both arms returned RF 120 to truth and paired unrooted RF zero.
The runs took 452.32 and 449.25 seconds, including verification.
They scored 5,044,558 and 5,029,057 evaluations.

In Shirokane job 135276580, reserving time unconditionally
left less time for topology search even though fitted transfer
remained 0.1 and the terminal profile did not run. Compared with
the baseline, X1 B GTR+R4 used 40,960 fewer evaluations, gave
up 129.84 objective units and changed four splits by paired RF.
X1 A LG+R4 (135276581) kept the same tree and objective at
positive transfer, with 53 fewer evaluations. Both native pairs
used a 1,050-second search ceiling.

A second prototype reserves time only while fitted transfer
is zero. Its GTR+R4 and LG+R4 native controls (135278116 and
135278118) retained transfer 0.1 and did not profile eta under
the 450-second ceiling. LG returned the same tree and objective.
GTR returned a different tree after 80,631 more evaluations
and improved its objective by 33.81 units with lower competing
activity. That gain occurred during topology and branch search.
Both reservation policies remain experimental.

The conditional prototype also completed both positive profiles
after a zero-transfer start. The matched search ceilings were
450 seconds. The fixed-tree gain compares the terminal profile
with the incumbent that entered it. Whole wall includes final
verification and parameter diagnostics.

| Job | Model | Eta after profile | Fixed-tree objective gain | Trials | Whole wall s | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135278651 | X1 B GTR+R4 | 0.472348 | 865.63 | 12 | 461.86 → 492.50 | 126 → 124 |
| 135278652 | X1 A LG+R4 | 0.534661 | 988.83 | 13 | 502.23 → 623.47 | 122 → 122 |

The GTR+R4 comparison completed 1,226,370 → 1,695,286
evaluations. The LG+R4 comparison completed 207,265 → 218,364
while 5.93 → 5.61 equivalent cores were busy with other work.
The changes in the whole-run likelihood also include different
topology and branch search progress. The larger whole-process
cost of verifying and diagnosing positive eta remains relevant
to choosing the deadline policy.

### Repeat with faster independent verification

On the M2 Max, both arms used the same experimental verifier that
omits zero-transfer recipient projections. They used eight requested
threads and a 450-second search ceiling, including a five-second
reservation in the terminal-profile arm. The input X1 B had 1,536
nucleotide columns and X1 A had 768 amino-acid columns. Both inputs
had 10,000 gene copies.

| Model | Evaluations | Eta in candidate | Fixed-tree objective gain | Whole-run objective gain | Whole wall s | Peak RSS GiB | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| X1 B GTR+R4 | 6,140,154 → 5,904,680 | 0.467709 | 348.21 | 334.89 | 451.94 → 448.13 | 3.80 → 3.55 | 118 |
| X1 A LG+R4 | 626,238 → 628,761 | 0.534456 | 988.44 | 988.44 | 453.20 → 451.81 | 5.86 → 5.88 | 122 |

Paired unrooted RF was zero. The LG+R4 pair also had identical
branch-labelled rooted trees, sequence likelihoods and DTL rates.
GTR+R4 returned different branch lengths and its boundary score was
13.32 units below baseline before profiling eta. Final verification
took 1.59 → 2.41 seconds on GTR+R4 and 2.57 → 3.81 seconds on LG+R4.
These runs share the configured ceiling and include separate windows
with concurrent validation on the host. The reservation remains experimental.

The eight-core Shirokane repeats on pca18 used the installed faster
verifier. The 450-second search ceiling stayed the same in each pair.
Their rooted trees with branch lengths matched byte for byte. X1 A
LG+R4 reached a slightly different FreeRate fit under the wall limit.

| Job | Model and input | Evaluations | RF to truth | Fixed-tree objective gain | Whole-run objective gain | Whole wall s | Rate diagnostics s |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135280529 | Simulation B GTR+R4 | 4,054,843 → 4,040,714 | 28 | 13.41 | 13.41 | 455.21 → 469.73 | 2.54 → 18.15 |
| 135280530 | X1 A LG+R4 | 297,628 → 297,626 | 122 | 988.83 | 987.04 | 459.37 → 473.21 | 2.60 → 18.04 |

Independent verification took 2.12 → 4.76 seconds on GTR+R4 and
5.68 → 7.99 on LG+R4. Competing activity was 1.02 → 1.30 and
0.61 → 0.72 equivalent cores, respectively. The terminal eta profiles
themselves took 0.92 and 0.68 seconds. Most of the additional
post-search time went to reporting the conditional DTL rate slices.

The next Shirokane pairs reserved an additional 15 seconds for candidate
finalization. The configured search ceilings were 450 seconds for the
baseline and 435 for the candidate, with observed whole times below.
Both pairs used eight pinned cores on pca10, matched their unrooted
topologies and returned verified wall-limited endpoints.

| Job | Input | Evaluations | RF to truth | Fixed-tree objective gain | Whole-run objective gain | Whole wall s | Diagnostic wall s |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135282392 | Simulation B GTR+R4 | 2,283,821 → 2,104,658 | 50 | 88.11 | 84.60 | 459.93 → 472.93 | 4.31 → 31.32 |
| 135282393 | X1 A LG+R4 | 297,605 → 297,685 | 122 | 988.83 | 1,004.47 | 458.98 → 457.44 | 2.63 → 18.15 |

The DNA candidate ran first. Competing activity was 3.77 → 3.83
and 0.53 → 0.45 equivalent cores for DNA and protein. The additional
search-time reserve covered the protein finalization cost in this
allocation. DNA still took 13 seconds longer, with 27 seconds more
spent on rate diagnostics. The experimental reservation remains held.

## Repeat with a common 450-second search ceiling

The December 12 prototype reserved the final 22 seconds for a
conditional eta profile after fitting transfer to zero. Both arms
used the faster post-search diagnostics, eight pinned AArch64 cores
and one search ceiling. Each pair had zero unrooted RF between its
returned trees. All six endpoints were wall-limited.

| Job | Input | Evaluations | RF to truth | Fixed-tree objective gain | Whole-run objective change | Whole wall s |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135284192 | X1 B GTR+R4 | 518,359 → 479,614 | 128 | 872.06 | +141.46 | 460.31 → 454.39 |
| 135284193 | X1 A LG+R4 | 297,279 → 297,278 | 122 | 988.83 | +936.13 | 477.24 → 479.00 |
| 135284194 | Simulation B GTR+R4 | 592,772 → 526,369 | 66 | 136.84 | −2436.19 | 464.78 → 467.04 |

Competing activity averaged 3.44 → 3.40, 5.38 → 5.44 and 5.02 →
4.99 equivalent pinned cores. On Simulation B the reserved time cut
short branch and topology work, and the resulting sequence log-likelihood
was 2573.03 lower. Its improvement from positive eta could cover only
part of that loss. The reservation stays experimental.

[Branch profiles](medium-branch-profiles-20261211.md) ·
[Initial model fitting](large-freerate-trial-pairs-20261211.md) ·
[Positive-eta SPR](medium-positive-local-spr-20261211.md)
