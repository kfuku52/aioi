"""Summarize the paired independent panel and predeclared development gates."""

from collections import Counter, defaultdict
import argparse
import gzip
import json
from pathlib import Path
from statistics import median, mean

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats

METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
T_METHODS = (METHODS[1], METHODS[4], METHODS[5])
COLORS = ("#9bb3cc", "#466986", "#96c3b6", "#62a998", "#237e79", "#d07a3f")
REGIMES = ("DL", "DTL", "DTLX", "ILS")


def read(path):
    return [json.loads(s) for s in gzip.open(path, "rt")]


def interval(x):
    return np.quantile(x, [0.025, 0.975]).tolist()


def ratio(n, d):
    return np.divide(n, d, out=np.full(np.shape(n), np.nan), where=d != 0)


def totals(a, div):
    t, fp, fn, dp, dfn, x, xfn, err, root, neg_false, negative = a.T
    return dict(
        F1=ratio(2 * t, 2 * t + fp + fn),
        RF=err / div,
        root=root / div,
        D=ratio(dp, dp + dfn),
        X=ratio(x, x + xfn),
        FPR=ratio(neg_false, negative),
    )


def asfloat(x):
    return None if not np.isfinite(x) else float(x)


def box(ax, data, labels, colors, ylabel, title):
    stats = boxplot_stats(list(data), whis=1.5)
    assert len(stats) == len(labels) == len(colors)
    assert np.allclose([s["med"] for s in stats], [np.median(v) for v in data])
    limits = [v[k] for v in stats for k in ("whislo", "whishi")]
    span = max(max(limits) - min(limits), 0.02)
    ax.set_ylim(max(0, min(limits) - 0.09 * span), max(limits) + 0.09 * span)
    bp = ax.bxp(
        stats,
        showfliers=False,
        patch_artist=True,
        widths=0.55,
        manage_ticks=False,
        medianprops={"color": "#202b33", "linewidth": 1.7},
        boxprops={"linewidth": 0.8},
    )
    for p, color in zip(bp["boxes"], colors):
        p.set_facecolor(color)
    ax.set_xlim(0.45, len(labels) + 0.55)
    ax.set_xticks(
        range(1, len(labels) + 1), labels, rotation=24, ha="right", fontsize=8
    )
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    ax.set_ylabel(ylabel, fontsize=9)
    ax.grid(axis="y", alpha=0.18)
    for edge in ("right", "top"):
        ax.spines[edge].set_visible(False)


