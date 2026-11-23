"""Summarize prespecified natural HGT positives and vertical orthogroups."""

import csv
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from evaluate import LOCK, METHODS, ROOT, score
from scipy.stats import binomtest

# isort: split
from event_accuracy import species_clades

METHODS = METHODS + ["plugin", "mixture"]
PANEL = ["GeneRax_DTL", "aioi_DTL", "aioi_DTLX", "plugin", "mixture"]
LABEL = ["GeneRax DTL", "aioi DTL", "aioi DTLX", "ML-rate support", "Rate mixture"]


def read(path):
    with gzip.open(path, "rt") as f:
        return [json.loads(x) for x in f]


def classify(r, method):
    x = r["runs"][method if method not in ("mixture", "plugin") else "support"]
    if x["status"] != "success":
        return x["status"], "unscored"
    y = x if method not in ("mixture", "plugin") else x[method]
    assert score(r["case"], y["events"]) == y["score"]
    return "success", y["score"]


def intervals(k, n):
    ci = binomtest(k, n).proportion_ci(confidence_level=0.95, method="wilson")
    return [ci.low, ci.high]


def group_summary(rows, positive):
    outcome = "correct_direction" if positive else "false_positive"
    result = {}
    for m in METHODS:
        values = [classify(r, m) for r in rows]
        state = Counter(s for s, _ in values)
        cls = Counter(v for _, v in values)
        n = len(rows) if positive else state["success"]
        hits = cls[outcome]
        result[m] = {
            "N": len(rows),
            "success": state["success"],
            "status": dict(state),
            "class": dict(cls),
            "hits": hits,
            "denominator": n,
            "overall_bounds": [
                hits / len(rows),
                (hits + len(rows) - state["success"]) / len(rows),
            ],
            "conditional": hits / state["success"] if state["success"] else None,
            "fraction": hits / n if n else None,
            "interval": intervals(hits, n) if n else None,
        }
    return result


def paired(rows, method, positive):
    target = "correct_direction" if positive else "false_positive"
    pairs = [(classify(r, "aioi_DTL"), classify(r, method)) for r in rows]
    valid = [
        (a[1] == target, b[1] == target) for a, b in pairs if a[0] == b[0] == "success"
    ]
    lost = valid.count((True, False))
    gained = valid.count((False, True))
    return {
        "N": len(rows),
        "matched": len(valid),
        "ordinary_only": lost,
        "candidate_only": gained,
        "paired_difference": (gained - lost) / len(valid) if valid else None,
        "mcnemar_two_sided": binomtest(gained, lost + gained).pvalue
        if gained + lost
        else 1.0,
    }


def whitefly_control_directions(rows):
    """Rescore vertical controls using the same broad labels as whitefly positives."""
    recipient = "Bemisia_tabaci"
    labels = {
        "correct_direction": "plant_to_whitefly_call",
        "reverse_direction": "reverse_call_only_or_with_other",
        "other_transfer": "other_calls_only",
        "no_transfer": "no_transfer",
    }
    result = {m: Counter() for m in METHODS}
    for row in rows:
        c = row["case"]
        genes = [g for g, t in c["gene_species"].items() if t == recipient]
        assert len(genes) == 1
        target = c | {
            "donor_species": sorted(set(c["taxa"]) - {recipient}),
            "recipient_species": [recipient],
            "recipient_genes": genes,
        }
        for m in METHODS:
            state, generic = classify(row, m)
            if state != "success":
                result[m]["unscored"] += 1
                continue
            run = (
                row["runs"]["support"][m]
                if m in ("plugin", "mixture")
                else row["runs"][m]
            )
            direction = score(target, run["events"])
            assert (direction == "no_transfer") == (generic == "no_transfer")
            result[m][labels[direction]] += 1
    return result


