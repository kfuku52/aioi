"""Generate matched summaries and scientific figures from the retained inventories."""

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from analysis import calls, eligible, obs, paired, ratio, read
from matplotlib.cbook import boxplot_stats
from run import plant_score

COLORS = ["#526479", "#248276", "#b45630", "#8262a2"]


def distribution(x):
    return {
        "n": len(x),
        "median": float(np.median(x)),
        "mean": float(np.mean(x)),
        "q25": float(np.quantile(x, 0.25)),
        "q75": float(np.quantile(x, 0.75)),
    }


def inventory(rows):
    result = {}
    for arm in sorted({a for r in rows for a in r["runs"]}):
        status = Counter(
            r["runs"].get(arm, {"status": "missing"})["status"] for r in rows
        )
        result[arm] = {"status": dict(status)}
        valid = [r["runs"][arm]["resources"] for r in eligible(rows, arm)]
        for k in ("wall", "cpu", "child_peak", "worker_peak", "evals"):
            if valid:
                result[arm][k] = distribution([v[k] for v in valid])
    return result


def transfer(rows, lock):
    result = {}
    for arm in ("GeneRax", "ordinary", "plugin", "mixture"):
        accepted = eligible(rows, "ordinary", "rates", "GeneRax")
        obsrows = [obs(r, arm, lock) for r in accepted]
        tp, fp, fn = np.sum([x["T2"] for x in obsrows], axis=0).tolist()
        neg = [x for x, r in zip(obsrows, accepted) if r["case"]["cohort"] == "DL"]
        nf = sum(
            x["positive"] if "positive" in x else bool(x["events"]["T2"]) for x in neg
        )
        result[arm] = {
            "n": len(accepted),
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "F1": ratio((tp, fp, fn)),
            "recall": tp / (tp + fn),
            "precision": tp / (tp + fp) if tp + fp else None,
            "negative_n": len(neg),
            "false_families": nf,
            "FPR": nf / len(neg),
        }
    return result


def plant(rows, lock):
    out = {}
    for arm in ("ordinary", "plugin", "mixture"):
        freq = Counter()
        positives = {}
        for r in eligible(rows, "ordinary", "rates"):
            case = r["case"]
            sig = (
                r["runs"]["ordinary"]["events"]["T2"]
                if arm == "ordinary"
                else calls(r, arm, lock[arm]["threshold"])
            )
            events = [
                {"genes": b, "donor": d, "recipient": t}
                for _, b, d, t in map(json.loads, sig)
            ]
            outcome = plant_score(
                case, {"method": "aioi_DTL", "status": "success", "transfers": events}
            )
            freq[(case["cohort"], case["positive"], outcome)] += 1
            if case["positive"]:
                positives[case["family"]] = outcome
        out[arm] = {"positive_families": positives, "by_cohort": {}}
        for c in ("grass", "dodder"):
            out[arm]["by_cohort"][c] = {
                "correct": freq[c, True, "correct_direction"],
                "positive": sum(n for (s, p, _), n in freq.items() if s == c and p),
                "false": freq[c, False, "false_positive"],
                "negative": sum(n for (s, p, _), n in freq.items() if s == c and not p),
            }
    return out


def curves(rows, lock):
    rows = eligible(rows, "rates", "ordinary", "GeneRax")
    result = {}
    for a in ("plugin", "mixture"):
        # Step once per distinct support, including ties, from no calls to all calls.
        ranked = []
        for i, r in enumerate(rows):
            truth = Counter(r["case"]["truth"]["T2"])
            for e, p in r["runs"]["rates"][a]:
                if p > 0:
                    ranked.append((p, i, bool(truth[e]), r["case"]["cohort"] == "DL"))
        ranked.sort(reverse=True)
        tp = 0
        falsefamilies = set()
        points = [[0, 0]]
        hits = sum(len(r["case"]["truth"]["T2"]) for r in rows)
        neg = sum(r["case"]["cohort"] == "DL" for r in rows)
        for j, (p, i, hit, negative) in enumerate(ranked):
            tp += hit
            if negative:
                falsefamilies.add(i)
            if j + 1 == len(ranked) or ranked[j + 1][0] < p:
                points.append([len(falsefamilies) / neg, tp / hits])
        result[a] = points
    return result


