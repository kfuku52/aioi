# Native workspace performance, 2026-10-23

Three individually evaluated improvements are selected: fixed-state branch
kernels, exact subtree site-repeat reuse, and contextual root/edge sharing.
The first two are committed as `6c8efb6` and `743b71f`; the contextual integration
is committed as `0255092`. Software
version is0.1.5-dev. The direct final-versus-f6254ed comparison is below; primitive
and superseded-prototype timings remain separate.

## Measurement scope

The [prospective protocol](validation/native-workspace-20261023-protocol.json)
records conditions, thresholds and supplements before their respective timings.
The [structured evidence](validation/native-workspace-20261023-results.json)
contains per-cell commands, input and binary hashes, statuses, timings and checks.
Raw immutable sources, builds, outputs and inventories are retained under
`benchmarks/results/native-workspace-20261023/` in the data checkout and its NIG
counterpart. Historical outputs are preserved.

All primary pairs use one allocated CPU on NIG, GCC13.3 Release, the same pinned
CPU BEAGLE source and one warmup followed by three alternating pairs. Each pair
runs on the same node/allocation. A host lock serializes this study's timed
processes. Other users' shared-node load is uncontrolled. Warmups are excluded
from timing ratios; failed or incomplete rows remain in the inventories.

The four inputs have1,000 species and10,000 gene sequences: JC100 sites,
LG+G4+I256 sites on the existing tree seed, LG+G4+I256 on tree seed2026102303,
and LG+G4+I1000 on that same new tree. These are **two underlying tree seeds**,
not four independent biological families. AA parameters are fixed at shape.45
and invariant fraction.3. The longest alignment has its own simulation seed.

The primary command uses sequence-only reconciliation `none`, fixed parameters
and root, NNI, branch optimization and two rounds. The first three cells have
60,000 counted evaluations; the AA1000 cell has15,000, registered before timing.
The watchdog is1200s. Work is identical **within** each comparison; raw times
across unequal caps are not compared. Every primary process reaches exit6:
these are inference prefixes, **not converged maximum-scale ML/DTL analyses**.

RAM requests follow measured peaks:1GiB for DNA,16GiB for AA256,48GiB for AA1000.
The first long-AA canary requested64GiB; its measured maximum24,915,775,488bytes
justified48GiB with more than2x headroom. Build/test jobs request two CPUs/4GiB;
small complete inferences request one CPU/512MiB. Site loader overrides are
removed for native execution and dependency collection.

## Individually adopted improvements

| Candidate versus f6254ed | Huge wall ratio | Worst cell median | Max RSS ratio | Primary status |
|---|---:|---:|---:|---|
| Fixed4/20-state branch kernels | .887865 | .980232 | 1.000092 | 32/32 partial |
| Reused exact subtree repeat classes | .938955 | 1.032700 | 1.004619 | 32/32 partial |
| Both | .841496 | .962977 | 1.004604 | 32/32 partial |

All three comparisons have zero failed/timeout/missing rows and zero scientific
differences. Each also passes its eight-process canary. An independent inventory
audit checks all24 completed canary/timing cells and120 native processes.

| Combined candidate cell | Median paired wall ratio |
|---|---:|
| Existing JC100 | .962977 |
| Existing LG+G4+I256 | .793869 |
| New-tree LG+G4+I256 | .776720 |
| New-tree LG+G4+I1000 | .854332 |

The branch implementation vectorizes independent output states while preserving
each ascending input-state sum and normalization order. It uses fixed4/20-state
arrays on x86 GCC/Clang without new ISA flags or intrinsics. ARM retains the
original loop because an initial ARM20-state prototype changed floating-point
bits; its arithmetic mechanism was not established. Other state counts retain
the generic path.

AA inputs with at least64 global patterns use first-occurrence representatives
for equal tip masks or equal pairs of descendant representatives. Full-key
equality resolves hash collisions. Class tables depend on topology and masks,
so branch updates can reuse them. Numeric partials/scales still use the original
model/tree/branch invalidation. Repeats apply to inside partials; descendant-only
classes are not incorrectly applied to outside messages. Dense CLV storage is
retained. DNA and short alignments retain their original path.

One AA cell is3.27% slower for repeat reuse alone. Its6.1% aggregate huge-data
benefit and all per-cell/memory bounds pass the registered criteria. The first
prototype rebuilt repeat classes during branch changes and regressed DNA; it is
not adopted. All measurements, including that negative result, remain preserved.

