"""Compare standard searches when transfer and X truth are known."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import random
from statistics import median
import sys
import xml.etree.ElementTree as ET

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "dtl_boundary_20261112"))
from confirm_refit import INPUTS, event_score, generate, t_signature
from event_accuracy import generax_events, native_events
from local_refit import execute, make_command, sha, status
from run_pilot import METHODS


def matched_counts(truth, calls):
    expected, actual = Counter(truth), Counter(calls)
    found = sum((expected & actual).values())
    return [found, sum(actual.values()) - found, sum(expected.values()) - found]


def evaluate(method, binaries, case, base):
    folder = base / "runs" / case["family"] / method
    folder.mkdir(parents=True)
    inputs = base / "inputs" / case["family"]
    command = make_command(method, binaries, case, inputs, folder, False)
    measurements = execute(command, folder)
    row = {"status": status(measurements), **measurements}
    if row["status"] != "success":
        return row
    try:
        if method.startswith("aioi_"):
            doc = json.loads((folder / "aioi.run.json").read_text())
            model, search = doc["model"], doc["search"]
            budget = search["evaluations"] + search["final_verification_evaluations"]
            budget += (doc["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
            if doc["status"] != "success" or budget > 500_000 or model["reconciliation"] != method.split("_")[1]:
                raise ValueError("Native status, model or budget disagrees with the recorded command")
            calls = native_events(doc["outputs"]["reconciliation_document"])
            tree = folder / "aioi.gene_tree.nwk"
            row.update(evaluations=budget, fitted_eta=model["eta"], dtl_parameters=model["dtl_parameters"])
        else:
            rec = folder / "generax/reconciliations"
            calls = generax_events(rec / "family_reconciliated.xml", rec / "family_eventCounts.txt")
            tree = folder / "generax/results/family/geneTree.newick"
        row.update(event_score(case, tree, calls))
        row["D"] = [row["D"][0], len(calls["D"]) - row["D"][0], row["D"][1] - row["D"][0]]
        row["X"] = matched_counts(case["truth"]["X"], calls["X"])
        row["any_T"] = bool(calls["T"])
        row["recovered_t2"] = list((
            Counter(map(t_signature, case["truth"]["T2"])) & Counter(map(t_signature, calls["T2"]))
        ).elements())
        row["tree_sha256"] = sha(tree)
    except (AssertionError, KeyError, ValueError, OSError, ET.ParseError) as error:
        row.update(status="invalid_output", error=repr(error))
    return row


def event_summary(events):
    tp, fp, fn = (int(x) for x in np.asarray(events).sum(axis=0))
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
    }


def paired_summary(rows, cohort):
    if not rows:
        return None
    rng = np.random.default_rng(121126411)
    draws = rng.integers(len(rows), size=(10000, len(rows)))
    score = {}
    for method in ("aioi_DTL", "aioi_DTLX"):
        t = np.asarray([row[method]["T"] for row in rows])
        sample = t[draws].sum(axis=1)
        tp, fp, fn = sample.T
        with np.errstate(invalid="ignore", divide="ignore"):
            score[method] = {
                "T2_F1": 2 * tp / (2 * tp + fp + fn),
                "T2_recall": tp / (tp + fn), "T2_precision": tp / (tp + fp),
                "rooted_RF": np.asarray([row[method]["RF"] for row in rows])[draws].mean(axis=1),
                "family_T2_FPR": (t[:, 1] > 0)[draws].mean(axis=1),
            }
    metrics = ("family_T2_FPR", "rooted_RF") if cohort == "DL" else (
        "T2_F1", "T2_recall", "T2_precision", "rooted_RF",
    )
    interval = {}
    for metric in metrics:
        values = score["aioi_DTLX"][metric] - score["aioi_DTL"][metric]
        finite = values[np.isfinite(values)]
        interval[metric] = np.quantile(finite, [.025, .975]).tolist() if len(finite) else None

    overlap = Counter()
    etas = []
    for row in rows:
        left, right = (Counter(json.dumps(x) for x in row[method]["recovered_t2"])
                       for method in ("aioi_DTL", "aioi_DTLX"))
        overlap["DTL_only"] += sum((left - right).values())
        overlap["DTLX_only"] += sum((right - left).values())
        overlap["both"] += sum((left & right).values())
        if left - right:
            etas.append([row["family"], row["aioi_DTLX"]["fitted_eta"], sum((left-right).values())])
    return {
        "families": len(rows), "DTLX_minus_DTL_bootstrap_95_percent_intervals": interval,
        "T2_truth_recovered": dict(overlap), "families_with_dtl_only_truth_and_eta": etas,
    }


def summarize(rows, cohorts):
    reports = {}
    for cohort in cohorts:
        group = [row for row in rows if row["cohort"] == cohort]
        complete = [row for row in group if all(row[method]["status"] == "success" for method in METHODS)]
        paired = [row for row in group if all(row[method]["status"] == "success" for method in ("aioi_DTL", "aioi_DTLX"))]
        report = {"scheduled_families": len(group), "complete_all_six": len(complete), "methods": {}}
        for method in METHODS:
            report["methods"][method] = {"statuses": dict(Counter(row[method]["status"] for row in group))}
            successful = [row[method] for row in complete]
            if not successful:
                continue
            report["methods"][method].update({
                "T2": event_summary([r["T"] for r in successful]),
                "D": event_summary([r["D"] for r in successful]),
                "X": event_summary([r["X"] for r in successful]),
                "families_with_T2": sum(r["T"][0]+r["T"][1]>0 for r in successful),
                "families_with_any_T": sum(r["any_T"] for r in successful),
                "mean_rooted_rf": float(np.mean([r["RF"] for r in successful])),
                "mean_unrooted_rf": float(np.mean([r["RF_unrooted"] for r in successful])),
                "root_accuracy": float(np.mean([r["root_correct"] for r in successful])),
                **{f"median_{key}": median(r[key] for r in successful)
                   for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")},
            })
        report["DTLX_vs_DTL"] = paired_summary(paired, cohort)
        reports[cohort] = report
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--generax", type=Path, required=True)
    parser.add_argument("--endpoint-confirmation", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    binaries = {"aioi": args.aioi.resolve(), "GeneRax": args.generax.resolve()}
    design_path = HERE / ("endpoint-confirmation-design.json" if args.endpoint_confirmation else "design.json")
    design = json.loads(design_path.read_text())
    cases = [generate(cohort, i, output) for cohort in design["cohorts"] for i in range(cohort["families"])]
    validation = HERE.parents[1] / "docs/validation"
    if args.endpoint_confirmation:
        previous = validation / "dtlx-transfer-specificity-20261112/manifest.json.gz"
        old = json.loads(gzip.decompress(previous.read_bytes()))
        if {case["seed"] for case in old} & {case["seed"] for case in cases}:
            raise ValueError("Confirmation seed overlaps the development data")
    else:
        previous = validation / "dtl-local-refit-confirmation-20261112/manifest.json.gz"
        old = {case["family"]: case for case in json.loads(gzip.decompress(previous.read_bytes()))}
        present = {case["family"]: case for case in json.loads(json.dumps(cases)) if case["cohort"] in ("DL", "DTL")}
        if old != present:
            raise ValueError("Regenerated original families disagree with the sealed manifest")
    manifest = output / "manifest.json"
    manifest.write_text(json.dumps(cases, allow_nan=False) + "\n")
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as stream:
        for case in cases:
            family = case["family"]
            if case["inputs"] != {name: sha(output / "inputs" / family / name) for name in INPUTS}:
                raise ValueError(f"Inputs changed: {family}")
            row = {"family": family, "cohort": case["cohort"]}
            methods = list(METHODS)
            random.Random(case["seed"] + 509).shuffle(methods)
            for method in methods:
                row[method] = evaluate(method, binaries, case, output)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
            rows.append(row)
            if len(rows) % 12 == 0:
                print(f"{len(rows)}/{len(cases)} families", flush=True)
    report = {
        "cohorts": summarize(rows, [cohort["name"] for cohort in design["cohorts"]]),
        "hashes": {arm: sha(path) for arm, path in binaries.items()} | {
            "manifest": sha(manifest), "design": sha(design_path), "script": sha(Path(__file__)),
        },
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
