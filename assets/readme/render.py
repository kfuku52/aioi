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
from pathlib import Path

import pypdfium2 as pdfium
from nwkit.reconciliation_colors import GENE_COLORS, X1_COLOR, x1_internal_children
from nwkit.reconciliation_document import read_document, validate_document
from nwkit.reconciliation_observed import (
    _context,
    _observed_geometry,
    _placements,
    observed_topology_scene,
)
from nwkit.reconciliation_overlay import history_layout
from nwkit.reconciliation_projection import observed_context
from nwkit.reconciliation_scene import _standalone_scene, build_scene
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
INK = "#203b50"
FONT = 8
LAYOUT_FONT = 16  # Extra scene clearance keeps fitted panel labels at 8 pt readable.


def text(canvas, x, y, value, width=None, color=INK):
    canvas.setFillColor(HexColor(color))
    canvas.setFont("Helvetica", FONT)
    lines = []
    for paragraph in value.split("\n"):
        line = ""
        for word in paragraph.split():
            if (
                width
                and line
                and stringWidth(line + " " + word, "Helvetica", FONT) > width
            ):
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        lines.append(line)
    for index, line in enumerate(lines):
        canvas.drawString(x, canvas._pagesize[1] - y - index * 11, line)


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


def panel_layout(sources, width, height):
    bounds = [scene_bounds(source) for source in sources]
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


def scene(canvas, source, x, y, width, height, layout=None):
    primitives = source.primitives
    xlow, xhigh, ylow, yhigh = scene_bounds(source)
    if layout is None:
        scale = min(width / (xhigh - xlow), height / (yhigh - ylow))
    else:
        xlow, scale = layout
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
                (a[0] + b[0]) / 2 - (b[1] - a[1]) * 0.25,
                (a[1] + b[1]) / 2 + (b[0] - a[0]) * 0.25,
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
            radius = max(1.2, 2 * scale)
            canvas.setStrokeColor(HexColor(p.color))
            canvas.setFillColor(HexColor("#ffffff" if p.marker == "O" else p.color))
            canvas.setLineWidth(max(0.5, scale))
            if p.marker == "s":
                canvas.rect(xx - radius, yy - radius, 2 * radius, 2 * radius, fill=1)
            elif p.marker == "x":
                cross = 3 * scale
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
                canvas.drawPath(path, fill=p.marker == "*", stroke=1)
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


def single(doc, tid):
    record = copy.deepcopy(doc.record)
    record["trees"] = [t for t in record["trees"] if t["id"] == tid]
    record["reconciliations"] = []
    record["transformations"] = []
    return _standalone_scene(validate_document(record), 380, 16)


def finalize(canvas, path):
    canvas.showPage()
    canvas.save()
    document = pdfium.PdfDocument(str(path))
    document[0].render(scale=2).to_pil().save(path.with_suffix(".png"))
    document.close()


