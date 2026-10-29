# DTLX speed validation, 2026-10-27 JST

The baseline is the frozen pre-task working source, including the preceding
interaction and AA-basis repairs. This is not a comparison of published releases.
Original source, binaries, dependencies, outputs and the specification bundle
are preserved. Measurements use Apple M2 Max, macOS 27.0.1 arm64, AppleClang 21,
C++20 Release and one thread under the shared serial execution lock. An unrelated
long-running inference remains on the host; results are local shared-host evidence.

## Fixed-work results

Eight registered cells span 8–1000 species, 16–1000 genes, balanced/comb trees,
root/NNI evaluation, eta profiles and eta=0. There is no alignment in these
reconciliation-only workloads. Baseline-only calibration increases fresh-model
passes toward 0.4 seconds before paired timings; exact workloads are frozen.
Each series completes 128/128 processes, one warmup plus seven AB/BA measured
pairs per cell. All 64/64 pairs per series preserve scores, counted evaluations
and numerical-cache counters exactly. No failed, partial, timeout or missing
process occurs in these four fixed-work series.

| Proposal | Geometric mean of cell-median wall ratios | Largest cell ratio | Decision |
|---|---:|---:|---|
| A: same-candidate structure preparation reuse | 0.9944 | 1.0144 | Reject: below the registered 5% speed gate |
| B: hash caches plus separate hash LRU-age index | 0.9602 | 1.0019 | Reject: below the same gate |
| C: hash caches with embedded LRU age | 0.9402 | 0.9967 | Kernel gate passes |
| C, independent confirmation | 0.9355 | 1.0026 | Kernel gate reproduced |

Proposal C removes the second associative lookup on cache hits and the separate
age-index allocation. Full pair equality decides hash hits; FIFO/LRU chronology,
numerical operand order, counters, entry/byte limits and mathematical recurrences
are preserved. Retained bucket arrays are included in working-memory accounting.
Maximum cell-median peak-RSS ratios are 1.0500 and 1.0609 in the two C series;
there is no general RAM-saving claim. The 1000/1000 fixed-root cell is essentially
unchanged, so the average improvement does not apply uniformly to large inputs.

The initial phase profile shows structure preparation is only 0.1–0.8% of the
four eta-profile cells. Tree solves and reconciliation recurrence dominate.
The profile is diagnostic and is excluded from speed ratios. Prior 2026-10-26
two-cache hashing and per-mixture log-reuse failures remain historical evidence;
C additionally removes the separate age index, rather than readopting those trials.

## Explicit cache budgets

The same frozen baseline executable compares default root/inside budgets
128/64 MiB with explicit 512/256 MiB. Each of four cells has one warmup plus
seven measured AB/BA pairs: 64/64 processes succeed, 32/32 score/evaluation pairs
are exact. All other status categories are zero. Cache counters are allowed to
differ because capacity and eviction are the experimental variable.

| Species / genes, fixed work | Default wall s | Larger wall s | Paired wall ratio | Default / larger peak MiB |
|---|---:|---:|---:|---:|
| 128 / 128, 16 roots × 2 passes | 0.02021 | 0.02008 | 0.9932 | 6.73 / 6.73 |
| 1000 / 1000, 32 NNI candidates | 9.07814 | 0.42403 | 0.04671 | 92.19 / 193.86 |
| 1000 / 1000, 16 roots | 0.31609 | 0.32015 | 1.0146 | 93.91 / 150.22 |
| 1000 / 10000, 4 roots | 9.36619 | 2.25437 | 0.23973 | 457.66 / 384.95 |

The wall and RSS columns are separate medians; ratios are medians of individual
pairs. NNI LRU evictions fall from 220371 to 0. The 10000-gene root workload falls
from 224145 to 37893 evictions, while peak RSS also falls, consistent with reduced
reconstruction/allocation churn. This does not establish a general causal RAM
guarantee. The 1000-gene roots remove their evictions but get slightly slower and
use more memory. These are bounded candidate workloads, not completed ML searches
or maximum-scale inference acceptance. Cache defaults remain unchanged.

## Numerical and failure audits

The C candidate matches the complete baseline verification transcript exactly
across 1–1000 species, transfer on/off, eta boundaries, invalid inputs, roots,
NNI/SPR, public-tree edits, rate generations and independent small dense replays.
Cache-budget shrink/zero/restore scientific records and counters also match.
Both sides pass the existing cold-allocation recovery audit.

A new warm LRU-insertion failure test exposes a pre-existing baseline abnormal
termination. The C candidate recovers at all 421/421 injected allocation points,
then safely shrinks/disables/restores the cache on the same object. It prepares
the LRU node before insertion and rolls it back if insertion throws; an entry
cannot survive without its age metadata. The abnormal baseline attempt is retained,
not counted as a successful numerical audit.

## Complete inference and adoption

Six DNA JC/DTLX ML cells are registered from the archived pure-X1/DTLX/MSC
performance inputs by identifiers and size, before candidate inference. Each uses
all roots, SPR5/K24, 100 rounds, 500000 trials, seed 0, one thread and a 120-second
watchdog. The six fixtures contain 8–16 species and 6–16 genes, with 100 aligned
DNA sites. They are known performance fixtures, not a new accuracy cohort.

