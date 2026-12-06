#!/usr/bin/env python3
"""Development-only README figures from frozen illustrative JSON and nwkit scenes.

Requires nwkit (with observed-embedded support), reportlab and pypdfium2.
Does not run aioi, fit a model or change a scientific document.
"""

import argparse
import copy
import hashlib
import json
import math
from bisect import bisect_right
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pypdfium2 as pdfium
from nwkit.reconciliation_colors import GENE_COLORS, X1_COLOR, x1_internal_children
from nwkit.reconciliation_corridors import corridor_centers
from nwkit.reconciliation_document import read_document, validate_document
from nwkit.reconciliation_observed import (
    _context,
    _observed_geometry,
    _placements,
    observed_topology_scene,
)
from nwkit.reconciliation_overlay import history_layout
from nwkit.reconciliation_projection import observed_context
from nwkit.reconciliation_scene import (
    EVENT_STYLE,
    Scene,
    _standalone_scene,
    build_scene,
)
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
INK = "#203b50"
FONT = 8
LAYOUT_FONT = 16  # Extra scene clearance keeps fitted panel labels at 8 pt readable.
MARKER_SCALE = 0.85
SCENARIO_ARC_BEND = -0.20  # Bow to the tip side, away from the A/B speciation.


def text(canvas, x, y, value, width=None, color=INK, *, font="Helvetica", size=FONT):
    canvas.setFillColor(HexColor(color))
    canvas.setFont(font, size)
    lines = []
    for paragraph in value.split("\n"):
        line = ""
        for word in paragraph.split():
            if width and line and stringWidth(line + " " + word, font, size) > width:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        lines.append(line)
    for index, line in enumerate(lines):
        canvas.drawString(
            x, canvas._pagesize[1] - y - index * max(11, size * 1.25), line
        )


def scene_bounds(source):
    primitives = source.primitives
    xlow = min(
        xx - (p.width / 2 + 1 if p.kind == "upper" else 12)
        for p in primitives
        for xx, _ in p.points
    )
    xhigh = max(
        xx + (45 if p.kind == "text" else p.width / 2 + 1 if p.kind == "upper" else 12)
        for p in primitives
        for xx, _ in p.points
    )
    ylow = min(
        yy - (p.width / 2 + 1 if p.kind == "upper" else 8)
        for p in primitives
        for _, yy in p.points
    )
    yhigh = max(
        yy + (p.width / 2 + 1 if p.kind == "upper" else 8)
        for p in primitives
        for _, yy in p.points
    )
    return xlow, xhigh, ylow, yhigh


def panel_layout(sources, width, height, *, left=None):
    bounds = [scene_bounds(source) for source in sources]
    if left is None:
        left = min(box[0] for box in bounds)
    right = max(box[1] for box in bounds)
    scale = min(width / (right - left), *(height / (box[3] - box[2]) for box in bounds))
    for source in sources:
        for primitive in source.primitives:
            if primitive.kind == "text" and primitive.points[0][0] > left:
                label_width = max(
                    stringWidth(line, "Helvetica", FONT)
                    for line in primitive.text.split("\n")
                )
                scale = min(
                    scale, (width - label_width) / (primitive.points[0][0] - left)
                )
    return left, scale