def boxes(ax, series, labels, colors, ylabel):
    stats = boxplot_stats(series, whis=1.5)
    parts = ax.bxp(
        stats,
        showfliers=False,
        patch_artist=True,
        widths=0.58,
        medianprops={"color": "#142730", "linewidth": 1.6},
    )
    for p, c in zip(parts["boxes"], colors):
        p.set_facecolor(c)
        p.set_alpha(0.75)
    ax.set_xticks(range(1, len(labels) + 1), labels)
    ax.set_ylabel(ylabel)
    upper = max(s["whishi"] for s in stats)
    ax.set_ylim(-0.015 * upper, upper * 1.08 if upper > 0 else 0.01)


def plots(out, summary, coding, holdout, curve_points):
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 145,
        }
    )
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 3.75), layout="constrained")
    keys = ("GeneRax", "ordinary", "plugin", "mixture")
    lbl = ["GeneRax\nDTL", "aioi\nDTL", "ML-rate\nsupport", "Rate\nmixture"]
    s = summary["transfer"]
    pos = np.arange(4)
    axes[0].bar(pos, [s[k]["F1"] for k in keys], color=COLORS)
    axes[0].set_xticks(pos, lbl)
    axes[0].set_ylabel("Directed transfer F1  ↑ better")
    axes[0].set_title("Independent simulation · 240 families")
    for j, k in enumerate(keys):
        axes[0].text(
            j, s[k]["F1"] + 0.006, f"{s[k]['F1']:.3f}", ha="center", fontsize=9
        )
    axes[0].set_ylim(0, 0.32)
    for k, c, name in zip(keys[2:], COLORS[2:], ["ML-rate support", "Rate mixture"]):
        xy = np.array(curve_points[k])
        axes[1].step(xy[:, 0], xy[:, 1], where="post", label=name, color=c)
        axes[1].plot(s[k]["FPR"], s[k]["recall"], marker="D", color=c)
    axes[1].set(
        xlabel="Transfer-free family FPR  ← better",
        ylabel="Directed transfer recall  ↑ better",
        title="Independent threshold curves",
    )
    axes[1].legend(fontsize=8, loc="lower right")
    axes[1].set_xlim(-0.02, 1.02)
    axes[1].set_ylim(bottom=0)
    for j, k in enumerate(keys[1:]):
        v = summary["plant"][k]["by_cohort"]
        hits = sum(z["correct"] for z in v.values())
        fp = sum(z["false"] for z in v.values())
        x = np.array([0, 1]) + (j - 1) * 0.24
        axes[2].bar(x, [hits / 5, fp / 134], width=0.22, color=COLORS[j + 1])
        for u, val, lab in zip(x, [hits / 5, fp / 134], [f"{hits}/5", f"{fp}/134"]):
            axes[2].text(u, val + 0.024, lab, ha="center", fontsize=8, rotation=15)
    axes[2].set(
        xticks=[0, 1],
        xticklabels=["Direction recall ↑", "Vertical-control FPR ↓"],
        ylabel="Fraction of families",
        ylim=(0, 1.02),
        title="Natural plant transfers · 5 + 134",
    )
    from matplotlib.patches import Patch

    axes[2].legend(
        handles=[
            Patch(color=c, label=n)
            for c, n in zip(COLORS[1:], ["aioi DTL", "ML-rate", "Mixture"])
        ],
        fontsize=8,
    )
    fig.savefig(out / "transfer.png")
    plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 3.7), layout="constrained")
    labels = ["Pooled\n+R3", "Position\nrates"] * 2
    keys = ("pooled", "partition")
    valid = eligible(coding, *keys)
    for j, (field, title, ylabel) in enumerate(
        [
            ("rf", "Coding-tree accuracy", "Normalized RF  ↓ better"),
            ("wall", "Coding search time", "Wall time (seconds)  ↓ better"),
        ]
    ):
        series = [
            [
                r["runs"][k]["rf"]
                if field == "rf"
                else r["runs"][k]["resources"]["wall"]
                for r in valid
                if r["case"]["regime"] == g
            ]
            for g in ("equal", "hetero")
            for k in keys
        ]
        boxes(axes[j], series, labels, COLORS[1:3] * 2, ylabel)
        axes[j].axvline(2.5, color=".8", linewidth=0.8)
        axes[j].set_xlabel("Equal rates                      Unequal rates")
        axes[j].set_title(title)
        if field == "rf" and all(s["whishi"] == 0 for s in boxplot_stats(series)):
            axes[j].set_ylim(-0.001, 0.02)
            axes[j].text(
                0.5,
                0.85,
                "All four medians and whiskers are zero",
                ha="center",
                transform=axes[j].transAxes,
            )
            for idx, values in enumerate(series, 1):
                axes[j].text(
                    idx, 0.010, f"mean\n{np.mean(values):.4f}", ha="center", fontsize=9
                )
            axes[j].set_yticks([0])
    v = eligible(holdout, "ordinary", "rates", "GeneRax")
    boxes(
        axes[2],
        [
            [r["runs"][k]["resources"]["wall"] for r in v]
            for k in ("GeneRax", "ordinary", "rates")
        ],
        ["GeneRax\nDTL", "aioi\nDTL", "aioi DTL +\nrate audit"],
        [COLORS[0], COLORS[1], COLORS[3]],
        "Wall time (seconds)  ↓ better",
    )
    axes[2].set_title("Transfer workflows · 240 families")
    fig.savefig(out / "coding-and-time.png")
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    info = json.loads((out / "development-decision.json").read_text())
    lock = info["rates"]
    expected = {
        "dev": 48,
        "coding-dev": 48,
        "yeast": 46,
        "plant": 139,
        "confirmation": 240,
        "coding-confirmation": 240,
    }
    datasets = {name: read(out / f"{name}.jsonl.gz") for name in expected}
    assert {k: len(v) for k, v in datasets.items()} == expected
    hold = datasets["confirmation"]
    coding = datasets["coding-confirmation"]
    dev = datasets["dev"]
    summary = {
        "inventory": {k: inventory(v) for k, v in datasets.items()},
        "transfer": transfer(hold, lock),
        "plant": plant(datasets["plant"], lock),
        "transfer_contrasts": {},
        "coding": {},
    }
    for a, b in [
        ("mixture", "plugin"),
        ("mixture", "ordinary"),
        ("ordinary", "GeneRax"),
    ]:
        summary["transfer_contrasts"][f"{a}-{b}"] = paired(hold, a, b, "T2", lock)
    for g in ("equal", "hetero"):
        subset = [r for r in coding if r["case"]["regime"] == g]
        summary["coding"][g] = {
            k: paired(subset, k, "pooled", "rf")
            for k in ("partition", "aioi_R3", "aioi_G4", "GeneRax_G4")
        }
    summary["pilot"] = {
        k: sum(r["runs"]["race"][k] for r in eligible(dev, "race"))
        for k in ("distinct", "second_selected")
    }
    summary["pool"] = {
        "changed": sum(
            r["runs"]["pool"]["winner"]["max"]
            != r["runs"]["pool"]["winner"]["expected"]
            for r in eligible(dev, "pool")
        ),
        "oracle_better": sum(
            r["runs"]["pool"]["oracle_rf"] < r["runs"]["ordinary"]["rf"]
            for r in eligible(dev, "ordinary", "pool")
        ),
    }
    curves_cache = curves(hold, lock)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    plots(out, summary, coding, hold, curves_cache)
