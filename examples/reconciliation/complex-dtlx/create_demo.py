#!/usr/bin/env python3
"""Synthetic D/T/L/X display example; no inference, probabilities or event times."""

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from nwkit.reconciliation_document import document_json, validate_document
from nwkit.reconciliation_import import RawNode, empty_document, flatten_tree
from nwkit.reconciliation_observed import (
    _context,
    _observed_geometry,
    _placements,
    observed_topology_scene,
)
from nwkit.reconciliation_overlay import history_layout
from nwkit.reconciliation_projection import observed_context
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]


def make_document():
    species_leaves = {label: RawNode(label) for label in "ABCDEFGHIJKL"}
    species_groups = [
        RawNode(
            children=[
                RawNode(children=[species_leaves[a], species_leaves[b]]),
                species_leaves[c],
            ]
        )
        for a, b, c in ("ABC", "DEF", "GHI", "JKL")
    ]
    species_root = RawNode(
        children=[
            RawNode(children=species_groups[:2]),
            RawNode(children=species_groups[2:]),
        ]
    )
    species_groups[0].label = "ABC"
    species_groups[2].label = "GHI"
    ancestral_de = species_groups[1].children[0]
    ancestral_de.label = "DE"
    species, sids = flatten_tree(species_root, "S", "species")
    specifications = {}

    def node(kind, location, children=(), label="", **extra):
        raw = RawNode(label, children=list(children))
        if kind == "loss":
            raw.annotations["observed"] = False
        specifications[raw] = [{"type": kind, "location": location, **extra}]
        return raw

    def leaf(label, species_label):
        return node("leaf", species_leaves[species_label], label=label)

    def copies(donor, recipient, recipient_label, transfer_first):
        first, second = (
            leaf(donor.lower() + "1", donor),
            leaf(donor.lower() + "2", donor),
        )
        foreign = leaf(recipient_label, recipient)
        transfer = node(
            "transfer",
            species_leaves[donor],
            [first if transfer_first else second, foreign],
            recipient=species_leaves[recipient],
            recipient_lower=foreign,
        )
        return node(
            "duplication",
            species_leaves[donor],
            [transfer, second] if transfer_first else [first, transfer],
        )

    replacements = {
        "A": copies("A", "D", "d_from_A", True),
        "E": copies("E", "H", "h_from_E", False),
        "G": copies("G", "B", "b_from_G", True),
        "J": copies("J", "L", "l_from_J", False),
    }

    def full_history(snode):
        if snode.children:
            result = node(
                "speciation", snode, [full_history(c) for c in snode.children]
            )
            if snode is ancestral_de:
                return node("duplication", snode, [result, node("loss", snode)])
            if snode is species_groups[0]:
                foreign = node(
                    "speciation",
                    species_groups[2],
                    [
                        node(
                            "speciation",
                            species_groups[2].children[0],
                            [leaf("g_from_ABC", "G"), leaf("h_from_ABC", "H")],
                        ),
                        leaf("i_from_ABC", "I"),
                    ],
                )
                return node(
                    "transfer",
                    snode,
                    [result, foreign],
                    recipient=species_groups[2],
                    recipient_lower=foreign,
                )
            return result
        if snode.label in replacements:
            return replacements[snode.label]
        if snode.label in "BIK":
            return node("loss", snode)
        return leaf(snode.label.lower(), snode.label)

    full_root = full_history(species_root)
    specifications[full_root].insert(0, {"type": "origin", "location": species_root})
    full, fids = flatten_tree(full_root, "H_full", "complete_history")
    events = []
    for raw, entries in specifications.items():
        for entry in entries:
            event = {
                "id": f"e{len(events):02d}",
                "type": entry["type"],
                "lower_node": fids[raw],
                "upper_node": sids[entry["location"]],
            }
            if entry["type"] == "transfer":
                event.update(
                    donor_node=sids[entry["location"]],
                    recipient_node=sids[entry["recipient"]],
                    recipient_lower_node=fids[entry["recipient_lower"]],
                )
            events.append(event)

    retained = {}

    def prune(raw):
        if specifications[raw][-1]["type"] == "loss":
            return None
        children = [
            result for child in raw.children if (result := prune(child)) is not None
        ]
        if raw.children and len(children) == 1:
            return children[0]
        result = RawNode(raw.label, children=children)
        retained[result] = raw
        return result

    hroot = prune(full_root)
    latent, hids = flatten_tree(hroot, "H", "latent_observed_copies")

    def labels(raw):
        return (
            frozenset().union(*(labels(c) for c in raw.children))
            if raw.children
            else frozenset([raw.label])
        )

    # Four disjoint blocks, one per native species triplet after pruning losses.
    hgroups = [
        hroot.children[side].children[index] for side in (0, 1) for index in (0, 1)
    ]
    chosen = []
    for group, resolution in zip(hgroups, (1, 2, 1, 2), strict=True):
        child = next(c for c in group.children if c.children)
        other = next(c for c in group.children if c is not child)
        chosen.append((group, child, [*child.children, other], resolution))
    by_root = {
        root: (child, boundaries, resolution)
        for root, child, boundaries, resolution in chosen
    }
    mapped = {}

    def transform(raw):
        if raw in by_root:
            _, boundaries, resolution = by_root[raw]
            a, b, c = [transform(n) for n in boundaries]
            inner = RawNode(children=[a if resolution == 1 else b, c])
            result = RawNode(children=[inner, b if resolution == 1 else a])
            mapped[raw] = result
            mapped[by_root[raw][0]] = inner
            return result
        result = RawNode(raw.label, children=[transform(c) for c in raw.children])
        mapped[raw] = result
        return result

    groot = transform(hroot)
    observed, gids = flatten_tree(groot, "G", "observed")
    blocks = []
    for index, (root, inner, boundaries, resolution) in enumerate(chosen, 1):
        blocks.append(
            {
                "id": f"X{index}",
                "source_nodes": [hids[root], hids[inner]],
                "target_nodes": [gids[mapped[root]], gids[mapped[inner]]],
                "resolution": resolution,
                "boundaries": [
                    {"source_node": hids[n], "target_node": gids[mapped[n]]}
                    for n in boundaries
                ],
            }
        )

    record = empty_document(
        "Complex synthetic DTLX: internal events; D=5, T=5, L=4, X=4"
    )
    record["provenance"] = {
        "description": "Constructed display example, not an inferred history or simulation replicate.",
        "created_date": "2026-10-25",
        "scientific_probabilities_reported": False,
    }
    record["trees"] = [species, full, latent, observed]
    record["reconciliations"] = [
        {
            "id": "R",
            "lower_tree": "H_full",
            "upper_tree": "S",
            "history_kind": "representative",
            "selection": {"method": "hand_constructed_display_fixture"},
            "model": {"id": "synthetic_complete_DTL_history"},
            "events": events,
        }
    ]
    record["transformations"] = [
        {
            "id": "observed_projection",
            "source_tree": "H_full",
            "target_tree": "H",
            "model_id": "prune_recorded_losses_and_suppress_unary",
            "blocks": [],
            "annotations": {
                "status": "explicit terminal-loss projection; topology and retained-node map verified by the viewer",
                "retained_nodes": {hids[n]: fids[old] for n, old in retained.items()},
            },
        },
        {
            "id": "X",
            "source_tree": "H",
            "target_tree": "G",
            "model_id": "X1",
            "blocks": blocks,
        },
    ]
    document = validate_document(record)
    counts = Counter(e["type"] for e in events)
    assert {k: counts[k] for k in ("duplication", "transfer", "loss")} == {
        "duplication": 5,
        "transfer": 5,
        "loss": 4,
    }
    assert len(blocks) == 4 and len(labels(hroot)) == len(labels(groot)) == 20
    assert labels(hroot) == labels(groot)
    assert len([n for n in full["nodes"] if not n["children"]]) == 24
    observed_context(document)
    return document, counts


