# Large-AA full inference follow-up, 2026-10-23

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


This study preserves both the original full-run protocol and subsequent user
resource amendments. Historical timing scopes are kept distinct from final
integration validation. The
[registered suite](../benchmarks/generax/fair_large_aa_full_20261023_suite.json)
retains GeneRax DL/DTL and aioi DL/DTL/DTLX on eight inputs: three Fig.5 families
selected prospectively by descending gene count/site count/ID, plus one
16-species/1000-gene synthetic family, each under LG+G4+I and WAG. There are40
primary analyses. The synthetic generating tree is the initial tree and its
alignment uses LG+G4+I, shape.45, invariant fraction.3, seed2026102305. It is a
scale fixture, not a DTL simulation or a fourth biological Fig.5 replicate.

## User stops the final frozen baseline, 2026-10-26

The user explicitly requested stopping the remaining old case and proceeding.
Inference21585200 is CANCELLED after26h50m35s; its unstarted dependent audit
21585201 is also CANCELLED. All steps terminate with signal15 and the queue is
empty. Checkpoint19 retains19 hashed files, including raw partial progress,
resource/command/preflight records, cancellation accounting and the comparison.
No normal result or scientific output seal is invented for the cancelled run.

The unchanged v4 comparator rechecks every eligible input/key/output inventory:
**23/24 native pairs match exactly**, including scientific state, tree, trace and
work. Its only pending pair is34 (baseline-not-normal). Baseline remains
**39/40 normal and independently audited**; the experimental two-patch binary
remains**40/40 normal and independently audited**. The cancelled oldLG1000DTLX
final likelihood, RF, eta and final pair equivalence remain unknown. Original
6h/12h/23h timeouts, parser failures and resource-only retries remain recorded.
This explicit user resource stop amends the former40baseline/24pair adoption
prerequisite; it does not establish the missing scientific result.

The two selected changes are separately committed after integrating main through
`ba7e678` (0.1.13-dev). The native AVX helper uses main's `target("avx")` and
`-ffp-contract=off` compatibility contract. Rejected experimental frontier/eager
patches are absent. Existing independently published main improvements remain.
Final integration is prepared as0.1.14-dev; its source differs from the historical
experimental0.1.7 measurement, so current-source delivery checks and a fresh
actual-binary five-method refresh are required before push. NIGjob21607719 completes checks/timings but fails its audit import;
21608214 repairs that dependency and passes the independent audit.

[Cancellation,23pair hashes and source/delivery provenance](validation/large-aa-user-cancellation-20261026.json).

## Experimental LG1000 DTLX completes, 2026-10-25 13:29 JST

The experimental first-two-patch binary now has **40/40 normal, independently
audited analyses and8/8 all-five common inputs**. Resource23 retry34 finishes
normally in71017.79s (19h43m38s),1CPU,945.48MiB peak,514rounds and94,253,372
counted evaluations. Its stop is `no-improving-tested-move`, with no exhausted
budget. Audit21575578 passes the exact original new-binary ELF environment,
key/inventory/command, two independent RF checks, schema/trace, independent
AA/Gamma-I, final DTL and fresh fixed-state replay. AA/Gamma errors are
3.49e-10/8.88e-16; fresh replay is exact and final-DTL difference9.09e-13.
The same audit wrapper rechecks the39 prior normal audit/result seals, with no
unmatched or failed cases. Original39normal/1timeout plus this1normal retry
remain41 attempts; the original12h timeout retains null scientific metrics.

The newly complete synthetic1000-gene/256-site LG+G4+I input gives:

| Method | Normal outputs / planned | Normalized unrooted RF | Process seconds | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL |1/1|**.000000**|1979.37|109.50|
| GeneRax DTL |1/1|.001003|1868.74|114.00|
| aioi DL |1/1|**.000000**|30591.65|884.11|
| aioi DTL |1/1|.001003|35823.10|908.70|
| aioi DTLX |1/1|.002006|71017.79|945.48|