All 96/96 planned processes succeed: 48/48 warmup/measured pairs preserve complete
scientific JSON, output inventory, trees, search traces and evaluation counts.
There are 42 measured pairs. Arguments, runtime wall/RSS and rate-cache retained
memory accounting are explicitly excluded; the changed accounting is retained.

| Complete-inference cell | Median paired wall ratio | Median paired peak-RSS ratio |
|---|---:|---:|
| pure-00, 8 species / 8 genes | 0.9815 | 1.0243 |
| pure-01, 16 / 16 | 0.9777 | 0.9903 |
| dtlx-00, 8 / 6 | 1.0085 | 1.0314 |
| dtlx-01, 16 / 16 | 0.9903 | 0.9985 |
| msc-00, 8 / 8 | 0.9625 | 1.0263 |
| msc-01, 16 / 16 | 0.9796 | 1.0000 |

The equally weighted geometric mean of within-cell mean log wall ratios is
**0.988601**, only about **1.14% shorter**. It exceeds the registered 0.97 adoption
threshold. C is rejected for production despite its reproducible kernel benefit;
no complete-inference confirmation is run after that failed gate. A and B also
remain isolated experiments. This does not establish a useful general improvement
of complete default DTLX inference, nor rule out other algorithms or workloads.

The only production change is a minimal correctness repair to the existing
map-based LRU: if either age/list allocation throws after numerical insertion,
remove the just-inserted cache entry and undo its byte charge. It retains the old
containers, successful-path allocation order, lookup/eviction policy and all
performance defaults. The experimental hashes, embedded ages and same-view
shortcut are not adopted. A new native regression injects every allocation failure
in a warm LRU evaluation and then shrinks, disables and restores its cache.

## Final validation

Final Release native CTest passes **71/71**. The 12 development reference tests
pass as an initial 5 passes plus a successful 7-test retry after supplying the
existing `.bench-deps/dtlx-python` and `.bench-deps/python` paths. The initial
missing-module failures remain recorded. Assert-enabled Debug-O1 ASan/UBSan also
passes **71/71**; leak detection is disabled on this Mac. The final correctness-only
binary reproduces the baseline verification transcript and budget-shrink scientific
records/counters exactly, while recovering **504/504** warm-LRU allocation failures.
The baseline abnormal termination is independently reproduced in that final audit.
Installed version/resources and DNA/AA DTLX evaluate/infer pass with empty PATH
and explicit fixed rates. The original 22-file specification bundle is unchanged.
The actual installed final executable also completes the unchanged standing
five-method suite: **560/560 success**, 112/112 common inputs, 20 families,
reuse/import 0. Partial/failed/timeout/missing/unavailable/late-output/cache-error
are each zero. GeneRax DL/DTL and aioi DL/DTL/DTLX are all retained.

| Method | Success/planned | Normalized unrooted RF | Family-weighted wall s | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.1990 | 11.28 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.1997 | 11.32 |
| aioi_DL | 112/112 | 0.133551 | 0.3159 | 6.75 |
| aioi_DTL | 112/112 | 0.104577 | 0.3112 | 6.78 |
| aioi_DTLX | 112/112 | 0.086614 | 0.9563 | 8.31 |

These fresh 2026-10-27 timings use ML/JC, seed 0, one thread, 60-second whole-command
ceilings, 500000 aioi trials, 100 rounds and SPR5/K24. Means first average within
families, then weight the 20 families equally. One repetition is a regression
readout, not a speed-superiority claim; equal ceilings do not match consumed
CPU/time/evaluations. Historical timing epochs are not causal controls for this
correctness-only repair. Independent audit passes 560 keys/inventories/resources,
1120 RF checks, 224 GeneRax contracts and 336 native JC/schema/default/final-DTL
checks, maximum independent JC error 1.18e-11.

These are local M3/M4/M6 and T-B02/B05/B07 checks plus limited installed T-B03/B04
evidence. Linux/x86, clean OS distribution acceptance, leak detection, maximum-scale
ML completion and general inference speed superiority are not established.

## Reproduction and retained attempts

[Commands, gates and workload definition](../benchmarks/dtlx_speed_validation_20261027/README.md)
and [compact machine-readable evidence](validation/dtlx-speed-validation-20261027/summary.json)
point to all archived records under
`benchmarks/results/dtlx-speed-validation-20261027/`. The original experiment
made no commit, push or release. A later user request authorized a local checkpoint:
`53f1ab6` records only the existing-map LRU rollback, its regression and CMake
registration. That isolated HEAD-plus-fix snapshot also passes all1032 dynamically
counted allocation-failure recoveries; unrelated working-tree changes remain outside
that commit. The previously tested working snapshot has504 such allocation points.
The differing allocation counts reflect the two source scopes, not skipped faults.
No push or release was performed.

The first C preparation script rejected a non-unique replacement before writing
source. Its queued build was cancelled before compilation, then preparation was
corrected. The first CLI preflight expected an unnormalized dataset `paths` field
and failed before any inference; its empty result directory and traceback remain.
The retry uses the existing five-method dataset normalizer with the same six
registered identifiers. Neither failed preflight contributes a timing sample.
The first installed DTLX fixed-parameter smoke omitted the required explicit rate
file and correctly returned exit 2; the corrected smoke supplies that file.
