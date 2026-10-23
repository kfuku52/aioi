# Large-AA full inference follow-up, 2026-10-23

This is an ongoing study, not an adoption or speed/accuracy-win report. The
[registered suite](../benchmarks/generax/fair_large_aa_full_20261023_suite.json)
retains GeneRax DL/DTL and aioi DL/DTL/DTLX on eight inputs: three Fig.5 families
selected prospectively by descending gene count/site count/ID, plus one
16-species/1000-gene synthetic family, each under LG+G4+I and WAG. There are40
primary analyses. The synthetic generating tree is the initial tree and its
alignment uses LG+G4+I, shape.45, invariant fraction.3, seed2026102305. It is a
scale fixture, not a DTL simulation or a fourth biological Fig.5 replicate.

## Completed comparison and pending conditions

At the [2026-10-23T15:01Z checkpoint](validation/large-aa-full-20261023-checkpoint4.json),
37/40 distinct analyses have normal outputs. All30 Fig.5 analyses and all five
1000-tip WAG analyses are complete. Three1000-tip LG+G4+I native analyses are
still running; their first-attempt elapsed times are not completion timings.
The four original GeneRax format failures and four successful format-only repairs
remain separate attempts. All37 normal outputs have passed the independent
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
paths are exercised. Separate paired topology timings are underway.

The [protocol](validation/large-aa-full-20261023-protocol.json), amendments,
registered suite and [reproduction guide](../benchmarks/large_aa_full_20261023/README.md)
retain prospective decisions. Raw sources, commands, outputs, fixtures and logs
are under `benchmarks/results/large-aa-full-20261023/` in the data checkout and
its NIG counterpart. Next gates are full normal-completion/independent comparison,
matched repeated performance measurements, actual integration checks and delivery.