def render(out, s):
    fig, axes = plt.subplots(1, 5, figsize=(16, 4.6), sharey=True, layout="constrained")
    colors = ["#657584", "#137b79", "#50839b", "#ba6938", "#775493"]
    meta = [
        ("whitefly", "Plant → whitefly", "Direction recall  → better"),
        ("orobanchaceae", "Between plant orders", "Direction recall  → better"),
        ("original-positive", "Original positives", "Direction recall  → better"),
        ("cross-kingdom-control", "New BUSCO controls", "Family FPR  ← better"),
        ("original-negative", "Original plant controls", "Family FPR  ← better"),
    ]
    for ax, (g, title, label) in zip(axes, meta):
        t = s[g]
        ax.set_ylim(-0.65, 4.65)
        ax.set_xlim(-0.05, 1.05)
        for j, (k, c) in enumerate(zip(PANEL, colors)):
            v = t[k]
            q = v["fraction"]
            n = v["denominator"]
            if q is None:
                continue
            lo, hi = v["interval"]
            y = 4 - j
            ax.errorbar(
                q,
                y,
                xerr=[[max(0, q - lo)], [max(0, hi - q)]],
                fmt="o",
                color=c,
                capsize=3,
                ms=6,
            )
            ax.text(
                q,
                y + 0.21,
                f"{v['hits']}/{n}",
                va="bottom",
                ha="center",
                fontsize=8,
                color=c,
            )
        ax.set_title(title + f"\n(n = {t['aioi_DTL']['N']})", fontsize=12)
        ax.grid(axis="x", alpha=0.2)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xlabel(label, fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(4, -1, -1), LABEL)
    fig.savefig(out / "recovery.png", dpi=160)
    plt.close(fig)


def bundle(out, rows):
    target = out / "evaluation-set.zip"
    recorded = json.loads((out / "execution.json").read_text()).get(
        "sealed_combined_archive_sha256"
    )
    if target.exists() and recorded:
        assert hashlib.sha256(target.read_bytes()).hexdigest() == recorded
        with ZipFile(target) as sealed:
            inputs = {
                c["family"]: c["inputs"]
                for c in json.loads(sealed.read("manifest.json"))
            }
        assert inputs == {r["case"]["family"]: r["case"]["inputs"] for r in rows}
        return
    sources = {
        "new": out / "inputs.zip",
        "old-positive": ROOT / "docs/validation/natural-hgt-20261111/pilot-inputs.zip",
        "old-negative": ROOT
        / "docs/validation/natural-hgt-heldout-controls-20261112/inputs.zip",
    }
    manifest = []
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as dest:

        def write(name, data):
            dest.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)

        for key, path in sources.items():
            with ZipFile(path) as src:
                for row in rows:
                    case = row["case"]
                    old = case["cohort"] in ("dodder", "grass")
                    origin = (
                        ("old-positive" if case["positive"] else "old-negative")
                        if old
                        else "new"
                    )
                    if origin != key:
                        continue
                    prefix = (
                        (case["cohort"] + "/" if old else "") + case["family"] + "/"
                    )
                    for n, h in case["inputs"].items():
                        data = src.read(prefix + n)
                        assert hashlib.sha256(data).hexdigest() == h
                        write(case["family"] + "/" + n, data)
                    manifest.append(
                        {k: v for k, v in case.items() if k != "gene_species"}
                    )
        assert len(manifest) == len(rows)
        write("manifest.json", json.dumps(manifest, indent=2))
        for n in ("sources.json", "positive-evidence.tsv"):
            write(n, (out / n).read_bytes())