All five use the same alignment/species/mapping/initial generating tree; none
recovers its correct root. This is a scale fixture, not a DTL-generated
accuracy cohort, and remains separate from the3-family Fig.5 means below.
All methods are retained: DL and DTL tie their GeneRax counterparts on unrooted
RF here, while DTLX is worse than GeneRax DTL and takes more observed time/RAM.
GeneRax/other native LG jobs have12h scheduler ceilings; the DTLX retry has23h.
These1CPU/8GiB, single-repeat shared-node observations retain distinct exact
ELF contexts/resource epochs and tool-specific work. Ratios are not causal
optimization speedups or matched consumed-compute comparisons.

At this historical checkpoint baseline remained39/40normal/audited: resource72 oldDTLX21585200 was still running
on m03. Native equivalence remains23/24; final comparatorv4 is not run until
both variants have40 normal independently audited results. No production
adoption or push occurs. Checkpoint18 contains98 locally SHA-verified files,
including the completed run, audit, prior39 references and retained timeout.
[Full result, all-five values and provenance](validation/large-aa-full-20261025-new-lg-dtlx-complete.json).

## Frozen LG1000 DTLX resource recovery, 2026-10-25 04:36 JST

The frozen DTLX34 resource23 attempt reaches its82740s process watchdog:
82740.28s, exit-9, status timeout, no final RF/eta or peak-RSS/CPU value.
The Slurm collector finishes0, which is not a normal inference completion.
The original6h and this23h attempt remain sealed and retained. The final23h
audits recheck normal32/33 on matching m01; a049 matches neither environment
and audits0 cases. Neither subset audit validates timed-out34 or all40.

A fresh resource-only72h attempt21585200 starts on the same m03 environment,
1CPU/8GiB, process259080s, with dependent independent audit21585201.
Registration and allocated-worker preflight pass: same frozen source archive,
binary, original entire ELF record, input hashes and normalized inference argv.
Only external wall/timing scope changes; no model, precision, stopping-rule or
resume change. The new key is410af356b9793a6defb8639a8048652217d206f530a491968172f1ed809fce16.
The copied auditor changes only five lines selecting the new normal34 directory;
all mathematical/key/command/engine/schema/trace/fresh checks are unchanged.
Comparatorv4 is prepared with explicit72h baseline phase selection but is not run.

Both variants remain39/40normal/audited and23/24native pairs exact. The new
DTLX23h retry21575577 continues separately. Final normal receipts, independent
mathematical audits and all24-pair/source/check gates still precede adoption/push.
Checkpoint17 SHA and all49 files are verified locally. No failed/partial science
or estimated final metrics are extracted from progress records.
[Attempts, exact resource-only guards and audit-source delta](validation/large-aa-full-20261025-baseline-dtlx-resource72.json).

## Frozen LG1000 DTL completion, 2026-10-24 20:02 JST

The frozen0.1.6-dev LG1000 DTL resource23 attempt33 completes normally after
51699.24s,1CPU,889.84MiB peak,437rounds and78,808,489counted evaluations.
Independent audit21578868 on the matching m02 ELF environment passes exact
key/inventory/command, rooted/unrooted RF, schema/trace, independent AA/Gamma-I,
final DTL and fresh fixed-state replay. Maximum AA/fresh differences are
4.37e-10/2.91e-11; final-DTL difference is2.73e-12.
Its model/scores/search/parameter diagnostics, tree and scientific trace/work
match experimental new33 exactly (trace version metadata is excluded, as in the
registered comparison). The new fit took35823.10s and908.70MiB. Old/new ran on
m02/a026 with the same CPU model but differing bundled CPU-plugin hashes and
uncontrolled shared load/start times; these are descriptive single-run times.

Both baseline and experimental variants are now39/40normal and independently
audited;23/24native pairs are scientifically exact. Only LG1000 DTLX remains on
each side, with the new resource23 retry running. The original new12h timeout
and earlier baseline attempts remain preserved. The all40normal/audit and final
source/equivalence/check gates still precede production adoption and push.
No prior successful inference or test suite is repeated.
[Completion, exact pair and checkpoint16](validation/large-aa-full-20261024-baseline-lg-dtl.json).

## Matched completed-input readout, 2026-10-24 16:06 JST

The actual experimental0.1.7-dev binary has39 normal independently audited
outputs and one original timeout among40 planned analyses. A fresh checksum/key
and audit-seal readout finds **7/8 inputs with all five methods normal**: all six
Fig.5 family/model conditions and the synthetic WAG input. The incomplete LG
synthetic input is retained as4normal/1timeout and excluded from every method's
common-input means. No pending retry is treated as completed. The three Fig.5
families are independent units; two model conditions do not create six families.