def scene(
    canvas,
    source,
    x,
    y,
    width,
    height,
    layout=None,
    *,
    marker_scale=None,
    arc_bend=0.25,
):
    primitives = source.primitives
    xlow, xhigh, ylow, yhigh = scene_bounds(source)
    if layout is None:
        scale = min(width / (xhigh - xlow), height / (yhigh - ylow))
    else:
        xlow, scale = layout
    symbol = scale if marker_scale is None else marker_scale
    top = y + (height - scale * (yhigh - ylow)) / 2

    def point(p):
        return x + (p[0] - xlow) * scale, canvas._pagesize[1] - top - (
            p[1] - ylow
        ) * scale

    def stroke(points, color, weight, *, upper=False, dashed=False):
        canvas.saveState()
        canvas.setLineCap(0 if upper else 1)
        canvas.setLineJoin(0 if upper else 1)
        canvas.setDash([3 * scale, 2 * scale] if dashed else [])
        path = canvas.beginPath()
        path.moveTo(*point(points[0]))
        for p in points[1:]:
            path.lineTo(*point(p))
        canvas.setStrokeColor(HexColor(color))
        canvas.setLineWidth(weight * scale)
        canvas.drawPath(path)
        canvas.restoreState()

    canvas.setLineCap(1)
    canvas.setLineJoin(1)
    # All corridor outlines go behind all corridor fills, as in the HTML viewer.
    for p in primitives:
        if p.kind == "upper" and p.outline_color:
            stroke(p.points, p.outline_color, p.width + 1.8, upper=True)
    for p in primitives:
        if p.kind == "upper":
            stroke(p.points, p.color, p.width, upper=True)
    for p in primitives:
        if p.kind == "upper":
            continue
        if p.kind == "line":
            stroke(p.points, p.color, p.width, dashed=p.dashed)
        elif p.kind == "transfer":
            a, b = p.points[0], p.points[-1]
            q = (
                (a[0] + b[0]) / 2 - (b[1] - a[1]) * arc_bend,
                (a[1] + b[1]) / 2 + (b[0] - a[0]) * arc_bend,
            )
            aa, bb = point(a), point(b)
            control = point(q)
            path = canvas.beginPath()
            path.moveTo(*aa)
            path.curveTo(
                aa[0] + 2 * (control[0] - aa[0]) / 3,
                aa[1] + 2 * (control[1] - aa[1]) / 3,
                bb[0] + 2 * (control[0] - bb[0]) / 3,
                bb[1] + 2 * (control[1] - bb[1]) / 3,
                *bb,
            )
            canvas.setLineWidth(p.width * scale)
            canvas.setStrokeColor(HexColor(p.color))
            canvas.drawPath(path)
            angle = math.atan2(bb[1] - control[1], bb[0] - control[0])
            arrow = canvas.beginPath()
            arrow.moveTo(*bb)
            for delta in (-0.45, 0.45):
                arrow.lineTo(
                    bb[0] - 5 * math.cos(angle + delta),
                    bb[1] - 5 * math.sin(angle + delta),
                )
            arrow.close()
            canvas.setFillColor(HexColor(p.color))
            canvas.drawPath(arrow, fill=1, stroke=0)
        elif p.kind == "event":
            xx, yy = point(p.points[0])
            radius = max(1.2, 2 * symbol)
            canvas.setStrokeColor(HexColor(p.color))
            canvas.setFillColor(
                HexColor("#ffffff" if p.marker in {"O", "D"} else p.color)
            )
            canvas.setLineWidth(max(0.5, symbol))
            if p.marker == "s":
                canvas.rect(xx - radius, yy - radius, 2 * radius, 2 * radius, fill=1)
            elif p.marker == "x":
                cross = 3 * symbol
                canvas.line(xx - cross, yy - cross, xx + cross, yy + cross)
                canvas.line(xx - cross, yy + cross, xx + cross, yy - cross)
            elif p.marker in {"D", "*"}:
                n = 4 if p.marker == "D" else 10
                path = canvas.beginPath()
                for i in range(n):
                    r = 2.7 if n == 4 or i % 2 == 0 else 1.2
                    v = (
                        xx + r * math.sin(2 * math.pi * i / n),
                        yy + r * math.cos(2 * math.pi * i / n),
                    )
                    if i == 0:
                        path.moveTo(*v)
                    else:
                        path.lineTo(*v)
                path.close()
                canvas.drawPath(path, fill=1, stroke=1)
            else:
                canvas.circle(xx, yy, radius, fill=1)
        elif p.kind == "text":
            xx, yy = point(p.points[0])
            # Scene labels are short; the main figure supplies its own headings.
            text(canvas, xx, canvas._pagesize[1] - yy + FONT / 3, p.text, color=p.color)


