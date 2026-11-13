"""Read the registered candidate experiment and calculate paired family metrics."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.cbook import boxplot_stats
import numpy as np

MODELS = ("LG+G4", "LG+R4", "LG+C20+G4")
METHODS = ("sequence", "0.5", "1.0", "2.0", "branch_support")


def read(path):
    return json.loads(path.read_text())


def complete(rows):
    return [r for r in rows if r["status"] == "success"]


def selected(row, model, method):
    scored = row["models"][model]
    chosen = scored["selected"][method]
    return next(item["metrics"] for item in scored["rows"] if item["id"] == chosen)


def audit(rows):
    for row in complete(rows):
        assert tuple(row["models"]) == MODELS
        reference = None
        for model in MODELS:
            values = row["models"][model]
            candidates = {
                c["id"]: (c["tree"], c["oracle"], c["reconciliation"], c["metrics"])
                for c in values["rows"]
            }
            assert len(candidates) == len(values["rows"])
            if reference is None:
                reference = candidates
            assert candidates == reference
            assert tuple(values["selected"]) == METHODS
            assert all(k in candidates and not candidates[k][1] for k in values["selected"].values())
            assert all(candidates[k][2] is not None for method, k in values["selected"].items()
                       if method != "sequence")
        for timing in row["timing"].values():
            assert timing["peak_rss_bytes"] <= 6 * (1 << 30)
            assert timing["wall_seconds"] <= 180.5


def rate(a, b):
    return a / b if b else None


def f1(counts):
    tp, fp, fn = counts
    return rate(2 * tp, 2 * tp + fp + fn)


def measure(rows, values):
    if not values:
        return {}
    tp, fp, fn = np.sum([v["T"] for v in values], axis=0).tolist()
    dt, dn = np.sum([v["D"] for v in values], axis=0).tolist()
    xt, _, xn = np.sum([v["X_counts"] for v in values], axis=0).tolist()
    negatives = [v for r, v in zip(rows, values, strict=True) if r["transfer"] == 0]
    nfp = sum(v["T"][1] > 0 for v in negatives)
    exact = [v for v in values if v["RF_unrooted"] == 0]
    return {"n": len(values), "T2_counts": [tp, fp, fn], "T2_f1": f1([tp, fp, fn]),
            "T2_precision": rate(tp, tp + fp), "T2_recall": rate(tp, tp + fn),
            "T2_FPR_counts": [nfp, len(negatives)], "T2_FPR": rate(nfp, len(negatives)),
            "D_recall": rate(dt, dn), "X_recall": rate(xt, xt + xn),
            "exact_unrooted": len(exact),
            "root_correct_on_exact_unrooted": [sum(v["root_correct"] for v in exact), len(exact)],
            "root_accuracy": sum(v["root_correct"] for v in values) / len(values),
            "rooted_RF": float(np.mean([v["RF"] for v in values])),
            "unrooted_RF": float(np.mean([v["RF_unrooted"] for v in values]))}


def compare(rows, alternative, baseline):
    if not rows:
        return {}
    indices = np.random.default_rng(936131300).integers(0, len(rows), (4000, len(rows)))
    out = {}
    for name in ("T2_f1", "root_accuracy", "unrooted_RF"):
        if name == "T2_f1":
            def statistic(values):
                counts = np.asarray([v["T"] for v in values])
                totals = counts[indices].sum(axis=1)
                num = 2 * totals[:, 0]
                den = num + totals[:, 1] + totals[:, 2]
                return np.divide(num, den, out=np.full(len(num), np.nan), where=den != 0)
        else:
            def statistic(values):
                key = {"root_accuracy": "root_correct", "unrooted_RF": "RF_unrooted"}[name]
                return np.asarray([v[key] for v in values])[indices].mean(axis=1)
        delta = statistic(alternative) - statistic(baseline)
        if np.isfinite(delta).any():
            out[name] = np.nanquantile(delta, [.025, .975]).tolist()
    return out


def diagnostic(row, model):
    data = row["models"][model]
    good = next(c for c in data["rows"] if c["metrics"]["RF_unrooted"] == 0)
    wrong = [c for c in data["rows"] if c["metrics"]["RF_unrooted"] > 0]
    truth_in_pool = not good["oracle"]
    if not wrong:
        return truth_in_pool, None
    ds = good["sequence"] - max(c["sequence"] for c in wrong)
    def rec(c):
        return c["reconciliation"] if c["reconciliation"] is not None else -np.inf

    best_rec = max(map(rec, wrong))
    if not np.isfinite(rec(good)) and not np.isfinite(best_rec):
        return truth_in_pool, [ds, 0, 0]
    dr = rec(good) - best_rec
    # The strongest joint competitor need not be either marginal competitor.
    dj = good["sequence"] + rec(good) - max(c["sequence"] + rec(c) for c in wrong)
    return truth_in_pool, [ds, dr, dj]


def group(rows, plant=False):
    scored = complete(rows)
    results = {"scheduled": len(rows), "status": dict(Counter(r["status"] for r in rows))}
    if not scored:
        return results
    results["process_exit_codes"] = dict(Counter(
        str(x["exit_code"]) for r in rows for x in r.get("timing", {}).values()
    ))
    results["candidate_counts"] = dict(Counter(
        sum(not c["oracle"] for c in r["models"][MODELS[0]]["rows"]) for r in scored
    ))
    results["zero_reconciliation_candidates"] = sum(
        c["reconciliation"] is None for r in scored for c in r["models"][MODELS[0]]["rows"]
    )
    if all("baseline_evaluations" in r for r in scored):
        results["baseline_max_evaluations"] = max(r["baseline_evaluations"] for r in scored)
        results["fixed_parameter_boundaries"] = {
            "transfer_zero": sum(r["fixed_rates"]["transfer"] == 0 for r in scored),
            "eta_one": sum(r["fixed_rates"]["eta"] == 1 for r in scored),
            "true_T2_with_transfer_zero": sum(
                len(r["case"].get("truth", {}).get("T2", []))
                for r in scored if r["fixed_rates"]["transfer"] == 0
            ),
        }
    results["resources"] = {}
    for metric, aggregate in (("wall_seconds", sum), ("cpu_seconds", sum), ("peak_rss_bytes", max)):
        results["resources"][metric] = {
            "across_processes": aggregate(x[metric] for r in rows for x in r.get("timing", {}).values()),
            "baseline_median": float(np.median([r["timing"]["baseline"][metric] for r in scored])),
            "per_family_median": float(np.median([
                aggregate(x[metric] for x in r["timing"].values()) for r in scored]))
        }
    if plant:
        return results | {"families": {
            r["family"]: {"ordinary": r["baseline"]} | {
                m: {k: selected(r, m, k) for k in METHODS} for m in MODELS
            } for r in scored}}
    results["ordinary"] = measure(scored, [r["baseline"] for r in scored])
    results["models"] = {}
    for model in MODELS:
        choices = {k: [selected(r, model, k) for r in scored] for k in METHODS}
        diag = [diagnostic(row, model) for row in scored]
        in_pool = sum(flag for flag, _ in diag)
        signs = Counter(tuple(int(x > 1e-4) - int(x < -1e-4) for x in margins)
                        for flag, margins in diag if flag and margins is not None)
        directions = Counter()
        for seq, joint, local in zip(choices["sequence"], choices["1.0"], choices["branch_support"], strict=True):
            before, after, branch = (value["RF_unrooted"] == 0 for value in (seq, joint, local))
            if before != after:
                directions["joint_restores_truth" if after else "joint_displaces_truth"] += 1
            if after != branch:
                directions["branch_restores_truth" if branch else "branch_displaces_truth"] += 1
        roots = Counter()
        for row in scored:
            candidate = next(c for c in row["models"][model]["rows"] if c["metrics"]["RF_unrooted"] == 0)
            if not candidate["oracle"]:
                roots["candidate_present"] += 1
                roots["root_correct"] += int(candidate["metrics"]["root_correct"])
                roots["true_T2"] += sum((candidate["metrics"]["T"][i] for i in (0, 2)))
                roots["recovered_T2"] += candidate["metrics"]["T"][0]
                if candidate["metrics"]["root_correct"]:
                    roots["correct_root_true_T2"] += sum((candidate["metrics"]["T"][i] for i in (0, 2)))
                    roots["correct_root_recovered_T2"] += candidate["metrics"]["T"][0]
        results["models"][model] = {
            "candidate_truth_present": in_pool,
            "truth_topology_history": dict(roots),
            "truth_margins_signs": {",".join(map(str, sign)): n for sign, n in sorted(signs.items())},
            "exact_topology_transitions": dict(directions),
            "rules": {key: measure(scored, vals) for key, vals in choices.items()},
            "branch_support_vs_joint_95": compare(scored, choices["branch_support"], choices["1.0"]),
        }
    results["C20_vs_G4_joint_95"] = compare(scored, [selected(r, MODELS[2], "1.0") for r in scored],
                                           [selected(r, MODELS[0], "1.0") for r in scored])
    return results


def screen(development):
    if len(complete(development)) != len(development):
        return {"branch_support_pass": False, "C20_pass": False, "coverage": len(complete(development))}
    data = group(development)["models"]
    g, c = data[MODELS[0]]["rules"], data[MODELS[2]]["rules"]
    j, b, cj = g["1.0"], g["branch_support"], c["1.0"]
    def effects(x):
        return {"T2_f1_delta": x["T2_f1"] - j["T2_f1"],
                "negative_family_FP_delta": x["T2_FPR_counts"][0] - j["T2_FPR_counts"][0],
                "D_recall_delta": x["D_recall"] - j["D_recall"]}
    branch, profile = effects(b), effects(cj)
    branch["exact_delta"] = b["exact_unrooted"] - j["exact_unrooted"]
    profile["exact_delta"] = c["sequence"]["exact_unrooted"] - g["sequence"]["exact_unrooted"]
    def passes(e, exact):
        return (e["T2_f1_delta"] >= .02 and e["negative_family_FP_delta"] <= 0
                and e["D_recall_delta"] >= -.02 and e["exact_delta"] >= exact)
    return {"coverage": len(development), "branch_support": branch, "C20": profile,
            "branch_support_pass": passes(branch, 0), "C20_pass": passes(profile, 3)}


def plot(rows, dest):
    groups = list(dict.fromkeys(r["generator"] for r in rows))
    fig, axes = plt.subplots(1, len(groups), figsize=(11, 4.4), sharey=True, layout="constrained")
    lower, upper = 0.0, 0.0
    for ax, name in zip(np.atleast_1d(axes), groups, strict=True):
        data = [r for r in rows if r["generator"] == name and r["status"] == "success"]
        if not data:
            continue
        boxes, names = [], []
        for model in MODELS:
            margins = [m[0] for r in data for present, m in [diagnostic(r, model)] if present and m is not None]
            if margins:
                boxes.append(boxplot_stats(margins, whis=1.5)[0])
                names.append(model)
        if not boxes:
            continue
        ax.bxp(boxes, showfliers=False, patch_artist=True,
               boxprops={"facecolor": "#d5e5ef"}, medianprops={"color": "#185079"})
        ax.axhline(0, color="#555555", linewidth=.8, linestyle="--")
        lower = min(lower, *(b["whislo"] for b in boxes))
        upper = max(upper, *(b["whishi"] for b in boxes))
        ax.set_xticks(range(1, len(names)+1), names, rotation=12)
        ax.set_title(f"{name} · {len(data)}/{sum(r['generator'] == name for r in rows)} families")
        ax.grid(axis="y", alpha=.18)
    pad = max((upper - lower) * .08, .1)
    np.atleast_1d(axes)[0].set_ylim(lower - pad, upper + pad)
    np.atleast_1d(axes)[0].set_ylabel("Sequence log likelihood margin (nat) · higher is better")
    fig.suptitle("True topology minus best incorrect candidate")
    for suffix in ("png", "pdf"):
        fig.savefig(dest / f"sequence-margins.{suffix}", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.5), layout="constrained")
    successful = complete(rows)
    if successful:
        times = [
            [r["timing"]["baseline"]["wall_seconds"] for r in successful],
            [sum(t["wall_seconds"] for t in r["timing"].values()) for r in successful],
        ]
        boxes = boxplot_stats(times, whis=1.5)
        ax.bxp(boxes, orientation="horizontal", showfliers=False, patch_artist=True,
               boxprops={"facecolor": "#d5e5ef"}, medianprops={"color": "#185079"})
        ax.set_xlim(0, max(b["whishi"] for b in boxes) * 1.06)
        ax.set_yticks([1, 2], ["Ordinary aioi DTLX", "All diagnostic fits"])
    ax.set_xlabel("Sum of process wall times per family (s) · lower is better")
    ax.set_title(f"Cost of the candidate diagnostics · {len(successful)}/{len(rows)} families")
    ax.grid(axis="x", alpha=.18)
    for suffix in ("png", "pdf"):
        fig.savefig(dest / f"process-wall.{suffix}", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.8), layout="constrained")
    labels = []
    for name in groups:
        data = [r for r in successful if r["generator"] == name]
        if not data:
            continue
        standard = [selected(r, MODELS[0], "1.0") for r in data]
        for label, model, method in (
            ("Branch support", MODELS[0], "branch_support"),
            ("C20 joint", MODELS[2], "1.0"),
        ):
            alternative = [selected(r, model, method) for r in data]
            delta = measure(data, alternative)["T2_f1"] - measure(data, standard)["T2_f1"]
            interval = compare(data, alternative, standard)["T2_f1"]
            y = len(labels)
            ax.hlines(y, *(100 * x for x in interval), linewidth=2, color="#185079")
            ax.scatter(100 * delta, y, s=26, color="#185079", zorder=3)
            labels.append(f"{name} · {label}")
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.axvline(0, color="#555555", linewidth=.8, linestyle="--")
    ax.set_xlabel("Directional transfer F1 change (percentage points) · higher is better")
    ax.set_title("Paired changes versus LG+G4 joint ranking")
    ax.grid(axis="x", alpha=.18)
    for suffix in ("png", "pdf"):
        fig.savefig(dest / f"transfer-f1.{suffix}", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", required=True, type=Path)
    parser.add_argument("--confirmation", type=Path, nargs="+")
    parser.add_argument("--plant", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True)
    summary = {}
    for name in ("development", "confirmation", "plant"):
        folder = getattr(args, name)
        if folder is None:
            continue
        folders = folder if isinstance(folder, list) else [folder]
        registrations, rows = [], []
        for source in folders:
            registration = read(source / "registration.json")
            data = [json.loads(line) for line in (source / "rows.jsonl").open()]
            assert [r["family"] for r in data] == registration["families"]
            registrations.append(registration)
            rows.extend(data)
        assert len({r["family"] for r in rows}) == len(rows)
        audit(rows)
        summary[name] = {"registrations": registrations, "overall": group(rows, name == "plant")}
        if name == "development":
            summary[name]["screen"] = screen(rows)
        if name == "confirmation":
            assert len({r["case"]["inputs"]["alignment.fasta"] for r in complete(rows)}) == len(complete(rows))
            summary[name]["by_generator"] = {g: group([r for r in rows if r["generator"] == g])
                                             for g in sorted({r["generator"] for r in rows})}
            summary[name]["by_generator_and_sites"] = {
                f"{g}-{sites}": group([
                    r for r in rows if r["generator"] == g
                    and (240 if int(r["family"].rsplit("-", 1)[1]) % 4 < 2 else 600) == sites
                ])
                for g in summary[name]["by_generator"] for sites in (240, 600)
            }
            plot(rows, args.output)
        (args.output / f"{name}-rows.jsonl.gz").write_bytes(
            gzip.compress("".join(json.dumps(row, allow_nan=False) + "\n" for row in rows).encode(), mtime=0))
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
