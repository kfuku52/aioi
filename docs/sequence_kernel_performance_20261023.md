# Sequence kernel performance, 2026-10-23

The adopted runtime guarded AA SIMD kernel and exact identity-category shortcut
reduce large AA inference-prefix time by26.8% in the final-binary confirmation.
They are separate commits, f813e28 and b5e3049. The projection-cache candidate is
not adopted: it adds overhead on small families and misses the prospective
large-data benefit threshold. Scientific scores, trees, traces and evaluation
work remain equivalent; no model, stopping rule or search setting is weakened.

The [registered protocol](validation/sequence-kernels-20261023-protocol.json)
preserves the original small-data rules and the prospective large-data supplement.
Baseline runtime is a4b1f17 (documentation snapshot4095e42); final runtime source
is821330a, software0.1.4-dev. The later validation commit changes only development
fixtures, dependency metadata and documentation. [Structured results](validation/sequence-kernels-20261023-results.json)
include commands, hashes, statuses, failed preflights, numerical checks and limits.
All raw runs, sources and failed prototypes remain under
`benchmarks/results/sequence-kernels-20261023/`. The two exported NIG inventories
verify all6,939 and602 files respectively; prior studies are preserved.

## Adopted changes

The MIT20-state partial/partial AVX override vectorizes four independent output
states while preserving the pinned generic even/odd sum order. Runtime CPU
feature detection guards registration. Only the hot function has an AVX target;
ARM omits this translation unit and SIMD-OFF retains the generic build. Alias
updates delegate to the original implementation. The exact identity shortcut
replaces both identity transition products with a partial product plus positive
zero, preserving category weights, gamma/invariant integration and scaling.
Generic and AVX implementations both apply it. Near identity matrices retain
all their original contributions.

The first SIMD prototype crashed during allocation recovery because optional
base flags were uninitialized; value initialization fixes the cause. A second
file-wide AVX proposal passed numerical tests but was rejected because generic
COMDAT code could require AVX before runtime dispatch. The final object audit
confines AVX instructions to the guarded override. No upstream SIMD target or
GeneRax source is imported.

## Independent small-data measurements

Two pre-existing AA families have35/36genes and51/246sites. LG+G4+I and WAG are
used for fixed-tree ML evaluation and complete DTL inference. One warmup plus
five alternating measured pairs per cell, CPU1,600second external watchdog.
Each variant has96/96 successful native processes, zero partial/failed/timeout/
missing; scientific records, trees, traces and evaluation work match exactly.

| Candidate | Host | Inference paired geometric wall ratio | Largest inference cell median ratio | Largest cell median RSS ratio |
|---|---|---:|---:|---:|
| SIMD | NIG/a026 EPYC9654 |0.610411|0.751679|1.000000|
| Identity | NIG/a026 EPYC9654 |0.888528|0.989763|1.000000|
| Projection cache | NIG/a026 EPYC9654 |1.014672|1.018568|1.126002|
| Identity | Mac/M2Max |0.905222|1.001891|1.019499|
| Projection cache | Mac/M2Max |1.019372|1.027821|1.124854|
| Adopted combination | NIG/a026 EPYC9654 |0.589758|0.753224|1.000000|

Ratios below1 mean less time/memory. Each inference estimate combines20 matched
pairs across four conditions, **two independent families**, not20families.
The combination is41.0% shorter on this cohort. Original acceptance requires
geometric mean of four cell medians<=0.98, each median<=1.05 and RSS<=1.1;
subsecond evaluations are auxiliary. The prospective large-data supplement can
rescue a minor small-data regression without weakening scientific equivalence.

These timings precede the cold partition-API ownership fix below. Final metadata
canaries compare16 processes/eight pairs with only software_version normalized;
all other scientific outputs agree. Final same-platform native profile hashes
also match the scalar baseline. The active ARM numeric source and dispatch are
identical to the timed identity prototype except for that unused cold API;
compiler flags have the same effective SDK. Earlier whole-library text equality
applies only to the pre-ownership build and is not claimed for final libraries.

## Huge-data confirmation using the actual final binary