Two complete Fig.5 AA families, each with LG+G4+I and WAG, supplement the huge
prefixes. Each individual variant completes64/64 evaluate/infer processes with
exact scientific records, trees and traces. Inference geometric wall ratios are
.874849 for branch kernels and.973825 for repeat reuse; worst inference-cell
medians are.920730/.997958. These are two independent families, not64 replicates
of biological accuracy. Fixed evaluation and inference timings remain separate.

## Contextual root/edge sharing

Whole-tree scores can read the same scaled native inside partials used by edge
profiles. This removes duplicate search-time BEAGLE/native pruning work and
storage. After search, the large private workspace is released and a fresh
uncached BEAGLE instance independently verifies the returned state. The existing
absolute1e-7 final-score bound is unchanged; failures remain numerical errors.
There is no on-error backend or model fallback.

Two broader prototypes are deliberately superseded. Sharing at every size
completed all16 small AA canary processes with the same rooted topologies and
independent Pade errors at most1.64e-11, but its first LG+G4+I inference took
115.463s versus81.612s. This is one warmup/preflight pair, not a three-pair speed
claim. Its planned64 small timing processes and1120 standing-comparison commands
were superseded before timing and remain explicitly not-run.

Sharing for every cached alignment with at least1000 taxa passed all four giant
inference cells (32/32 partial, wall ratio.413906), but auxiliary fixed evaluation
revealed a real tradeoff: DNA/AA median wall ratios1.114293/1.234407, all16/16
successful. An evaluate-only command has no subsequent edge work to share.
That size-only route is not published. Its full tests,1120 successful five-method
commands, phase profiles and negative evaluation timings remain separate records.

The final CLI requests sharing only for **branch-optimized inference**, and the
workspace additionally requires caching and at least1000 alignment taxa.
`evaluate` and inference with branch optimization disabled retain whole-tree
BEAGLE evaluation. The original three-argument C++ constructor retains its
previous behavior and constructor symbols; an additive four-argument overload
lets branch-search callers opt in. Backend/branch-verifier metadata describes
the selected path. This changes no substitution/reconciliation model, search
radius, prior, stopping rule, public CLI option or saved-data format.

The1000-taxon boundary is a conservative application rule, not an estimated
optimal crossover. Boundary999/1000 checks include both original and opt-in APIs,
independent BEAGLE, native scaled pruning, model/length changes and workspace
release. Final maximum-size timings and standalone-evaluation confirmation are
reported separately from superseded prototypes in the structured results.

## Actual final contextual comparison

Final GNU executable `9975feddf14916e7236732f0d836524ffc475750f21a8ed61b6747a206d56440` uses the frozen source
archive `d5ff49c647e79311e8cf24e729ff4ba5eaa46faa0deee0c16e10602568fd3aca`. Every one of
132 runtime/header/test/reference/CMake files matches the production worktree.
The same four inference prefixes complete32/32 planned processes as exit6/partial,
with zero failed/timeout/missing. Eight separate canary processes also pass.
Every sampled final independently verified objective and rooted topology agrees;
the counter differences and changed root arithmetic remain visible in the raw
records. A fresh independent inventory audit checks all40 processes.

Final paired inference wall geometric ratio is0.426066
(57.4% shorter), worst cell median
0.650636, maximum cell median peak-RSS ratio
0.645833. Ratios are candidate/baseline and include every timed
pair; warmups are excluded. These are sequence-only, fixed-parameter **partial
prefixes**, not completed maximum-scale ML/DTL inference or an accuracy ranking.

| Final cell | Median paired wall ratio | Median peak-RSS ratio |
|---|---:|---:|
| Existing JC100 | 0.289854 | 0.645833 |
| Existing LG+G4+I256 | 0.495544 | 0.580811 |
| New-tree LG+G4+I256 | 0.423238 | 0.582182 |
| New-tree LG+G4+I1000 | 0.650636 | 0.535302 |

The standalone-evaluation guard is confirmed with16/16 successes and equivalent
scientific outputs. Both cells pass the prospectively recorded1.05 wall/1.1 RSS
bounds. The superseded23.4% AA evaluation slowdown is not inherited by this route.

| Fixed evaluation | Median paired wall ratio | Median peak-RSS ratio |
|---|---:|---:|
| Existing JC100 | 0.996945 | 0.999835 |
| Existing LG+G4+I256 | 0.991670 | 0.999836 |

