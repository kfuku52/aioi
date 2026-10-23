# Large-AA full inference follow-up, 2026-10-23

This is an ongoing study, not an adoption or speed/accuracy-win report. The
[registered suite](../benchmarks/generax/fair_large_aa_full_20261023_suite.json)
retains GeneRax DL/DTL and aioi DL/DTL/DTLX on eight inputs: three Fig.5 families
selected prospectively by descending gene count/site count/ID, plus one
16-species/1000-gene synthetic family, each under LG+G4+I and WAG. There are40
primary analyses. The synthetic generating tree is the initial tree and its
alignment uses LG+G4+I, shape.45, invariant fraction.3, seed2026102305. It is a
scale fixture, not a DTL simulation or a fourth biological Fig.5 replicate.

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
are not equal units of work. Attribution for the completed1000-tip inference is
still pending, and large-prefix timings from earlier studies are separate.

Two external, untimed prototypes pass their initial correctness gates: retain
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

The [protocol](validation/large-aa-full-20261023-protocol.json), amendments,
registered suite and [reproduction guide](../benchmarks/large_aa_full_20261023/README.md)
retain prospective decisions. Raw sources, commands, outputs, fixtures and logs
are under `benchmarks/results/large-aa-full-20261023/` in the data checkout and
its NIG counterpart. Next gates are full normal-completion/independent comparison,
matched repeated performance measurements, actual integration checks and delivery.
