#!/usr/bin/env python3
"""Development-only audit of a completed fair_compare panel.

Run after all timed inference and builds have ended. This program also starts
fresh fixed-state evaluations, outside the comparison's timing measurements.
Dependencies (NumPy/SciPy, DendroPy, jsonschema) are development-only.
Original panel/cache files are read-only; every replay has a new directory.
"""
from collections import Counter, defaultdict
import argparse
import inspect
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as fair
from trees import parse
import dendropy
from dendropy.calculate import treecompare
import jsonschema
import numpy as np
from scipy.special import gammainc, gammaincinv, logsumexp

SCORE_TOL = 1e-7
SEQUENCE_TOL = 1e-6
GAMMA_TOL = 1e-8
STATUSES = {"success", "partial", "timeout", "failed", "late-output",
            "missing", "unavailable", "cache-error", "output-error"}
DNA = {"A": 1, "C": 2, "G": 4, "T": 8, "R": 5, "Y": 10,
       "S": 6, "W": 9, "K": 12, "M": 3, "B": 14, "D": 13,
       "H": 11, "V": 7, "N": 15, "?": 15, "-": 15}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fasta(path):
    sequences, label = {}, None
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            label = line[1:].strip()
            require(label and label not in sequences, "Empty/duplicate FASTA label")
            sequences[label] = ""
        else:
            require(label is not None, "FASTA sequence before header")
            sequences[label] += "".join(line.split()).upper()
    lengths = {len(v) for v in sequences.values()}
    require(sequences and len(lengths) == 1 and min(lengths) > 0, "Invalid alignment lengths")
    require(all(set(v) <= DNA.keys() for v in sequences.values()), "Unsupported DNA character")
    return sequences


def dna_q(model):
    """Independently reconstruct JC/HKY/GTR; HKY uses kappa for AG and CT."""
    base = model["substitution"].split("+", 1)[0]
    require(base in ("JC", "HKY", "GTR"), "Independent oracle supports DNA JC/HKY/GTR only")
    pi = np.asarray(model["frequencies"], dtype=float)
    require(pi.shape == (4,) and np.all(pi > 0) and abs(float(pi.sum()) - 1) < 1e-10,
            "Invalid DNA frequencies")
    if base == "JC":
        require(np.max(abs(pi - .25)) < 1e-12, "JC frequencies are not uniform")
    exchange = np.asarray(model["exchangeabilities"], dtype=float)
    if base == "GTR":
        require(exchange.shape == (6,) and np.all(exchange > 0), "Invalid GTR exchangeabilities")
    kappa = float(model["kappa"]) if base == "HKY" else 1.
    require(math.isfinite(kappa) and kappa > 0, "Invalid HKY kappa")
    q, pair = np.zeros((4, 4)), 0
    for i in range(4):
        for j in range(i + 1, 4):
            rate = (exchange[pair] if base == "GTR" else
                    kappa if base == "HKY" and (i, j) in ((0, 2), (1, 3)) else 1.)
            q[i, j], q[j, i] = rate * pi[j], rate * pi[i]
            pair += 1
    q -= np.diag(q.sum(axis=1))
    q /= -float(pi @ q.diagonal())
    return pi, q


def category_error(model):
    """Independent gamma bin means and +I rescaling, including weight-zero I."""
    text = model["substitution"]
    match = re.search(r"\+G([0-9]+)(?:\+|$)", text)
    if "+G" in text:
        require(match is not None, "Unrecognized gamma category count")
        count = int(match[1])
        shape = float(model["gamma_shape"])
        require(count > 0 and math.isfinite(shape) and shape > 0, "Invalid gamma model")
        bins = np.r_[0., gammaincinv(shape, np.arange(1, count) / count), np.inf]
        rates = count * np.diff(gammainc(shape + 1, bins))
        weights = np.full(count, 1. / count)
    else:
        rates, weights = np.ones(1), np.ones(1)
    invariant = float(model["invariant_fraction"])
    require(0 <= invariant < 1, "Invalid invariant fraction")
    if "+I" in text:
        rates = np.r_[0., rates / (1 - invariant)]
        weights = np.r_[invariant, weights * (1 - invariant)]
    else:
        require(invariant == 0, "Invariant fraction without +I")
    saved_rates = np.asarray(model["category_rates"], dtype=float)
    saved_weights = np.asarray(model["category_weights"], dtype=float)
    require(saved_rates.shape == rates.shape and saved_weights.shape == weights.shape,
            "Category dimensions disagree")
    require(np.all(np.isfinite(saved_rates)) and np.all(saved_rates >= 0) and
            np.all(np.isfinite(saved_weights)) and np.all(saved_weights >= 0), "Invalid category values")
    require(abs(float(saved_weights.sum()) - 1) < 1e-10, "Category weights do not sum to one")
    return max(float(np.max(abs(rates - saved_rates))), float(np.max(abs(weights - saved_weights))))