Small confirmation uses the same eight frozen NIG input-role hashes relocated to
Mac, with actual final and frozen0.1.4-dev Mac executables. All64/64 processes
succeed and scientific records, trees, traces and work match after software-version
normalization. Inference geometric wall ratio0.993711, worst inference
cell median1.020708, maximum RSS ratio1.011460. This fresh shared-M2
measurement is distinct from the earlier GNU individual-primitive timings;
architectures and timing dates are not pooled. CPU affinity is not controlled on
Mac. Other host load is recorded and uncontrolled.

Final Mac Release+references67/67 passes. The final constructor/context-only
change passes7/7 affected ASan/UBSan tests after the parent arithmetic snapshot's
full54/54 pass; macOS uses detect_leaks=0. Final GNU Release+references66/66,
full strict ASan/UBSan/LeakSanitizer53/53 and SIMD-OFF48/48 pass. The boundary/API
regression contains40 independent likelihood comparisons. Both platforms retain
the small3,360-profile/48-phase hashes; large native-root arithmetic is checked
separately. Constrained native-only build/installation, actual Mac relocation,
empty-tool-PATH DNA/AA analyses and a10,000-tip shared-path inference pass.
The original three-argument constructor C1/C2 symbols remain present alongside
the additive overload. No new BEAGLE source/overlay/ISA requirement is introduced.

A separate instrumented AA256 prefix matches its uninstrumented result/tree/work.
The following exclusive wall times partition nested work, and are diagnostic,
not additional paired speed estimates. Search-time whole-tree and edge work
share native partials; the retained full BEAGLE final verification still appears
in sequence-evaluation/setup time.

| Exclusive phase, seconds | f6254ed | Final |
|---|---:|---:|
| sequence_evaluate | 16.7012 | 2.1398 |
| native_prepare | 18.6390 | 9.2347 |
| edge_outside | 4.0233 | 2.7179 |
| edge_evaluate | 2.2222 | 2.2126 |
| edge_derivatives | 0.4899 | 0.4654 |
| sequence_setup | 1.1042 | 0.9875 |

All12 final frozen-operation replay processes pass, with identical16-edit,
root-score, edge-profile and derivative schedules. Their numeric differences,
three alternating process pairs and inner timing ratios are stored separately.
This checks reduced duplicate computation without inferring speed from fewer
search evaluations. Dense CLV storage and some matrix/outside work remain;
these results do not establish that the own kernel is faster than coraxlib.

Final giant work ran only after the full GNU check job. Nodes were selected from
public medium capacity because a026 had abundant physical free RAM but only
2600MiB unreserved Slurm memory. RAM requests remain1/16/16/48GiB; no allocation
was bypassed or under-requested. One CPU is allocated per native pair and the
same host lock serializes this study's giant/profile/replay jobs. Aggregate
Slurm caps are15min per giant cell and the process watchdog is1200s; all rows
complete within both. Node/library inventories are retained per pair. A shared
DNS configuration-discovery failure affected status queries; explicit use of
/etc/slurm/slurm.conf restored the same cluster client, without changing its
configuration. Cancelled pending requests and scheduler amendments are retained.

The1000-taxon rule has numerical boundary coverage, but the1000–9999 range and
completed giant-family ML/DTL are not separately certified for throughput or
accuracy by these fixed prefixes. ARM giant-AA throughput, physical pre-AVX
hardware, Windows and fresh OS images are not tested. The older one-family
GeneRax AA ratio remains historical; no new whole-AA GeneRax speed claim follows
from these sequence-only prefixes.

## External library experiment

An external executable compares the exact same frozen matrices, tip masks,
pattern weights and full-pruning operation schedule. Each of three rotating
process repetitions contains one warmup and three timed traversals. Model setup
and repeat-map construction are excluded from the inner timer; process wall/RSS
and setup failures are retained. This measures a kernel, not an optimizer.

| Library/kernel | DNA JC100, seconds | AA LG+G4+I256, seconds |
|---|---:|---:|
| Current BEAGLE generic | .015197 | 2.306799 |
| Current own BEAGLE AVX20 | unavailable | .771114 |
| Upstream BEAGLE SSE | .013866 | 1.396434 |
| coraxlib AVX2 | .006813 | .493413 |
| coraxlib AVX2 with repeats | .005302 | .199664 |