| Method | LG+G4+I mean normalized unrooted RF | Mean process seconds | WAG mean normalized unrooted RF | Mean process seconds |
|---|---:|---:|---:|---:|
| GeneRax DL |.42646|224.41|.13799|41.06|
| GeneRax DTL |.19702|205.66|**.08155**|55.31|
| aioi DL |.22380|1032.93|.11231|222.52|
| aioi DTL |.23016|1291.79|.14813|321.01|
| aioi DTLX |**.17736**|4162.55|.13010|1545.85|

Each cell averages the same3/3 Fig.5 families equally. Lower RF is better.
For LG, aioi DTLX has the lowest mean, but its paired results versus GeneRax DTL
are one better, one equal and one worse. For WAG, aioi DTL and DTLX each have
higher RF than GeneRax DTL in all three families. These size-selected three-family
results do not establish an overall accuracy advantage.

The separately completed synthetic1000-gene/256-site WAG input gives:

| Method | Normal outputs / planned | Normalized unrooted RF | Process seconds | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax DL |1/1|**.000000**|513.52|42.00|
| GeneRax DTL |1/1|.003009|567.04|46.50|
| aioi DL |1/1|.001003|970.89|224.18|
| aioi DTL |1/1|.002006|1154.56|221.64|
| aioi DTLX |1/1|.003009|5899.53|236.77|

This is a scale fixture starting at truth, not a DTL simulation or a fourth
Fig.5 family; it is excluded from the Fig.5 means. All35 observations in these
two tables stop normally before their21540s external ceilings. Each requests
one CPU; Fig.5 jobs request1GiB and the WAG scale jobs8GiB. Times are descriptive,
single-repetition, distributed shared-node observations with different exact
ELF contexts and tool-specific search/stopping work. They are not causal kernel
speed or matched consumed-compute measurements. Existing fixed-work experiments
remain the controlled evidence for the optimization candidates.

All40 execution identities/input and output inventories and the39 normal
result/audit hashes were rechecked, without repeating inference or mathematical
audits. The actual binary is unchanged from the external two-candidate study.
[Per-family values, exact keys, statuses and aggregation proof](validation/large-aa-completed-five-20261024.json).

## External 0.1.7-dev: 1000-tip LG completions

At 2026-10-24T07:17Z, the experimental first-two GNU binary has **39/40 normal,
independently audited outputs**. All30 Fig.5 cases, all5 WAG scale cases, both
GeneRax LG scale cases and the native LG DL/DTL cases are complete. The native LG
DTLX first attempt reached its external43140s watchdog; a separate23h retry is
queued. All40 original attempts are collected:39 normal,1 timeout. The frozen
baseline now has38/40 normal/audited outputs: its LG DL retry is complete,
with the two resource-only23h DTL/DTLX retries running. Neither full40 gate is satisfied;
the production C++ changes and push remain pending.

The newly completed case has1000 genes/256 sites, estimates LG+G4+I and uses the
same registered scale input and all-five-method scope. These are individual
observations, not a completed five-method set:4/5 normal,1/5 timeout,0 failed,
partial or missing; the complete-method intersection is0/1 inputs. All five original
LG scale attempts have one CPU,8GiB, a12h scheduler/43140s process ceiling and one
repetition. Shared-node and exact library contexts are recorded separately.

The original new-run metadata says `maximum_workers=8`, but this was not a global
scheduler limit: three independent arrays each permit four tasks, for a potential
maximum of12. Accounting for all40 primary allocations, including the sequential
canary, shows a peak of10; every allocation requests one CPU. The original keys,
protocols and output seals are preserved with this explicit correction. Do not
interpret these times as an eight-worker experiment or a causal speed comparison.
A corrected producer declaration and distinct future timing epoch are prepared,
without changing or resubmitting the current runs. The separate paired fixed-work
candidate evidence is unaffected.
[Accounting and metadata correction](validation/large-aa-full-20261024-concurrency-erratum.json).

