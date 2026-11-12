"""Replay fixed native states to diagnose loss of known directed transfers."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

from run import execute, native_events, sha, status, t_signature

METHODS = ("DTL", "DTLX")
XS = ("zero", "fitted")
BASELINE = ("DTL", "DTL", "zero")
FULL_X = ("DTLX", "DTLX", "fitted")
RESTORATION = {
    "eta_only": ("DTLX", "DTLX", "zero"),
    "rates_only": ("DTLX", "DTL", "fitted"),
    "tree_only": ("DTL", "DTLX", "fitted"),
    "eta_rates": ("DTLX", "DTL", "zero"),
    "eta_tree": ("DTL", "DTLX", "zero"),
    "rates_tree": ("DTL", "DTL", "fitted"),
}


def native_state(source, family, method):
    folder = source / "runs" / family / ("aioi_" + method)
    document = json.loads((folder / "aioi.run.json").read_text())
    if document["status"] != "success":
        raise ValueError(f"Missing normal-search state: {family} {method}")
    return document


def evaluate(binary, work, inputs, state, fitted_rates, eta):
    (work / "tree.nwk").write_text(state["outputs"]["gene_tree_newick"])
    (work / "rates.json").write_text(json.dumps({
        key: fitted_rates[key] for key in ("duplication", "transfer", "loss")
    }))
    args = [
        str(binary), "evaluate", "--species-tree", str(inputs / "species.nwk"),
        "--gene-tree", str(work / "tree.nwk"), "--alignment", str(inputs / "alignment.fasta"),
        "--mapping", str(inputs / "mapping.tsv"), "--datatype", "dna", "--model", "JC",
        "--parameter-mode", "fixed", "--reconciliation", "DTLX", "--dtl-parameters",
        str(work / "rates.json"), "--x-rate", f"fixed:{eta}", "--threads", "1", "--seed", "0",
        "--root-support", "off", "--event-inference", "off", "--traceback-mode", "viterbi_derivation",
    ]
    timing = execute(args, work)
    observed_status = status(timing)
    raw = (work / "stdout.log").read_text()
    document = json.loads(raw) if raw else {}
    scores = document.get("scores", {})
    t2 = None
    if observed_status == "success" and scores.get("feasible"):
        t2 = native_events(document["outputs"]["reconciliation_document"])["T2"]
    elif observed_status == "infeasible" and scores.get("feasible") is False:
        pass
    elif observed_status in ("success", "infeasible"):
        observed_status = "failed"
    return {"status": observed_status, "scores": scores, "T2": t2, **timing}


def signatures(events):
    return Counter(map(t_signature, events or []))


def diagnose(case, arms, fitted_eta):
    truth = signatures(case["truth"]["T2"])
    before, after = (signatures(arms[key]["T2"]) & truth for key in (BASELINE, FULL_X))
    lost = before - after
    if not lost:
        return None
    rows = []
    for event, count in lost.items():
        restores = {}
        for label, arm in RESTORATION.items():
            calls = signatures(arms[arm]["T2"])
            restores[label] = min(count, calls[event])
        rows.append({"event": event, "lost_count": count, "restores": restores})
    return {"family": case["family"], "cohort": case["cohort"], "eta": fitted_eta, "lost": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", type=Path, required=True)
    args = parser.parse_args()
    source, output, binary = args.source.resolve(), args.output.resolve(), args.aioi.resolve()
    run_info = json.loads((source / "summary.json").read_text())
    if sha(binary) != run_info["hashes"]["aioi"] or sha(source / "manifest.json") != run_info["hashes"]["manifest"]:
        raise ValueError("Input or binary fingerprint differs from the original comparison")
    cases = [case for case in json.loads((source / "manifest.json").read_text()) if case["cohort"] in METHODS]
    if len(cases) != 240:
        raise ValueError("Expected both complete 120-family transfer cohorts")
    work = output / "scratch"
    work.mkdir(parents=True, exist_ok=False)
    diagonals = []
    counts = Counter()
    diagnoses = []
    with (output / "rows.jsonl").open("w", buffering=1) as stream:
        for index, case in enumerate(cases, 1):
            family = case["family"]
            inputs = source / "inputs" / family
            if any(sha(inputs / path) != expected for path, expected in case["inputs"].items()):
                raise ValueError(f"Input inventory differs for {family}")
            states = {method: native_state(source, family, method) for method in METHODS}
            rates = {method: state["model"]["dtl_parameters"] for method, state in states.items()}
            fitted_eta = states["DTLX"]["model"]["eta"]
            arms = {}
            for tree, rate, x in product(METHODS, METHODS, XS):
                eta = 0 if x == "zero" else fitted_eta
                row = evaluate(binary, work, inputs, states[tree], rates[rate], eta)
                row.update(family=family, cohort=case["cohort"], tree=tree, rates=rate, x=x, eta=eta)
                key = tree, rate, x
                if key in (BASELINE, FULL_X):
                    original = states[tree]
                    delta = max(abs(row["scores"][field] - original["scores"][field])
                                for field in ("log_sequence", "log_reconciliation", "objective_value"))
                    old_t2 = native_events(original["outputs"]["reconciliation_document"])["T2"]
                    if row["status"] != "success" or delta > 1e-7 or signatures(old_t2) != signatures(row["T2"]):
                        raise ValueError(f"Archive diagonal mismatch: {family} {key}")
                    row["archive_max_score_diff"] = delta
                    diagonals.append(delta)
                stream.write(json.dumps(row, allow_nan=False) + "\n")
                counts[row["status"]] += 1
                arms[key] = row
            recovered = diagnose(case, arms, fitted_eta)
            if recovered:
                diagnoses.append(recovered)
            if index % 30 == 0:
                print(f"{index}/240 families", flush=True)

    summary = {
        "families": len(cases), "statuses": dict(counts), "diagonals": len(diagonals),
        "max_diagonal_score_diff": max(diagonals), "diagnoses": diagnoses,
        "lost": sum(event["lost_count"] for family in diagnoses for event in family["lost"]),
        "restored": {
            label: sum(event["restores"][label] for family in diagnoses for event in family["lost"])
            for label in RESTORATION
        },
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
