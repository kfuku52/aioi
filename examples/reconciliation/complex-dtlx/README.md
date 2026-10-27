# Complex DTLX display example

Synthetic, hand-constructed example: 12 species, 20 observed gene copies,
5 duplications, 5 transfers, 4 explicit losses and 4 nonoverlapping
X1 blocks. No inference, event probabilities, support or times are reported.

- `complex-dtlx.pdf` / `.png`: one S containing G, D/T/L and X1. There is no
  companion species-tree panel.
- `complex-dtlx.html`: the actual nwkit default X1 viewer with the same unified
  scene, event selection and saved views.
- `complex-dtlx.json`: validated scientific document.
- `create_demo.py`: deterministic construction, pruning and drawing script.
- `manifest.json`: counts and output hashes.

The complete event history (tree ID `H_full`, corresponding to R) includes four
extinct lineages. H is constructed
by pruning those four terminal loss nodes and suppressing resulting unary nodes.
Terminal means the gene lineage ends; one loss occurs on an internal species
branch. The viewer independently validates the complete projection and its
explicit retained-node map. H -> G has four ordinary X1 blocks
whose local boundaries and full target topology are validated by nwkit.

G-in-S is the default for X1 documents. One observed G preserves its exact
branching order, purple X1 pairs, centered vertical bundles and display stem.
There are no H comparison routes, paired H/G labels or dotted history overlays.
Compatible source S/D are actual forks; D daughters depart upward and downward.
Each transfer arrow enters a fresh recipient lineage, separately from native
copies. Pruning unobserved sides and suppressing display subdivisions recovers
exact G. Species pipes keep flat caps, square joins and equal sibling widths.

Source events replaced by X remain in the unchanged JSON and interactive X
node/edge details, in ancestral order. They are not drawn as extra G events.
The figure distinguishes its recorded totals (D=5, T=5, L=4) from visible
markers: D=2, T=4, L=2, with five transfer arrows and four X blocks. All 48
source records are retained: 36 have compatible visible positions and 12 are
available in X details. The manifest records these counts. The following
ancestral-event descriptions refer to the recorded source history.

Ancestral events include duplication and loss on DE, and transfer from ABC to
GHI, with transferred descendants in G, H and I. Other transfers are A -> D,
E -> H, G -> B and J -> L. Native copies in B, I and K become extinct; B and I
retain transferred copies. The duplicated DE lineage becomes entirely extinct.

Regenerate with the updated editable nwkit checkout, ReportLab and pypdfium2:

```sh
python examples/reconciliation/complex-dtlx/create_demo.py
```

The overview uses the repository's README scene renderer, with Helvetica 8 pt.
The native HTML is exported through `python -m nwkit draw` with no `--view`
override, exercising the new default. Explicit embedded/paired and saved legacy
views remain available.