def overview(document, counts):
    spec = importlib.util.spec_from_file_location(
        "readme_renderer", REPO / "assets/readme/render.py"
    )
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    unified = observed_topology_scene(document, width=1100, font_size=8)
    visible = Counter(p.text for p in unified.primitives if p.id.startswith("event:"))
    arrows = sum(p.kind == "transfer" for p in unified.primitives)
    hidden = {key for p in unified.primitives for key in p.source_event_ids}
    layout = renderer.panel_layout([unified], 1080, 748)
    path = ROOT / "complex-dtlx.pdf"
    canvas = Canvas(str(path), pagesize=(1128, 984), invariant=1)
    canvas.setTitle(document.record["title"])
    renderer.text(
        canvas,
        24,
        24,
        "Complex DTLX display example: internal-branch events; 12 species, 20 observed gene copies",
    )
    renderer.text(
        canvas,
        24,
        42,
        f"Shown: D = {visible['duplication']}, transfer arrows = {arrows}, L = {visible['loss']}, X = 4. Recorded totals: D = 5, T = 5, L = 4.",
    )
    renderer.text(
        canvas,
        24,
        60,
        "Constructed example for visual inspection. No inference, probabilities, support values or event times.",
    )
    renderer.text(
        canvas,
        24,
        78,
        "Internal events: duplication and loss on DE; transfer from ancestral ABC to ancestral GHI, retaining copies in G, H and I.",
    )
    renderer.text(
        canvas,
        24,
        108,
        "G, D/T/L and X in one species tree; square branch junctions, no second panel",
    )
    renderer.scene(canvas, unified, 24, 128, 1080, 748, layout)
    renderer.text(
        canvas,
        24,
        898,
        "D: red squares. T: orange circles/arrows. L: red crosses. Source speciation: blue circles. Origin: green star. Purple: X1 internal branches and G nodes.",
    )
    renderer.text(
        canvas,
        24,
        914,
        "Recorded transfers: ABC -> GHI; A -> D; E -> H; G -> B; J -> L. Recorded losses: one duplicated DE lineage, plus native B, I and K copies.",
    )
    renderer.text(
        canvas,
        24,
        930,
        "One observed G is drawn. Compatible S/D are actual forks; X-replaced source S/D/L stay in the document and X details.",
    )
    renderer.text(
        canvas,
        24,
        946,
        "Transfer arrows start fresh recipient lineages. No H/G comparison, paired-copy labels or dotted history overlay is drawn.",
    )
    renderer.text(
        canvas,
        24,
        962,
        "Constructed display example; all G joins and ancestral placement are schematic, with no inferred ILS, event times or G origin.",
    )
    renderer.finalize(canvas, path)
    _, transform, upper, target, mapping = _context(document)
    *_, search = _observed_geometry(
        upper,
        target,
        _placements(upper, target, mapping),
        12,
        1100,
        None,
        {n for b in transform["blocks"] for n in b["target_nodes"]},
        history_layout(observed_context(document), 12),
    )
    return {
        "visible_recorded_events": dict(sorted(visible.items())),
        "source_events_in_x_details": len(hidden),
        "transfer_arrows": arrows,
        "history_comparison": False,
        "horizontal_pitch": search["horizontal_pitch"],
        "crossing_score": search["score"],
        "counting": "event-expanded G orthogonal paths before gaps; transfer arcs excluded",
        "orientations_evaluated": search["evaluated"],
        "exhaustive": search["exhaustive"],
        "main_scale": layout[1],
        "species_tree_panels": 1,
        "species_junctions": "equal sibling widths at each split; butt caps and miter joins; no rounded internal-node swellings",
    }


