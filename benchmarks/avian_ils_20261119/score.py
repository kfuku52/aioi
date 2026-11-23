"""Audit all scheduled arms and independently re-score marker splits and focal events."""

import csv
import gzip
import json
import math
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from bird_flanks import HERE, OUT
from scipy.stats import binomtest

sys.path.insert(0, str(HERE.parent / "empirical_ils_20261119"))
from report import S, leaves

MODELS = ("GeneRax DTL", "aioi DTL", "aioi DTLX")
METRICS = (
    "T2",
    "focal_T2",
    "outgroup_recipient_T2",
    "X",
    "strict_X",
    "rooted",
    "unrooted",
)


def external_clades(xml):
    root = ET.fromstring(xml).find(".//{*}recGeneTree/{*}phylogeny/{*}clade")
    subsets = set()

    def visit(node):
        name = node.findtext("{*}name")
        children = node.findall("{*}clade")
        tips = (
            frozenset.union(*(visit(c) for c in children))
            if children
            else frozenset([S[name]])
            if name in S
            else frozenset()
        )
        if tips:
            subsets.add(tips)
        return tips

    assert visit(root) == set("HCGO")
    return subsets


def score(q, mode, model, raw):
    status = raw["status"]
    resources = raw.get("resources", raw.get("resource"))
    if "timeout" in resources["limit_reason"]:
        status = "timeout"
    d = dict(
        id=q["id"],
        kind="discordant" if q["kind"] == "positive" else "concordant",
        mode=mode,
        model=model,
        status=status,
        sites=q["sites"],
        **{k: resources[k] for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")},
    )
    if status != "success":
        return d
    pair = {k for k, v in q["aliases"].items() if q["presence"][v]}
    assert len(pair) == 2 and ("G" in pair) == (q["kind"] == "positive")
    if model == MODELS[0]:
        clades = external_clades(raw["xml"])
    else:
        doc = raw["document"]
        assert all(
            math.isfinite(raw["scores"][k])
            for k in ("log_sequence", "log_reconciliation", "objective_value")
        )
        hp, gp = [
            leaves(next(t for t in doc["trees"] if t["id"] == ident))
            for ident in ("H", "G")
        ]
        clades = set(gp.values())
        blocks = doc["transformations"][0]["blocks"]
        assert bool(blocks) == raw["any_X"]
        d["X"] = bool(blocks)
        if q["kind"] == "positive" and model == MODELS[2]:
            d["strict_X"] = any(
                hp[b["source_nodes"][0]] == set("HCG")
                and hp[b["source_nodes"][1]] == set("HC")
                and gp[b["target_nodes"][1]] == pair
                for b in blocks
            )
            assert d["strict_X"] == raw["strict_X"]
    edges = [json.loads(e)[2:] for e in raw["events"]["T2"]]
    d.update(
        T2=bool(edges),
        focal_T2=any(len(a) == len(b) == 1 and set(a + b) == pair for a, b in edges),
        outgroup_recipient_T2=any(b == ["O"] for a, b in edges),
        rooted=frozenset(pair) in clades and frozenset("HCG") in clades,
        unrooted=frozenset(pair) in clades or (frozenset("HCGO") - pair) in clades,
    )
    if model != MODELS[0] and q["kind"] == "positive":
        assert all(d[k] == raw[k] for k in ("focal_T2", "rooted", "unrooted"))
    if mode == "fixed":
        assert d["rooted"]
    splits = {
        min("".join(sorted(c)), "".join(sorted(set("HCGO") - c)))
        for c in clades
        if len(c) == 2
    }
    assert len(splits) == 1
    d["split"] = splits.pop()
    return d


def run():
    with ZipFile(OUT / "registry.zip") as z:
        cases = json.loads(z.read("quartets.json"))
        ledger = json.loads(z.read("ledger.json"))
    with gzip.open(OUT / "histories.jsonl.gz", "rt") as f:
        histories = [json.loads(line) for line in f]
    ids = {r["id"] for r in cases}
    actual = {r["id"]: r for r in histories}
    assert (
        len(ids) == len(cases) and len(actual) == len(histories) and set(actual) <= ids
    )
    for i, a in enumerate(cases):
        assert all(
            a["chrom"] != b["chrom"] or abs(a["p"] - b["p"]) >= 100000
            for b in cases[:i]
        )
        assert (
            len({len(s) for s in a["seq"].values()}) == 1
            and len(a["seq"]["H"]) == a["sites"]
        )
    rows = []
    for q in cases:
        r = actual.get(q["id"], {})
        for mode in ("normal", "fixed") if q["kind"] == "positive" else ("normal",):
            for i, m in enumerate(MODELS):
                raw = r.get("GeneRax" if i == 0 else "aioi", {}).get(
                    mode if i == 0 else mode + "_" + m.split()[1]
                )
                if raw is None:
                    rows.append(
                        {
                            "id": q["id"],
                            "kind": "discordant"
                            if q["kind"] == "positive"
                            else "concordant",
                            "mode": mode,
                            "model": m,
                            "status": "missing",
                        }
                    )
                else:
                    rows.append(score(q, mode, m, raw))
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (OUT / "per-locus.tsv").open("w") as fp:
        w = csv.DictWriter(fp, fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    strata = {}
    for kind, mode in (
        ("discordant", "normal"),
        ("discordant", "fixed"),
        ("concordant", "normal"),
    ):
        for m in MODELS:
            arms = [
                r for r in rows if (r["kind"], r["mode"], r["model"]) == (kind, mode, m)
            ]
            ok = [r for r in arms if r["status"] == "success"]
            strata[f"{kind}/{mode}/{m}"] = {
                "scheduled": len(arms),
                "success": len(ok),
                **{
                    k: sum(r[k] for r in ok) if ok and all(k in r for r in ok) else None
                    for k in METRICS
                },
                **{
                    k: statistics.median(r[k] for r in ok) if ok else None
                    for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
                },
            }
    paired = {}
    for mode in ("normal", "fixed"):
        pairs = [
            (a, b)
            for a in rows
            if (a["kind"], a["mode"], a["model"], a["status"])
            == ("discordant", mode, MODELS[1], "success")
            for b in rows
            if (b["id"], b["mode"], b["model"], b["status"])
            == (a["id"], mode, MODELS[2], "success")
        ]
        lost = sum(a["T2"] and not b["T2"] for a, b in pairs)
        gained = sum(not a["T2"] and b["T2"] for a, b in pairs)
        paired[mode] = {
            "n": len(pairs),
            "T2_lost": lost,
            "T2_gained": gained,
            "mcnemar_p": binomtest(lost, lost + gained).pvalue if lost + gained else 1,
            "DTL_T2_to_any_X_without_T2": sum(
                a["T2"] and b["X"] and not b["T2"] for a, b in pairs
            ),
            "DTL_T2_to_strict_X_without_T2": sum(
                a["T2"] and b["strict_X"] and not b["T2"] for a, b in pairs
            ),
            "same_unrooted": sum(a["split"] == b["split"] for a, b in pairs),
        }
    summary = {
        "qc": dict(Counter(r["qc"] for r in ledger)),
        "stages": strata,
        "paired": paired,
        "statuses": dict(Counter(r["status"] for r in rows)),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    figure(strata)
    print(json.dumps(summary, indent=2))


def figure(strata):
    fig, axs = plt.subplots(1, 2, figsize=(9.3, 4.1), sharey=True)
    endpoints = [
        (MODELS[0], "T2"),
        (MODELS[1], "T2"),
        (MODELS[2], "T2"),
        (MODELS[2], "X"),
        (MODELS[2], "strict_X"),
    ]
    for ax, mode, title in zip(
        axs, ["normal", "fixed"], ["Ordinary tree search", "Marker tree supplied"]
    ):
        for y, (model, key) in enumerate(endpoints):
            r = strata["discordant/" + mode + "/" + model]
            n, k = r["success"], r[key]
            if n == 0:
                continue
            ci = binomtest(k, n).proportion_ci(method="wilson")
            p = 100 * k / n
            ax.errorbar(
                p,
                y,
                xerr=[[max(0, p - 100 * ci.low)], [max(0, 100 * ci.high - p)]],
                fmt="o",
                capsize=3,
                color=["#785f50", "#b45640", "#b45640", "#597d92", "#13745e"][y],
            )
            ax.annotate(
                f"{k}/{n}",
                (p, y),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )
        ax.set_title(title)
        ax.set(
            xlim=(-7, 107),
            xlabel="Loci (%)",
            xticks=[0, 25, 50, 75, 100],
            ylim=(4.5, -0.65),
        )
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", alpha=0.18)
    axs[0].set_yticks(
        range(5),
        [
            "GeneRax DTL · T2 ↓",
            "aioi DTL · T2 ↓",
            "aioi DTLX · T2 ↓",
            "aioi DTLX · any X",
            "aioi DTLX · marker-matched X ↑",
        ],
    )
    fig.suptitle(
        "Avian loci with discordant insertion markers",
        x=0.035,
        ha="left",
        weight="bold",
    )
    fig.subplots_adjust(left=0.28, right=0.975, top=0.8, bottom=0.23, wspace=0.12)
    fig.text(
        0.035,
        0.04,
        "Bars show nominal 95% Wilson intervals. Arrows indicate the preferred direction on this ILS-enriched panel.",
        fontsize=9,
    )
    fig.savefig(OUT / "outcomes.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    run()
