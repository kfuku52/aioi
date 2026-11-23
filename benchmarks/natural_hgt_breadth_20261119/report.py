"""Audit paired ordinary searches and plot per-family T2 outcomes."""

import argparse
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
NAMES = {
    "fish-typeII-AFP": "Fish · type II AFP",
    "aphid-carotene-desaturase": "Aphid · carotene desaturase",
    "fern-neochrome": "Fern · neochrome",
    "budding-yeast-URA1": "Yeast · URA1",
    "ws-OG0001133": "W/S yeast · OG0001133",
    "ws-OG0004021": "W/S yeast · OG0004021",
}
STYLE = {
    "correct_direction": ("Matched", "#087f70", "white"),
    "reverse_direction": ("Reverse", "#a34424", "white"),
    "other_transfer": ("Other T", "#e7bc77", "#352310"),
    "no_transfer": ("No T", "#ebedef", "#373f47"),
    "structural": ("No T¹", "#f5f5f5", "#646970"),
    "unscored": ("Unscored", "#c4acdb", "#382148"),
}


def summarize(out):
    with ZipFile(out / "inputs.zip") as z:
        cases = json.loads(z.read("manifest.json"))
    with gzip.open(out / "results.jsonl.gz", "rt") as f:
        raw = [json.loads(line) for line in f]
    obs = {r["case"]["family"]: r for r in raw}
    assert len(obs) == len(raw) and set(obs) <= set(NAMES) == {
        c["family"] for c in cases
    }
    summary = {tier: {m: {} for m in METHODS} for tier in ("case", "silver")}
    rows = []
    colors = {}
    for case in cases:
        fam, tier = case["family"], case["label_tier"]
        result = obs.get(fam, {})
        lookup = result.get("runs", {})
        src = result.get("case", {})
        if result:
            assert {k: src[k] for k in case} == case
        for m in METHODS:
            row = lookup.get(m, {"status": "missing"})
            status = row["status"]
            s = row.get("score", "unscored")
            assert (status == "success") == (s != "unscored") and s in STYLE
            if status == "success":
                assert row.get("history_sha256") and row.get("tree")
                events = [json.loads(e) for e in row["events"]]
                d, r, genes = (
                    set(case[key])
                    for key in ("donor_species", "recipient_species", "recipient_genes")
                )
                assert all(don and rec for _, _, don, rec in events)
                good = any(
                    set(don) <= d
                    and set(rec) == r
                    and {src["gene_species"][g] for g in set(children) & genes} == r
                    for _, children, don, rec in events
                )
                reverse = any(
                    set(don) <= r and set(rec) <= d for _, _, don, rec in events
                )
                assert s == (
                    "correct_direction"
                    if good
                    else "reverse_direction"
                    if reverse
                    else "other_transfer"
                    if events
                    else "no_transfer"
                )
                if "T" not in m.split("_")[1]:
                    assert not events
            stats = row.get("resources", {})
            rows.append(
                {
                    "family": fam,
                    "tier": tier,
                    "method": m,
                    "status": status,
                    "outcome": s,
                    "T2_count": len(row["events"]) if "events" in row else None,
                    "wall_s": stats.get("wall"),
                    "cpu_s": stats.get("cpu"),
                    "peak_child_RSS_bytes": stats.get("child_peak"),
                }
            )
            colors[fam, m] = (
                "structural" if s == "no_transfer" and "T" not in m.split("_")[1] else s
            )
    for tier, table in summary.items():
        for m in table:
            group = [r for r in rows if r["tier"] == tier and r["method"] == m]
            table[m] = {
                "correct": sum(r["outcome"] == "correct_direction" for r in group),
                "scheduled": len(group),
                "status": dict(Counter(r["status"] for r in group)),
                "outcomes": dict(Counter(r["outcome"] for r in group)),
            }
    with (out / "outcomes.tsv").open("w") as fp:
        w = csv.DictWriter(
            fp, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n"
        )
        w.writeheader()
        w.writerows(rows)
    (out / "recovery.json").write_text(json.dumps(summary, indent=2) + "\n")
    fig, ax = plt.subplots(figsize=(9.1, 4.45))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    fig.subplots_adjust(left=0.265, right=0.99, top=0.72, bottom=0.15)
    for i, f in enumerate(NAMES):
        for j, m in enumerate(METHODS):
            text, col, fg = STYLE[colors[f, m]]
            ax.add_patch(
                Rectangle(
                    (j + 0.025, i + 0.045), 0.95, 0.91, facecolor=col, edgecolor="none"
                )
            )
            ax.text(
                j + 0.5, i + 0.5, text, ha="center", va="center", color=fg, fontsize=9
            )
    ax.axhline(4, color="#293949", lw=1.25)
    ax.set_xlim(0, 6)
    ax.set_ylim(6, 0)
    ax.set_xticks(
        [i + 0.5 for i in range(6)], [m.replace("_", "\n") for m in METHODS], fontsize=9
    )
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(6)], list(NAMES.values()), fontsize=10)
    ax.tick_params(length=0, pad=5)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.text(
        0.028,
        0.91,
        "Natural transfers: did the search recover the published direction?",
        fontsize=15.5,
        weight="bold",
        color="#192c38",
    )
    fig.text(
        0.028,
        0.838,
        "Four case studies above the line; two survey families below.  Matched = better.",
        fontsize=10.3,
        color="#394b59",
    )
    fig.text(
        0.028,
        0.045,
        "¹ Model has no transfer event.   Other T = transfer called, but the labelled event did not match.",
        fontsize=9,
        color="#394b59",
    )
    fig.savefig(out / "recovery.png", dpi=180, facecolor="white")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    print(json.dumps(summarize(p.parse_args().output), indent=2))
