# Reconciliation illustrations

The six frozen JSON documents in `sources/` transcribe the illustrative histories
shown in earlier README figures. They are synthetic display fixtures, not aioi
run outputs or newly replayed inference results. No likelihoods or support values
are invented, and earlier inference/replay claims are not carried into them.

Each main panel draws one gene tree inside S. The X1 panels show exact observed
G, with ordinary teal branches and purple limited to the two X nodes and their
connecting internal edge. There are no H comparison routes or paired H/G labels.
Both figures use the same species-branch positions and widths in their
embedded trees. Each gene lineage starts at the left edge of the ancestral species
branch. This extension is schematic. The transfer arrow curves from the donor
in A to the new lineage in C, with both ends at the same horizontal position.
The graphical key uses the same branches, event markers and transfer arrow as
the panels.

In the model comparison, the left column shows the two observed topologies
shared by DL, DTL and DTLX. The headings count D, T, L and X in the illustrated
minimum-event histories. With complete tip detection, each extinct side (E)
requires a loss. Both figures mark a loss with a red cross. DL has three crosses
(A, B and C) and DTL has one (C). Their positions are schematic. The source
documents integrate over the possible histories on these sides. DTLX has one
X1 block, counted once.

Compatible source S/D events remain actual forks, with parent-before-child order
and D daughters diverging upward and downward. Transfers enter fresh recipient
branches separately from existing copies. Source events replaced by X remain
unchanged in the scientific JSON and can be inspected by selecting X in HTML;
they are not drawn as extra G forks.

Crossing gaps, G joins and the ancestral extension are display conventions,
without inferred coalescence times, a G origin or a causal ILS claim. G's stem
extends into S's root corridor. Turns use a common horizontal pitch and centered
bundles. Species pipes have square joins and equal widths for both sibling arms.
The bounded orientation search is not a global crossing-minimum certificate;
the nwkit layout scores before panel fitting and the final panel scales are
recorded in `figure-manifest.json`.

The [complex DTLX example](../../examples/reconciliation/complex-dtlx/README.md)
uses the same single-G display, including ancestral events and a verified
loss-pruning projection before X1. It reports recorded totals and visible
source markers separately.

To regenerate the one-page vector PDFs and PNG previews, use the updated nwkit
checkout with ReportLab and pypdfium2:

```sh
PYTHONPATH=/path/to/nwkit python assets/readme/render.py
```

The renderer performs no model fitting and does not call aioi. The PDFs use
8 pt Helvetica tree labels with extra clearance around the tips. PNGs use
PDFium at two pixels per point. Source/output SHA-256 hashes and source fidelity
are recorded in the manifest. These Python dependencies are development-only;
native aioi builds and runtime remain independent of them.