def likelihood(tree_path, alignment, model):
    """Independent spectral transitions and site-scaled four-state pruning.

    IUPAC observations are indicator vectors. An invariant category has exactly
    rate zero, hence exact identity transitions; impossible sites contribute
    -infinity for that category before the mixture's logsumexp.
    """
    pi, q = dna_q(model)
    rootpi = np.sqrt(pi)
    eigen, basis = np.linalg.eigh(rootpi[:, None] * q / rootpi[None, :])
    require(abs(float(eigen[-1])) < 1e-10, "No stationary eigenvalue")
    eigen[-1] = 0.
    nodes, root = parse(Path(tree_path).read_text())
    tips = {n["label"] for n in nodes if not n["children"]}
    require(tips == set(alignment), "Tree/alignment labels disagree")
    sites = len(next(iter(alignment.values())))
    leaves = {label: np.asarray([[float(DNA[base] & (1 << state) != 0)
                                 for state in range(4)] for base in seq])
              for label, seq in alignment.items()}
    logs = []
    for rate, weight in zip(model["category_rates"], model["category_weights"]):
        if weight == 0:
            continue

        def visit(node_id):
            node = nodes[node_id]
            if not node["children"]:
                return leaves[node["label"]], np.zeros(sites)
            clv, scale = np.ones((sites, 4)), np.zeros(sites)
            for child in node["children"]:
                values, offsets = visit(child)
                length = nodes[child]["length"] * rate
                if length == 0:
                    transition = np.eye(4)
                else:
                    transition = (basis * np.exp(eigen * length)) @ basis.T
                    transition *= rootpi[None, :] / rootpi[:, None]
                    require(float(transition.min()) > -1e-11, "Invalid transition probability")
                    transition = np.maximum(transition, 0)
                clv *= values @ transition.T
                scale += offsets
            norm = clv.max(axis=1)
            safe = np.where(norm > 0, norm, 1.)
            scale += np.log(safe)
            scale[norm == 0] = -np.inf
            return clv / safe[:, None], scale

        values, offset = visit(root)
        with np.errstate(divide="ignore"):
            logs.append(np.log(values @ pi) + offset + math.log(weight))
    require(logs, "No nonzero mixture weight")
    result = float(logsumexp(np.asarray(logs), axis=0).sum())
    require(math.isfinite(result), "Independent likelihood is not finite")
    return result


def independent_rf(truth, estimate, rooted):
    namespace = dendropy.TaxonNamespace()
    options = dict(schema="newick", taxon_namespace=namespace, preserve_underscores=True,
                   rooting="force-rooted" if rooted else "force-unrooted")
    a, b = [dendropy.Tree.get(path=str(p), **options) for p in (truth, estimate)]
    require({n.taxon.label for n in a.leaf_node_iter()} ==
            {n.taxon.label for n in b.leaf_node_iter()}, "RF taxon sets disagree")
    return treecompare.symmetric_difference(a, b), len(list(a.leaf_node_iter()))


def emitted_contract(folder, method, config, substitution):
    # The clean baseline helper has a three-argument JC-only interface. A
    # recorded extension may add an explicit fourth substitution argument.
    if len(inspect.signature(fair.outputs).parameters) >= 4:
        return fair.outputs(folder, method, config, substitution)
    require(substitution == "JC", "This fair_compare version cannot certify non-JC execution")
    return fair.outputs(folder, method, config)


