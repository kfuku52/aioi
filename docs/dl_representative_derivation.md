# A1 native undated DL representative derivations — 2026-10-14

Implementation commit `8239af0475886e6db54ad65da8f9281a0f473239`, isolated on the
preserved A0 commit `4aacd58b499e364fb41abd3ae20b66f0a6ec3ea9`. Primary checkout's
concurrent dated work is untouched. No pushes or publication.

## Native implementation and measurement

`UndatedDtl::traceback_dl` implements the [A0 measurement](representative_derivation.md)
for undated DL at fixed returned G and final parameters. H has G's observed
binary topology and labelled leaves, in its own namespace; every H branch
length is null. It does not inherit G's substitution lengths. Entirely
nonobserved side trees remain integrated in E. No physical loss, missed-detection
count, event time, support or posterior sample is invented.

The log-space table stores one maximum and backpointer per gene/species state.
Each binary source treats ordered label assignments as distinct alternatives,
with `pD*r` for each duplication assignment (never the summed `2*pD*r`).
Speciation sources use `pS*r` and their explicit ordered gene/species children.
The inverse-binomial coefficient r is applied once per binary source and nowhere
else. Hidden single-surviving speciation uses `pS*E_sibling`, without an extra
label coefficient. Origin q is applied before selecting the root state; the
same at-least-one Z_C supplies the optional ascertainment correction.

A positive native mean-progeny certificate is reused to explicitly check the
hidden operator's weighted contraction bound. Contracting duplication self
cycles cannot improve a derivation. The remaining hidden transitions descend
the species tree, so postorder gives an exact maximum over this discrete
partially marginalized representation, without a history-count cutoff.
Numerical uncertified cases fail; there is no alternate-model fallback.

Ties use strict double `>` comparisons. Gene/species child slots and origin
states are ordered by their stable clade IDs. Candidate order is leaf, ordered
D assignments, ordered S assignments, then surviving S children. Equal scores
retain the first candidate. The rule is recorded as
`strict_double_max_then_stable_clade_source_order_v1`; floating-point ties are
not regrouped using an epsilon. Full SHA-256 clade IDs have separate S/H
namespaces and collision checks. Internal array positions are not persisted.

The diagnostic ceiling is **8,000,000 gene×species cells** by default. API callers
can pass a smaller ceiling; overflow/ceiling violations return resource error 5.
This bounds the table, not complete process RSS or serialization storage.
Large species/family performance is not certified.

## CLI and partial output contract

```sh
build-dl-traceback-native/aioi evaluate \
  --species-tree S.nwk --gene-tree G.nwk --alignment A.fasta --mapping M.tsv \
  --datatype dna --model JC --reconciliation DL --parameter-mode fixed \
  --dtl-parameters rates.json --traceback-mode viterbi_derivation
```

The default is `--traceback-mode off`. The option also works after ML inference
and on a verified budget-exhausted incumbent. It runs after final summed-score
verification and never modifies the objective, search schedule, fit or caches.
DTL/DTLX, dated, posterior and unknown modes remain explicitly unsupported
(exit 3). A nonfeasible state does not acquire a fabricated history.

Run JSON embeds `outputs.latent_tree` and `outputs.representative_reconciliation`
plus `traceback` verification/timing metadata. The representative schema is
`schemas/dl_derivation.schema.json`. Model/rate/origin/observation conditions are
in the parent run and its hashed input files. This is an embedded A1 trace, not
an independently restorable common-document export. A4 still owns saved-run
restoration, complete self-contained producer files, transactional multi-file
history output and full completed markers. No such marker is emitted here.
Existing prefix outputs are checked before writes; trace/replay errors occur
before normal result files are written.

Runtime seconds still include normal mandatory costs and any requested trace.
`traceback.seconds` separately includes reconstruction, independent replay and
serialization. It is not charged as a likelihood trial or called inference-only
runtime. The standing five-method regression uses traceback off in every aioi
method and GeneRax `--do-not-reconcile`; its timing is not a history-cost comparison.

## Independent checks actually executed

Native replay is in a separate translation unit. It recomputes the minimal DL
extinction probability using the quadratic analytic solution, and replays the
ordered event graph with independent inverse-binomial calculations. It never
uses stored local/total weights, a max table, native inside values, the native
fixed-point iterate or a cached hidden solve. `long double` has **53 mantissa
bits on this ARM64 host**; the independence is algorithmic, not a claim of extra
precision. CLI rejects replay disagreement above
`1e-10 * max(1, abs(log_weight))` and a representative heavier than the summed
reconciliation under that tolerance.

- **13,500** native model/tree/origin/ascertainment cases, all rooted 1–5-leaf
  topologies, three 1/2/3-species trees, three D/L settings and three detection
  levels. **69,673** assertions pass; maximum absolute native replay difference
  **9.2370555648813e-14**. Summed likelihood/unconditional/correction scalars are
  bit-identical before and after trace; summed caches/solver counts are untouched.
- **29,700** explicitly enumerated cycle-free ordered histories for the smaller
  cases independently check the maximum; largest log-weight difference
  **7.4606987254811e-14**. A counterexample proves choosing the greatest summed
  inside/origin is wrong for the representative rule.
