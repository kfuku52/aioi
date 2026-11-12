"""Cross archived normal-search states without a new fit."""
import argparse
from collections import Counter, defaultdict
from io import StringIO
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from Bio import Phylo

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parent
sys.path.insert(0, str(BENCHMARKS / "natural_hgt_20261111"))
from run_pilot import execute
from prepare_pilot import sha


def tree_keys(newick):
    tree = Phylo.read(StringIO(newick), "newick")
    leaves = frozenset(tip.name for tip in tree.get_terminals())
    clades = {
        frozenset(tip.name for tip in node.get_terminals())
        for node in tree.get_nonterminals() if node is not tree.root
    }
    return clades, {
        min(tuple(sorted(clade)), tuple(sorted(leaves - clade)))
        for clade in clades if len(leaves - clade) > 1
    }


def substitution_flags(model):
    options = []
    if model["substitution"].startswith("GTR"):
        for option in ("frequencies", "exchangeabilities"):
            options += [f"--{option}", ",".join(map(str, model[option]))]
    if "+G" in model["substitution"]:
        options += ["--gamma-shape", str(model["gamma_shape"])]
    return options


def transfers(decoder, document, mapping):
    return sorted(
        (sorted(t.donor), sorted(t.recipient), sorted(t.genes))
        for t in decoder.native_history(document, mapping).transfers
    )


def evaluate(args, work, family, state, rates, eta, mapping, decoder):
    for name, text in {
        "current.nwk": state["outputs"]["gene_tree_newick"],
        "rates.json": json.dumps({key: rates[key] for key in ("duplication", "transfer", "loss")}),
    }.items():
        (work / name).write_text(text)
    command = [
        str(args.aioi), "evaluate", "--species-tree", str(work / "species.nwk"),
        "--gene-tree", str(work / "current.nwk"), "--alignment", str(work / "alignment.fasta"),
        "--mapping", str(work / "mapping.tsv"), "--datatype", family["datatype"],
        "--model", family["model"], "--parameter-mode", "fixed", "--reconciliation", "DTLX",
        "--dtl-parameters", str(work / "rates.json"), "--x-rate", f"fixed:{eta}",
        "--threads", "1", "--seed", "0", "--root-support", "off",
        "--traceback-mode", "viterbi_derivation", "--event-inference", "off",
    ] + substitution_flags(state["model"])
    measurement = execute(command, work)
    raw = (work / "stdout.log").read_bytes()
    result = json.loads(raw) if raw else {}
    scores = result.get("scores", {})
    if measurement["exit_code"] == 0 and scores.get("feasible"):
        status = "success"
        events = transfers(decoder, result["outputs"]["reconciliation_document"], mapping)
    elif measurement["exit_code"] == 4 and scores.get("feasible") is False:
        status = "infeasible"
        events = None
    else:
        status = (measurement["limit_reason"] or [
            "partial" if measurement["exit_code"] == 6 else "failed",
        ])[0]
        events = None
    return dict(
        status=status, scores=scores, transfers=events,
        stdout_sha256=hashlib.sha256(raw).hexdigest(),
        stderr=(work / "stderr.log").read_text(), **measurement,
    )


def run(args, manifest, inputs, archived, cohort, rows, decoder):
    for family in manifest["families"]:
        name = family["family"]
        work = args.output / "scratch"
        for filename, digest in family["inputs"].items():
            contents = inputs.read(f"{cohort}/{name}/{filename}")
            if hashlib.sha256(contents).hexdigest() != digest:
                raise ValueError(f"Input digest mismatch for {name}/{filename}")
            (work / filename).write_bytes(contents)
        mapping = json.loads((work / "mapping.json").read_text())
        states = {
            model: json.loads(archived.read(f"{cohort}/{name}/search/aioi_{model}/aioi.run.json"))
            for model in ("DTL", "DTLX")
        }
        keys = {model: tree_keys(state["outputs"]["gene_tree_newick"]) for model, state in states.items()}
        rates = {model: state["model"]["dtl_parameters"] for model, state in states.items()}
        fitted_eta = states["DTLX"]["model"]["eta"]
        for tree, rate, x in product(states, rates, ("zero", "fitted")):
            eta = fitted_eta if x == "fitted" else 0
            row = evaluate(args, work, family, states[tree], rates[rate], eta, mapping, decoder)
            row.update(
                family=name, cohort=cohort, label="positive" if family["recipient_species"] else "vertical",
                tree=tree, rates=rate, rate_values=rates[rate], x=x, eta=eta,
                same_rooted=keys["DTL"][0] == keys["DTLX"][0],
                same_unrooted=keys["DTL"][1] == keys["DTLX"][1],
            )
            if (tree, rate, x) in (("DTL", "DTL", "zero"), ("DTLX", "DTLX", "fitted")):
                expected = states[tree]
                score_diff = {
                    key: row["scores"][key] - expected["scores"][key]
                    for key in ("log_sequence", "log_reconciliation", "objective_value")
                } if row["status"] == "success" else None
                events = transfers(decoder, expected["outputs"]["reconciliation_document"], mapping)
                row["archive_match"] = {
                    "delta": score_diff, "events_equal": row["transfers"] == events,
                    "archive_transfers": events,
                }
            rows.write(json.dumps(row, sort_keys=True) + "\n")
        print(f"{cohort}/{name}: 8 states", flush=True)


