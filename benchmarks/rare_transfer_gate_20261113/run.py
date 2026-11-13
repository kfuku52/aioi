"""Run paired ordinary searches and evaluate an experimental rare-transfer gate."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import math
from pathlib import Path
import platform
import random
from statistics import median
import sys
import time
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parent
ROOT = BENCHMARKS.parent
sys.path.insert(0, str(BENCHMARKS / "dtl_boundary_20261112"))
from confirm_refit import INPUTS, d_signature, event_score, generate, t_signature
from event_accuracy import generax_events, native_events, species_clades
from report_pilot import score as plant_score
from run_pilot import METHODS, execute, make_command, sha
from trees import parse, summary as tree_summary

DESIGN = HERE / "design.json"
PAIRS = {"DTL": ("aioi_DL", "aioi_DTL"), "DTLX": ("aioi_DLX", "aioi_DTLX")}
RESOURCES = ("wall_seconds", "cpu_seconds", "peak_rss_bytes")


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, allow_nan=False, indent=2) + "\n")


def prepare_simulation(work, phase, design):
    reference = ROOT / "docs/validation/dtlx-transfer-specificity-20261112/manifest.json.gz"
    old = json.loads(gzip.decompress(reference.read_bytes()))
    if phase == "development":
        design_file = BENCHMARKS / "dtlx_transfer_specificity_20261112/design.json"
        cases = [generate(cohort, i, work) for cohort in read(design_file)["cohorts"]
                 for i in range(cohort["families"])]
        if json.loads(json.dumps(cases)) != old:
            raise ValueError("Development inputs or truth differ from registered histories")
        return cases
    cases = [generate(cohort, i, work) for cohort in design["confirmation"]
             for i in range(cohort["families"])]
    earlier = ROOT / "docs/validation/dtlx-eta-endpoint-confirmation-20261112/six-method-manifest.json.gz"
    earlier_cases = json.loads(gzip.decompress(earlier.read_bytes()))
    seeds = {case["seed"] for case in cases}
    alignments = {case["inputs"]["alignment.fasta"] for case in cases}
    if (len(seeds) != len(cases) or seeds & {case["seed"] for case in old + earlier_cases}
            or len(alignments) != len(cases)
            or alignments & {case["inputs"]["alignment.fasta"] for case in old + earlier_cases}):
        raise ValueError("Confirmation overlaps previous simulation inputs")
    return cases


def prepare_plant(work, design):
    validation = ROOT / "docs/validation"
    cases = []
    for key, file in (("plant_pilot", "natural-hgt-20261111/pilot-inputs.zip"),
                      ("plant_holdout", "natural-hgt-heldout-controls-20261112/inputs.zip")):
        path = validation / file
        if sha(path) != design[f"{key}_sha256"]:
            raise ValueError(f"Plant archive hash changed: {path}")
        with ZipFile(path) as archive:
            for cohort in ("grass", "dodder"):
                for case in json.loads(archive.read(f"{cohort}/manifest.json"))["families"]:
                    positive = bool(case["donor_species"])
                    if positive != (key == "plant_pilot"):
                        continue
                    folder = work / "inputs" / case["family"]
                    folder.mkdir(parents=True)
                    if set(case["inputs"]) != set(INPUTS):
                        raise ValueError("Unexpected plant input names")
                    for name in INPUTS:
                        (folder / name).write_bytes(archive.read(f"{cohort}/{case['family']}/{name}"))
                    cases.append(case | {"cohort": cohort, "positive": positive})
    counts = Counter((case["cohort"], case["positive"]) for case in cases)
    if counts != {("grass", True): 3, ("dodder", True): 2,
                  ("grass", False): 34, ("dodder", False): 100}:
        raise ValueError(f"Unexpected plant family inventory: {counts}")
    return cases


def counts(expected, predicted):
    tp = sum((expected & predicted).values())
    return [tp, sum(predicted.values()) - tp, sum(expected.values()) - tp]


def unoriented(signature):
    genes, donor, recipient = signature
    return genes, tuple(sorted((donor, recipient)))


def fit(binaries, method, case, inputs, folder, *, component=False):
    folder.mkdir(parents=True)
    argv = make_command(method, binaries, case, inputs, folder, False)
    cap, deadline = (250000, 90) if component else (500000, 180)
    if method.startswith("aioi_"):
        argv[argv.index("--max-evaluations") + 1] = str(cap - 29)
    timing = execute(argv, folder, wall_limit=deadline)
    status = next(iter(timing["limit_reason"]), None)
    if status is None:
        code = timing["exit_code"]
        status = "timeout" if timing["wall_seconds"] > deadline else {0: "success", 6: "partial"}.get(code, "failed")
    row = timing | {"status": status, "argv": argv}
    if status != "success":
        return row
    try:
        if method.startswith("aioi_"):
            document = read(folder / "aioi.run.json")
            model, search = document["model"], document["search"]
            scores = document["scores"]
            evaluations = search["evaluations"] + search["final_verification_evaluations"]
            evaluations += (document["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
            joint = scores["log_sequence"] + scores["log_reconciliation"]
            if (document["status"] != "success" or evaluations > cap
                    or model["reconciliation"] != method.split("_")[1]
                    or model["parameter_mode"] != "ml" or model["substitution"] != case["model"]
                    or document["runtime"]["threads"] != 1 or not math.isfinite(joint)
                    or not math.isclose(joint, scores["objective_value"], rel_tol=0, abs_tol=1e-7)):
                raise ValueError("Native model, status, objective or budget mismatch")
            calls = native_events(document["outputs"]["reconciliation_document"])
            tree = folder / "aioi.gene_tree.nwk"
            row.update(joint=joint, evaluations=evaluations, rates=model["dtl_parameters"], eta=model["eta"],
                       run_sha256=sha(folder / "aioi.run.json"))
        else:
            rec = folder / "generax/reconciliations"
            calls = generax_events(rec / "family_reconciliated.xml", rec / "family_eventCounts.txt")
            tree = folder / "generax/results/family/geneTree.newick"
        mapping = read(inputs / "mapping.json")
        if set(tree_summary(parse(tree.read_text()))[0]) != set(mapping):
            raise ValueError("Estimated tree leaf inventory differs")
        species = set(species_clades((inputs / "species.nwk").read_text()).values())
        transfers = [{"genes": genes, "donor": donor, "recipient": recipient}
                     for _, genes, donor, recipient in map(json.loads, calls["T"])]
        if any(tuple(event["donor"]) not in species or tuple(event["recipient"]) not in species
               or not set(event["genes"]) <= set(mapping) for event in transfers):
            raise ValueError("Transfer does not map to the input species/gene inventory")
        if "T" not in method.split("_")[1] and transfers:
            raise ValueError("No-T method emitted a transfer")
        row.update(tree_sha256=sha(tree), any_T=bool(transfers), T2_calls=len(calls["T2"]))
        if "truth" in case:
            row.update(event_score(case, tree, calls))
            true_t = Counter(map(unoriented, map(t_signature, case["truth"]["T2"])))
            pred_t = Counter(map(unoriented, map(t_signature, calls["T2"])))
            row["T2_unoriented"] = counts(true_t, pred_t)
            row["D"] = counts(Counter(map(d_signature, case["truth"]["D"])), Counter(map(d_signature, calls["D"])))
            row["X"] = counts(Counter(case["truth"]["X"]), Counter(calls["X"]))
        else:
            row["label"] = plant_score(case | {"gene_species": mapping},
                                       {"status": status, "method": method, "transfers": transfers})
        row["T_signatures"] = calls["T"]
    except (AssertionError, KeyError, OSError, ValueError, ET.ParseError) as error:
        row.update(status="invalid_output", error=repr(error))
    return row


def run_family(binaries, work, case, full):
    family = case["family"]
    inputs = work / "inputs" / family
    if case["inputs"] != {name: sha(inputs / name) for name in INPUTS}:
        raise ValueError(f"Family inputs changed: {family}")
    ordinary = METHODS if full else tuple(m for m in METHODS if m.startswith("aioi_"))
    jobs = [(m, False) for m in ordinary] + [(m, True) for pair in PAIRS.values() for m in pair]
    random.Random(case.get("seed", family)).shuffle(jobs)
    row = {"family": family, "cohort": case["cohort"], "ordinary": {}, "components": {}}
    if "positive" in case:
        row["positive"] = case["positive"]
    for method, component in jobs:
        group = "components" if component else "ordinary"
        folder = work / "runs" / family / group / method
        row[group][method] = fit(binaries, method, case, inputs, folder, component=component)
    return row


def select(components, mode, threshold):
    no, yes = (components.get(method, {"status": "missing"}) for method in PAIRS[mode])
    status = {m: r["status"] for m, r in zip(PAIRS[mode], (no, yes))}
    if set(status.values()) != {"success"}:
        return {"status": "incomplete", "component_statuses": status}
    delta = yes["joint"] - no["joint"]
    keep = delta > threshold
    return (yes if keep else no) | {
        "choice": PAIRS[mode][keep], "delta_nats": delta,
        "transfer_admitted": keep, "component_statuses": status,
        "wall_seconds": no["wall_seconds"] + yes["wall_seconds"],
        "cpu_seconds": no["cpu_seconds"] + yes["cpu_seconds"],
        "peak_rss_bytes": max(no["peak_rss_bytes"], yes["peak_rss_bytes"]),
        "evaluations": no["evaluations"] + yes["evaluations"],
    }


def metric_array(matrix):
    t, u, d, x = [matrix[..., i:i+3].sum(axis=-2) for i in (0, 3, 6, 9)]

    def rate(top, bottom):
        return np.divide(top, bottom, out=np.full(top.shape, np.nan), where=bottom > 0)

    tp, fp, fn = np.moveaxis(t, -1, 0)
    up, uf, un = np.moveaxis(u, -1, 0)
    return dict(T2_precision=rate(tp, tp + fp), T2_recall=rate(tp, tp + fn),
                T2_F1=rate(2 * tp, 2 * tp + fp + fn), direction_erased_T2_recall=rate(up, up + un),
                direction_given_branch_pair_match=rate(tp, up),
                D_recall=rate(d[..., 0], d[..., 0] + d[..., 2]),
                X_recall=rate(x[..., 0], x[..., 0] + x[..., 2]),
                rooted_RF=matrix[..., 12].mean(axis=-1), root_accuracy=matrix[..., 13].mean(axis=-1),
                family_T2_call_rate=matrix[..., 14].mean(axis=-1),
                unrooted_RF=matrix[..., 15].mean(axis=-1))


def vector(r):
    return [*r["T"], *r["T2_unoriented"], *r["D"], *r["X"], r["RF"], r["root_correct"],
            bool(r["T2_calls"]), r["RF_unrooted"]]


def describe(data, simulation):
    complete = [r for r in data if r["status"] == "success"]
    result = {"statuses": dict(Counter(r["status"] for r in data)), "scheduled": len(data),
              "completed": len(complete)}
    if not complete:
        return result
    result.update({f"median_{k}": median(r[k] for r in complete) for k in RESOURCES})
    if simulation:
        values = np.asarray(list(map(vector, complete)), dtype=float)
        result.update({k: float(v) if np.isfinite(v) else None for k, v in metric_array(values).items()})
        for i, name in enumerate(("T2", "T2_unoriented", "D", "X")):
            result[name] = values[:, i*3:i*3+3].sum(axis=0).astype(int).tolist()
    else:
        result["labels"] = dict(Counter(r["label"] for r in complete))
    return result


def interval(delta):
    finite = delta[np.isfinite(delta)]
    return np.quantile(finite, [.025, .975]).tolist() if len(finite) else None


def comparison(rows, mode, threshold, design):
    base = [row["ordinary"][PAIRS[mode][1]] for row in rows]
    gate = [select(row["components"], mode, threshold) for row in rows]
    pairs = [(a, b) for a, b in zip(base, gate) if a["status"] == b["status"] == "success"]
    sim = "positive" not in rows[0]
    result = {"complete_pairs": len(pairs), "scheduled": len(rows),
              "baseline_statuses": dict(Counter(r["status"] for r in base)),
              "gated_statuses": dict(Counter(r["status"] for r in gate)),
              "component_statuses": {m: dict(Counter(r["components"][m]["status"] for r in rows))
                                     for m in PAIRS[mode]}}
    if not pairs:
        return result
    left, right = zip(*pairs)
    result.update(baseline=describe(left, sim), gated=describe(right, sim),
                  admitted=sum(r["transfer_admitted"] for r in right),
                  negative_delta=sum(r["delta_nats"] < -1e-7 for r in right))
    indices = np.random.default_rng(design["bootstrap_seed"]).integers(
        len(pairs), size=(design["bootstrap_draws"], len(pairs)))
    if sim:
        a, b = (metric_array(np.asarray(list(map(vector, arm)), dtype=float)[indices]) for arm in (left, right))
        result["paired_95"] = {k: interval(b[k] - a[k]) for k in a}
    else:
        label = "correct_direction" if rows[0]["positive"] else "false_positive"
        a, b = (np.asarray([r["label"] == label for r in arm], dtype=float) for arm in (left, right))
        result["paired_95"] = {label: interval((b - a)[indices].mean(axis=1))}
    return result


def groups(rows):
    result = {}
    for row in rows:
        cohort = row["cohort"]
        if "positive" in row:
            cohort += "_positive" if row["positive"] else "_vertical"
        result.setdefault(cohort, []).append(row)
    return result


def report(rows, threshold, design):
    return {cohort: {"comparisons": {m: comparison(group, m, threshold, design) for m in PAIRS},
                     "ordinary": {m: describe([r["ordinary"][m] for r in group], "positive" not in group[0])
                                  for m in group[0]["ordinary"]}}
            for cohort, group in groups(rows).items()}


def safeguards(results):
    for cohort, report in results.items():
        for r in report["comparisons"].values():
            if r["complete_pairs"] != r["scheduled"]:
                return False
            a, b = r["baseline"], r["gated"]
            keys = ["D_recall", "root_accuracy"]
            if cohort in ("DTL", "DTLX"):
                keys += ["T2_recall", "T2_F1"]
            if any(a[k] is None or b[k] is None or a[k] - b[k] > .0200000001 for k in keys):
                return False
            if b["rooted_RF"] - a["rooted_RF"] > .0200000001:
                return False
    return True


def delta_fpr(comparison):
    return comparison["gated"]["family_T2_call_rate"] - comparison["baseline"]["family_T2_call_rate"]


def assess_development(rows, design):
    screens = {}
    passing = []
    for threshold in design["thresholds_nats"]:
        result = report(rows, threshold, design)
        passed = (threshold > 0 and safeguards(result)
                  and all(delta_fpr(r) <= -.03 for r in result["DL"]["comparisons"].values()))
        screens[str(threshold)] = {"pass": passed, "results": result}
        if passed:
            passing.append(threshold)
    return screens, {"threshold_nats": min(passing) if passing else design["diagnostic_threshold_nats"],
                     "development_pass": bool(passing), "design_sha256": sha(DESIGN)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=("development", "confirmation", "plant"))
    p.add_argument("output", type=Path)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--generax", required=True, type=Path)
    p.add_argument("--lock", type=Path)
    args = p.parse_args()
    design = read(DESIGN)
    binaries = {"aioi": args.aioi.resolve(), "GeneRax": args.generax.resolve()}
    if {key: sha(binary) for key, binary in binaries.items()} != {
            "aioi": design["aioi_sha256"], "GeneRax": design["generax_sha256"]}:
        raise ValueError("Binary hashes differ from preregistration")
    if args.phase != "development":
        if args.lock is None:
            p.error("Confirmation and plant evaluation require a frozen development lock")
        lock = read(args.lock)
        if lock["design_sha256"] != sha(DESIGN) or lock["threshold_nats"] not in design["thresholds_nats"]:
            raise ValueError("Development lock disagrees with the registered design")
    work = args.output.resolve()
    work.mkdir()
    cases = (prepare_plant(work, design) if args.phase == "plant"
             else prepare_simulation(work, args.phase, design))
    save(work / "manifest.json", cases)
    start = time.monotonic()
    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool, (work / "rows.jsonl").open("w", buffering=1) as stream:
        for row in pool.map(lambda case: run_family(binaries, work, case, args.phase != "development"), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
            if len(rows) % 12 == 0 or len(rows) == len(cases):
                print(f"{len(rows)}/{len(cases)} {args.phase}", flush=True)
    audit = {"phase": args.phase, "rows": len(rows), "python": sys.version, "platform": platform.platform(),
             "workers": 4, "elapsed_seconds": time.monotonic() - start,
             "design_sha256": sha(DESIGN), "source_sha256": sha(Path(__file__)),
             "manifest_sha256": sha(work / "manifest.json"), "rows_sha256": sha(work / "rows.jsonl"),
             "binary_sha256": {key: sha(binary) for key, binary in binaries.items()}}
    if args.phase == "development":
        screens, lock = assess_development(rows, design)
        save(work / "summary.json", {"audit": audit, "lock": lock, "screens": screens})
        save(work / "threshold-lock.json", lock | {"development_rows_sha256": audit["rows_sha256"]})
    else:
        result = report(rows, lock["threshold_nats"], design)
        if args.phase == "confirmation":
            negative = [r for r in rows if r["cohort"] in ("DL", "DLX")]
            pooled = {m: comparison(negative, m, lock["threshold_nats"], design) for m in PAIRS}
            simulation_pass = (safeguards(result) and all(
                delta_fpr(r) <= -.03 and r["paired_95"]["family_T2_call_rate"][1] < 0
                for r in pooled.values()))
            decision = {"pooled_negative": pooled, "simulation_gate_pass": simulation_pass}
        else:
            plant_pass = True
            for cohort, group in result.items():
                label = "correct_direction" if cohort.endswith("_positive") else "false_positive"
                for r in group["comparisons"].values():
                    if r["complete_pairs"] != r["scheduled"]:
                        plant_pass = False
                        continue
                    diff = r["gated"]["labels"].get(label, 0) - r["baseline"]["labels"].get(label, 0)
                    plant_pass &= diff >= 0 if label == "correct_direction" else diff <= 0
            decision = {"plant_gate_pass": bool(plant_pass)}
        save(work / "summary.json", {"audit": audit, "lock": lock, "results": result, **decision})


if __name__ == "__main__":
    main()