def fresh_replay(row, data, engine, record, work, index, timeout):
    folder = work / (f"{index:05d}-" + row["key"])
    folder.mkdir()
    model = record["model"]
    rates = folder / "rates.json"
    fair.dump(rates, {name: model["dtl_parameters"][name]
                      for name in ("duplication", "transfer", "loss")})
    command = [engine["path"], "evaluate", "--parameter-mode", "fixed", "--datatype", "dna",
               "--model", model["substitution"], "--species-tree", data["paths"]["species"],
               "--gene-tree", row["tree_path"], "--alignment", data["paths"]["alignment"],
               "--mapping", data["paths"]["mapping"], "--reconciliation", model["reconciliation"],
               "--dtl-parameters", str(rates), "--origin", model["origin"]["mode"],
               "--ascertainment", model["ascertainment"], "--prefix", str(folder / "aioi")]
    if model["reconciliation"] == "DTLX":
        command += ["--x-rate", "fixed:" + format(model["eta"], ".17g")]
    base = model["substitution"].split("+", 1)[0]
    if base != "JC":
        command += ["--frequencies", ",".join(format(v, ".17g") for v in model["frequencies"])]
    if base == "HKY":
        command += ["--kappa", format(model["kappa"], ".17g")]
    if base == "GTR":
        command += ["--exchangeabilities", ",".join(format(v, ".17g") for v in model["exchangeabilities"])]
    if "+G" in model["substitution"]:
        command += ["--gamma-shape", format(model["gamma_shape"], ".17g")]
    if "+I" in model["substitution"]:
        command += ["--invariant-fraction", format(model["invariant_fraction"], ".17g")]
    # Fair panels currently use the complete-observation assumption. Preserve
    # an explicit quality file when a registered panel contains one.
    quality = record["inputs"].get("species_quality")
    if quality is not None:
        command += ["--species-quality", quality["path"]]
    fair.dump(folder / "command.json", command)
    receipt = dict(dataset=row["dataset"], method=row["method"], key=row["key"], command=command,
                   executable_sha256=fair.sha(engine["path"]), original_status=row["status"],
                   timeout_seconds=timeout, timing_role="untimed-scientific-audit-not-inference-benchmark")
    start = time.monotonic()
    try:
        completed = subprocess.run(command, check=False, text=True, capture_output=True,
                                   timeout=timeout, env=dict(os.environ, **fair.OVERRIDES))
        stdout, stderr = completed.stdout, completed.stderr
        receipt.update(exit_code=completed.returncode, status="completed")
    except subprocess.TimeoutExpired as error:
        stdout, stderr = error.stdout or "", error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode(errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode(errors="replace")
        receipt.update(exit_code=None, status="timeout")
    receipt["wall_seconds"] = time.monotonic() - start
    (folder / "stdout.log").write_text(stdout)
    (folder / "stderr.log").write_text(stderr)
    fair.dump(folder / "receipt.json", receipt)
    require(receipt["exit_code"] == 0, f"Fresh replay failed: {folder}")
    fresh = json.loads(stdout)
    jsonschema.validate(fresh, fair.read(ROOT / "schemas/run.schema.json"))
    differences = {field: abs(fresh["scores"][field] - record["scores"][field]) for field in
                   ("log_sequence", "log_reconciliation", "log_ascertainment_correction",
                    "log_parameter_prior", "objective_value")}
    receipt["absolute_errors"] = differences
    fair.dump(folder / "receipt.json", receipt)
    require(all(math.isfinite(v) and v < SCORE_TOL for v in differences.values()),
            f"Fresh-state score mismatch: {folder}: {differences}")
    return max(differences.values())


def audit(panel, output):
    require(not output.exists(), "Preserve the previous audit output; choose a new --output")
    work = output.with_name(output.stem + "-work")
    require(not work.exists(), "Preserve previous replay work; choose a new --output")
    require(not output.with_name(output.stem + "-inventory.json").exists(), "Preserve previous replay inventory")
    output.parent.mkdir(parents=True, exist_ok=True)
    work.mkdir()
    protocol, rows = [fair.read(panel / name) for name in ("protocol.json", "results.json")]
    config = protocol["config"]
    data = {d["id"]: d for d in protocol["datasets"]}
    require(data and config["repetitions"] >= 1, "An audit panel must contain datasets and repetitions")
    planned = {(d, m, rep) for d in data for m in fair.METHODS for rep in range(config["repetitions"])}
    observed = [(r["dataset"], r["method"], r["repetition"]) for r in rows]
    counts, maximum, failures, checked_rows = Counter(), defaultdict(float), [], []
    statuses = Counter(r["status"] for r in rows)
    statuses_by_method = {m: dict(Counter(r["status"] for r in rows if r["method"] == m)) for m in fair.METHODS}
    result = dict(status="incomplete", panel=str(panel), expected_rows=len(planned), actual_rows=len(rows),
                  datasets=len(data), families=len({d["family"] for d in data.values()}),
                  methods=list(fair.METHODS), statuses=dict(statuses), statuses_by_method=statuses_by_method,
                  reused=sum(bool(r.get("reused")) for r in rows),
                  missing_slots=[list(v) for v in sorted(planned - set(observed))],
                  unexpected_slots=[list(v) for v in sorted(set(observed) - planned)],
                  duplicate_slots=[list(v) for v, n in Counter(observed).items() if n > 1],
                  non_success_rows=[{k: r.get(k) for k in ("dataset", "family", "method", "repetition",
                                    "status", "key", "folder", "error", "stop_reason", "wall_seconds")}
                                    for r in rows if r["status"] != "success"],
                  limits=dict(wall_seconds=config["budget_seconds"], total_evaluations=config["aioi_total_cap"],
                              note="Equal ceilings do not match consumed time/CPU/evaluation counts"),
                  tolerances=dict(scores=SCORE_TOL, independent_sequence=SEQUENCE_TOL, gamma=GAMMA_TOL),
                  protocol_sha256=fair.sha(panel / "protocol.json"), results_sha256=fair.sha(panel / "results.json"),
                  script_sha256=fair.sha(__file__), fair_compare_sha256=fair.sha(fair.__file__),
                  checks={}, maximum_absolute_errors={}, failures=failures, row_audits=checked_rows)

    def checkpoint():
        result.update(checks=dict(counts), maximum_absolute_errors=dict(maximum))
        fair.dump(output, result)

    checkpoint()
    if result["missing_slots"] or result["unexpected_slots"] or result["duplicate_slots"]:
        failures.append(dict(scope="panel", error="Planned five-method row inventory mismatch"))
    require(len(data) == len(protocol["datasets"]), "Duplicate protocol dataset IDs")
    try:
        require(protocol["source_sha256"] == fair.sha(fair.__file__), "Comparison driver changed since panel execution")
        for name, digest in protocol["analysis_sha256"].items():
            require(fair.sha(ROOT / "benchmarks/generax" / name) == digest, "Analysis source changed: " + name)
        require(fair.datasets(config) == protocol["datasets"], "Frozen dataset definitions/inputs changed")
        for engine in protocol["engines"].values():
            require(fair.engine(Path(engine["path"])) == engine, "Engine/library inventory changed")
        counts["frozen_protocol_inputs_engines"] += 1
    except Exception as error:
        failures.append(dict(scope="protocol", error=str(error)))
        result["status"] = "fail"
        checkpoint()
        return result
    schema = fair.read(ROOT / "schemas/run.schema.json")
    sequence_cache = {}
    for index, row in enumerate(rows):
        item = {k: row.get(k) for k in ("dataset", "method", "repetition", "key", "status")}
        item["audit_status"] = "incomplete"
        checked_rows.append(item)
        try:
            require(row["status"] in STATUSES, "Unknown inference status")
            require((row["dataset"], row["method"], row["repetition"]) in planned, "Unplanned row")
            d = data[row["dataset"]]
            require(row["family"] == d["family"], "Dataset family mismatch")
            engine = protocol["engines"][row["method"].split("_")[0]]
            if row["status"] == "unavailable":
                require(not engine["available"] and row.get("metrics") is None, "Invalid unavailable row")
                counts["explicit_unavailable_no_output"] += 1
                item["audit_status"] = "pass-no-execution"
                continue
            require(engine["available"], "Executed row with unavailable engine")
            key = fair.identity(d, row["method"], engine, config, protocol["host"], row["repetition"])
            require(row["key"] == fair.digest(key), "Exact execution key mismatch")
            counts["exact_execution_keys"] += 1
            if row["status"] == "missing":
                require(row.get("metrics") is None, "Missing row has metrics")
                counts["explicit_missing_no_output"] += 1
                item["audit_status"] = "pass-no-execution"
                continue
            require(row["status"] != "cache-error", "Panel records a cache integrity error")
            folder = Path(row["folder"])
            entry = fair.cached(folder, key)
            args = fair.read(folder / "command.json")
            expected = fair.command(d, row["method"], Path(engine["path"]), config, folder)
            if row["method"].startswith("GeneRax"):
                mapping_path = folder.parent.parent / "inputs" / row["key"] / "mapping.link"
                expected[expected.index("--families") + 1] = str(mapping_path.with_name("families.txt"))
                require((folder / "input-config/mapping.link").read_text() == d["mapping_link"], "GeneRax mapping changed")
                require((folder / "input-config/families.txt").read_text() == fair.families_text(d, mapping_path),
                        "GeneRax family config changed")
            require(args == expected, "Recorded command differs from registered command")
            for field, value in entry["measurement"].items():
                if field == "status":
                    continue
                require(row.get(field) == value, "Measurement field mismatch: " + field)
            expected_status = entry["measurement"]["status"]
            if expected_status in ("success", "partial") and not entry["measurement"]["finished_before_deadline"]:
                expected_status = "late-output"
            require(row["status"] == expected_status, "Inference status changed after measurement")
            counts["complete_output_inventory_command_measurement"] += 1
            if row["status"] not in ("success", "partial"):
                require(row.get("metrics") is None, "Ineligible failed/late/killed output has metrics")
                counts["explicit_non_success_no_output"] += 1
                item["audit_status"] = "pass-no-eligible-output"
                continue
            require(row.get("metrics") is not None, "Eligible completed row is missing metrics")
            contract = emitted_contract(folder, row["method"], config, d.get("model", "JC"))
            for field, value in contract.items():
                require(row.get(field) == value, "Emitted output contract mismatch: " + field)
            tree = Path(row["tree_path"])
            require(fair.sha(tree) == row["tree_sha256"], "Final tree hash mismatch")
            for rooted, field in ((False, "unrooted_rf"), (True, "rooted_rf")):
                distance, genes = independent_rf(d["paths"]["truth"], tree, rooted)
                require(distance == row["metrics"][field], "Independent RF mismatch: " + field)
                denominator = 2 * (genes - (2 if rooted else 3))
                require(denominator > 0 and abs(distance / denominator - row["metrics"][field + "_normalized"]) < 1e-14,
                        "Independent normalized RF mismatch")
                counts["independent_RF"] += 1
            if row["method"].startswith("GeneRax"):
                checkpoints = list(folder.glob("generax/gene_optimization_*/checkpoints/family"))
                require(checkpoints, "No saved GeneRax fitted model")
                latest = max(checkpoints, key=lambda p: int(p.parent.parent.name.rsplit("_", 1)[1]))
                saved_model = latest.read_text().splitlines()[1]
                substitution = d.get("model", "JC")
                expected_base = substitution.split("+", 1)[0]
                require(saved_model.startswith(expected_base), "GeneRax saved substitution differs")
                gamma = re.search(r"\+G([0-9]+)(?:\+|$)", substitution)
                saved_gamma = re.search(r"\+G([0-9]+)m\{([^}]+)\}", saved_model)
                require(bool(gamma) == bool(saved_gamma), "GeneRax saved gamma model differs")
                if gamma:
                    require(gamma[1] == saved_gamma[1] and float(saved_gamma[2]) > 0,
                            "GeneRax saved gamma bins/shape differ")
                require(("+I" in substitution) == ("+I" in saved_model), "GeneRax saved invariant model differs")
                item["saved_GeneRax_model"] = saved_model
                counts["external_saved_model_rate_contract"] += 1
                item["audit_status"] = "pass"
                continue
            record = fair.read(folder / "aioi.run.json")
            jsonschema.validate(record, schema)
            require(record["exit_code"] == (0 if row["status"] == "success" else 6), "Native exit status mismatch")
            require(record["outputs"]["gene_tree_newick"].strip() == tree.read_text().strip(), "Run-record/tree mismatch")
            scores = record["scores"]
            require(all(math.isfinite(scores[k]) for k in ("log_sequence", "log_reconciliation",
                                                          "log_parameter_prior", "objective_value")), "Nonfinite final score")
            require(abs(scores["log_sequence"] + scores["log_reconciliation"] +
                        scores["log_parameter_prior"] - scores["objective_value"]) < SCORE_TOL, "Final score terms disagree")
            require(scores["log_parameter_prior"] == 0, "Five-method ML panel contains a prior")
            trace = [json.loads(line) for line in (folder / "aioi.search.jsonl").read_text().splitlines() if line.strip()]
            require(trace and all(t["objective"] is not None and math.isfinite(t["objective"]) for t in trace),
                    "Empty/nonfinite search trace")
            require(all(b["objective"] >= a["objective"] - SCORE_TOL and b["evaluation"] >= a["evaluation"]
                        for a, b in zip(trace, trace[1:])), "Nonmonotone search trace")
            search = record["search"]
            require(all(0 <= t["evaluation"] <= search["evaluations"] for t in trace), "Trace evaluations exceed returned count")
            require(abs(trace[-1]["objective"] - scores["objective_value"]) < SCORE_TOL, "Trace/final score mismatch")
            require(search["final_verification_evaluations"] == 1, "Missing independent final verifier")
            count = search["evaluations"] + search["final_verification_evaluations"] + (record["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
            require(count == row["counted_evaluations"] <= config["aioi_total_cap"], "Counted evaluation cap violated")
            require(abs(record["final_reconciliation_log_difference"]) < SCORE_TOL, "Dense final reconciliation mismatch")
            maximum["final_dense_reconciliation"] = max(maximum["final_dense_reconciliation"], abs(record["final_reconciliation_log_difference"]))
            counts["native_schema_budget_trace_final_dense"] += 1
            model = record["model"]
            require(model["datatype"] == "dna", "Independent pruning currently covers DNA panels only")
            gamma_difference = category_error(model)
            require(gamma_difference < GAMMA_TOL, "Independent gamma/invariant categories disagree")
            maximum["gamma_invariant_categories"] = max(maximum["gamma_invariant_categories"], gamma_difference)
            counts["independent_gamma_invariant_categories"] += 1
            signature = (fair.sha(d["paths"]["alignment"]), fair.sha(tree), fair.digest(model))
            if signature not in sequence_cache:
                sequence_cache[signature] = likelihood(tree, fasta(d["paths"]["alignment"]), model)
            difference = abs(sequence_cache[signature] - scores["log_sequence"])
            maximum["independent_DNA_pruning"] = max(maximum["independent_DNA_pruning"], difference)
            require(difference < SEQUENCE_TOL, "Independent DNA log-likelihood mismatch")
            counts["independent_DNA_pruning"] += 1
            # Every completed native row is replayed, including explicit exit-6
            # partial estimates; failed/timeout rows remain in the denominator.
            require(model["dtl_mode"] == "undated" and record["undated_branch_model"] == "constant",
                    "Fixed-state replay supports registered constant-undated panels only")
            replay_difference = fresh_replay(row, d, engine, record, work, index, max(120., 2 * config["budget_seconds"]))
            maximum["fresh_fixed_state"] = max(maximum["fresh_fixed_state"], replay_difference)
            counts["fresh_fixed_final_state"] += 1
            item.update(audit_status="pass", sequence_absolute_error=difference, fresh_state_absolute_error=replay_difference)
        except Exception as error:
            item.update(audit_status="fail", error=str(error))
            failures.append(dict(scope="row", dataset=row.get("dataset"), method=row.get("method"),
                                 repetition=row.get("repetition"), error=str(error)))
        finally:
            checkpoint()
    inventory_path = output.with_name(output.stem + "-inventory.json")
    fair.dump(inventory_path, fair.inventory(work))
    result.update(status="fail" if failures else "pass", replay_work=str(work),
                  replay_inventory=str(inventory_path), replay_inventory_sha256=fair.sha(inventory_path),
                  completed_native_expected=sum(r["method"].startswith("aioi") and r["status"] in ("success", "partial") for r in rows),
                  eligible_rows=sum(r.get("metrics") is not None for r in rows),
                  execution_coverage_note="Missing/unavailable slots are explicit; no output or accuracy is invented.")
    try:
        require(fair.sha(panel / "protocol.json") == result["protocol_sha256"] and
                fair.sha(panel / "results.json") == result["results_sha256"], "Panel changed during audit")
        require(fair.datasets(config) == protocol["datasets"], "Inputs changed during audit")
        for engine in protocol["engines"].values():
            require(fair.engine(Path(engine["path"])) == engine, "Engine/libraries changed during audit")
        counts["post_audit_inputs_engines_unchanged"] += 1
    except Exception as error:
        failures.append(dict(scope="post-audit", error=str(error)))
        result["status"] = "fail"
    checkpoint()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.panel.resolve(), args.output.resolve())
    print(json.dumps({k: result[k] for k in ("status", "expected_rows", "actual_rows", "statuses", "checks", "maximum_absolute_errors", "failures")}, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
