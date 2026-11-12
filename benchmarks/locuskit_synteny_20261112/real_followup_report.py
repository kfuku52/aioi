"""Verify and visualize the expanded real-yeast paired comparison."""

import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np

from real_followup import ARMS, METHODS, PROBE_MODELS, SCOPES, HERE, sha
from report import METRICS, intervals, optional, rates, split_keys

DRAW_METHODS = METHODS + tuple(f"aioi_{m}_synteny" for m in PROBE_MODELS)
LABELS = ("GR DL", "GR DTL", "aioi DL", "aioi DLX", "aioi DTL", "aioi DTLX", "DL + syn", "DTL + syn", "DTLX + syn")
COLORS = ("#9f5d2d", "#b27748", "#4e6b90", "#6b88a5", "#385879", "#47758c", "#17866f", "#158072", "#146354")
AXES = ("D precision ↑", "D recall ↑", "D F1 ↑", "D false-positive rate ↓")


def bootstrap(rows):
    rng = np.random.default_rng(20261112)
    draws = []
    for stratum in sorted({r["stratum"] for r in rows}):
        pool = [i for i, r in enumerate(rows) if r["stratum"] == stratum]
        draws.append(rng.choice(pool, size=(10000, len(pool)), replace=True))
    matrix = np.concatenate(draws, axis=1)
    weights = np.zeros((len(matrix), len(rows)), dtype=int)
    np.add.at(weights, (np.arange(len(matrix))[:, None], matrix), 1)
    return weights


def summarize(rows):
    common = [r for r in rows if all(r["methods"][m]["status"] == "success" for m in ARMS)]
    counts = {m: dict(Counter(r["methods"][m]["status"] for r in rows)) for m in ARMS}
    if not common:
        raise ValueError("No common successful real-data cases")
    weights = bootstrap(common)
    result = {"scheduled": len(rows), "common_success": len(common), "status": counts,
              "context_status": dict(Counter(r["context"]["status"] for r in rows)),
              "context_wall_median_s": float(np.median([r["context"]["wall_seconds"] for r in common])),
              "metrics": {}, "changes": {}, "resources": {}}
    for scope in SCOPES:
        data = np.asarray([[r["methods"][m]["counts"][scope] for m in ARMS] for r in common])
        totals = data.sum(axis=0)
        points = rates(totals)
        boot = rates((weights @ data.reshape(len(common), -1)).reshape(len(weights), len(ARMS), 4))
        summary = {}
        for i, method in enumerate(ARMS):
            summary[method] = {
                "counts": totals[i].tolist(), "metrics": dict(zip(METRICS, map(optional, points[i]), strict=True)),
                "ci95": dict(zip(METRICS, intervals(boot[:, i]), strict=True)),
            }
        differences = {}
        for model in PROBE_MODELS:
            j = ARMS.index(f"aioi_{model}_synteny")
            i = ARMS.index(f"aioi_{model}_neutral")
            differences[model] = {"delta": dict(zip(METRICS, map(optional, points[j] - points[i]), strict=True)),
                                  "ci95": dict(zip(METRICS, intervals(boot[:, j] - boot[:, i]), strict=True))}
        denominators = data[:, 0, :]
        summary["informative_families"] = int(np.count_nonzero(denominators.sum(axis=1)))
        summary["D_positive_families"] = int(np.count_nonzero(denominators[:, 0] + denominators[:, 2]))
        summary["differences"] = differences
        result["metrics"][scope] = summary
    for model in PROBE_MODELS:
        model_name = f"aioi_{model}"
        result["changes"][model] = [
            r["family"] for r in common if split_keys(r["methods"][model_name + "_neutral"]["splits"]) !=
            split_keys(r["methods"][model_name + "_synteny"]["splits"])
        ]
        result["changes"][model + "_neutral_vs_baseline"] = [
            r["family"] for r in common if split_keys(r["methods"][model_name]["splits"]) !=
            split_keys(r["methods"][model_name + "_neutral"]["splits"])
        ]
    for method in DRAW_METHODS:
        observations = [r["methods"][method] for r in common]
        result["resources"][method] = {
            key: {"median": float(np.median([r[key] for r in observations])),
                  "max": max(r[key] for r in observations)}
            for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
        }
    return result, common


