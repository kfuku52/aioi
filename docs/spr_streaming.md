# Streaming SPR candidates — 2026-10-15

This M4/M6 change addresses the remaining materialized SPR generation and ranked
candidate storage identified in [the repository audit](repository_efficiency.md).
The baseline is `cb08151`. The original `spr_neighbors()` implementation remains
unchanged as a development/native reference. No model, likelihood, rate fitting,
candidate order, tie rule, branch arithmetic or evaluation ceiling is changed.

## Implementation

`SprCandidates` owns one tree and restores at most six affected nodes before the
next edit. Its undo records preserve ordered children, parents, optional branch
lengths and labels. The edit repeats the reference's cut, length addition,
post-cut graft-parent lookup and length halving in the same order, including
targets at the original sibling edge. It preserves the root and NodeIds.

For a finite radius, breadth-first traversal stops at that radius in the
original graph, then sorts eligible targets by original postorder. Generation
stamps avoid clearing an O(G) distance array for every prune edge. Radius zero
retains the full postorder target scan. DFS leaf intervals identify descendants
without a per-prune set or subtree walk. Both paths retain the reference's
prune-major/target-minor order and first-occurrence deduplication.

Search stores `(pruned, target)` move descriptors after scoring. It copies a
tree when retaining an incumbent or refining a selected proposal, including
root refinement, stall rescoring, full-branch rescue and local-MSC ranking.
The existing materialized search path remains available through the native
`SearchOptions::stream_spr=false` control for differential tests; no new CLI
option or inference model is introduced.

## Exact duplicate removal

For distinct gene labels, a rooted tree is determined by its set of descendant
leaf clades. Assign the fixed source tree's leaves consecutive DFS indices. A
source clade is one half-open interval. Let U be the pruned clade, p its parent,
g the cut parent, W the original target clade and q the post-cut graft parent.
The new clade at p is U union W: if W originally contains U, the cut removes U
from W and the graft adds it back. Along the two source ancestor paths from
g and q to their LCA, cut-side clades lose U and graft-side clades gain U.
Shared ancestors are unchanged; skip p on the graft-side source path because
its replacement was handled separately.

Each changed clade is exactly a union/difference of source intervals, so at
most two disjoint intervals (four integers) suffice. Normalize adjacent unions
and boundary differences. Collect removed source clades with coefficient -1
and new clades with +1; sort and cancel matching clades. The resulting exact
signed difference uniquely identifies the candidate relative to this fixed
source. This also handles moves that reuse another node's old clade.

A 64-bit XOR fingerprint only selects a bucket. **Every bucket hit is resolved
by comparing the complete normalized signed clade differences**, recomputed
from the stored moves. No topology is accepted or discarded solely because of
a hash. Tests set the fingerprint mask to zero to force all moves into a single
bucket, then compare the full ordered output sequence to the independent
canonical-string reference. Thus correctness does not rely on collision odds.
Duplicate-label native trees retain canonical Newick deduplication, including
the original-tree exclusion. The CLI still requires unique gene labels.

## Costs and boundaries

For valid unique-label inputs, the iterator retains O(G+C) metadata/tree storage
and temporary O(h) clade differences, where C is the generated unique prefix
and h the affected ancestor-path length. It does not retain C full trees or
C canonical strings. A finite radius bounds the affected cut/graft paths;
unrestricted SPR still has a quadratic-size neighborhood and can involve long
paths. Exact collision resolution can cost more when buckets collide; forced
collisions remain correct. Duplicate-label compatibility retains the older
canonical-string storage costs.

Ranked search storage becomes O(C + R*G), plus one working tree/context, for R
materialized refined/incumbent candidates. Choosing to refine every candidate
can still materialize the whole neighborhood. Root scans, reconciliation
caches/solvers, sequence partials, memory ceilings and full 1000-species/10000-
gene acceptance remain separate issues.

A budget stop generates only the demanded prefix, including the last proposal
used by the existing budget check if it cannot be scored. Scientific evaluation
counts, attempted topology counts and stop reasons remain unchanged. The opt-in
`spr_candidates` timing counter now counts actual generation, so it need not
equal the old eager whole-neighborhood count on a partial scan.

## Validation and reproducibility