| Method | Normal outputs / planned | State | Process seconds | Peak MiB | Normalized unrooted RF |
|---|---:|---|---:|---:|---:|
| GeneRax DL |1/1|audited|1979.37|109.50|.000000|
| GeneRax DTL |1/1|audited|1868.74|114.00|.001003|
| aioi DL |1/1|audited|30591.65|884.11|.000000|
| aioi DTL |1/1|audited|35823.10|908.70|.001003|
| aioi DTLX |0/1|timeout;23h retry queued|43140.19†|—|—|

† The timed-out attempt's consumed wall time is retained; its final science,
RF and missing process CPU/RSS measurements are not extracted or imputed.
Slurm reports collector completion with exit0, but the inference row has
`status=timeout`, exit-9 and `finished_before_deadline=false`.

The new DL result stops normally after366 rounds and64,615,462 counted
evaluations. Independent AA pruning differs by3.78e-10, Gamma/I by2.22e-15 and
fresh fixed-state replay by2.91e-11; final reconciliation difference is zero.
Both RF calculations, exact execution key, original output inventory, schema,
command, trace and actual engine/libraries pass the auditor. Unrooted RF zero
does not imply a correct root. This fixture starts at its generating tree and is
not a DTL simulation. Its corresponding frozen-baseline DL retry is now normal
and independently audited. All scientific fields, final tree, trace and work
are exactly equal between versions, including64,615,462 counted evaluations
and366 rounds. This adds one new pair to the21 previously confirmed pairs;
the final all24-pair/all40-normal gates remain pending. The GNU binary SHA256 is
`bf2f04c2c08d083a552ea3a6d6109490fa4b4781a4180b70b52be7a2863ee04b`.
[Sealed completion and independent audit](validation/large-aa-full-20261024-first-lg-native.json).

| Version, LG1000 DL | Process seconds | Peak MiB | Normalized unrooted RF |
|---|---:|---:|---:|
| Frozen0.1.6-dev baseline |42467.13|886.24|.000000|
| External0.1.7-dev two candidates |30591.65|884.11|.000000|

Both runs use one CPU on m02, the same EPYC9654, collector, environment and
system-library hashes. The bundled BEAGLE CPU plugin hashes differ and remain
recorded in their respective exact execution identities/audits. Start times and
shared-node load are not controlled; these are single observations, not a
confirmed causal speed factor. No binary/library fingerprint check is relaxed.
The baseline audit passes independent AA/Gamma-I/fresh-state/final-DTL differences
of3.78e-10/2.22e-15/2.91e-11/0, plus both RFs, schema, trace, key and command.
[Baseline completion and exact scientific-pair proof](validation/large-aa-full-20261024-baseline-lg-dl.json).

The DTL case completes normally after437 rounds and78,808,489 counted
evaluations. Its independent AA/Gamma-I differences are4.37e-10/3.55e-15,
fresh fixed-state difference2.91e-11 and final reconciliation difference2.73e-12.
The exact-engine audit also rechecks the original seals of all38 prior audited
outputs. The DTL root is incorrect, and its baseline remains incomplete, so the
same limits on accuracy and before/after timing claims apply.
[DTL completion, sealed checkpoint13 and independent audit](validation/large-aa-full-20261024-lg-dtl-native.json).

The resource-only DTLX retry is job21575577, with independent audit21575578
queued after it. It retains one CPU/8GiB, the exact binary/source/input hashes and
normalized inference argv, model, precision, seed and stopping/search conditions;
only the external process/scheduler limits become82740s/23h, with a distinct
execution/timing scope and one inference worker. It starts fresh in a separate
folder, preserving the original timeout. Registration preflight passes; actual
allocated resources and exact original ELF libraries are checked before inference.
The mathematical auditor retains all original checks and the later final native
comparison must select this attempt only after a normal receipt and sealed
preflight. The original three final audit batches recheck all39 prior sealed
normal outputs; they do not validate the timed-out case.
[Resource amendment, attempts and independent-audit plan](validation/large-aa-full-20261024-resource23-retry.json).

## Frozen baseline comparison and pending conditions

