"""Paired family summaries for speed, memory, and exact-output verification."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np

KEYS = ("cpu_seconds", "wall_seconds", "peak_rss_bytes")
ARMS = ("base", "A", "B", "C", "AB", "AC", "BC", "ABC")


def load(path):
    with gzip.open(path, "rt") as f:
        return list(map(json.loads, f))


def paired(rows, left, right):
    by = defaultdict(list)
    for row in rows:
        if "rep" in row and row["rep"] == 0:
            continue
        a, b = (row["runs"][k]["usage"] for k in (left, right))
        by[row["family"]].append([b[k] / a[k] for k in KEYS])
    return {k: np.median(val, axis=0) for k, val in sorted(by.items())}


def stats(data, stratified=False):
    vals = np.array(list(data.values()))
    n = len(vals)
    rng = np.random.default_rng(20261119)
    if stratified:
        groups = defaultdict(list)
        for i, name in enumerate(data):
            groups[name.split("-")[0]].append(i)
        idx = np.concatenate(
            [rng.choice(ids, (10000, len(ids))) for ids in groups.values()], axis=1
        )
    else:
        idx = rng.integers(n, size=(10000, n))
    ci = np.quantile(np.median(vals[idx], axis=1), [0.025, 0.975], axis=0)
    return dict(n=n, ratio=np.median(vals, axis=0).tolist(), CI95=ci.T.tolist())


def box(ax, data, labels, title, metric):
    series = [100 * (1 - np.asarray(v)) for v in data]
    ss = boxplot_stats(series, whis=1.5)
    assert len(ss) == len(labels)
    limits = [0] + [s[k] for s in ss for k in ("whislo", "whishi")]
    pad = max(max(limits) - min(limits), 0.5) * 0.10
    ax.set_ylim(min(limits) - pad, max(limits) + pad)
    artist = ax.bxp(
        ss,
        showfliers=False,
        widths=0.57,
        patch_artist=True,
        manage_ticks=False,
        medianprops=dict(color="#192d37", linewidth=1.7),
    )
    for b, col in zip(
        artist["boxes"],
        ["#81b2b0", "#80a6c1", "#c0b7ae", "#4c9693", "#68a5ac", "#668ca4", "#e18e57"],
    ):
        b.set_facecolor(col)
    ax.axhline(0, color="#5d6a6a", ls=":", lw=1)
    ax.set_title(title, fontsize=11, loc="left", fontweight="bold")
    ax.set_ylabel(metric + " time saved (%) ↑")
    ax.set_xticks(range(1, len(labels) + 1), labels, fontsize=9)
    ax.set_xlim(0.48, len(labels) + 0.52)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.15)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--phase", choices=["development", "final"], default="final")
    args = p.parse_args()
    w = args.work
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    fact = load(w / "factorial.jsonl.gz")
    controls = load(w / "controls.jsonl.gz")
    assert len(fact) == 120 and len(controls) == 240
    result = {"keys": KEYS, "factorial": {}, "controls": {}, "status": {}}
    for name, rows in (("factorial", fact), ("controls", controls)):
        status = Counter(x["status"] for r in rows for x in r["runs"].values())
        assert all(r["match"] for r in rows)
        result["status"][name] = status
    for a in ARMS:
        for b in ARMS:
            result["factorial"][a + "/" + b] = stats(paired(fact, b, a))
    for m in ("aioi_DL", "aioi_DTL"):
        rows = [r for r in controls if r["method"] == m]
        result["controls"][m] = {
            a + "/" + b: stats(paired(rows, b, a))
            for a, b in (
                ("B", "base"),
                ("C", "base"),
                ("BC", "base"),
                ("BC", "B"),
                ("BC", "C"),
            )
        }
    (out / "development.json").write_text(json.dumps(result, indent=2) + "\n")
    if args.phase == "development":
        return
    hold = load(w / "independent.jsonl.gz")
    parity = load(w / "parity.jsonl.gz")
    assert (
        len(hold) == 480
        and len(parity) == 336
        and all(r["match"] for r in hold + parity)
    )
    for label, rs in (("independent", hold), ("standing_history", parity)):
        result["status"][label] = dict(
            Counter(x["status"] for r in rs for x in r["runs"].values())
        )
    ind = {}
    methods = ("aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
    for m in methods:
        rows = [r for r in hold if r["method"] == m]
        ind[m] = paired(rows, "base", "retained")
        result.setdefault("independent", {})[m] = stats(ind[m], True)
        result["independent"][m]["median_resources"] = {
            arm: {
                k: float(np.median([r["runs"][arm]["usage"][k] for r in rows]))
                for k in KEYS
            }
            for arm in ("base", "retained")
        }
        result["independent"][m]["total_seconds"] = {
            arm: {k: sum(r["runs"][arm]["usage"][k] for r in rows) for k in KEYS[:2]}
            for arm in ("base", "retained")
        }
        truth = [r["truth_metrics"] for r in rows]
        result["independent"][m]["identical_accuracy"] = {
            "correct_roots": sum(v["root_correct"] for v in truth),
            "mean_unrooted_RF": float(np.mean([v["RF_unrooted"] for v in truth])),
            **{
                k: np.sum([v[k] for v in truth], axis=0).tolist()
                for k in ("T2_strict", "D_strict", "X_strict")
            },
        }
    fig, axes = plt.subplots(2, 2, figsize=(10.8, 6.9), layout="constrained")
    for i, metric in enumerate(("CPU", "Wall")):
        box(
            axes[i, 0],
            [[x[i] for x in paired(fact, "base", a).values()] for a in ARMS[1:]],
            list(ARMS[1:]),
            "DTLX · 20 families · five timed rounds" if i == 0 else "",
            metric,
        )
        box(
            axes[i, 1],
            [[x[i] for x in ind[m].values()] for m in methods],
            [m[5:] for m in methods],
            "Selected build · 120 separate families" if i == 0 else "",
            metric,
        )
    fig.suptitle(
        "End-to-end inference  |  A  sequence seed     B  extinction     C  zero-transfer join",
        fontsize=12,
        fontweight="bold",
    )
    fig.savefig(out / "timing.png", dpi=165)
    plt.close(fig)
    (out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