The AA alignment compresses to203 global patterns. coraxlib with repeats takes
about one quarter of the current AA AVX kernel time here; that does not imply a
fourfold whole-inference speedup. Upstream SSE is slower than the existing own
AA AVX kernel. Requested upstream AVX resources and current AVX DNA are absent:
the36 planned rows contain27 successes and9 explicit resource failures
(`BEAGLE -6`, exit1), not36 numerical successes. Maximum coraxlib score differences
are1.60e-8 for DNA and9.31e-10 for AA. These external-only checks use their stated
scale-aware tolerance; product tolerances are unchanged.

Sources are pinned BEAGLE `615c85312953c7febffc0d79b213d060e5302412` and coraxlib
`433985298e32636b30ea499fd443b89e9a955242`. The latter is AGPL-3.0 according to its
[official repository](https://github.com/Exelixis-Lab/coraxlib). It is compiled
and linked only into the separate benchmark executable. No coraxlib/GPL/AGPL
implementation or dependency is added to aioi. Product dependency licenses and
the pinned BEAGLE source/overlays remain unchanged.

## Retained unsuccessful setup attempts

The initial local repeat canary lacked the frozen AA alignment at its old path;
both CLI failures are retained. The corrected location is checked against the
original input hashes. An earlier local controller/inventory preflight also
failed before native timing. The obsolete NIG repeat-v1 controller read an old
`canary-rows` path: its eight canary processes do not constitute a full repeat-v1
NIG timing comparison. No mislabeled gate from that controller is used above.

The first external exporter failed to compile a mixed-width initializer list;
explicit NodeId casts repaired that harness. The original source/log is retained.
A shared-small preflight failed because the independent verifier module had not
been copied; the unchanged verifier was then transferred and its16-process
canary completed. An allocation waiting only for this study's host lock was
cancelled before native execution and resubmitted on another node. A generated
Mac shared-delivery controller initially duplicated its source-path prefix and
failed before configuration. That log is preserved and the path is corrected.
These setup attempts are separate from the primary native-process denominators.

## Primitive candidate verification and retained limits

The combined0.1.5-dev source passes Mac Release with independent references
66/66 and full ASan/UBSan53/53 (`detect_leaks=0` on macOS). GNU passes Release
with independent references65/65, full strict ASan/UBSan/LeakSanitizer52/52 and
SIMD-OFF native47/47. Both platforms preserve the frozen3,360-profile/48-phase
hashes. The permanent216-check regression exercises repeated patterns, length
and model changes, NNI, rollback, release, relabeling and NodeId reuse against
independent pruning and finite differences. Allocation-failure tests include
160-pattern AA inputs.

A constrained-PATH native build and physically relocated installation pass on
Mac. Installed native runtime checks on Mac/GNU run without compiler, Python,
Rust, nwkit, other commands on PATH or loader overrides. Linux installation is
tested in place; a second physical Linux relocation is not claimed. There is
no new BEAGLE overlay/ISA change. No physical pre-AVX machine, Windows or fresh
OS image is tested. The original bundle's21 SHA-256 hashes match.

The [standing five-method comparison](five_method_comparison.md) uses the actual
final0.1.5-dev executable and freshly runs both distinct112-input/20-family DNA
panels:1120/1120 success, no partial/failed/timeout/missing/cache errors, no reuse
or import. Per-row RF/quartet/root metrics match0.1.4-dev. Each panel's independent
audit checks560 execution keys/inventories/commands,1120 RF calculations,
336 native schema/trace/independent sequence/final-DTL checks and336 fresh
fixed-state replays. Single-repeat shared-Mac panel timings are not used as
paired causal performance evidence.

The earlier one-family AA GeneRax comparison remains historical. These native
kernel measurements do not establish a new whole-AA GeneRax speed ratio or a
general accuracy advantage. Shared-workspace experiments are evaluated
separately because their root arithmetic can change search trajectories.

To reproduce the primary command with separately built immutable binaries:

```sh
aioi infer --species-tree DATA/species.nwk --gene-tree DATA/gene.nwk \
  --alignment DATA/alignment.fasta --mapping DATA/mapping.tsv \
  --datatype aa --model LG+G4+I --gamma-shape .45 --invariant-fraction .3 \
  --parameter-mode fixed --reconciliation none --root-search fixed \
  --root-support off --threads 1 --seed 0 --branch-optimization on \
  --topology-moves nni --max-evaluations 60000 --max-rounds 2 --prefix NEW/aioi
```

Use15,000 for AA1000; use DNA/JC without AA/Gamma/I options for JC100. Preserve
each process's outputs and inventory, alternate immutable before/after binaries,
and retain exit6 rows. The structured protocol/cell records contain exact
commands, caps, input hashes and the original measurement environment.