def four_scenarios(docs, out):
    path = out / "four-scenarios-compact.pdf"
    canvas = Canvas(str(path), pagesize=(640, 342), invariant=1)
    canvas.setTitle("Duplication, transfer, loss and X1 discordance")
    text(
        canvas, 16, 20, "aioi: duplication, transfer, loss and topological discordance"
    )
    text(
        canvas,
        16,
        36,
        "Fixed illustrative histories. X1 preserves the observed G topology; its biological cause is unspecified.",
    )
    names = ["duplication", "transfer", "loss", "discordance"]
    descriptions = [
        "A copy becomes a1 and a2.",
        "A transfers a copy to C; its donor copy remains.",
        "A and C retain copies; B loses its copy.",
        "Observed G=((a,c),b).",
    ]
    captions = [
        "One duplication.",
        "One transfer A -> C.",
        "D=T=0; detection=1.\nLoss endpoint is schematic.",
        "D=T=L=0; one X1 block.\nObserved G; cause unspecified.",
    ]
    main_scenes = [
        observed_topology_scene(docs[name], width=380, font_size=LAYOUT_FONT)
        if name == "discordance"
        else recorded(docs[name])
        for name in names
    ]
    main_layout = panel_layout(main_scenes, 142, 120)
    for index, name in enumerate(names):
        x = 16 + index * 154
        text(
            canvas,
            x,
            66,
            f"{'ABCD'[index]}  {name.capitalize()}" + (" (X1)" if index == 3 else ""),
        )
        text(canvas, x, 84, descriptions[index], 142)
        text(
            canvas,
            x,
            116,
            "Gene tree inside S",
        )
        scene(canvas, main_scenes[index], x, 125, 142, 120, main_layout)
        text(canvas, x, 263, captions[index], 142)
    text(
        canvas,
        16,
        302,
        "Red square: D. Blue circle: recorded speciation. Orange circle/arrow: T. Red cross: extinction (L). Green star: recorded origin.",
    )
    text(
        canvas,
        16,
        313,
        "Teal: gene branches. Purple: X1. X1 preserves G; other panels show recorded histories. Transfers start fresh recipient lineages.",
    )
    text(
        canvas,
        16,
        324,
        "All placements are schematic, including the ancestral extension; X1 does not infer ILS, coalescence times, or a G origin.",
    )
    text(
        canvas,
        16,
        335,
        "Fixed display fixtures; no fitting or event probabilities. Helvetica 8 pt. Geometry: nwkit draw reconciliation viewer.",
    )
    finalize(canvas, path)
    return {"main_scale": main_layout[1], "main_left_scene_units": main_layout[0]}


def comparison(docs, out):
    path = out / "discordance-dl-dtl-dtlx-compact.pdf"
    canvas = Canvas(str(path), pagesize=(640, 460), invariant=1)
    canvas.setTitle("The same discordance under DL, DTL and DTLX")
    text(
        canvas,
        16,
        20,
        "The same observed species and gene trees under DL, DTL and DTLX",
    )
    text(
        canvas,
        16,
        36,
        "Fixed illustrative histories: d=0.05, l=0.1; detection=1; crown origin. No refitting or model-selection claim.",
    )
    text(
        canvas,
        16,
        52,
        "DL: t=0, eta=0. DTL: t=0.08, eta=0. DTLX: t=0.08, eta=0.6. The X1 panel shows G with its exact topology.",
    )
    text(canvas, 125, 80, "Observed species tree S")
    text(canvas, 335, 80, "Observed gene tree G")
    scene(canvas, single(docs["discordance"], "S"), 125, 90, 160, 75)
    scene(canvas, single(docs["discordance"], "G"), 335, 90, 160, 75)
    captions = [
        "One duplication.\nThree extinct sides (E): A, B, C.\nHistories are integrated in E; no exact loss count or time is reported.",
        "One transfer A -> C.\nOne extinct side, integrated in E.\nNo exact loss count or time is reported.",
        "D=T=L=0; one X1 block.\nG=((a,c),b) inside S.\nX1 leaves the cause unspecified.",
    ]
    names = ["comparison-dl", "comparison-dtl", "discordance"]
    main_scenes = [
        observed_topology_scene(docs[name], width=380, font_size=LAYOUT_FONT)
        if name == "discordance"
        else recorded(docs[name])
        for name in names
    ]
    main_layout = panel_layout(main_scenes, 190, 145)
    for index, name in enumerate(names):
        x = 16 + index * 208
        text(canvas, x, 180, ["DL", "DTL", "DTLX"][index])
        text(
            canvas,
            x,
            196,
            "Gene tree inside S",
        )
        scene(canvas, main_scenes[index], x, 210, 190, 145, main_layout)
        text(canvas, x, 371, captions[index], 190)
    text(
        canvas,
        16,
        426,
        "Red square: D. Blue circle: recorded speciation. Orange donor/arrow: T. Gray diamond: integrated E. Green star: recorded origin.",
    )
    text(
        canvas,
        16,
        439,
        "One gene tree per model panel. Purple: X1. X-replaced source events remain in the JSON/HTML details.",
    )
    text(
        canvas,
        16,
        452,
        "Fixed display fixtures; no posterior support or full-history MAP claim. Helvetica 8 pt. Geometry: nwkit draw.",
    )
    finalize(canvas, path)
    return {"main_scale": main_layout[1], "main_left_scene_units": main_layout[0]}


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