def summarize(rows, expected_families=53):
    families = defaultdict(dict)
    for row in rows:
        arm = row["tree"], row["rates"], row["x"]
        key = row["cohort"], row["family"]
        if arm in families[key]:
            raise ValueError(f"Duplicate arm {key} {arm}")
        families[key][arm] = row
    if len(families) != expected_families or any(len(arms) != 8 for arms in families.values()):
        raise ValueError(f"Expected exactly {expected_families} complete eight-arm families")
    diagonal = [row["archive_match"] for row in rows if "archive_match" in row]
    if len(diagonal) != 2 * expected_families or any(not check["events_equal"] or check["delta"] is None for check in diagonal):
        raise ValueError("A native diagonal did not reproduce the archived transfer history")
    max_diff = max(abs(delta) for check in diagonal for delta in check["delta"].values())
    if max_diff > 1e-6:
        raise ValueError(f"Archived diagonal score mismatch: {max_diff}")
    summaries = []
    for (cohort, family), arms in families.items():
        dtl = arms["DTL", "DTL", "zero"]
        dtlx = arms["DTLX", "DTLX", "fitted"]
        if dtl["label"] != "vertical" or dtl["transfers"] or dtlx["transfers"]:
            summaries.append({
                "cohort": cohort, "family": family, "label": dtl["label"],
                "same_unrooted": dtl["same_unrooted"], "same_rooted": dtl["same_rooted"],
                "joint_change": dtlx["scores"]["objective_value"] - dtl["scores"]["objective_value"],
                "arms": [{key: row[key] for key in (
                    "tree", "rates", "rate_values", "x", "eta", "status", "scores", "transfers",
                )} for row in arms.values()],
            })
    return {
        "families": len(families), "rows": len(rows), "statuses": dict(Counter(row["status"] for row in rows)),
        "diagonals": len(diagonal), "max_diagonal_score_diff": max_diff, "families_with_labels_or_transfers": summaries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--study", choices=("pilot", "heldout"), default="pilot")
    args = parser.parse_args()
    args.aioi = args.aioi.resolve()
    args.output = args.output.resolve()
    validation = BENCHMARKS.parent / "docs/validation"
    if args.study == "heldout":
        seal_path = HERE / "heldout-design.json"
        source = validation / "natural-hgt-heldout-controls-20261112"
        inputs_name, evidence_name = "inputs.zip", "run-evidence.zip"
    else:
        seal_path = HERE / "design.json"
        source = validation / "natural-hgt-20261111"
        inputs_name, evidence_name = "pilot-inputs.zip", "pilot-run-evidence.zip"
    seal = json.loads(seal_path.read_text())
    for name, digest in seal["inputs_sha256"].items():
        if sha(source / name) != digest:
            raise ValueError(f"Input archive SHA changed: {name}")
    if sha(args.aioi) != seal["binary_sha256"]:
        raise ValueError("Unexpected aioi SHA")
    (args.output / "scratch").mkdir(parents=True, exist_ok=False)
    rows = args.output / "rows.jsonl"
    with ZipFile(source / inputs_name) as inputs, ZipFile(source / evidence_name) as archived:
        decoder_path = args.output / "scratch" / "metrics.py"
        decoder_path.write_bytes(inputs.read("decoder/metrics.py"))
        spec = importlib.util.spec_from_file_location("natural_hgt_pilot_metrics", decoder_path)
        decoder = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = decoder
        spec.loader.exec_module(decoder)
        with rows.open("w", buffering=1) as handle:
            for cohort in ("grass", "dodder"):
                run(args, json.loads(inputs.read(f"{cohort}/manifest.json")), inputs, archived, cohort, handle, decoder)
    result = [json.loads(line) for line in rows.read_text().splitlines()]
    summary = summarize(result, seal.get("expected_families", 53))
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary["statuses"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