def verify(run, cases, rows, output):
    by_family = {case["family"]: case for case in cases}
    assert len(rows) == len(by_family) == 158 and {r["family"] for r in rows} == by_family.keys()
    members = {"manifest.json", "results.jsonl"}
    rescored, max_eval = 0, 0
    anchor_summary = Counter()
    for row in rows:
        case = by_family[row["family"]]
        assert row["methods"].keys() == set(ARMS)
        assert row["stratum"] == case["stratum"]
        assert len({(a, b) for a, b, _ in case["reference"]}) == len(case["reference"])
        folder = Path("results") / case["family"]
        for name, expected in case["inputs"].items():
            path = Path("inputs") / case["family"] / name
            assert sha(run / path) == expected
            members.add(path.as_posix())
        members.add((Path("inputs") / case["family"] / "iqtree.log").as_posix())
        context = row["context"]
        anchor = context.get("anchor")
        if context["status"] == "success":
            for name, key in (("context.tsv", "context_sha256"), ("anchor.tsv", "anchor_sha256")):
                path = folder / "context" / name
                assert sha(run / path) == context[key]
                members.add(path.as_posix())
        if anchor:
            a, b, kind, _ = anchor
            reference = {(x, y): val for x, y, val in case["reference"]}
            state = "unlabeled" if (a, b) not in reference else ("correct" if reference[a, b] == (kind == "D") else "incorrect")
            anchor_summary[f"{kind}_{state}"] += 1
        else:
            anchor_summary["abstain"] += 1
        for method, result in row["methods"].items():
            if method in METHODS:
                path = folder / method
                if result["status"] == "success":
                    if method.startswith("aioi_"):
                        history, tree = path / "aioi.run.json", path / "aioi.gene_tree.nwk"
                        max_eval = max(max_eval, result["total_evaluations"])
                    else:
                        history = path / "generax/reconciliations/family_reconciliated.xml"
                        tree = path / "generax/results/family/geneTree.newick"
                        members.add((path / "generax/stats.txt").as_posix())
                    assert sha(run / history) == result["history_sha256"] and sha(run / tree) == result["gene_tree_sha256"]
                    members.update((history.as_posix(), tree.as_posix()))
                else:
                    members.update((path / p).as_posix() for p in ("stderr.log", "stdout.log"))
            if result["status"] != "success":
                continue
            if "wall_seconds" in result:
                assert 0 <= result["wall_seconds"] <= 180 and result["peak_rss_bytes"] <= 6 * 2**30
            calls = {tuple(sorted((x, y))) for left, right in result["splits"] for x in left for y in right}
            endpoints = set(anchor[:2]) if anchor else set()
            for scope in SCOPES:
                observed = [(a, b, truth) for a, b, truth in case["reference"]
                            if scope == "all" or
                            (scope == "heldout" and not {a, b} & endpoints) or
                            (scope == "excluding_input_pair" and {a, b} != endpoints)]
                truth = {(a, b) for a, b, known in observed if known}
                universe = {(a, b) for a, b, _ in observed}
                predicted = calls & universe
                counts = [len(predicted & truth), len(predicted - truth),
                          len(truth - predicted), len(universe - truth - predicted)]
                assert counts == result["counts"][scope]
                rescored += len(observed)
            if method.endswith("_synteny"):
                path = folder / (method.removesuffix("_synteny") + "_probe") / "stdout.log"
                members.add(path.as_posix())
    archive = output / "evidence.zip"
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        for name in sorted(members):
            z.write(run / name, name)
    with ZipFile(archive) as z:
        assert len(z.namelist()) == len(members) and set(z.namelist()) == members
        assert z.testzip() is None
        assert all(z.read(p) == (run / p).read_bytes() for p in members)
    return {"members": len(members), "sha256": sha(archive), "bytes": archive.stat().st_size,
            "verified_pair_scores": rescored, "max_aioi_likelihood_evaluations": max_eval,
            "anchors": dict(anchor_summary)}