def main(out):
    a = read(out / "original.jsonl.gz")
    b = read(out / "new.jsonl.gz")
    with ZipFile(out / "inputs.zip") as z:
        manifest = json.loads(z.read("manifest.json"))
        screened = json.loads(z.read("whitefly-inventory.json"))
        assert {r["case"]["family"] for r in b} == {c["family"] for c in manifest}
        for r in b:
            c = r["case"]
            prefix = c["family"] + "/"
            branches = set(
                species_clades(z.read(prefix + "species.nwk").decode()).values()
            )
            assert set(c["gene_species"].values()) == set(c["taxa"])
            for m in METHODS:
                arm = r["runs"][m if m not in ("plugin", "mixture") else "support"]
                if arm["status"] != "success":
                    continue
                unpack = arm if m not in ("plugin", "mixture") else arm[m]
                for sig in unpack["events"]:
                    left, right, donor, recipient = map(tuple, json.loads(sig))
                    assert (
                        donor in branches and recipient in branches and left and right
                    )
                    assert not set(left) & set(right)
                    if set(donor) & set(recipient):
                        # The GeneRax PARENTS constraint admits strict descendants.
                        assert m == "GeneRax_DTL" and set(recipient) < set(donor)
                    assert set(left + right) <= c["gene_species"].keys()
    rows = a + b
    assert len({r["case"]["family"] for r in rows}) == len(rows)
    assert len(a) == 139
    groups = {
        k: [r for r in b if r["case"]["cohort"] == k]
        for k in ("whitefly", "orobanchaceae", "cross-kingdom-control")
    }
    strongest = {
        "whitefly-" + k
        for k, v in screened.items()
        if v.get("retained")
        and len(v["assemblies"]) == 3
        and len(v["animal_flanks"]) == 2
    }
    groups["whitefly-three-assemblies-two-flanks"] = [
        r for r in b if r["case"]["family"] in strongest
    ]
    for positive, k in ((True, "positive"), (False, "negative")):
        groups["original-" + k] = [r for r in a if r["case"]["positive"] == positive]
        groups["new-" + k] = [r for r in b if r["case"]["positive"] == positive]
        groups["all-" + k] = [r for r in rows if r["case"]["positive"] == positive]
    summary = {}
    pairs = {}
    for k, g in groups.items():
        assert g and len({r["case"]["positive"] for r in g}) == 1
        summary[k] = group_summary(g, g[0]["case"]["positive"])
        pairs[k] = {
            m: paired(g, m, g[0]["case"]["positive"])
            for m in ("GeneRax_DTL", "aioi_DTLX", "plugin", "mixture")
        }
    meta = {}
    for k, g in groups.items():
        meta[k] = {
            j: [
                min(r["case"][j] for r in g),
                float(np.median([r["case"][j] for r in g])),
                max(r["case"][j] for r in g),
            ]
            for j in ("leaves", "sites")
        }
    previous = {
        r["case"]["family"]: r
        for r in read(ROOT / "docs/validation/accuracy-four-20261119/plant.jsonl.gz")
    }
    same = Counter()
    threshold = json.loads(LOCK.read_text())["rates"]
    for r in a:
        name = r["case"]["family"]
        p = previous[name]
        assert r["case"]["inputs"] == p["case"]["inputs"]
        for k in ("ordinary", "plugin", "mixture"):
            sig = (
                p["runs"]["ordinary"]["events"]["T2"]
                if k == "ordinary"
                else [
                    e
                    for e, q in p["runs"]["rates"][k]
                    if q >= threshold[k]["threshold"]
                ]
            )
            state, value = classify(r, "aioi_DTL" if k == "ordinary" else k)
            same[k] += state == "success" and value == score(r["case"], sig)
    resource = {}
    for m in [*METHODS[:-2], "support"]:
        vals = [r["runs"][m]["resources"] for r in rows if "resources" in r["runs"][m]]
        resource[m] = {
            k: float(np.median([v[k] for v in vals]))
            for k in ("wall", "cpu", "child_peak", "worker_peak")
        }
    data = {
        "groups": summary,
        "paired": pairs,
        "panel_sizes_min_median_max": meta,
        "reference_replay_n": len(a),
        "reference_outcomes_matching": dict(same),
        "median_resources": resource,
        "exploratory_new_control_direction_classes": whitefly_control_directions(
            groups["cross-kingdom-control"]
        ),
    }
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")
    with (out / "outcomes.tsv").open("w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["family", "cohort", "label", "method", "status", "outcome"])
        for r in rows:
            c = r["case"]
            for m in METHODS:
                w.writerow(
                    [
                        c["family"],
                        c["cohort"],
                        "positive" if c["positive"] else "control",
                        m,
                        *classify(r, m),
                    ]
                )
    bundle(out, rows)
    render(out, summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