At the [2026-10-23T15:01Z checkpoint](validation/large-aa-full-20261023-checkpoint4.json),
37/40 distinct analyses have normal outputs. All30 Fig.5 analyses and all five
1000-tip WAG analyses are complete. Three1000-tip LG+G4+I native analyses are
incomplete. All three first attempts subsequently reached the21540s external
watchdog and are recorded as timeouts, with no scientific output extracted.
The originally queued3-day requests have not executed. Under
[resource amendment11](validation/large-aa-full-20261024-amendment11.json),
23h/82740s attempts for the same three cases request the original8GiB and one CPU.
The never-started3-day duplicates were cancelled after the new configurations
passed preflight. At2026-10-24T07:17Z, the LG DL retry has completed and passed
independent auditing, bringing the current baseline count to38/40. Only the DTL
and DTLX23h retries remain running. Queued scheduler forecasts are provisional: shorter jobs have
started despite distant nominal predictions.
The four original GeneRax format failures and four successful format-only repairs
remain separate attempts. The earlier37 normal outputs passed the independent
auditors, including exact keys/inventories/commands and74 RF checks. The21 native
outputs also pass schema/trace/AA pruning/final reconciliation and fresh fixed-state
replays. Maximum independent AA error is3.20e-10, Gamma/I error7.11e-15, fresh-state
difference2.91e-11 and final reconciliation difference1.82e-12.

Completed Fig.5 means below weight each of the three families equally. All cells
have3/3 normal outputs. This selected three-family scope does not establish an
overall accuracy advantage. Times are distributed, single-repetition descriptive
observations; models, search schedules and stopping rules differ between tools.

| Estimation model | Method | Mean normalized unrooted RF | Mean process seconds |
|---|---|---:|---:|
| LG+G4+I | GeneRax DL | .42646 |211.31|
| LG+G4+I | GeneRax DTL | .19702 |186.61|
| LG+G4+I | aioi DL | .22380 |1115.67|
| LG+G4+I | aioi DTL | .23016 |1346.27|
| LG+G4+I | aioi DTLX | .17736 |4158.18|
| WAG | GeneRax DL | .13799 |42.02|
| WAG | GeneRax DTL | .08155 |54.59|
| WAG | aioi DL | .11231 |236.85|
| WAG | aioi DTL | .14813 |328.57|
| WAG | aioi DTLX | .13010 |1561.30|

The completed1000-gene/256-site WAG scale input starts at its generating tree.
It is excluded from the biological Fig.5 means and is not a DTL simulation.
GeneRax repairs request2GiB; original native scale jobs request8GiB. All request
one CPU, but these allocation ceilings and the distributed node/library contexts
are not identical. The three native LG+G4+I scale rows remain explicitly pending.

| Method | Normal outputs | Process seconds | Peak MiB | Normalized unrooted RF |
|---|---:|---:|---:|---:|
| GeneRax DL |1/1|567.99|42.00|.00000|
| GeneRax DTL |1/1|574.70|46.50|.00301|
| aioi DL |1/1|1219.08|225.58|.00100|
| aioi DTL |1/1|1423.90|223.23|.00201|
| aioi DTLX |1/1|6246.38|237.58|.00301|

## Paired fixed-work experiments

[Amendment10](validation/large-aa-full-20261023-amendment10.json) explicitly changes
the timing sequence before any candidate timing was observed: after the completed
1000-tip WAG five-method input and all30 Fig.5 outputs pass the35-row independent
gate, exploratory fixed-work timings may run while the three LG inferences continue.
All40 normal outputs and final-binary validation remain adoption/full-study gates.
No method/model/input is removed and no pending inference is shortened.

Two external candidates pass the registered fixed-work gates. Their controlled
replays use1000 and10000 AA genes,256 sites, LG+G4+I and WAG; every comparison has
one warmup pair and three alternating measured pairs under one CPU allocation.
The baseline likelihood translation unit is recompiled with the same compiler and
flags as each candidate. All100 processes finish normally:72 measured,24 warmup,
four separate baseline profiles. Every pair matches the complete scientific
digest/tree/work counters. These public-tree/model/branch operations are not
complete ML inference and retain public validation walks.

| Genes | Model | Structural-class reuse wall ratio | Native AVX wall ratio | Combined wall ratio |
|---:|---|---:|---:|---:|
|1000|LG+G4+I|.96493|.79554|.76786|
|1000|WAG|1.00993|.80340|.79359|
|10000|LG+G4+I|.91691|.82144|.75390|
|10000|WAG|1.00389|.88574|.88451|

