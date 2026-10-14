# Native representative histories and saved-state restoration (A2–A4)

This is an implementation of the A0 maximum **partially marginalized ordered
derivation**, at a fixed returned tree and final fitted parameters. Unobserved
side histories remain integrated in E. It is neither full physical R MAP nor
marginal H MAP, and its event markers are not posterior support.

## Completed stages

| Stage | Implemented behavior | Verification |
| --- | --- | --- |
| A2 | Event-expanded undated DTL paths, ordered donor/recipient children, hidden transfer with an unobserved donor; q before selection, unchanged ascertainment | Native replay and exact forward enumeration; transfer alternatives stay separate |
| A3 | Selected latent H, distinct G/H namespaces, nonoverlapping X1 blocks and boundary correspondence, raw B at consumed internal nodes | All 1–5 copy topologies in three rational processes × four eta settings: 1,500 conditions; maximum and summed weights agree with independent Fraction forward H/channel enumeration |
| A4 | Self-contained fixed reconciliation state; legacy recorded-input restoration; no search or refitting; native common JSON/TSV/Newick bundle | 48 old/new/trace CLI cases, 48 independent Decimal80 wire replays, 48 fixed-state restorations, input/hash/lock/output failure checks |

The combined native test covers 16,176 positive conditions, 12,664 selected X1
blocks and 17,228 transfer events. The largest independent replay discrepancy is
2.13163e-14. The exact reference includes 219 zero-weight conditions: native
traceback refuses to invent a positive history there. The largest exact
reference log discrepancy is 8.881784197001252e-15.

For hidden paths, a checked positive A_E witness proves every event-expanded
cycle contracts. Synchronous max relaxation therefore needs at most n−1 edges
of a simple optimal hidden path. Hidden donor-surviving transfers and hidden
duplications are individual contracting self loops; they cannot improve the
representative. This does not truncate the summed likelihood or maximize an
inverse matrix. Fitting/search models are unchanged; boundary-case numerical
corrections are recorded in the subsequent audits below. Default traceback
remains off.

## Commands

```sh
aioi infer ... --traceback-mode viterbi_derivation --prefix fitted
aioi reconcile --run fitted.run.json --prefix history
```

The first command embeds `outputs.reconciliation_document` and an independently
verified representative in the run record. A feasible run also records a hashed
`fixed_reconciliation_state`, including effective detection probabilities,
mapping, final dimensionless propensities, origin, ascertainment, eta, S and G.
The state preserves missing species lengths, internal labels and child order;
H never receives G substitution lengths. Scientific scores/search/solver counts
in the 48 old/new CLI cases are identical. The new document/state fields are
intentional additive output.

`reconcile` independently re-evaluates the fixed reconciliation likelihood and
replays the representative. It does not re-estimate sequence parameters,
propensities, eta, branches or rooting. With a new state, original input files
need not remain present. For legacy A1-style records, all recorded input hashes
must match; detection defaults and fragmented weights are recovered from the
recorded arguments. A failed, infeasible, inconsistent or unknown-version run
is rejected. Feasible inference-budget-exhausted runs retain that inference
status even when history reconstruction succeeds.

The history prefix writes:

- `.reconciliation.json`: common file-only document, S/H/G trees, H→S events,
  H→G identity or X1 correspondence, all effective reconciliation conditions.
- `.latent_tree.nwk`: branchless selected H.
- `.events.tsv`: stable IDs and explicit donor, recipient and marginalized-side
  fields. An unobserved side is not converted into a biological loss.
- `.history.json`: saved-run/state hashes, independent replay and fixed-score
  verification, separate inference/history statuses.
- `.completed.json`: **history-bundle** inventory and SHA-256 hashes, installed
  last. This is not the full inference/checkpoint contract's completion marker.

Existing outputs require `--force`. A prefix lock prevents a second writer from
claiming an active transaction. Input/output aliases, symlinks and nonregular
output targets are rejected. Files are staged and handled commit errors roll
back the bundle. A multi-file transaction is not power-failure atomic; readers
must verify the final marker inventory, and interrupted staging/locks need
inspection. No destructive takeover of an existing lock occurs.

The explicit cell ceiling is 8,000,000 for diagnostic tables/recipient layout;
it is not a total RSS ceiling. JSON transport has a 32 MiB/128-level ceiling,
rejects duplicate keys, nonfinite values, invalid UTF-8 and bad escapes. Native
input/unsupported/numerical/resource errors retain exit codes 2/3/4/5.

## File-only generic viewer and five-method wrapper

