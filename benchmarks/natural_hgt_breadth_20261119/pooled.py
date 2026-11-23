"""Pool the November ordinary-search records; one vote per labelled family."""

import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binomtest

V = Path(__file__).resolve().parents[2] / "docs/validation"
OLD = V / "distant-hgt-20261119"
NEW = V / "natural-hgt-breadth-20261119"
METHODS = ("GeneRax_DL", "GeneRax_DTL", "aioi_DL", "aioi_DLX", "aioi_DTL", "aioi_DTLX")
ACTIVE = ("GeneRax_DTL", "aioi_DTL", "aioi_DTLX")
SUPPORT = ("plugin", "mixture")


def read_rows():
    rows = {}
    files = {}
    for dataset, archive, logs in (
        (OLD, "evaluation-set.zip", ("original", "new")),
        (NEW, "inputs.zip", ("results",)),
    ):
        tsv = {}
        with (dataset / "outcomes.tsv").open() as fp:
            for r in csv.DictReader(fp, delimiter="\t"):
                k = (r["family"], r["method"])
                assert k not in tsv
                tsv[k] = (r["status"], r["outcome"])
        with ZipFile(dataset / archive) as z:
            manifest = json.loads(z.read("manifest.json"))
            cases = {c["family"]: c for c in manifest}
            assert len(cases) == len(manifest) and not rows.keys() & cases.keys()
            for n, c in cases.items():
                assert len(c["inputs"]) == 5 and all(
                    hashlib.sha256(z.read(f"{n}/{p}")).hexdigest() == h
                    for p, h in c["inputs"].items()
                )
        for tag in logs:
            path = dataset / (tag + ".jsonl.gz")
            files[str(path.relative_to(V))] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            with gzip.open(path, "rt") as fp:
                records = [json.loads(line) for line in fp]
            for r in records:
                case = r["case"]
                n = case["family"]
                c = cases.pop(n)
                assert all(c[k] == case[k] for k in c)
                category = c["cohort"] if c["positive"] else "control"
                result = {}
                for m in (*METHODS, *SUPPORT):
                    arm = r["runs"]["support" if m in SUPPORT else m]
                    status = arm["status"]
                    assert status == "success", (
                        n,
                        m,
                        status,
                    )  # Frozen all-success reports; no silent filtering.
                    score = (arm[m] if m in SUPPORT else arm)["score"]
                    result[m] = score
                    if m in METHODS or dataset == OLD:
                        assert (status, score) == tsv.pop((n, m))
                    assert (
                        c["positive"]
                        and score
                        in {
                            "correct_direction",
                            "reverse_direction",
                            "other_transfer",
                            "no_transfer",
                        }
                    ) or (
                        not c["positive"] and score in {"false_positive", "no_transfer"}
                    )
                rows[n] = (category, result)
        assert not cases and not tsv
    return rows, files


def main():
    rows, files = read_rows()
    assert len(rows) == 195
    groups = {
        "primary": [
            n for n, (c, _) in rows.items() if c not in ("control", "breadth-silver")
        ],
        "with_survey": [n for n, (c, _) in rows.items() if c != "control"],
        "control": [n for n, (c, _) in rows.items() if c == "control"],
    }
    groups.update(
        {
            g: [n for n, (c, _) in rows.items() if c == g]
            for g in sorted({c for c, _ in rows.values() if c != "control"})
        }
    )
    assert [len(groups[k]) for k in ("primary", "with_survey", "control")] == [
        27,
        29,
        166,
    ]
    tab = {}
    pairs = {}
    for g, ns in groups.items():
        hit = "false_positive" if g == "control" else "correct_direction"
        tab[g] = {}
        pairs[g] = {}
        for m in (*METHODS, *SUPPORT):
            scores = Counter(rows[n][1][m] for n in ns)
            k = scores[hit]
            ci = binomtest(k, len(ns)).proportion_ci(method="wilson")
            tab[g][m] = {
                "hits": k,
                "n": len(ns),
                "wilson95": [ci.low, ci.high],
                "outcomes": dict(scores),
            }
        for m in ("GeneRax_DTL", "aioi_DTLX"):
            a = [
                n for n in ns if rows[n][1]["aioi_DTL"] == hit and rows[n][1][m] != hit
            ]
            b = [
                n for n in ns if rows[n][1]["aioi_DTL"] != hit and rows[n][1][m] == hit
            ]
            pairs[g][m] = {
                "aioi_DTL_only": a,
                "other_only": b,
                "mcnemar_exact_two_sided": binomtest(len(a), len(a) + len(b)).pvalue
                if a or b
                else 1.0,
            }
    output = {
        "source_results_sha256": files,
        "counts": tab,
        "paired_vs_aioi_DTL": pairs,
        "status_counts": {"success": len(METHODS) * len(rows)},
    }
    (NEW / "pooled.json").write_text(json.dumps(output, indent=2) + "\n")
    fig, axes = plt.subplots(1, 3, figsize=(10.6, 3.35), sharey=True)
    for ax, (g, title, label) in zip(
        axes,
        [
            (
                "primary",
                "Primary positives (27)",
                "Directed recall (%)  ·  higher is better",
            ),
            (
                "with_survey",
                "Including survey positives (29)",
                "Directed recall (%)  ·  higher is better",
            ),
            (
                "control",
                "Vertical controls (166)",
                "Family FPR (%)  ·  lower is better",
            ),
        ],
    ):
        for y, m, color in zip((2, 1, 0), ACTIVE, ("#475569", "#176b91", "#934b26")):
            z = tab[g][m]
            k, n = z["hits"], z["n"]
            v = 100 * k / n
            lo, hi = [100 * x for x in z["wilson95"]]
            ax.errorbar(
                v, y, xerr=[[v - lo], [hi - v]], fmt="o", color=color, capsize=3
            )
            ax.text(v, y + 0.17, f"{k}/{n}", ha="center", fontsize=9)
        ax.set(title=title, xlabel=label, ylim=(-0.35, 2.56))
        ax.set_xlim((0, 32) if g == "control" else (0, 100))
        ax.set_xticks([0, 10, 20, 30] if g == "control" else [0, 25, 50, 75, 100])
        ax.grid(axis="x", alpha=0.16)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks([2, 1, 0], [m.replace("_", " ") for m in ACTIVE])
    fig.subplots_adjust(left=0.14, right=0.987, top=0.79, bottom=0.26, wspace=0.24)
    fig.suptitle(
        "Natural HGT across studies: ordinary gene-tree search",
        x=0.03,
        ha="left",
        weight="bold",
        fontsize=15,
    )
    fig.text(
        0.03,
        0.04,
        "Points: family proportions. Bars: nominal 95% Wilson intervals. The middle panel includes the same 27 primary families.",
        fontsize=9,
    )
    fig.savefig(NEW / "pooled.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