Release native tests pass 30/30, including optional research contracts. The SPR
unit's additional MSC diagnostics assertions were rebuilt and retested
separately (1/1). It passes **2,082,249 checks and 35,237 ordered proposals**:
all 105 rooted five-tip topologies at radii 0/1/2/3/5/100; 1000 randomized
six-tip move/layout/branch-length sequences; missing/zero lengths; non-root
internal labels; an unrooted trifurcating root; repeated labels/quoting; forced
fingerprint collisions; owned-source/copy/assignment/move/exhaustion behavior;
and a 1000-tip first-proposal test proving no suffix generation.

Forty-eight paired native searches compare the materialized/streamed paths with
JC/GTR+G4, sequence-only/DL/DTL/DTLX, fixed/all roots, radii 0/2/5, six evaluation
caps, branch optimization on/off, zero/nonzero refinement counts, actual flat-
likelihood fit callbacks and separate local-MSC guides. Ordered final trees,
scores, traces, all search counters and MSC diagnostic/cache accounting agree
exactly. These exercise 14 fit calls, 290 root candidates, 71 rescue candidates
and four MSC selection rounds. The callback consumes a real score evaluation; it is a test of the
stall/fit scheduling path, not a replacement inference score.

The fresh Release build uses `AIOI_ENABLE_REFERENCE_TESTS=OFF`. A separate
RelWithDebInfo build instruments the core and BEAGLE for ASan/UBSan and enables
the four development-only mathematical references: **29/29 CTests pass**
(25 native + dated ODE, exact X1, local-MSC and MSC-eta references). The final
expanded SPR unit passes separately under both Release and ASan/UBSan; the
production source is unchanged between these runs.

A fresh configure/build/install succeeds with Python, Rust and nwkit withheld
from PATH. The installed CLI succeeds with an empty PATH (including no compiler
tools) on version/resource discovery and fixed-DTLX SPR inference. The runtime
timing sidecar records 58 generated SPR candidates, so the new inference path
is exercised. This is macOS arm64 PATH isolation, not a clean OS image or
cross-platform distribution acceptance.

The original bundle passes all **21 manifest hashes and 22 ZIP entries**.
[Native environment](validation/spr-stream-native-environment.json),
[specification preservation](validation/spr-stream-preserved-spec.json),
`validation/spr-stream-{build,ctest,check-build,check-ctest}.log` and the final
`spr-stream-{check-,}unit-final.log` preserve the evidence. Reproduction uses
the bundled CMake, Release with benchmarks ON, or RelWithDebInfo with
`AIOI_ENABLE_SANITIZERS=ON`, `AIOI_ENABLE_REFERENCE_TESTS=ON`, the explicitly
selected development interpreter and absolute Python dependency paths.

Build logs are under `validation/spr-stream-*`; the initial missing-brace compiler failure is
preserved separately from the successful build. Raw history and original
specification files are preserved. No publication, remote creation or push is
performed; existing README image candidates remain untouched.

## Measured candidate generation

Twelve prespecified workloads × five paired repeats × two methods give **120/120 successful attempts**, zero failed/timeout/missing rows, and exact full ordered-node checksums/counts in every workload. Both methods use the same Release executable; the study verifies that the materialized reference function is byte-unchanged from `cb08151`. Each process has one warmup plus one measured sample, with method order alternating by workload/repeat.

| Shape | Genes | Radius | Demand | Proposals visited | Legacy ms | Stream ms | Ratio | Legacy peak MiB | Stream peak MiB | Success |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| balanced | 16 | 0 | all | 668 | 3.600 | 0.555 | 6.49× | 4.42 | 2.03 | 10/10 |
| balanced | 32 | 0 | all | 3292 | 32.696 | 3.395 | 9.63× | 21.92 | 2.39 | 10/10 |
| balanced | 64 | 0 | all | 14620 | 281.609 | 19.393 | 14.52× | 179.17 | 3.33 | 10/10 |
| balanced | 64 | 5 | all | 2652 | 43.458 | 6.516 | 6.67× | 34.59 | 2.22 | 10/10 |
| balanced | 128 | 5 | all | 5852 | 237.164 | 15.046 | 15.76× | 145.22 | 2.59 | 10/10 |
| ladder | 16 | 0 | all | 522 | 2.931 | 0.274 | 10.71× | 3.97 | 2.03 | 10/10 |
| ladder | 32 | 0 | all | 2554 | 21.599 | 2.708 | 7.98× | 17.78 | 2.19 | 10/10 |
| ladder | 64 | 0 | all | 11226 | 213.781 | 17.804 | 12.01× | 138.34 | 2.94 | 10/10 |
| ladder | 64 | 5 | all | 1306 | 24.848 | 2.011 | 12.35× | 18.41 | 2.12 | 10/10 |
| ladder | 128 | 5 | all | 2714 | 130.029 | 9.383 | 13.86× | 68.91 | 2.30 | 10/10 |
| balanced | 128 | 5 | prefix | 1 | 208.902 | 0.027 | 7654.33× | 145.17 | 1.98 | 10/10 |
| ladder | 128 | 5 | prefix | 1 | 135.981 | 0.026 | 5263.65× | 68.88 | 1.98 | 10/10 |