```sh
nwkit draw --document history.reconciliation.json --outfile history.pdf
nwkit draw --document history.reconciliation.json --outfile history.html \
  --view-out history.view.json
python benchmarks/generax/export_history_comparison.py \
  --results benchmarks/results/fair-history-A2-A4/results.json \
  --dataset fresh:pure-00-eta0-n100 --aioi build-dl-traceback-native/aioi \
  --directory benchmarks/results/my-history-comparison
nwkit draw --comparison benchmarks/results/my-history-comparison/comparison.json \
  --outfile comparison.pdf
```

The development wrapper retains all five rows, verifies exact execution keys
and output inventories, and reconstructs only aioi's fixed saved states. GeneRax
runs measured with `--do-not-reconcile` retain their emitted inferred trees and
missing histories. Explicit externally saved common history documents can be
provided with `--history-document METHOD=JSON`; their selection/model semantics
remain their source's, and the wrapper performs no replacement inference.
Inference timings are reused with their original dates/conditions; history
wall timings and reconstruction binary hashes are separate. A wall ceiling is
not a matched consumed-time or likelihood-evaluation budget.

nwkit N3/N4 and recorded three-layer nesting pass 495 selected regression checks,
reproducible packaging and wheel-only PDF/HTML exports. Browser-saved display
state re-renders through the CLI; the downloaded vector PDF matches the offline
embedded bytes. The full nwkit repository suite was not run.

Native builds and runtime have no Python, Rust or nwkit dependency. Python
oracles and the benchmark wrapper are development tools. Three optional CTests
for the common contract, A0 mathematics and native exact-reference comparison
are registered only with `AIOI_ENABLE_REFERENCE_TESTS=ON`.

## Evidence and limits

Release: 29/29 native CTests. Debug ASan/UBSan: 29/29, followed by 4/4 affected
checks on the final native source (state codec, restoration, history and CLI).
After strengthening missing-length/transaction assertions, the native
restoration integration check passes again. The three selected development
reference CTests pass 3/3. Apple ARM64 long double has double precision here;
algorithmic independence, rather than a precision claim, is the replay basis.

The 48 CLI cases use one four-copy family. They do not establish biological
calibration, posterior quality or worst-case resource/performance behavior.
Dated histories, posterior inference and checkpoint/resume remain outside
A2–A4. Uncertified/nonfinite native cases fail explicitly. Dense transfer
systems and very large X1 histories have no new runtime/readability guarantee.
All 560 fresh five-method inference runs and their independent inventories/RF
audits pass. Separate restoration succeeds for all 336 aioi saved states;
224 GeneRax histories remain missing, with their emitted inferred trees retained.
The standing five-method inference regression is recorded separately in
`five_method_comparison.md`.

Native restoration also passes with an empty environment and `PATH=/nonexistent`;
no Python/Rust/nwkit/compiler is needed at runtime. Original A0/A1 outputs and
pre-existing work/jobs were preserved.

Artifacts: `validation/native-history-exact.json`,
`validation/history-cli-A2-A4.json`, `validation/history-contract-check.json`,
and the final native/reference/sanitizer logs. Historical A0/A1 evidence and
runs are retained. No push or publication was performed.


## Subsequent audit (2026-10-15)

[Audit corrections and evidence](history_audit_20261015.md) document stricter
run/state score/unit consistency, bounded byte-accurate input transport, safe
symlink/lock/rollback handling and formatter index checks. A post-completion
cleanup error reports a committed bundle and its staging path rather than
rolling back after old backups were deleted. Likelihood/search equations remain
unchanged. The final 560-run regression and all native scientific records agree
exactly with the prior A2–A4 execution; historical evidence above remains intact.

## Additional numerical and fault audit (2026-10-15)

[Audit II](history_audit2_20261015.md) records independent near-critical replay,
stable pure-observation conditioning, rejection of unresolved tiny nontrivial
normalizers, and real Darwin rename/unlink faults plus concurrent writers.
The incorrect positive log probability at detection1e-14 is intentionally
corrected; global likelihood invariance is not claimed. Normal48 CLI cases and
all336 native scientific records in the refreshed560-run cohort remain exact.
Final Release30/30, affected sanitizer5/5, exact1500, and added300 heterogeneous
history conditions pass. Viewer fixes cover X1 event colors, displayed coordinates
and deep XML; affected492 tests and reproducible distribution checks pass.

## Subsequent performance increment (2026-10-15)

[Native history timing and reproduction](history_speed_20261015.md) records fixed
event-log caching, stable species metadata, immutable subtree references and
reused synchronous snapshot storage. The18 fixed-work history conditions improve
by20.1–51.9%, with90 exact output/replay pairs. All336 audit-II saved histories
restore to byte-identical common documents/events/latent trees. Sum likelihoods,
search/trial accounting, candidate/tie order and independent replay are unchanged.
Default traceback-off inference speed is not claimed to double. Final native30/30,
affected sanitizer5/5, exact1500 and48 CLI conditions pass; the refreshed560-run
five-method comparison and all112 restored manifests pass independent checks.
