# Reconciliation illustrations

The six frozen JSON documents in `sources/` transcribe the illustrative histories
shown in earlier README figures. They are synthetic display fixtures, not aioi
run outputs or newly replayed inference results. No likelihoods or support values
are invented, and earlier inference/replay claims are not carried into them.

Each main panel draws one gene tree inside S. The X1 panels show exact observed
G, with ordinary teal branches and purple limited to the two X nodes and their
connecting internal edge. There are no H comparison routes or paired H/G labels.
The four-scenario figure also omits its redundant standalone gene-tree row.
All panel headings use "Gene tree inside S". D/T/L panels retain recorded
event histories; the X1 panels preserve G after the X transformation. H denotes
the latent detected-copy topology before X, rather than every lost lineage in
the complete event history. The pure-X example has D=T=L=0 and one X1 block.

Compatible source S/D events remain actual forks, with parent-before-child order
and D daughters diverging upward and downward. Transfers enter fresh recipient
branches separately from existing copies. Source events replaced by X remain
unchanged in the scientific JSON and can be inspected by selecting X in HTML;
they are not drawn as extra G forks. Unknown unobserved sides remain integrated
E rather than invented explicit losses.

Crossing gaps, G joins and the ancestral extension are display conventions,
without inferred coalescence times, a G origin or a causal ILS claim. G's stem
extends into S's root corridor. Turns use a common horizontal pitch and centered
bundles. Species pipes have square joins and equal widths for both sibling arms.
The bounded orientation search is not a global crossing-minimum certificate;
actual geometry counts and scales are recorded in `figure-manifest.json`.

The complex example in [`examples/reconciliation/complex-dtlx`](../../examples/reconciliation/complex-dtlx/README.md) uses
the same single-G display, including ancestral events and a verified explicit
loss-pruning projection before X1. Recorded totals and visible source markers
are reported separately.

To regenerate the one-page vector PDFs and PNG previews, use the updated nwkit
checkout with ReportLab and pypdfium2:

```sh
PYTHONPATH=/path/to/nwkit python assets/readme/render.py
```

The renderer performs no fitting and does not call aioi. PDF text is Helvetica
8 pt, with extra scene clearance before fitting the compact panels. PNGs use
PDFium at two pixels per point. Source/output SHA-256 hashes and source fidelity
are recorded in the manifest. These Python dependencies are development-only;
native aioi builds and runtime remain independent of them.

A separate [native conditional X1 example](../../examples/reconciliation/native-x1/README.md)
lets aioi select H and the X block at the same fixed S/G/rates. It is distinct
from these hand-constructed display fixtures and from joint sequence/rate ML.
The [publication checks](../../docs/reconciliation_viewer_20261027.md) record the
actual native output, drawing audit and delivery tests.