def recorded(doc):
    record = copy.deepcopy(doc.record)
    rec = record["reconciliations"][0]
    record["trees"] = [
        t for t in record["trees"] if t["id"] in {rec["upper_tree"], rec["lower_tree"]}
    ]
    record["transformations"] = []
    result = build_scene(validate_document(record), width=380, font_size=LAYOUT_FONT)
    internal = x1_internal_children(
        doc.trees[rec["lower_tree"]],
        [b for t in doc.record["transformations"] for b in t["blocks"]],
        "source_nodes",
    )
    for primitive in result.primitives:
        if (
            primitive.kind == "line"
            and primitive.tree == rec["lower_tree"]
            and primitive.owner
            and primitive.owner[1] in internal
        ):
            primitive.color = X1_COLOR
            primitive.width = max(primitive.width, 2.4)
    return result


def reference_tree(doc, tid, branch, label, tip=None):
    record = copy.deepcopy(doc.record)
    record["trees"] = [t for t in record["trees"] if t["id"] == tid]
    record["reconciliations"] = []
    record["transformations"] = []
    source = _standalone_scene(validate_document(record), 380, 16)
    tip_x = max(p.points[-1][0] for p in source.primitives if p.kind == "line")
    # All observed tips belong in the same column, irrespective of node depth.
    leaves = {nid for nid, node in doc.trees[tid].nodes.items() if not node["children"]}
    styled = []
    for p in source.primitives:
        y = p.points[-1][1]
        if p.kind == "text":
            styled.append(replace(p, color=label.color, points=[(tip_x + 10, y)]))
            continue
        if p.owner[1] in leaves:
            p.points[-1] = (tip_x, y)
            if tip is not None:
                styled.append(
                    replace(tip, tree=tid, owner=p.owner, points=[p.points[-1]])
                )
        styled.append(
            replace(
                p,
                kind=branch.kind,
                width=branch.width,
                color=branch.color,
                outline_color=branch.outline_color,
            )
        )
    source.primitives = sorted(styled, key=lambda p: p.kind in {"event", "text"})
    return source


def finalize(canvas, path):
    canvas.showPage()
    canvas.save()
    document = pdfium.PdfDocument(str(path))
    document[0].render(scale=2).to_pil().save(path.with_suffix(".png"))
    document.close()


def rescale_y(y, old, new):
    k = max(0, min(bisect_right(old, y) - 1, len(old) - 2))
    fraction = (y - old[k]) / (old[k + 1] - old[k])
    return new[k] + fraction * (new[k + 1] - new[k])