The frozen JC100 fixture has1,000species and10,000gene sequences, seed2026101505.
The separately registered AA fixture has256sites on the same frozen trees and
mapping, LG+G4+I, shape0.45, invariant fraction0.3, seed2026102302. These are two
performance fixtures, not an original Fig.5 accuracy cohort or multiple
independent biological families. DNA is never reinterpreted as amino acids.

Fixed evaluation and fixed-parameter sequence-only branch/NNI inference use a
fixed root,60,000evaluation cap, max_rounds2 and seed0. Each cell has one warmup
plus three alternating measured pairs; both members share one CPU, allocation
and1200second watchdog. The final8-process canary passed before all32 native
timing processes were run:16 evaluation successes and16 partial inferences,
zero failed/timeout/missing. All capped inferences exit6; this does not establish
complete ML/reconciliation convergence at maximum scale. Scientific records,
trees, traces and evaluation work match after only software_version normalization.

| Final confirmation | Baseline median s | Final median s | Median paired wall ratio |
|---|---:|---:|---:|
| JC100 evaluation |0.2475|0.2669|1.065615|
| JC100 capped inference |1.7161|1.6998|0.993881|
| LG+G4+I256 evaluation |9.8285|5.4493|0.555836|
| LG+G4+I256 capped inference |58.9929|43.1481|0.732090|

Ratios are medians of paired ratios, not ratios of separate medians. Across the
six inference pairs, the geometric ratio is0.850130 (15.0% shorter); AA inference
is26.8% shorter. Maximum added RSS across all measured cells is1,101,824bytes
(1.05MiB). The preregistered executable gate applies to inference-prefix cells:
overall<=0.95, each inference cell median<=1.05 and added RSS<=64MiB. Auxiliary
DNA evaluation retains its6.6%/~0.02second startup-scale regression. We do not
claim that every operation is faster or reinterpret the gate after observing it.
The earlier prototype combination ratio0.83217 is retained but does not replace
this later, less favorable actual-final confirmation.

Individual huge-data inference ratios are0.843470 (SIMD),0.97287 (identity) and
0.99622 (projection cache). Identity passes its original small-data gate and the
huge no-inference-regression condition, so it remains an eligible constituent
under the registered scope; it alone misses the5% aggregate large-benefit gate.
The2MiB/64entry right-projection cache fails its small gate and the large-data
rescue; its AA inference median is about1.4% slower. Direct native/BEAGLE buffer
sharing is also rejected because the pinned scale-factor API/representation does
not support a valid exact exchange. Neither candidate enters production.

Large timings run on public medium/m01 (EPYC9654/GCC13.3), because other nodes'
schedulable memory was unavailable. Initial canaries request32GiB; measured native
peak8,517,947,392bytes (<8GiB) supports16GiB for final measured jobs. Earlier jobs
retain their actual32GiB requests. Small individual trials request2GiB; combined
trials use128MiB after a Slurm-step peak53,176KiB. No tested pair reaches its cap.
Site loader overrides are explicitly cleared for medium launches, while the
strict ELF dependency/hash collector is unchanged.

Initial fixed-mode commands incorrectly included a sequence-seed option:6 native
successes/6 failures of24 planned processes,12 not run. A256-evaluation diagnostic
then completed4success/4partial of32 planned;24 unrun after increasing both
cohorts' work prospectively. A strict loader-provenance preflight subsequently
stopped before native execution (0/32). These attempts and cancelled/not-run rows
are preserved and excluded from successful timing denominators.

## Final correctness and packaging evidence

The partition-range regression checks18,864,000 scalar/AVX values with zero bit
mismatches, covering categories, partial ranges, both aliases, signed zero,
underflow and near identity matrices. Native edge-profile and derivative probes
match3,360 profiles/48phase hashes on each of Mac and GNU, including model,
branch, topology, rollback, release, NodeId reuse and cache eviction changes.
Independent AA verification passes96 rows,32 input-hash checks, eight independent
Pade pruning states, four independent gamma/invariant checks and48 final
reconciliation/monotonic-trace checks (maximum AA error1.82e-11).

