# DLX and event-inference publication, 0.1.22-dev (2026-10-27 JST)

DLX and the experimental event companion are integrated onto published main
`370df6000a0785f8dc518eab8b8e63021b914abf` (0.1.21-dev). The companion remains **off by default**. Its historical
independent accuracy study did not meet all adoption guards: low-confidence
duplication selectivity did not improve, and the reported F1/recall differences
have intervals including zero. [Full historical results and figures](dtlx_event_stability_20261027_historical.md).

This publication adds a true transfer-zero DLX model, conditional root-mixture
D/T2/X supports, optional fixed-topology marginal refitting, sampled legal-history
decisions, the corrected X signature, and optional separate D/T support constraints.
The primary ML record and saved-state restoration retain their existing meaning.
Existing published sequence/optimizer improvements are preserved. Unrelated local
time-limit, rate-floor, recipient, perturbation and viewer-schema work is excluded.
[Exact contract, limits and options](model.md#dlx-and-experimental-event-decisions).

## Delivery evidence

| Check | Result |
|---|---|
| Release native CTest | 75/75 pass |
| Reference-enabled CTest | 95/95 pass |
| SIMD-OFF native CTest | 75/75 pass |
| Debug O1 ASan/UBSan native CTest | 75/75 pass |
| Release/scalar install and installed version | pass |
| Installed DLX + sampled event inference with PATH=/nonexistent | pass |
| Parent 0.1.21 legacy scientific records | 32/32 exact pairs |
| Independent DLX likelihood identities | 5/5 pass |
| Candidate-selection unit regression | pass |
| Original specification bundle | 21/21 byte-identical to parent, manifest retained |

The repository [delivery entrypoint](../benchmarks/large_aa_full_20261023/delivery.py)
ran Release and scalar with explicit local BEAGLE source and development Python.
macOS safety follows the established Debug O1 ASan/UBSan path; LeakSanitizer is
unsupported on macOS and was disabled explicitly. **Strict Linux LeakSanitizer and
x86 checks were not run locally**; their CI outcomes are separate. Native inference
uses no Python, Rust or nwkit runtime. No workflow or coverage requirement is removed.

Full tests froze the source inventory. After those passes, only one empty-line
whitespace and one existing CMake condition's indentation were normalized. The
[final source closure](validation/event-publication-20261027/final-source-closure.json)
reconstructs the exact tested CMake bytes, verifies every other delivery source
hash unchanged, builds the final CMake graph, and proves the Release executable
unchanged: `988eceb05d2d54a9640364232410c77c9ecab32b5d637cfedfb1565f16e2799c`. No executable code or test changed after
delivery. This formatting-only validation is distinct from a second full test run.

[Release receipt](validation/event-publication-20261027/release/receipt.json),
[native tests](validation/event-publication-20261027/release/native-tests.log),
[reference tests](validation/event-publication-20261027/release/reference-tests.log),
[scalar receipt](validation/event-publication-20261027/scalar/receipt.json),
[macOS safety receipt](validation/event-publication-20261027/safety/receipt.json),
[executed safety driver](validation/event-publication-20261027/macos-safety-driver.py),
[verified parent source/binary](validation/event-publication-20261027/parent-baseline.json),
[legacy and independent DLX check](validation/event-publication-20261027/dlx-independent.json),
[installed empty-PATH check](validation/event-publication-20261027/installed-empty-PATH.json),
[bundle verification](validation/event-publication-20261027/original-bundle.json).
The complete argv, dependencies, timestamps and source hashes are in the receipts.

## Fresh standing five-method regression

The [recorded suite](../benchmarks/generax/fair_event_publication_20261027_suite.json)
keeps the inherited 112 inputs / 20 families and all five methods, fixed before
outcomes. All **560/560** commands succeeded; partial, timeout, failed, missing,
unavailable, late-output and cache-error counts are each zero. Common and
all-success denominators are 112/112. No rows or old timing measurements were
reused/imported. The actual new Release binary above was measured on 2026-10-27 JST.

| Method | success / partial / timeout / failed / missing / other | RF (lower is better) | wall seconds (lower is better) | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.190895 | 11.285 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.197219 | 11.327 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.319102 | 6.668 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.320827 | 6.694 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.999773 | 8.342 |

Each input has one repeat, one worker, 60-second whole-command wall ceiling,
native total evaluation cap 500000, 100 rounds/K24, SPR radius5 and seed0. Means
first average within family and then weight the 20 families equally. This is an
inherited regression panel, **not a new independent event-accuracy cohort**. The
event companion is off; GeneRax post-search reconciliation and aioi root support
are off under the standing protocol. Event accuracy with reconciliation enabled
is reported in the separately frozen historical studies, not inferred from RF.

Equal wall ceilings do not match consumed CPU/wall or likelihood-evaluation counts;
tool-specific optimizers, rates, recipients, origin and stopping rules differ.
Commands ran serially through the existing shared execution gateway, with one
long-running unrelated inference and background host activity still present.
The host was not idle. One repeat does not establish a general speed ranking.
Timing includes command startup, fitting, search, validation, diagnostics and output.

The independent audit checks 560 exact
execution keys/output inventories, 1120 independent RF
values, 336 native schemas/dense reconciliation and independent JC sequence
likelihoods, and 224 GeneRax output contracts. It also verifies measured engine/library hashes.
[Protocol](validation/event-publication-20261027/five-protocol.json),
[all 560 rows](validation/event-publication-20261027/five-results.json),
[summary and all status denominators](validation/event-publication-20261027/five-summary.json),
[full comparison](validation/event-publication-20261027/five-comparison.md),
[independent audit](validation/event-publication-20261027/five-audit.json).

## Historical research and publication scope

The independent event results and before/after/GeneRax figures were produced with
frozen unpublished **0.1.8-dev** engines. They are not presented as 0.1.22-dev accuracy
reruns. Their full negative results, calibration failures, denominators and audit
limits remain in [the final report](dtlx_event_stability_20261027_historical.md) and
[preceding failed decoder report](dtlx_decoder_improvement_20261027.md).
The new version's 32 legacy pairs, independent oracles and standing panel are the
integration/regression evidence; event-accuracy gains are not generalized across
the intervening main changes. DLX nesting is verified separately; it is not silently
added to or substituted for any method in the required five-method panel.

Portable protocol/summary/hash/audit/figure artifacts are versioned. Bulk raw runs,
cache entries, binaries and historical full source snapshots stay in their recorded
local ignored directories. Consequently, archive hashes are inspectable but full
historical raw-output replay requires those local artifacts. The
[link relocation inventory](validation/event-history/publication-links.json) retains
original report copies and artifact hashes. No old time is claimed for the new binary.

Publication uses an isolated detached checkout based on the fixed parent above.
The original dirty checkout, its HEAD/index, and unrelated user work remain intact.
Only the intended main ref is targeted; no tag, release or PR is created.