def main():
    document, counts = make_document()
    before = copy.deepcopy(document.record)
    path = ROOT / "complex-dtlx.json"
    path.write_text(document_json(document))
    geometry = overview(document, counts)
    subprocess.run(
        [
            sys.executable,
            "-m",
            "nwkit",
            "draw",
            "--document",
            str(path),
            "--figure-width",
            "14",
            "--font-size",
            "8",
            "--outfile",
            str(ROOT / "complex-dtlx.html"),
            "--view-out",
            str(ROOT / "complex-dtlx.view.json"),
        ],
        check=True,
    )
    assert document.record == before
    inventory = {
        "kind": "synthetic_display_example",
        "species": 12,
        "observed_gene_tips": 20,
        "complete_history_terminal_nodes": 24,
        "events": dict(sorted(counts.items())),
        "x1_blocks": 4,
        "source_unchanged_by_drawing": True,
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "projection": "four explicit loss tips pruned; unary nodes suppressed; full topology and retained-node map verified by viewer",
        "default_view": "observed_embedded",
        "display_geometry": geometry,
        "internal_events": dict(
            Counter(
                e["type"]
                for e in document.record["reconciliations"][0]["events"]
                if document.trees["S"].nodes[e["upper_node"]]["children"]
            )
        ),
        "validated": "nwkit document and full-target X1 reconstruction; real CLI HTML export; PDF rendered by PDFium",
        "outputs": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(ROOT.glob("complex-dtlx.*"))
        },
    }
    (ROOT / "manifest.json").write_text(json.dumps(inventory, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: inventory[k]
                for k in ("species", "observed_gene_tips", "events", "x1_blocks")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