Entries are median paired after/before ratios. Across the prospectively affected
LG cells, class retention has geometric wall ratio.93940, with all six measured
ratios between.90818 and.96544. Fixed WAG does not update substitution parameters
and is the negative guard. AVX has geometric ratio.82631 across all four cells;
the combination is.79832. Maximum median RSS ratio is1.00082. These meet the
registered.95 geometric/1.05 cell/1.10 RSS limits; WAG guards also pass.
Actual commands, node/ELF contexts, source and executable hashes, all rows and
scope limits are in the [paired evidence](validation/large-aa-full-20261023-replay.json).
No production optimization or full-inference speed win is claimed yet.

## Frozen baseline and execution

The baseline is2814e62/0.1.6-dev, source archive SHA256
`65017f208e39ce76a7b5edc021ded764d7472c313b9c3ca5530c2e8859dbbfd4`.
The GNU executable SHA256 is
`aaea7ff0397862eb2d9daa3df4c0373319bc64b7ab09e4033b6ba072a2dae305`.
Its reference-enabled Release CTest passes67/67. All timed inference commands
request one CPU. SPR radius5, all-root search, full ML, 10^12total evaluations
and10^8rounds remain; no native time-limit option is supplied. Normal stop,
partial exit6, failed, timeout and missing are distinct.

The original3-day primary requests never started; the scheduler forecast was
December17. They were cancelled only after all40tasks were verified PENDING
with no execution folders. First attempts now use6h scheduler/21540s process
ceilings,1GiB for Fig.5 and8GiB for the1000-tip scale case. Resource-only failures
get one explicitly recorded3-day/259080s retry, with2/16GiB respectively.
Numerical/model failures require diagnosis. Every attempt and its actual limits
remain; truncated timings are not completion or speed evidence.

All five separate72-tip LG canaries finish normally, including independent
AA pruning/Gamma/schema/final reconciliation checks. Maximum independent sequence
error is1.64e-11. Native canaries include phase instrumentation and are excluded
from primary speed estimates; their process seconds are196.25/187.66 for
GeneRax DL/DTL and992.39/1128.27/3400.98 for aioi DL/DTL/DTLX. CPUs are EPYC9654;
allocation/node/library details remain per run. Distributed/shared-node load and
single-repetition differences prevent causal kernel-speed claims.

At the [2026-10-23T12:45:03Z checkpoint](validation/large-aa-full-20261023-checkpoint.json),
34/40original first attempts have rows:30success,4GeneRax input-format failures,
6running/unstarted. One of four format-repair executions is complete/successful.
Thus31/40distinct planned analyses have a normal output, before the full final
independent audit. This checkpoint is historical, not an assertion that later
jobs remain in the same state. No method or family is removed.

## Exact GeneRax input representation

The native serializer quotes ordinary S0/g0 labels; GeneRax2.1.3 rejects the
resulting species tree before inference. Four1000-tip GeneRax first attempts exit10
and are retained. The explicit `safe-unquote-v1` development adapter removes
redundant quotes only on safe identifiers. It requires exact equality of every
parsed node/label/branch length/root/child order, rejects labels requiring quotes,
and preserves original source files. Alignment and mapping bytes are unchanged.
GeneRax execution keys hash actual derived inputs and retain original role hashes
and adapter source SHA; staged inputs are included in sealed inventories.
Native executions/keys remain unchanged. The repaired1000-tip GeneRax DL has
finished normally, confirming the parser correction beyond a mock test.

An initial negative test caught partial handling of doubled apostrophes. The
adapter now tokenizes whole quoted labels; its failed test and never-started
repair array are preserved. Linux16cache plus10AA/Linux/format tests pass.
Mac CMake/CTest passes70/70 after canonicalizing temporary paths in the new
fixture; the earlier69/70 attempt is retained. Its one Linux-only GNU-time
integration test is skipped internally on Mac and passes on GNU. The native AA
fixture generator reproduces the frozen GNU alignment byte-for-byte on Mac.
Python remains development-only; the generator is behind AIOI_BUILD_BENCHMARKS.