- Zero D/L, zero/full detection, critical-process rejection, missing/tampered
  events, invalid placements, latent branch lengths, ignored poisoned score
  fields, explicit resource limits, DTL rejection and child/index reordering.
- A **1,000-copy / one-species** underflow test retains a finite log weight when
  its ordinary probability underflows. This is not 1,000-species scalability.
- **48** actual old/new binary pairs across DL/DTL/DTLX, fixed/ML,
  evaluate/infer, uniform/crown and none/at-least-one, on one four-gene fixture.
  Scores, fitted model, search/counters, diagnostics, solver and default outputs
  are exactly equal. **16** DL trace pairs additionally preserve that state.
- Those **16 emitted JSON traces** pass the new schema and are independently
  re-scored from persistent IDs using **Decimal 80-digit** analytic extinction,
  exact integer binomial factors and emitted events. Maximum difference
  **3.5527136788005e-15**. This verifies serialization as well as native structs.

Fresh Release normal build passes **26/26 CTests**; Debug ASan/UBSan passes
**26/26**, including new native correctness/CLI tests. Two A0/contract reference
CTests pass with reference tests explicitly on. The entire optional historical
Python suite is not claimed as rerun. Native configuration does not discover
Python/Rust/nwkit; empty environment with `PATH=/nonexistent` runs a real DL
trace and independent verification. AppleClang 21.0.0 retains baseline warnings;
no new derivation/replay compiler warning was observed.

Actual build/test commands (the local CMake binary was invoked directly;
its native build tool is `/usr/bin/make`):

```sh
cmake -S . -B build-dl-traceback-native -G 'Unix Makefiles' \
  -DCMAKE_BUILD_TYPE=Release -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412
cmake --build build-dl-traceback-native -j 4
ctest --test-dir build-dl-traceback-native --output-on-failure -j 4
cmake -S . -B build-dl-traceback-sanitize -DCMAKE_BUILD_TYPE=Debug \
  -DAIOI_ENABLE_SANITIZERS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412
cmake --build build-dl-traceback-sanitize -j 4
ctest --test-dir build-dl-traceback-sanitize --output-on-failure -j 4
python reference/verify_dl_traceback_cli.py \
  --baseline build-reconciliation-native/aioi --aioi build-dl-traceback-native/aioi \
  --directory benchmarks/results/dl-traceback-pairs \
  --output docs/validation/dl-traceback-old-new-pairs.json
```

The pair script refuses to overwrite an existing evidence directory. The
baseline binary is the preserved pre-A1 native build; its hash and all actual
commands/stdout/stderr are retained with the pair report.

An initial integration test exposed that an optimized triangular-solver flag
was incorrectly used as DL eligibility; fresh dense DL verification was refused.
The gate now checks zero effective transfer probabilities, and the test passes.
Initial missing-Ninja configuration attempts and the initial failing CTest log
are preserved; successful builds use native `/usr/bin/make` and the CMake binary.

Evidence: [native checks](validation/dl-derivation-native.json),
[Release CTest](validation/dl-traceback-native-ctest.log),
[sanitizer CTest](validation/dl-traceback-sanitize-ctest.log),
[old/new and Decimal replay](validation/dl-traceback-old-new-pairs.json),
[emitted schema checks](validation/dl-traceback-schema-check.json),
[empty-environment native trace](validation/dl-traceback-no-python.json),
[source/binary freeze](validation/dl-traceback-source-freeze.json).

## Standing five-method regression

The actual new Release binary reruns all five methods on the same frozen
112-input/20-family ML-gradient cohort, one repetition and a new timing epoch:
**560/560 success**, no partial/failed/timeout/missing rows, no timing reuse.
The previous three-repetition table is preserved. All five family RF values are
unchanged; this is existing-cohort regression, not new held-out or superiority
evidence. The independent post-measurement audit checks560 output inventories,
RSS and commands,1120 RF values,336 native schema/count/trace outputs and5
family aggregates. The audit first encountered a stale development rpds module
on PYTHONPATH; preferring the dedicated ARM64 venv resolves it without changing
measurements, code, assertions or benchmark conditions.

```sh
python benchmarks/generax/fair_compare.py --aioi build-dl-traceback-native/aioi \
  --generax /opt/benchmark/user/repos/aioi/.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax \
  --suite benchmarks/generax/fair_dl_traceback_A1_suite.json \
  --cache benchmarks/results/fair-dl-traceback-cache \
  --directory benchmarks/results/fair-dl-traceback-A1 --no-import
```

See [the full five-method table](five_method_comparison.md) and
[independent audit](validation/dl-traceback-five-method-verification.json).
These wall ceilings are not matched consumed time or evaluation counts, and
traceback is off. Requested history reconstruction cost/accuracy still requires
its own later comparison protocol.

## Remaining work

A2 adds explicit donor/recipient and hidden transfer paths. A3 adds maximum
X1 derivations, separate H/G mappings and nonoverlapping consumed blocks. A4
restores frozen saved state and exports the self-contained common document with
rollback/resource checks. Dated derivations, posterior sampling, expected-event
maps and biological accuracy/calibration are separate work. Dense all-species
trace performance, cross-platform numerical boundaries and complete product
output/checkpoint contracts remain uncertified.