def scenario_scenes(docs, names):
    # Use one species-tree scaffold so differences between panels belong to the genes.
    upper = docs[names[0]].trees["S"]
    scenes = [
        observed_topology_scene(docs[name], width=380, font_size=LAYOUT_FONT)
        if name == "discordance"
        else recorded(docs[name])
        for name in names
    ]
    corridors = [
        {p.owner[1]: p for p in source.primitives if p.kind == "upper"}
        for source in scenes
    ]
    widths = {nid: max(group[nid].width for group in corridors) for nid in upper.order}
    leaves = sorted(
        (nid for nid in upper.order if not upper.nodes[nid]["children"]),
        key=lambda nid: corridors[0][nid].points[-1][1],
    )
    centers, _ = corridor_centers(upper, leaves, widths, spacing=LAYOUT_FONT * 1.5)

    for name, source, group in zip(names, scenes, corridors, strict=True):
        # Map each original corridor center onto the shared scaffold. Interpolating
        # between centers preserves gene track order and gaps at crossings.
        anchors = sorted((p.points[-1][1], centers[nid]) for nid, p in group.items())
        old, new = zip(*anchors)

        source.primitives = [
            p
            for p in source.primitives
            if p.id != "observed-ancestor-label:0"
            and not (p.kind == "event" and p.text == "origin")
        ]
        gene = docs[name].trees["G" if name == "discordance" else "H"]
        stem = next(
            p for p in source.primitives if p.kind == "line" and p.owner[1] == gene.root
        )
        stem.points[0] = group[upper.root].points[0]
        for arrow in (p for p in source.primitives if p.kind == "transfer"):
            (recipient,) = (
                p
                for p in source.primitives
                if p.kind == "line"
                and p.owner == arrow.owner
                and p.points[0] == arrow.points[-1]
            )
            # Place the transfer across species branches at one horizontal position.
            entry = (arrow.points[0][0], arrow.points[-1][1])
            arrow.points[-1] = recipient.points[0] = entry
        for p in source.primitives:
            p.points = [(x, rescale_y(y, old, new)) for x, y in p.points]
            if p.kind == "upper":
                p.width = widths[p.owner[1]]
            elif p.kind == "text" and p.tree == upper.id:
                nid = p.owner[1]
                p.points = [(p.points[0][0], centers[nid] - widths[nid] / 2 - 8)]
            elif p.kind == "text":
                x, y = p.points[0]
                p.points = [(x + 5, y)]
                p.color = GENE_COLORS[0]
            elif p.kind in {"line", "transfer"}:
                p.width = 2.8 if p.color == X1_COLOR else 2.0
        source.event_points = {
            key: (x, rescale_y(y, old, new))
            for key, (x, y) in source.event_points.items()
        }
        # Draw event symbols over every adjoining branch, including the donor arc.
        source.primitives.sort(key=lambda p: p.kind in {"event", "text"})
    return scenes


def scenario_legend(canvas, scenes, y, scale):
    # Build swatches from the actual panel primitives and use the same PDF renderer.
    primitives = [p for source in scenes for p in source.primitives]
    events = {p.text: p for p in primitives if p.kind == "event"}
    species = next(p for p in primitives if p.kind == "upper")
    lineage = next(
        p for p in primitives if p.kind == "line" and p.color == GENE_COLORS[0]
    )
    arc = next(p for p in primitives if p.kind == "transfer")
    block = next(p for p in primitives if p.kind == "line" and p.color == X1_COLOR)
    node = next(p for p in primitives if p.kind == "event" and p.color == X1_COLOR)
    center = [(14, 0)]
    span = [(1, 0), (27, 0)]
    transfer_span = [(14, -12), (14, 12)]
    keys = [
        ("Species branch", [replace(species, points=span, width=11)]),
        ("Gene lineage", [replace(lineage, points=span)]),
        ("Observed copy", [replace(events["leaf"], points=center)]),
        ("Speciation", [replace(events["speciation"], points=center)]),
        ("Duplication", [replace(events["duplication"], points=center)]),
        (
            "Transfer",
            [
                replace(arc, points=transfer_span),
                replace(events["transfer"], points=transfer_span[:1]),
            ],
        ),
        ("Loss", [replace(events["loss"], points=center)]),
        (
            "X1 block",
            [replace(block, points=span), *(replace(node, points=[pt]) for pt in span)],
        ),
    ]
    margin, icon_width, size = 16, 20, 8.5
    widths = [icon_width + stringWidth(label, "Helvetica", size) for label, _ in keys]
    gap = (canvas._pagesize[0] - 2 * margin - sum(widths)) / (len(keys) - 1)
    x = margin
    for (label, samples), width in zip(keys, widths, strict=True):
        scene(
            canvas,
            Scene(0, 0, samples),
            x,
            y - 6,
            icon_width,
            12,
            (0, scale),
            marker_scale=MARKER_SCALE,
            arc_bend=SCENARIO_ARC_BEND,
        )
        text(canvas, x + icon_width, y + 3, label, size=size)
        x += width + gap