## Preliminary attribution and correctness probes

The completed72-tip native DL diagnostic spends556.49s in whole-tree sequence
likelihood,139.74s in native preparation,113.51s in outside messages,71.11s in edge
scores and30.34s in derivatives. These are exclusive times within a992.39s
instrumented process. Its optional alternate joint start costs2,313,666 of
4,589,752search evaluations and improves its own objective by.179. Retaining the
actual search/parameter work is essential; cross-method likelihood-call counts
are not equal units of work. The completed1000-tip WAG attribution below is a
separate diagnostic; large-prefix timings from earlier studies remain separate.

The separate [GeneRax72-tip LG DL profile](validation/large-aa-full-20261023-generax-profile.json)
now finishes normally in198.61s on the original control node/CPU, with every result,
checkpoint and rate file unchanged. Sequence evaluation takes140.62s across459,312
calls; the corresponding native canary takes556.49s across1,074,591 calls.
Call boundaries differ and are not equal units of likelihood work. Both amount
of search and implementation cost contribute; timings are diagnostic, excluded
from primary observations.

A [full1000-tip WAG native DL profile](validation/large-aa-full-20261023-native-WAG-profile.json)
also finishes normally, with exact scientific record/tree/trace/work equality to
its completed control. In this separate1103.88s process, native preparation takes
477.87s, DTL inside preparation141.33s, recurrence311.10s and recipient aggregation
28.63s, all exclusive. This completed large case establishes substantial sequence
and reconciliation costs. Its1GiB allocation differs from the original8GiB;
instrumentation/shared load make the two process times unsuitable as an optimization
comparison. Full large LG phase attribution remains pending.

Two external prototypes first passed their untimed correctness gates: retain
structural subtree pattern classes across substitution updates while invalidating
all numeric rows/matrices/messages; and runtime-guarded native20-state AVX sums
with ascending input-state order/no FMA. Each passes8native regressions, including
model/tree mutation, independent pruning/derivatives, rollback/release and
allocation-failure recovery. AVX-enabled, disabled and original builds match all
3360profiles/48phases exactly, SHA256
`61918ccae8f90f0665325a016767265717a3301b322f050843dd175a75d311d6`.
These are correctness results, not performance adoption. Production source and
the immutable baseline have not been changed by the prototypes. See
[structured functional evidence](validation/large-aa-full-20261023-functional.json).

The additional external candidate uses the producers' certified consecutive NNI/SPR
frontiers in the shared native root path. Public tree/edge calls, model changes,
workspace release, producer interleaving/copy/move/skipped generations and expired
views force validation or reject the view; root views remain fully checked. Its
[490 independent BEAGLE checks](validation/large-aa-full-20261023-frontier-functional.json)
and existing8 regressions pass, with exact score/profile digests. The test session
checks1,133,006 node rows versus1,839,080 in its control, including independent
verification work. This is a functional work counter, not a speed claim.
The1000-tip fixture has67 sites and64 compressed patterns; an older receipt's
"67-pattern" wording describes the site count inaccurately. Both repeat/shared-root
paths are exercised. Its separate paired topology timings are complete and the
candidate is rejected: standalone geometric wall ratio.96212 and incremental
ratio.97050 both fail the prespecified.95 gate across all four conditions.
Exact scientific/work/cache checks pass; favorable individual cells do not
override the failed overall gate. The [full timing gate](validation/large-aa-full-20261023-frontier-timing.json)
retains all conditions and ratios. This sequence-frontier implementation is
excluded from the subsequent integration.

A separate reconciliation-preparation candidate targets the measured141.33s
eager-plan cost. For consecutive certified producer views at1000 or more genes,
it reuses the changed-node plan while retaining the exact current eager numerical
postorder. Public trees and skipped/invalid generations keep their existing
checks. Its external proof passes7843 checks each at999/1000 genes plus8 existing
regressions: exact scores, bilinear/cache counters, all four cache budgets,
NNI/SPR/root/unrooted/repeated/skipped/invalid views, rate changes and independent
dense-LU comparisons. [Functional evidence](validation/large-aa-full-20261023-eager-functional.json).
All26 prospectively registered timing conditions are now complete,208/208 processes
normal and exact in score/cache/work. The candidate is rejected: geometric wall
ratio.87794 passes the.95 gate, but the1000-gene SPR/T=.05/positive-eta cell has
median1.06453, exceeding the1.05 cell guard. Maximum negative guard1.04109 and
RSS ratio1.0 pass. The [complete timing gate](validation/large-aa-full-20261024-eager-timing.json)
retains every condition; no threshold is relaxed. Eight unstarted workers were
deferred after verifying no protocols/commands/samples existed, because other
checks held the shared timing lock. Prior allocations and the transition are
preserved; no completed timing or adoption threshold is replaced.

