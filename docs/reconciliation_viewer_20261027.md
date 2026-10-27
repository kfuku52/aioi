# Reconciliation figures and viewer (2026-10-27 JST)

NWKIT 0.45.2 draws one observed G inside S by default for X1 documents. The
compatible recorded D/T/L events remain on that genealogy; X-replaced source
events stay in the original JSON and selectable HTML details. Transfers create
fresh recipient lineages, visible S/D events are actual forks, and pruning
unobserved sides and suppressing display subdivisions reconstructs exact G.
Ancestral spacing and joins are schematic; X1 does not identify ILS or times.

The [two README figures](../assets/readme/README.md) use frozen illustrative
histories. All panel headings now say "Gene tree inside S"; D/T/L panels show
recorded event histories and X1 panels preserve G. H means the detected-copy
topology before X, rather than the entire event history including lost copies.
The historical explanatory prototype's extra D/L pair is absent from the pure-X
fixture. Its recorded counts are D=T=L=0, X1=1.

The [complex example](../examples/reconciliation/complex-dtlx/README.md) includes
internal species-branch events, 12 species, 20 observed copies and four X1
blocks. It retains all 48 source records: 36 visible and 12 in X details.
Recorded D/T/L totals are 5/5/4; visible markers are 2/4/2 with five transfer
arrows. Its PDF, PNG, offline HTML, JSON, view and deterministic generator are
included with output hashes. Its construction is illustrative, not inference.

The [native conditional check](../examples/reconciliation/native-x1/README.md)
supplies only the same S/G/mapping and fixed rates to aioi 0.1.23-dev. Native
decoding returns H=((a,b),c), one X1 block and zero explicit D/T/L markers.
The [native output](validation/reconciliation-viewer-20261027/native-x1.reconciliation.json)
and [proof](validation/reconciliation-viewer-20261027/native-x1-proof.json)
record independent replay difference 0. G and rates are fixed; the synthetic
CLI-required alignment does not select H. This is neither joint sequence/rate
ML nor full-R or marginal-H MAP. Unobserved sides remain integrated in E.

Validation includes all three vector PDFs (one page each, Helvetica 8 pt), PNG
previews, byte-identical README regeneration, unchanged source JSONs, exact G,
opposite-arm source forks, fresh transfer entries and complete source-record
accounting. See the [figure audit](validation/reconciliation-viewer-20261027/figure-audit.json).

| Delivery check | Result |
|---|---|
| NWKIT `tools/check.py release` | 5,484 passed, 130 skipped; coverage 86.21% (80% required) |
| NWKIT static/security/maintainability | pass; no known dependency vulnerabilities |
| NWKIT wheel/sdist reproduction and contents | pass |
| aioi Release native CTest | 75/75 pass |
| aioi reference-enabled CTest | 95/95 pass |
| aioi install and installed-version contract | pass |
| Shared schema bytes and preserved spec bundle | pass; 21 original files |

The [publication receipt](validation/reconciliation-viewer-20261027/publication.json)
records bases, versions, source inventory and validation history; raw
[native](validation/reconciliation-viewer-20261027/native-tests.log) and
[reference](validation/reconciliation-viewer-20261027/reference-tests.log) logs
are retained. The first version check found stale help/JSON version literals;
they were corrected before the final build. The final reference retry followed
installation of missing development-only DendroPy 5.0.8, with source unchanged.
NWKIT skips cover optional studies and unavailable optional integrations;
they are separate from passed backends.

Native numerical and optimizer source normalizes byte-identically to published
0.1.22-dev after replacing only software-version literals. This publication
adds drawings, schemas, documentation and version metadata; it adds no inference
or optimizer behavior and claims no new timing, accuracy, five-method benchmark,
or local Linux/x86 sanitizer evidence.