def independent(w, out):
    rows = read(w / "cohort/rows.jsonl.gz")
    assert len({r["case"]["seed"] for r in rows}) == len(rows) == 480
    rng = np.random.default_rng(27401)
    summary = {}
    samples = {}
    for reg in REGIMES:
        families = sorted(
            (r for r in rows if r["case"]["cohort"] == reg),
            key=lambda r: r["case"]["family"],
        )
        n = len(families)
        assert n == 120
        idx = rng.integers(n, size=(6000, n))
        s = {}
        samples[reg] = {}
        for m in METHODS:
            rr = [r["runs"][m] for r in families]
            status = Counter(r["status"] for r in rr)
            assert status == {"success": n}
            values = []
            for r in rr:
                t, fp, fn = r["T2_strict"]
                dp, _, dfn = r["D_strict"]
                x, _, xfn = r["X_strict"]
                values.append(
                    [
                        t,
                        fp,
                        fn,
                        dp,
                        dfn,
                        x,
                        xfn,
                        r["RF_unrooted"],
                        r["root_correct"],
                        bool(r["negative_FP"]),
                        r["negative_FP"] is not None,
                    ]
                )
            mat = np.array(values)
            a = mat.sum(axis=0)
            est = totals(a, n)
            boot = totals(mat[idx].sum(axis=1), n)
            samples[reg][m] = boot
            s[m] = dict(
                n=n,
                status=status,
                metrics={k: asfloat(v) for k, v in est.items()},
                ci={
                    k: interval(v) if np.isfinite(v).all() else None
                    for k, v in boot.items()
                },
                T_counts=a[:3].astype(int).tolist(),
                D_counts=a[3:5].astype(int).tolist(),
                X_counts=a[5:7].astype(int).tolist(),
                negatives=a[-2:].astype(int).tolist(),
                resources={
                    k: median(r[k] for r in rr)
                    for k in ("cpu_seconds", "wall_seconds", "peak_rss_bytes")
                },
            )
        s["paired_differences"] = {}
        for m, m2 in (
            ("aioi_DTLX", "aioi_DTL"),
            ("aioi_DTLX", "GeneRax_DTL"),
            ("aioi_DTL", "GeneRax_DTL"),
        ):
            s["paired_differences"][m + " minus " + m2] = {
                k: interval(v - samples[reg][m2][k])
                for k, v in samples[reg][m].items()
                if np.isfinite(v).all()
            }
        if reg in ("DTL", "DTLX"):
            s["F1_intervals_four_contrasts"] = {
                other: np.quantile(
                    samples[reg]["aioi_DTLX"]["F1"] - samples[reg][other]["F1"],
                    [0.00625, 0.99375],
                ).tolist()
                for other in ("aioi_DTL", "GeneRax_DTL")
            }
        summary[reg] = s
    fig, axes = plt.subplots(2, 3, figsize=(11.8, 6.5), layout="constrained")
    for ax, (reg, metric, ms, title, axis) in zip(
        axes.flat,
        [
            ("DTL", "F1", T_METHODS, "DTL families", "Directed T2 F1 ↑"),
            ("DTLX", "F1", T_METHODS, "DTLX families", "Directed T2 F1 ↑"),
            ("DTLX", "X", ("aioi_DLX", "aioi_DTLX"), "DTLX families", "X recall ↑"),
            (
                "DL",
                "FPR",
                T_METHODS,
                "DL negative controls",
                "False-positive families ↓",
            ),
            (
                "ILS",
                "FPR",
                T_METHODS,
                "ILS negative controls",
                "False-positive families ↓",
            ),
            ("ILS", "RF", METHODS, "ILS families", "Mean unrooted nRF ↓"),
        ],
    ):
        box(
            ax,
            [samples[reg][m][metric] for m in ms],
            [m.replace("_", " ") for m in ms],
            [COLORS[METHODS.index(m)] for m in ms],
            axis,
            title,
        )
    for first, second in ((axes[0, 0], axes[0, 1]), (axes[1, 0], axes[1, 1])):
        lo = min(first.get_ylim()[0], second.get_ylim()[0])
        hi = max(first.get_ylim()[1], second.get_ylim()[1])
        for ax in (first, second):
            ax.set_ylim(lo, hi)
    fig.suptitle(
        "Ordinary gene-tree search  ·  120 families per regime\nPaired family bootstrap estimates (6,000 resamples)",
        fontsize=14,
        fontweight="bold",
    )
    fig.savefig(out / "independent.png", dpi=165)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.1), layout="constrained")
    for ax, metric, y, title in zip(
        axes,
        ("wall_seconds", "peak_rss_bytes"),
        ("Wall time (s) ↓", "Peak RSS (MiB) ↓"),
        ("Elapsed time", "Memory"),
    ):
        ms = METHODS
        box(
            ax,
            [
                [
                    r["runs"][m][metric] / (2**20 if metric == "peak_rss_bytes" else 1)
                    for r in rows
                ]
                for m in ms
            ],
            [m.replace("_", " ") for m in ms],
            COLORS,
            y,
            title,
        )
    fig.suptitle(
        "End-to-end inference with histories  ·  480 families per method",
        fontsize=13,
        fontweight="bold",
    )
    fig.savefig(out / "resources.png", dpi=155)
    plt.close(fig)
    return summary