External integration checks are separate from production adoption. The first two
eligible changes pass Mac71/71 and GNU70/70 Release/reference CTests. Including
the reconciliation candidate passes Mac73/73 and GNU72/72 with the original
40-proposal permanent tests. A CI-sized variant retains all operation types,
four cache budgets, independent dense-LU checks and both threshold sizes, with12
proposals instead of40; all production sources are byte-identical and Mac73/73 pass.
Both reconciliation integration variants remain external and are excluded with
that failed performance candidate. The large external40-proposal proofs remain
preserved. For the selected first-two integration, GNU Debug ASan+UBSan with
leak detection passes55/55; scalar-only Release passes55/55. The installed fixed
AA/DTL comparison also passes with PATH=/nonexistent. Its first test invocation
omitted mandatory fixed DTL rates and exited2; that harness error and the corrected
two-command continuation are both preserved. Actual GNU CMake SIMD-on/off builds
match all18 large-AA model/topology/profile/derivative digests bitwise.
No production
C++ optimization, final-binary inference speed claim or push follows from these
checks alone. The [checkpoint](validation/large-aa-full-20261023-checkpoint5.json)
records raw archive hashes and the completed evidence.

The [next checkpoint](validation/large-aa-full-20261024-checkpoint6.json) includes
the failed eager gate, three baseline timeouts, strict sanitizer/scalar/install
checks and the actual0.1.7-dev first-two canary. The1000-tip WAG DL canary finishes
normally in970.888s, with exact tree/trace/scores/model/search/parameter/work equality
to its1219.079s frozen baseline. Different nodes/dates/shared load and one sample
make this descriptive, not a causal full-inference speed ratio. All39 remaining
new-binary analyses are dispatched, with the full cohort/method/model scope intact;
LG scale jobs have an explicit12h external ceiling, other cases6h. Every process
uses one CPU, Fig.5 requests1GiB and scale8GiB. These external limits do not change
the inference stopping rules. New-binary five-method regression panels also pass
independent audits over1130 planned rows:1129 normal and one explicit AA timeout.
[Small-cohort readout](five_method_comparison.md). Both original40-normal baseline
and final-binary validation gates remain; the product source and remote main
have not adopted these candidates yet.

The [protocol](validation/large-aa-full-20261023-protocol.json), amendments,
registered suite and [reproduction guide](../benchmarks/large_aa_full_20261023/README.md)
retain prospective decisions. Raw sources, commands, outputs, fixtures and logs
are under `benchmarks/results/large-aa-full-20261023/` in the data checkout and
its NIG counterpart. Next gates are full normal-completion/independent comparison,
matched repeated performance measurements, actual integration checks and delivery.

## Residual cost after the two selected changes

The [new full1000-tip WAG DL profile](validation/large-aa-full-20261024-new-profile.json)
finishes normally in976.955s with exact scores/model/search/parameters/tree/trace/work
equality to its970.888s uninstrumented new-binary control. Native preparation is
309.05s (31.6%); DTL preparation144.31s, recurrence349.07s and recipient aggregation
28.61s together occupy53.4%. These exclusive shares identify reconciliation as the
remaining largest component in this one WAG scale case. They do not establish
causal before/after phase ratios across dates/shared loads, or the cost split of
unfinished LG/Gamma cases. The eager-preparation proposal remains rejected despite
that bottleneck; its failed condition guard is not waived.

All three23h/8GiB/1CPU controller configurations and unchanged inference arguments
were verified; case32 has actually started. Only the original unstarted72h duplicates
and their pending coordinator were cancelled, with prior submissions preserved.
The40-normal baseline gate and final-source checks still precede production
adoption and push.
