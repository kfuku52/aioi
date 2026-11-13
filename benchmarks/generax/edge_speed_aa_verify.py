#!/usr/bin/env python3
"""Independent Pade pruning and Gamma validation of every emitted AA state."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import jsonschema
import numpy as np
from scipy.linalg import expm
from scipy.special import gammainc, gammaincinv, logsumexp
from trees import parse

ORDER = "ARNDCQEGHILKMFPSTWYV"


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fasta(path):
    values = {}
    for line in path.read_text().splitlines():
        if line.startswith(">"):
            name = line[1:]
            values[name] = ""
        else:
            values[name] += line.strip()
    return values


def independent(tree, alignment, model):
    pi = np.array(model["frequencies"])
    states = len(pi)
    q = np.zeros((states, states))
    index = 0
    for i in range(states):
        for j in range(i + 1, states):
            base = model["substitution"].split("+", 1)[0]
            if base == "JC":
                rate = 1.0
            elif base == "HKY":
                rate = model["kappa"] if (i, j) in ((0, 2), (1, 3)) else 1.0
            else:
                rate = model["exchangeabilities"][index]
            index += 1
            q[i, j], q[j, i] = rate*pi[j], rate*pi[i]
    q -= np.diag(q.sum(axis=1))
    q /= -pi@q.diagonal()
    nodes, root = parse(tree)
    sites = len(next(iter(alignment.values())))
    order = ORDER if states == 20 else "ACGT"
    alphabet = {c: {c} for c in order}
    if states == 20:
        alphabet.update(B=set("DN"), Z=set("EQ"), J=set("IL"), X=set(order))
    else:
        alphabet.update({c: set(v) for c, v in {
            "U":"T", "R":"AG", "Y":"CT", "S":"CG", "W":"AT", "K":"GT", "M":"AC",
            "B":"CGT", "D":"AGT", "H":"ACT", "V":"ACG", "N":order, "X":order,
        }.items()})
    alphabet.update({"?": set(order), "-": set(order)})
    tips = {name: np.array([[float(c in alphabet[base]) for c in order] for base in text])
            for name, text in alignment.items()}
    categories = []
    for rate, weight in zip(model["category_rates"], model["category_weights"]):
        if weight == 0:
            continue
        def visit(i):
            node = nodes[i]
            if not node["children"]:
                return tips[node["label"]], np.zeros(sites)
            values, scales = np.ones((sites, states)), np.zeros(sites)
            for child in node["children"]:
                partial, scale = visit(child)
                transition = expm(q*nodes[child]["length"]*rate)
                assert transition.min() > -1e-13
                values *= partial@np.maximum(transition, 0).T
                scales += scale
            maximum = values.max(axis=1)
            with np.errstate(divide="ignore"):
                scales += np.log(maximum)
            return values/np.where(maximum > 0, maximum, 1)[:, None], scales
        values, scales = visit(root)
        with np.errstate(divide="ignore"):
            categories.append(np.log(values@pi) + scales + np.log(weight))
    return float(logsumexp(np.array(categories), axis=0).sum())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--publication", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--glob", default="pair-*")
    parser.add_argument("--expected-rows", type=int, default=288)
    parser.add_argument("--repetitions", type=int, default=5)
    args = parser.parse_args()
    schema = read(args.publication / "schemas/run.schema.json")
    checks, statuses, maximum = collections.Counter(), collections.Counter(), collections.defaultdict(float)
    unique, failures = {}, []
    for cell in sorted(args.base.glob(args.glob)):
        protocol = read(cell / "protocol.json")
        assert protocol["repetitions"] == args.repetitions and protocol["warmups"] == 1
        assert protocol["external_watchdog_seconds"] == 600
        for name, digest in protocol["input_sha256"].items():
            path = Path(name)
            assert sha(args.inputs / path.parent.name / path.name) == digest
            checks["registered_input_hashes"] += 1
        for row in read(cell / "samples.json"):
            statuses[row["status"]] += 1
            if row["status"] != "success":
                checks["explicit_ineligible_rows"] += 1
                continue
            try:
                folder = cell / Path(row["folder"]).name
                record = read(folder / "aioi.run.json")
                jsonschema.validate(record, schema)
                model = record["model"]
                assert model["datatype"] == "aa" and model["substitution"] == row["model"]
                assert model["reconciliation"] == ("DTL" if row["mode"] == "infer" else "none")
                assert model["parameter_mode"] == "ml" and model["criterion"] == "ml"
                assert record["runtime"]["threads"] == 1 and record["scores"]["log_parameter_prior"] == 0
                assert row["exit_code"] == 0 and row["finished_before_deadline"]
                assert not row["resource_fallback"] and row["process_peak_rss_bytes"] > 0
                tree = (folder / "aioi.gene_tree.nwk").read_text()
                if row["mode"] == "infer":
                    assert record["search"]["final_verification_evaluations"] == 1
                    error = abs(record["final_reconciliation_log_difference"])
                    assert error < 1e-7
                    maximum["final_reconciliation_difference"] = max(maximum["final_reconciliation_difference"], error)
                    trace = [json.loads(line) for line in (folder / "aioi.search.jsonl").read_text().splitlines()]
                    assert all(b["objective"] >= a["objective"] - 1e-7 for a, b in zip(trace, trace[1:]))
                    assert abs(trace[-1]["objective"] - record["scores"]["objective_value"]) < 1e-7
                    checks["final_reconciliation_and_monotone_trace"] += 1
                key = hashlib.sha256(json.dumps([row["family"], tree, model], sort_keys=True).encode()).hexdigest()
                if key not in unique:
                    value = independent(tree, fasta(args.inputs / row["family"] / "alignment.fasta"), model)
                    if "+G4+I" in model["substitution"]:
                        alpha, invariant = model["gamma_shape"], model["invariant_fraction"]
                        boundaries = np.r_[0., gammaincinv(alpha, [.25, .5, .75]), np.inf]
                        rates = np.r_[0., 4*np.diff(gammainc(alpha+1, boundaries))/(1-invariant)]
                        weights = np.r_[invariant, np.full(4, (1-invariant)/4)]
                        error = max(float(np.max(abs(rates-model["category_rates"]))),
                                    float(np.max(abs(weights-model["category_weights"]))))
                        assert error < 1e-8
                        maximum["gamma_I_categories"] = max(maximum["gamma_I_categories"], error)
                        checks["independent_gamma_I_states"] += 1
                    unique[key] = value
                    checks["independent_Pade_pruning_states"] += 1
                error = abs(unique[key] - record["scores"]["log_sequence"])
                assert error < 1e-6, error
                maximum["independent_AA_pruning"] = max(maximum["independent_AA_pruning"], error)
                checks["schema_model_resources_independent_sequence_rows"] += 1
            except Exception as error:
                failures.append(dict(cell=cell.name, repetition=row["repetition"], variant=row["variant"], error=repr(error)))
    assert sum(statuses.values()) == args.expected_rows
    result = dict(status="pass" if not failures else "failed", planned_rows=args.expected_rows,
                  statuses=dict(statuses), checks=dict(checks), maximum_differences=dict(maximum), failures=failures,
                  verifier_sha256=sha(Path(__file__)))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2))
    if failures:
        raise SystemExit("Independent AA verification failed")


if __name__ == "__main__":
    main()