def history_panels(canvas, scenes, titles, *, first_column=0, tallies=None):
    panel_width, height = 153, 140
    stem_left = min(p.points[0][0] for p in scenes[0].primitives if p.kind == "upper")
    layout = panel_layout(scenes, panel_width, height, left=stem_left - 1)
    for index, (source, title) in enumerate(
        zip(scenes, titles, strict=True), start=first_column
    ):
        x = 16 + index * 166
        text(canvas, x, 19, title, font="Helvetica-Bold", size=12)
        if tallies is not None:
            offset = stringWidth(title, "Helvetica-Bold", 12) + 4
            text(canvas, x + offset, 19, tallies[title], size=10)
        scene(
            canvas,
            source,
            x,
            28,
            panel_width,
            height,
            layout,
            marker_scale=MARKER_SCALE,
            arc_bend=SCENARIO_ARC_BEND,
        )
    canvas.setStrokeColor(HexColor("#c4cfd6"))
    canvas.setLineWidth(0.5)
    canvas.line(16, 25, 668, 25)
    scenario_legend(canvas, scenes, 187, layout[1])
    return {"main_scale": layout[1], "main_left_scene_units": layout[0]}


def four_scenarios(docs, out):
    path = out / "four-scenarios-compact.pdf"
    canvas = Canvas(str(path), pagesize=(684, 200), invariant=1)
    canvas.setTitle("Four gene histories on the same species tree")
    panels = {
        "duplication": "Duplication (D)",
        "transfer": "Transfer (T)",
        "loss": "Loss (L)",
        "discordance": "Discordance (X)",
    }
    layout = history_panels(
        canvas, scenario_scenes(docs, list(panels)), panels.values()
    )
    finalize(canvas, path)
    return layout


def mark_minimum_losses(source, doc):
    """Draw one loss per extinct side in the illustrated minimum-event history."""
    sides = [
        p
        for p in source.primitives
        if p.kind == "event" and p.text == "empty_observation"
    ]
    if not sides:
        return
    detection = doc.record["reconciliations"][0]["model"]["conditions"]["detection"]
    if any(value != 1 for value in detection.values()):
        raise ValueError(
            "Counting extinct sides as required losses needs complete detection."
        )
    lines = {p.id: p for p in source.primitives if p.kind == "line"}
    for end in sides:
        end.text = "loss"
        end.color, end.marker = EVENT_STYLE["loss"]
        lines[f"{end.id}:stub"].color = GENE_COLORS[0]


def event_tally(source, doc):
    events = Counter(p.text for p in source.primitives if p.kind == "event")
    counts = {
        "D": events["duplication"],
        "T": events["transfer"],
        "L": events["loss"],
        "X": sum(len(t["blocks"]) for t in doc.record["transformations"]),
    }
    terms = " + ".join(f"{n}{code}" for code, n in counts.items() if n)
    total = sum(counts.values())
    unit = "event" if total == 1 else "events"
    return f"({terms} = {total} {unit})"