def development(w):
    roots = read(w / "roots/rows.jsonl.gz")
    rsummary = {}
    for data in ("dna", "aa"):
        ss = [r for r in roots if r["datatype"] == data]
        selectors = dict(
            fixed_max=lambda c: c["sequence"] + max(c["shared_roots"]),
            fixed_sum=lambda c: c["sequence"] + np.logaddexp.reduce(c["shared_roots"]),
            fitted_max=lambda c: c["sequence"] + c["fits"]["max"][0],
            fitted_sum=lambda c: c["sequence"] + c["fits"]["sum"][0],
            GeneRax=lambda c: c["GeneRax"][0],
        )
        picks = {
            m: [max(r["candidates"], key=f) for r in ss] for m, f in selectors.items()
        }
        rsummary[data] = dict(
            n=len(ss),
            mean_RF={m: mean(c["RF"] for c in cs) for m, cs in picks.items()},
            changed=sum(
                x != y for x, y in zip(picks["fitted_max"], picks["fitted_sum"])
            ),
            eligible_multiple=sum(len(r["candidates"]) > 1 for r in ss),
        )
    rows = read(w / "transfer/rows.jsonl.gz")
    t = {}
    for label in ("baseline", "interior", "gated"):
        cnt = Counter()
        for r in rows:
            improved = r["interior"]["ll"] > r["baseline"]["ll"] + 1e-6
            method = (
                ("interior" if improved else "baseline") if label == "gated" else label
            )
            truth = Counter(r["truth"])
            pred = Counter(r[method]["calls"])
            cnt.update(
                tp=sum((truth & pred).values()),
                fp=sum((pred - truth).values()),
                fn=sum((truth - pred).values()),
                negative=not truth,
                false_family=bool(pred) and not truth,
                improved=improved,
                generator_negative=(r["generator_T"] == 0),
                generator_false=bool(pred) and r["generator_T"] == 0,
            )
            for e in r[method]["events"]:
                if not e["called"]:
                    cnt["zero" if e["mass"]["correct"] == 0 else "outscored"] += 1
        t[label] = dict(cnt, F1=2 * cnt["tp"] / (2 * cnt["tp"] + cnt["fp"] + cnt["fn"]))
    return dict(
        roots=rsummary,
        quartet=json.loads((w / "roots/quartet.json").read_text()),
        transfer=t,
        cells=sum(len(r["cells"]) for r in rows),
        fixed_cases=len(rows),
    )


def speed(w, out):
    rng = np.random.default_rng(812)
    probe = read(w / "probe.jsonl.gz")
    dtlx = [r["result"] for r in probe if r["method"] == "aioi_DTLX"]
    assert len(dtlx) == 112 and all(
        len(r["seed"]) == 2 and r["seed"][0] == r["seed"][1] for r in dtlx
    )
    breakdown = {}
    for m in ("aioi_DL", "aioi_DTL"):
        for label, test in (("small", lambda x: x <= 9), ("large", lambda x: x >= 16)):
            rr = [r["result"] for r in probe if r["method"] == m and test(r["leaves"])]
            a = np.array(
                [np.array(r["stall"][:4]) / r["measurement"]["cpu_seconds"] for r in rr]
            )
            breakdown[m + "_" + label] = dict(
                n=len(a),
                fractions=np.median(a, axis=0).tolist(),
                max_seq=float(max(a[:, 0])),
            )
    times = {}
    for fname in ("timing", "timing-overlapping-load"):
        path = w / (fname + ".jsonl.gz")
        if fname == "timing-overlapping-load" and not path.exists():
            continue
        rows = read(path)
        assert len(rows) == 120
        d = defaultdict(list)
        for r in rows:
            a, b = (r["runs"][m] for m in ("release", "seed"))
            assert a["measurement"]["exit_code"] == b["measurement"]["exit_code"] == 0
            assert all(a[k] == b[k] for k in ("tree", "trace", "science", "logical"))
            if r["rep"]:
                d[r["family"]].append(
                    [
                        b["measurement"][k] / a["measurement"][k]
                        for k in ("cpu_seconds", "wall_seconds", "peak_rss_bytes")
                    ]
                )
        ratios = np.array([np.median(v, axis=0) for v in d.values()])
        bounds = np.quantile(
            np.median(ratios[rng.integers(20, size=(10000, 20))], axis=1),
            [0.025, 0.975],
            axis=0,
        )
        if fname == "timing":
            fig, ax = plt.subplots(figsize=(6.5, 4.1), layout="constrained")
            box(
                ax,
                ratios.T,
                ["CPU time", "Wall time", "Peak RSS"],
                ["#466986", "#237e79", "#d07a3f"],
                "Ratio to release ↓",
                "Sequence-seed reuse · 20 families",
            )
            ax.axhline(
                1.0, color="#58616a", linestyle=":", linewidth=1, label="Release"
            )
            ax.plot(
                [0.65, 1.35],
                [0.95, 0.95],
                color="#9d4529",
                linestyle="--",
                linewidth=1.5,
                label="CPU adoption threshold",
            )
            ax.legend(loc="lower right", frameon=False, fontsize=8)
            fig.savefig(out / "seed-reuse.png", dpi=155)
            plt.close(fig)
        times[fname] = dict(
            n=20,
            median=np.median(ratios, axis=0).tolist(),
            ci=bounds.T.tolist(),
            matching=len(rows),
        )
    return dict(seed_matches=len(dtlx), profile=breakdown, timing=times)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    s = dict(
        independent=independent(args.work, args.out),
        development=development(args.work),
        speed=speed(args.work, args.out),
    )
    (args.out / "summary.json").write_text(
        json.dumps(s, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