def render(summary, common, output):
    fig, axes = plt.subplots(4, 2, figsize=(11, 10), sharey="row")
    for col, (scope, title) in enumerate((("heldout", "Both anchor endpoints excluded"),
                                          ("all", "All directly labeled pairs"))):
        data = summary["metrics"][scope]
        tp, fp, fn, tn = data[METHODS[0]]["counts"]
        for row, (metric, axis) in enumerate(zip(METRICS, AXES, strict=True)):
            ax = axes[row, col]
            for i, (method, color) in enumerate(zip(DRAW_METHODS, COLORS, strict=True)):
                item = data[method]
                value, ci = item["metrics"][metric], item["ci95"][metric]
                if value is not None:
                    if ci:
                        ax.vlines(i, 100 * ci[0], 100 * ci[1], color=color, lw=1.6)
                    ax.plot(i, 100 * value, "o", color=color, ms=5)
            ax.set_xlim(-.5, len(DRAW_METHODS) - .5)
            ax.set_ylim(-3, 103)
            ax.grid(axis="y", alpha=.25)
            if col == 0:
                ax.set_ylabel(axis + " (%)")
            if row == 0:
                ax.set_title(f"{title}\n{tp+fn} different / {fp+tn} same-copy pairs", fontsize=10)
            if row == 3:
                ax.set_xticks(range(len(DRAW_METHODS)), LABELS, rotation=38, ha="right")
            else:
                ax.set_xticks([])
    fig.suptitle(f"Real yeast WGD copy-pair recovery · {summary['common_success']}/{summary['scheduled']} matched families\n"
                 "Micro scores with family-bootstrap 95% intervals", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .94))
    fig.savefig(output / "real-yeast-accuracy.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.3))
    data = [[r["methods"][m]["wall_seconds"] for r in common] for m in DRAW_METHODS]
    stats = boxplot_stats(data, whis=1.5)
    artists = ax.bxp(stats, showfliers=False, patch_artist=True)
    for box, color in zip(artists["boxes"], COLORS, strict=True):
        box.set(facecolor=color, alpha=.65)
    ax.set_ylim(0, 1.08 * max(s["whishi"] for s in stats))
    ax.set_xticks(range(1, len(data) + 1), LABELS, rotation=38, ha="right")
    ax.set_ylabel("Wall time (s) ↓")
    ax.grid(axis="y", alpha=.25)
    ax.set_title("Real yeast · linear time, 1.5 IQR whiskers\nAided arms include context extraction and probe")
    fig.tight_layout()
    fig.savefig(output / "real-yeast-runtime.png", dpi=160)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    out = args.output
    out.mkdir(exist_ok=False, parents=True)
    manifest = json.loads((args.run / "manifest.json").read_text())
    assert sha(HERE / "real_followup_design.json") == manifest["design_sha256"]
    assert sha(HERE / "real_followup.py") == manifest["runner_sha256"]
    for tool in manifest["binaries"].values():
        assert sha(Path(tool["path"])) == tool["sha256"]
    rows = list(map(json.loads, (args.run / "results.jsonl").read_text().splitlines()))
    audit = verify(args.run, manifest["cases"], rows, out)
    summary, common = summarize(rows)
    (out / "summary.json").write_text(json.dumps(summary, allow_nan=False, indent=2) + "\n")
    (out / "execution-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    with (out / "family-results.tsv").open("w", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["family", "method", "status", "anchor", "heldout_tp", "heldout_fp",
                         "heldout_fn", "heldout_tn", "wall_s", "cpu_s", "peak_rss_bytes"])
        for row in rows:
            anchor = row["context"].get("anchor")
            for method, record in row["methods"].items():
                writer.writerow([row["family"], method, record["status"], anchor[2] if anchor else "",
                                 *record.get("counts", {}).get("heldout", [""] * 4),
                                 record.get("wall_seconds"), record.get("cpu_seconds"), record.get("peak_rss_bytes")])
    render(summary, common, out)
    print("Common families", len(common), "audit", audit, flush=True)


if __name__ == "__main__":
    main()