def comparison(docs, out):
    path = out / "discordance-dl-dtl-dtlx-compact.pdf"
    canvas = Canvas(str(path), pagesize=(684, 200), invariant=1)
    canvas.setTitle("The same discordance under DL, DTL and DTLX")
    panels = {"DL": "comparison-dl", "DTL": "comparison-dtl", "DTLX": "discordance"}
    scenes = scenario_scenes(docs, list(panels.values()))
    tallies = {}
    for (title, name), source in zip(panels.items(), scenes, strict=True):
        mark_minimum_losses(source, docs[name])
        tallies[title] = event_tally(source, docs[name])
    layout = history_panels(canvas, scenes, panels, first_column=1, tallies=tallies)

    # The two model-independent inputs use the same branch and tip styles as the histories.
    primitives = scenes[0].primitives
    species = next(p for p in primitives if p.kind == "upper")
    gene = next(p for p in primitives if p.kind == "line" and p.color == GENE_COLORS[0])
    tip = next(p for p in primitives if p.kind == "event" and p.text == "leaf")
    species_label = next(p for p in primitives if p.kind == "text" and p.tree == "S")
    gene_label = next(p for p in primitives if p.kind == "text" and p.tree == gene.tree)
    doc = docs["discordance"]
    inputs = [
        (
            "Observed species tree (S)",
            reference_tree(doc, "S", replace(species, width=11), species_label),
        ),
        ("Observed gene tree (G)", reference_tree(doc, "G", gene, gene_label, tip)),
    ]
    ref_layout = panel_layout(
        [tree for _, tree in inputs], 145, 54, left=layout["main_left_scene_units"]
    )
    for (title, tree), top in zip(inputs, (19, 101), strict=True):
        text(canvas, 16, top, title, font="Helvetica-Bold", size=10)
        scene(canvas, tree, 16, top + 6, 145, 54, ref_layout, marker_scale=MARKER_SCALE)
    finalize(canvas, path)
    return layout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    docs = {p.stem: read_document(p) for p in sorted((ROOT / "sources").glob("*.json"))}
    before = {name: copy.deepcopy(doc.record) for name, doc in docs.items()}
    panel_layouts = {
        "four-scenarios": four_scenarios(docs, args.out_dir),
        "dl-dtl-dtlx": comparison(docs, args.out_dir),
    }
    assert before == {name: doc.record for name, doc in docs.items()}
    layouts = {}
    for name, doc in docs.items():
        if not doc.record["transformations"]:
            continue
        _, transform, upper, target, mapping = _context(doc)
        priority = {n for block in transform["blocks"] for n in block["target_nodes"]}
        *_, search = _observed_geometry(
            upper,
            target,
            _placements(upper, target, mapping),
            max(12, LAYOUT_FONT * 1.5),
            380,
            None,
            priority,
            history_layout(observed_context(doc), max(12, LAYOUT_FONT * 1.5)),
        )
        layouts[name] = {
            "counting": "event-expanded G polylines before crossing gaps; transfer arcs excluded; genuine shared nodes excluded",
            "horizontal_pitch_scene_units": search["horizontal_pitch"],
            "vertical_bundle_alignment": "centered on the species branch; overlapping turns share distinct tracks",
            "gene_root_branch": "display stem extends into the species root corridor; no inferred origin",
            "previous": dict(
                zip(
                    (
                        "overlapping_segments",
                        "intersections",
                        "stem_intersections",
                        "drawn_length",
                    ),
                    search["previous_score"],
                    strict=True,
                )
            ),
            "current": dict(
                zip(
                    (
                        "overlapping_segments",
                        "intersections",
                        "stem_intersections",
                        "drawn_length",
                    ),
                    search["score"],
                    strict=True,
                )
            ),
            "root_orientation_reversed": target.root in search["flipped"],
            "orientations_evaluated": search["evaluated"],
            "exhaustive_rotations": search["exhaustive"],
        }
    manifest = {
        "source_kind": "fixed illustrative documents transcribed from the original README diagrams; no inference",
        "renderer": "nwkit observed_topology_scene and recorded reconciliation scenes",
        "sources": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT / "sources").glob("*.json"))
        },
        "outputs": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(args.out_dir.glob("*-compact.*"))
        },
        "scientific_documents_unchanged": True,
        "gene_colors": {
            "ordinary_embedded_branches": GENE_COLORS[0],
            "x1": X1_COLOR,
            "x1_scope": "internal branch joining each consumed pair, plus its G nodes; incoming and boundary branches keep their ordinary colors",
            "event_routes": "one G with compatible source forks and fresh transfer entries; X-replaced events in details only; no H comparison or dashed routes",
        },
        "species_junctions": "equal sibling widths at each split; flat caps and square joins; no round internal-node swellings",
        "display_layouts": layouts,
        "main_panel_layouts": panel_layouts,
    }
    (args.out_dir / "figure-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
