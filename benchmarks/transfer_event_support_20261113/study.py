"""Measure T2 existence and direction after ordinary rooted gene-tree searches."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import platform
import random
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "rare_transfer_gate_20261113"))
from run import (DESIGN as FAMILY_DESIGN, INPUTS, PAIRS, counts, execute, fit, generate,
                 make_command, native_events, prepare_plant, prepare_simulation, read,
                 save, select, sha, plant_score)

DESIGN = HERE / "design.json"
DRAW_COUNT = 1024
CAP = 500000
T_MODELS = ("DTL", "DTLX")
RESOURCES = ("wall_seconds", "cpu_seconds", "peak_rss_bytes")


def signature(record):
    left, right, donor, recipient = map(tuple, record)
    return tuple(sorted((left, right))), (right, donor, recipient)


def signatures(records):
    return [signature(json.loads(record)) for record in records]


def sampler_rows(post):
    if post["mode"] != "conditional" or post["draws"] != DRAW_COUNT:
        raise ValueError("Unexpected sampler mode or draw count")
    directions = defaultdict(Counter)
    for item in post["supports"]:
        if item["feature"][0] == "T2" and item["count"] > 0:
            split, direction = signature(item["feature"][1:])
            directions[split][direction] += item["count"]
    rows = []
    for record in post["transfer_split_supports"]:
        split = tuple(map(tuple, record["daughters"]))
        n = record["transfer_draws"]
        if (sum(directions[split].values()) != n
                or sum(record[k] for k in ("transfer_draws", "duplication_draws",
                                            "speciation_draws", "absent_draws")) != DRAW_COUNT):
            raise ValueError("Split and directed draw counts disagree")
        rows.append(record | {"directions": sorted(directions.pop(split).items(), key=lambda x: (-x[1], x[0]))})
    if directions:
        raise ValueError("Directed T2 has no corresponding split")
    return rows


def fit_with_support(binaries, method, case, inputs, folder):
    folder.mkdir(parents=True)
    args = make_command(method, binaries, case, inputs, folder, False)
    args[args.index("--event-inference") + 1] = "conditional"
    args[args.index("--max-evaluations") + 1] = str(CAP - 2048 - 29)
    args += ["--event-draws", str(DRAW_COUNT), "--event-seed", "0"]
    measured = execute(args, folder)
    status = next(iter(measured["limit_reason"]), None)
    if status is None:
        status = ("timeout" if measured["wall_seconds"] > 180 else
                  {0: "success", 6: "partial"}.get(measured["exit_code"], "failed"))
    result = measured | {"status": status}
    if status != "success":
        return result
    try:
        run = read(folder / "aioi.run.json")
        search = run["search"]
        post = run["event_inference"]
        evaluations = search["evaluations"] + search["final_verification_evaluations"]
        evaluations += (run["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
        evaluations += post["root_likelihood_evaluations"]
        if (evaluations > CAP or run["status"] != "success" or
                run["model"]["reconciliation"] != method.split("_")[1] or
                any(run["model"]["dtl_parameters"][key] != value for key, value in post["rates"].items())
                or post["eta"] != (run["model"]["eta"] or 0)):
            raise ValueError("Sampler changed model parameters or exceeded its budget")
        primary = native_events(run["outputs"]["reconciliation_document"])
        result.update(splits=sampler_rows(post), evaluations=evaluations,
                      objective=run["scores"]["objective_value"], primary_T=primary["T"],
                      primary_D=primary["D"], primary_X=primary["X"],
                      tree_sha256=sha(folder / "aioi.gene_tree.nwk"),
                      state_sha256=run["reconciliation_state_sha256"],
                      run_sha256=sha(folder / "aioi.run.json"),
                      root_likelihood_evaluations=post["root_likelihood_evaluations"])
    except (AssertionError, KeyError, ValueError, OSError) as error:
        result.update(status="invalid_output", error=repr(error))
    return result


def evaluate(binaries, work, case, phase):
    family = case["family"]
    inputs = work / "inputs" / family
    if case["inputs"] != {name: sha(inputs / name) for name in INPUTS}:
        raise ValueError(f"Input fingerprint changed for {family}")
    base = work / "runs" / family
    jobs = [("support", "aioi_" + model) for model in T_MODELS]
    jobs += [("ordinary", "aioi_" + model) for model in T_MODELS]
    if phase != "development":
        jobs += [("ordinary", "GeneRax_DTL")]
        jobs += [("component", method) for pair in PAIRS.values() for method in pair]
    random.Random(case.get("seed", family)).shuffle(jobs)
    row = {"family": family, "cohort": case["cohort"],
           "support": {}, "ordinary": {}, "component": {}}
    if "truth" in case:
        row["truth"] = case["truth"]["T2"]
    else:
        row["plant"] = {k: case[k] for k in ("positive", "donor_species", "recipient_species", "recipient_genes")}
        row["plant"]["gene_species"] = read(inputs / "mapping.json")
    for kind, method in jobs:
        if kind == "support":
            result = fit_with_support(binaries, method, case, inputs, base / kind / method)
        else:
            result = fit(binaries, method, case, inputs, base / kind / method, component=kind == "component")
        row[kind][method] = result
    for model in T_MODELS:
        method = "aioi_" + model
        support, baseline = row["support"][method], row["ordinary"][method]
        if support["status"] == baseline["status"] == "success":
            # The ordinary arm has the full allowance. Any different search
            # trajectory at the smaller cap is surfaced, never assumed equal.
            ordinary_doc = read(base / "ordinary" / method / "aioi.run.json")
            ordinary_events = native_events(ordinary_doc["outputs"]["reconciliation_document"])
            support["primary_matches"] = (
                support["tree_sha256"] == baseline["tree_sha256"]
                and support["state_sha256"] == ordinary_doc["reconciliation_state_sha256"]
                and support["objective"] == baseline["joint"]
                and all(support["primary_" + k] == ordinary_events[k] for k in ("T", "D", "X")))
    return row


def prepare(work, phase, design):
    previous = read(FAMILY_DESIGN)
    if phase == "plant":
        return prepare_plant(work, previous)
    if phase == "development":
        return prepare_simulation(work, phase, previous)
    cases = [generate(cohort, i, work) for cohort in design["confirmation"] for i in range(cohort["families"])]
    old_cases = []
    for name in ("development", "confirmation"):
        path = HERE.parents[1] / "docs/validation/rare-transfer-gate-20261113" / f"{name}-manifest.json.gz"
        old_cases.extend(json.loads(gzip.decompress(path.read_bytes())))
    for key in (lambda row: row["seed"], lambda row: row["inputs"]["alignment.fasta"]):
        present = {key(row) for row in cases}
        if len(present) != len(cases) or present & {key(row) for row in old_cases}:
            raise ValueError("Confirmation overlaps the previous benchmark")
    return cases


def classify(support, existence, direction):
    present, directed = [], []
    for item in support["splits"]:
        n = item["transfer_draws"]
        if n / DRAW_COUNT < existence:
            continue
        split = tuple(map(tuple, item["daughters"]))
        present.append(split)
        directions = item["directions"]
        best, count = directions[0]
        if count / n >= direction and (len(directions) == 1 or count > directions[1][1]):
            directed.append((split, tuple(map(tuple, best))))
    return present, directed


def prediction(row, method, thresholds):
    if method.endswith("_support"):
        source = row["support"][method.removesuffix("_support")]
        if source["status"] != "success" or not source.get("primary_matches"):
            return {"status": source["status"] if source["status"] != "success" else "primary_mismatch"}
        present, directed = classify(source, *thresholds[method[5:-8]])
        any_transfer = bool(present)
    else:
        if method.endswith("_gate"):
            source = select(row["component"], method[5:-5], 2)
        else:
            source = row["ordinary"][method]
        if source["status"] != "success":
            return {"status": source["status"]}
        events = [event for event in source["T_signatures"] if all(json.loads(event)[:2])]
        directed = signatures(events)
        present = [split for split, _ in directed]
        any_transfer = source["any_T"]
    result = {"status": "success", "present": len(present), "directed": len(directed),
              "any_transfer": any_transfer}
    if "plant" in row:
        events = [{"genes": genes, "donor": donor, "recipient": recipient}
                  for _, (genes, donor, recipient) in directed]
        result["label"] = plant_score(row["plant"], {"status": "success", "method": "aioi_DTL", "transfers": events})
        if not method.endswith("_support"):
            result["label"] = source["label"]
        return result
    truth = signatures(row["truth"])
    result["T2"] = counts(Counter(truth), Counter(directed))
    result["presence"] = counts(Counter(split for split, _ in truth), Counter(present))
    truth_splits = {split for split, _ in truth}
    result["directions_on_true_splits"] = sum(split in truth_splits for split, _ in directed)
    result["unresolved_on_true_splits"] = sum(split in truth_splits for split in present) - result["directions_on_true_splits"]
    return result


def rate(a, b):
    return a / b if b else None


def summary(predictions):
    valid = [r for r in predictions if r["status"] == "success"]
    n = len(valid)
    base = {"scheduled": len(predictions), "statuses": dict(Counter(r["status"] for r in predictions)),
            "completed": n, "family_T2_call_rate": rate(sum(r["present"] > 0 for r in valid), n),
            "family_directed_call_rate": rate(sum(r["directed"] > 0 for r in valid), n),
            "family_any_T_call_rate": rate(sum(r["any_transfer"] for r in valid), n),
            "unresolved": sum(r["present"] - r["directed"] for r in valid)}
    if not n:
        return base
    if "label" in valid[0]:
        return base | {"labels": dict(Counter(r["label"] for r in valid))}
    tp, fp, fn = map(sum, zip(*(r["T2"] for r in valid)))
    ep, ef, en = map(sum, zip(*(r["presence"] for r in valid)))
    direction_denominator = sum(r["directions_on_true_splits"] for r in valid)
    return base | {"T2": [tp, fp, fn], "presence": [ep, ef, en],
                   "recall": rate(tp, tp + fn), "precision": rate(tp, tp + fp),
                   "f1": rate(2*tp, 2*tp + fp + fn), "presence_recall": rate(ep, ep + en),
                   "direction_accuracy": rate(tp, direction_denominator),
                   "direction_evaluable": direction_denominator,
                   "unresolved_on_true_splits": sum(r["unresolved_on_true_splits"] for r in valid)}


def grouped(rows):
    groups = defaultdict(list)
    for row in rows:
        cohort = row["cohort"]
        if "plant" in row:
            cohort += "_positive" if row["plant"]["positive"] else "_vertical"
        groups[cohort].append(row)
    return groups


def compare(rows, method, thresholds):
    return summary([prediction(row, method, thresholds) for row in rows])


def preserves(base, candidate):
    return all(candidate[k] is not None and candidate[k] >= base[k] - .02000000001
               for k in ("recall", "f1"))


def calibrate(rows, design):
    groups = grouped(rows)
    reports = {}
    lock = {}
    for model in T_MODELS:
        method = "aioi_" + model
        ordinary = {k: compare(g, method, {}) for k, g in groups.items()}
        grid = []
        for e in design["existence_grid"]:
            for q in design["direction_grid"]:
                results = {k: compare(g, method + "_support", {model: (e, q)}) for k, g in groups.items()}
                complete = all(r["completed"] == r["scheduled"] for r in results.values())
                neg = results["DL"]["family_T2_call_rate"]
                passes = (complete and neg <= ordinary["DL"]["family_T2_call_rate"] - .03
                          and all(preserves(ordinary[k], results[k]) for k in T_MODELS))
                grid.append({"thresholds": [e, q], "passed": passes, "results": results})
        feasible = [r for r in grid if r["passed"]]
        if feasible:
            best = min(feasible, key=lambda r: (r["results"]["DL"]["family_T2_call_rate"],
                        -sum(r["results"][k]["recall"] for k in T_MODELS), *r["thresholds"]))
        else:
            best = {"thresholds": design["diagnostic_thresholds"]}
        lock[model] = {"thresholds": best["thresholds"], "eligible": bool(feasible)}
        reports[model] = {"ordinary": ordinary, "grid": grid}
    return reports, lock


def readout(rows, lock):
    thresholds = {model: rule["thresholds"] for model, rule in lock.items()}
    methods = ["GeneRax_DTL"] + ["aioi_" + model + suffix for model in T_MODELS
                                 for suffix in ("", "_gate", "_support")]
    groups = grouped(rows)
    results = {cohort: {m: compare(group, m, thresholds) for m in methods}
               for cohort, group in groups.items()}
    paired = {}
    if "DL" in groups:
        negatives = groups["DL"] + groups["DLX"]
        for model in T_MODELS:
            method = "aioi_" + model
            values = [[prediction(row, m, thresholds) for m in (method, method + "_support")] for row in negatives]
            deltas = [int(b["present"] > 0)-int(a["present"] > 0) for a, b in values
                      if a["status"] == b["status"] == "success"]
            interval = None
            if deltas:
                rng = np.random.default_rng(131126412)
                interval = np.quantile(rng.choice(deltas, size=(10000, len(deltas))).mean(axis=1), [.025,.975]).tolist()
            paired[model] = {"n": len(deltas), "delta": rate(sum(deltas),len(deltas)), "ci95": interval}
    return results, paired


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("development", "confirmation", "plant"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--generax", required=True, type=Path)
    parser.add_argument("--lock", type=Path)
    args = parser.parse_args()
    design = read(DESIGN)
    binaries = {k: v.resolve() for k, v in (("aioi", args.aioi), ("GeneRax", args.generax))}
    hashes = {k: sha(v) for k, v in binaries.items()}
    work = args.output.resolve()
    if args.phase != "development":
        frozen = read(args.lock)
        if frozen["design_sha256"] != sha(DESIGN) or frozen["binaries"] != hashes:
            raise ValueError("Threshold lock mismatch")
    work.mkdir()
    cases = prepare(work, args.phase, design)
    save(work / "manifest.json", cases)
    rows = []
    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=8) as pool, (work / "rows.jsonl").open("w", buffering=1) as ledger:
        for row in pool.map(lambda case: evaluate(binaries, work, case, args.phase), cases):
            rows.append(row)
            ledger.write(json.dumps(row, allow_nan=False) + "\n")
            if len(rows) % 12 == 0 or len(rows) == len(cases):
                print(f"{len(rows)}/{len(cases)} {args.phase}", flush=True)
    audit = {"phase": args.phase, "platform": platform.platform(), "binaries": hashes,
             "design_sha256": sha(DESIGN), "source_sha256": sha(Path(__file__)),
             "elapsed_seconds": time.monotonic() - started, "manifest_sha256": sha(work / "manifest.json"),
             "rows_sha256": sha(work / "rows.jsonl")}
    if args.phase == "development":
        results, lock = calibrate(rows, design)
        frozen = audit | {"rules": lock}
        save(work / "threshold-lock.json", frozen)
        save(work / "summary.json", {"audit": audit, "lock": lock, "results": results})
    else:
        results, paired = readout(rows, frozen["rules"])
        save(work / "summary.json", {"audit": audit, "lock": frozen["rules"], "results": results, "paired": paired})


if __name__ == "__main__":
    main()