Full neighborhoods improve **6.49–15.76×** on these workloads. The 64-tip balanced unrestricted case falls from **179.17 to 3.33 MiB** process peak RSS; the 128-tip balanced radius5 case falls from **145.22 to 2.59 MiB**. Prefix ratios compare the same demand (one visited proposal): legacy still generates all 5852/2714 neighbors before returning that prefix, while streaming generates only one. They are not matched generated-work measurements.

Kernel wall time includes generation, full ordered-node checksumming, initialization and teardown. Source construction is excluded. Process RSS includes the whole process and warmup; it is not an allocator-only size. No statistical-significance or full-inference speedup claim is made. OS/CPU, commands, hashes, samples, load averages and all statuses remain in the frozen protocol/raw session. Background load and temperature were not controlled; own tests/builds finished before timing.

Raw immutable session: `benchmarks/results/spr-stream-v1/` (protocol, 120 attempt records, current-source snapshot and baseline Git archive). Tracked [summary](validation/spr-stream-kernels.json) and [protocol](validation/spr-stream-kernel-protocol.json) preserve the complete workload/denominator definition.

## Full inference regression

All **560/560** standing commands succeed, with 112 successes per method and
zero partial/failed/timeout/late/missing/unavailable/cache-error attempts.
GeneRax DL/DTL and aioi DL/DTL/DTLX run on every input. The unchanged registered
112-input/20-family suite uses 60s whole-command ceilings, one worker and one
timing repetition; aioi retains 500000 total counted trials, 100 rounds/K24,
all-root eligibility and SPR radius5. Shared ceilings are not matched consumed
time or likelihood-evaluation counts. All 560 timings are newly measured, with
zero reuse, 15 Oct 15:20:57–15:25:39 JST.

Independent verification passes 560 exact keys/inventories/RSS/commands,
224 GeneRax contracts, 336 native schemas/budgets/traces, 1120 RF checks and
five family means. All **336 paired old/new native scientific records,
gene-tree/branch files, search traces, metrics and counted evaluations agree
exactly**, after verifying 672 inventories across both sessions. Runtime/RSS,
paths, git identification and profile seconds are explicitly excluded. These
outputs also exercise the actual ML fit, root/refinement/rescue paths on the
common cohort. No new biological cohort or model claim is introduced.

Family-weighted whole-command means are GeneRax DL/DTL .2274/.2408s and aioi
DL/DTL/DTLX .3629/.3632/1.0961s. Whole-process RSS means are
11.2825/11.3193/6.4792/6.4938/8.1960 MiB in that order. RF remains
.1300/.0981/.1336/.1046/.0866. Current/historical full-inference measurements
have different ambient load and one repetition, so their ratios do not
establish a full-inference speedup. Historical timings remain dated as such.

See [five methods](five_method_comparison.md),
[independent verification](validation/spr-stream-five-method-verification.json),
[scientific equivalence](validation/spr-stream-scientific-equivalence.json) and
[source/binary/artifact freeze](validation/spr-stream-artifact-freeze.json).
The previous readout is preserved at
`validation/spr-stream-prior-five-method-comparison.md`; raw sessions remain
under `benchmarks/results/fair-spr-stream/` and the shared immutable run cache.

The measured binary is `build-spr-stream/aioi`, SHA-256
`dad9131154511e9a7dcf4de0c2c5f05a49775db0278b66800dc748c18952c3b2`.
The kernel freeze's 71 source hashes and all measured binary/library hashes
still match. The baseline `build-efficiency/aioi` also retains its frozen SHA.
