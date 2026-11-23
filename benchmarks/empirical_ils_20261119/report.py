"""Independently re-score the localized H-to-G transformation from saved trees."""

import csv
import gzip
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binomtest

OUT = Path(__file__).resolve().parents[2] / "docs/validation/empirical-ils-20261119"
S = {"g02": "H", "g04": "C", "g01": "G", "g03": "O"}


def leaves(t):
    nodes = {n["id"]: n for n in t["nodes"]}
    desc = {}

    def walk(i):
        n = nodes[i]
        desc[i] = (
            frozenset([S[n["label"]]])
            if not n["children"]
            else frozenset.union(*(walk(c) for c in n["children"]))
        )
        return desc[i]

    assert walk(t["root"]) == set("HCGO")
    return desc


def main():
    with ZipFile(OUT / "registry.zip") as z:
        cases = json.loads(z.read("quartets.json"))
        ledger = json.loads(z.read("apes.json"))
        birds = json.loads(z.read("birds.json"))
    with gzip.open(OUT / "histories.jsonl.gz", "rt") as f:
        runs = list(map(json.loads, f))
    src = {r["id"]: r for r in cases}
    assert len(runs) == len(src) == len(cases) == len(
        {r["id"] for r in runs}
    ) and src.keys() == {r["id"] for r in runs}
    rows = []
    changes = {}
    paired = {}
    concord = Counter()
    for r in runs:
        c = src[r["id"]]
        pos = c["kind"] == "positive"
        assert set(r["runs"]) == (
            {"normal_DTL", "normal_DTLX", "fixed_DTL", "fixed_DTLX"}
            if pos
            else {"normal_DTL", "normal_DTLX"}
        )
        sister = set("HG" if r["pattern"] == "HG_BCO" else "CG") if pos else set()
        top = {}
        raw = {}
        for m, v in r["runs"].items():
            base = {
                "locus": r["id"],
                "tier": r["tier"],
                "kind": r["kind"],
                "pattern": r["pattern"],
                "mode_model": m,
                "sites": c["sites"],
                "status": v["status"],
                **{
                    k: v["resource"][k]
                    for k in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
                },
                "evals": v.get("evaluations"),
            }
            assert v["status"] == "success"  # inventory for this completed study
            doc = v["document"]
            hp, gp = [
                leaves(next(t for t in doc["trees"] if t["id"] == key))
                for key in ("H", "G")
            ]
            blocks = doc["transformations"][0]["blocks"]
            strict = (
                any(
                    hp[b["source_nodes"][0]] == set("HCG")
                    and hp[b["source_nodes"][1]] == set("HC")
                    and gp[b["target_nodes"][1]] == sister
                    for b in blocks
                )
                if pos
                else None
            )
            events = [
                e
                for e in doc["reconciliations"][0]["events"]
                if e["type"] == "transfer" and e["annotations"]["observed_arity"] == 2
            ]
            assert (
                bool(events) == v["any_T2"]
                and bool(blocks) == v["any_X"]
                and strict == v.get("strict_X")
            )
            mids = {
                tuple(sorted((tuple(sorted(t)), tuple(sorted(set("HCGO") - t)))))
                for t in gp.values()
                if len(t) == 2
            }
            assert len(mids) == 1
            top[m] = mids
            rooted = (
                (sister in gp.values() and set("HCG") in gp.values()) if pos else None
            )
            assert rooted == v.get("rooted")
            item = base | {
                "T2": bool(events),
                "T2_species": ";".join(
                    ",".join(d) + ">" + ",".join(t)
                    for _, _, d, t in map(json.loads, v["events"]["T2"])
                ),
                "focal_T2": v.get("focal_T2"),
                "X": bool(blocks),
                "strict_X": strict,
                "marker_rooted": rooted,
                "marker_unrooted": v.get("unrooted"),
            }
            rows.append(item)
            raw[m] = item
        if pos:
            concord["same_normal_unrooted"] += top["normal_DTL"] == top["normal_DTLX"]
            for mode in ("normal", "fixed"):
                a, b = raw[mode + "_DTL"], raw[mode + "_DTLX"]
                changes.setdefault(mode, Counter())[
                    (a["T2"], b["T2"], b["X"], b["strict_X"])
                ] += 1
            if c["id"] + "-bg" in src:
                paired[c["id"]] = None
    with (OUT / "per-locus.tsv").open("w") as f:
        w = csv.DictWriter(
            f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n"
        )
        w.writeheader()
        w.writerows(rows)
    metrics = ["T2", "focal_T2", "X", "strict_X", "marker_rooted", "marker_unrooted"]
    tab = {}
    for group in (
        "positive",
        "PCR",
        "HG_BCO",
        "BCG_HO",
        "paired_positive",
        "background",
    ):
        for mode in ("normal", "fixed") if group != "background" else ("normal",):
            for m in ("DTL", "DTLX"):
                rr = [
                    x
                    for x in rows
                    if x["mode_model"] == mode + "_" + m
                    and x["kind"]
                    == ("background" if group == "background" else "positive")
                    and (group != "PCR" or x["tier"].startswith("Validated"))
                    and (group not in ["HG_BCO", "BCG_HO"] or x["pattern"] == group)
                    and (group != "paired_positive" or x["locus"] in paired)
                ]
                tab[group + "/" + mode + "/" + m] = {
                    "n": len(rr),
                    **{
                        m: sum(bool(x[m]) for x in rr)
                        if all(x[m] is not None for x in rr)
                        else None
                        for m in metrics
                    },
                }
    audit = {
        "strata": tab,
        "paired": [
            {
                "mode": mode,
                "DTL_T2": a,
                "DTLX_T2": b,
                "DTLX_X": x,
                "DTLX_strict_X": s,
                "n": n,
            }
            for mode, rows_ in changes.items()
            for (a, b, x, s), n in rows_.items()
        ],
        "statuses": dict(Counter(r["status"] for r in rows)),
        "positive_unrooted_agreement": dict(concord),
        "qc": dict(Counter(r["qc"] for r in ledger)),
        "bird_markers": len(birds),
        "normal_positive_DTL_T2_edges": dict(
            Counter(
                r["T2_species"]
                for r in rows
                if r["T2"]
                and r["kind"] == "positive"
                and r["mode_model"] == "normal_DTL"
            )
        ),
    }
    with gzip.open(OUT / "generax.jsonl.gz", "rt") as fp:
        external = list(map(json.loads, fp))
    assert len(external) == len(src) and {q["id"] for q in external} == set(src)
    assert all(
        set(q["runs"])
        == ({"normal", "fixed"} if q["kind"] == "positive" else {"normal"})
        for q in external
    )
    audit["external_statuses"] = dict(
        Counter(v["status"] for q in external for v in q["runs"].values())
    )
    for kind, mode in [
        ("positive", "normal"),
        ("positive", "fixed"),
        ("background", "normal"),
    ]:
        vv = [q["runs"][mode] for q in external if q["kind"] == kind]
        assert all(v["status"] == "success" for v in vv)
        tab[kind + "/" + mode + "/GeneRax DTL"] = {
            "n": len(vv),
            "T2": sum(bool(v["events"]["T2"]) for v in vv),
        }
    (OUT / "summary.json").write_text(json.dumps(audit, indent=2) + "\n")
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.25), sharex=True, sharey=True)
    for ax, mode, title in zip(
        axes, ["normal", "fixed"], ["Ordinary search", "Marker topology supplied"]
    ):
        for i, (model, metric) in enumerate(
            [
                ("GeneRax DTL", "T2"),
                ("DTL", "T2"),
                ("DTLX", "T2"),
                ("DTLX", "X"),
                ("DTLX", "strict_X"),
            ]
        ):
            v = tab["positive/" + mode + "/" + model]
            n = v["n"]
            k = v[metric]
            p = k / n
            ci = binomtest(k, n).proportion_ci(method="wilson")
            ax.errorbar(
                100 * p,
                4 - i,
                xerr=[[100 * max(0, p - ci.low)], [100 * max(0, ci.high - p)]],
                fmt="o",
                capsize=3,
                color=["#7d615a", "#b35b3e", "#b35b3e", "#468295", "#087e70"][i],
            )
            ax.text(100 * p, 4 - i + 0.19, f"{k}/{n}", ha="center", fontsize=9)
        ax.set_title(title)
        ax.set(xlim=(-7, 107), ylim=(-0.35, 4.58), xlabel="Loci (%)")
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.grid(axis="x", alpha=0.18)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(
        [4, 3, 2, 1, 0],
        [
            "GeneRax DTL: any T2  ↓",
            "aioi DTL: any T2  ↓",
            "DTLX: any T2  ↓",
            "DTLX: any X",
            "DTLX: marker-matched X  ↑",
        ],
    )
    fig.subplots_adjust(left=0.235, right=0.975, top=0.81, bottom=0.23, wspace=0.12)
    fig.suptitle(
        "Explaining discordance at ape insertion-marker loci",
        weight="bold",
        x=0.035,
        ha="left",
    )
    fig.text(
        0.035,
        0.035,
        "Arrows: preferred direction on this ILS-enriched panel. Any X alone is not a recovery metric. Bars: nominal 95% Wilson intervals.",
        fontsize=8.5,
    )
    fig.savefig(OUT / "outcomes.png", dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    main()