Final-source checks are Mac Release+benchmarks+references65/65 and full Debug
ASan/UBSan52/52 (macOS detect_leaks=0); GNU Release+benchmarks+references64/64,
SIMD-OFF complete native46/46, and four affected strict ASan/UBSan/LeakSanitizer
checks after the ownership fix. Before that fix the full GNU sanitizer suite
passed50/51: numerical values matched but one partition test leaked792,288bytes
in96 allocations. Its full failure logs and all50 prior successes are retained;
a fresh full51/51 GNU sanitizer run is not claimed. No sanitizer or tolerance
was disabled to hide that failure. Physical pre-AVX hardware, Windows and a fresh
OS image were not tested; baseline-ISA audit and SIMD-OFF cover the portable path.

Pinned BEAGLE's partition setter overwrote four derivative scratch owners. The
generated overlay now allocates replacements under scoped ownership, verifies
allocation, releases prior buffers, then publishes replacements. The regression
switches partitions down and back up. Normal native inference does not call this
partition API and requires THREADING_NONE. Original upstream files remain intact.

Constrained-PATH native builds, installs, relocation and installed DNA/AA analyses
pass on Mac and GNU with compiler/Python/Rust/nwkit absent from runtime PATH and
no loader overrides. The [built dependency closure](validation/beagle-sequence-kernels-built-files-20261023.json)
records original and generated sources, own MIT kernel and linked library hashes.
Actual final executable hashes are Mac9bd98ddf and GNU8d6138f8. The original
specification bundle's21 hashes are unchanged. A metadata verifier's initial raw
SDK-flag comparison failed on explicit-versus-default isysroot; compiler-driver
inspection confirms the identical effective SDK, and the corrected numeric/source
receipt passes. The initial log is retained.

Both standing DNA panels are refreshed using the actual post-fix Mac binary:
1120/1120success, zero partial/failed/timeout/missing/cache errors, no reuse/import.
Each560-row audit verifies keys, output inventories, commands,1120 RF results,
336 native independent pruning/schema/trace/final-DTL checks and336 fresh fixed
replays. These shared-host single-repetition timings are not causal kernel speed
measurements. See the [all-five readout](five_method_comparison.md); this DNA
cohort does not establish AA/huge-family accuracy superiority.

## Remaining GeneRax gap

A fresh one-family HBG284212_sim LG+G4+I DTL comparison on a026 has wall medians
89.709s aioi versus23.544s GeneRax (3.81x), one warmup plus three alternating pairs.
The previous same-host engine was195.820s versus23.653s (8.28x), retained with its
original timing date/build. This is method-native search/stopping work, not equal
likelihood-evaluation counts or a new100-family accuracy result. The fresh pair
uses the adopted active kernel before the cold ownership fix; final canaries
and numerical/source equivalence cover that later change.

A separate actual-final diagnostic takes91.127s, including sequence evaluation
36.415s and edge preparation36.312s (native inside preparation20.210s, outside
messages15.842s), edge evaluation5.819s, derivatives3.675s and reconciliation7.290s.
Counters overlap when nested: do not sum parents with children. Sequence evaluation
and repeated edge preparation remain the main bottlenecks. The tested cache does
not justify adoption; these measurements do not claim a giant-family GeneRax gap.

## Reproducing the large inputs

A fresh Mac generation matches all eight frozen DNA/AA tree, mapping and alignment
hashes, including the independently generated GNU AA fixture. Build development
benchmarks, then generate the original DNA fixture in a new directory:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BUILD_BENCHMARKS=ON
cmake --build build --parallel 2
build/aioi_timing_benchmark generate 1000 10000 100 balanced JC 1 on 2026101505 /tmp/aioi-jc100
mkdir /tmp/aioi-lg256
cp /tmp/aioi-jc100/gene.nwk /tmp/aioi-jc100/species.nwk /tmp/aioi-jc100/mapping.tsv /tmp/aioi-lg256/
c++ -std=c++20 -O3 -Iinclude benchmarks/sequence_scale_generate.cpp build/libaioi_core.a -Lbuild/lib -lhmsbeagle -Wl,-rpath,"$PWD/build/lib" -ldl -pthread -o /tmp/aioi-aa-simulate
/tmp/aioi-aa-simulate /tmp/aioi-lg256
```

The standalone development generator refuses an existing alignment. It adds no
product command or dependency. Use the frozen protocol's exact inference options
and compare every scientific record, tree and trace; do not substitute a wall cap
for its evaluation cap or relabel partial inference as convergence.
