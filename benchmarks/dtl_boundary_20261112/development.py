"""Verify and test a T=0 initialization under one common inference budget."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "yeast_duplication_20261111"))
from compare import execute, make_command, native_splits, sha

CAP = 500_000
TOLERANCE = 1e-7
INPUT_NAMES = ("alignment.fasta", "mapping.tsv", "species.nwk", "initial.nwk")
OBJECTIVE = "objective_value"
RATE_KEYS = ("duplication", "transfer", "loss")


def write_rates(path, run):
    rates = run["model"]["dtl_parameters"]
    assert rates["transfer"] == 0
    path.write_text(json.dumps({name: rates[name] for name in RATE_KEYS}) + "\n")


def counts(run_path, reference):
    pairs = {tuple(sorted((x, y))) for left, right in native_splits(run_path) for x in left for y in right}
    tp = fp = fn = tn = 0
    for a, b, truth in reference:
        predicted = (a, b) in pairs
        tp += truth and predicted
        fp += not truth and predicted
        fn += truth and not predicted
        tn += not truth and not predicted
    return [tp, fp, fn, tn]


def options(argv, key, value):
    argv[argv.index(key) + 1] = str(value)


def checked_extract(zipped, member, dest, expected):
    value = zipped.read(member)
    if hashlib.sha256(value).hexdigest() != expected:
        raise ValueError(f"Input digest mismatch: {member}")
    dest.write_bytes(value)


def probe(binary, case, inputs, archive, status, output):
    family = case["family"]
    path = output / family / "identity"
    path.mkdir(parents=True)
    tree = path / "archived-dl.nwk"
    dl = status["methods"]["aioi_DL"]
    checked_extract(archive, f"results/{family}/aioi_DL/aioi.gene_tree.nwk", tree, dl["gene_tree_sha256"])
    rate_file = path / "rates.json"
    doc = json.loads(archive.read(f"results/{family}/aioi_DL/aioi.run.json"))
    write_rates(rate_file, doc)
    argv = [str(binary), "evaluate", "--species-tree", str(inputs / "species.nwk"),
            "--gene-tree", str(tree), "--mapping", str(inputs / "mapping.tsv"),
            "--alignment", str(inputs / "alignment.fasta"), "--datatype", case["datatype"],
            "--model", case["model"], "--parameter-mode", "fixed", "--reconciliation", "DTL",
            "--dtl-parameters", str(rate_file), "--threads", "1", "--root-support", "off"]
    timing = execute(argv, path)
    assert timing["exit_code"] == 0 and not timing["limit_reason"], (family, timing)
    fixed = json.loads((path / "stdout.log").read_text())
    assert fixed["model"]["dtl_parameters"]["transfer"] == 0
    assert fixed["model"]["reconciliation"] == "DTL"
    assert fixed["solver"]["final_reconciliation_verifier"].startswith("fresh_uncached")
    for key in ("log_sequence", "log_reconciliation", OBJECTIVE):
        assert math.isclose(fixed["scores"][key], doc["scores"][key], rel_tol=0, abs_tol=TOLERANCE)
    return {"family": family, "DL": doc["scores"][OBJECTIVE],
            "DTL_at_zero": fixed["scores"][OBJECTIVE],
            "archived_DTL": status["methods"]["aioi_DTL"]["likelihoods"][-1]}


def stage(binary, case, inputs, path, model, cap, wall_limit, start=None):
    path.mkdir(parents=True)
    argv = make_command(f"aioi_{model}", {"aioi": binary}, case, inputs, path, False)
    options(argv, "--max-evaluations", cap)
    if start is not None:
        tree, doc = start
        options(argv, "--gene-tree", tree)
        write_rates(path / "initial-rates.json", doc)
    timing = execute(argv, path, wall_limit=wall_limit)
    reason = timing["limit_reason"]
    status = reason[0] if reason else {0: "success", 6: "partial"}.get(timing["exit_code"], "failed")
    if timing["wall_seconds"] > wall_limit:
        status = "timeout"
    doc_path = path / "aioi.run.json"
    row = {"argv": argv, "status": status, **timing}
    if status in {"success", "partial"}:
        doc = json.loads(doc_path.read_text())
        assert doc["model"]["reconciliation"] == model and doc["exit_code"] == timing["exit_code"]
        search = doc["search"]
        assert search["evaluations"] <= cap
        evaluation_count = (
            search["evaluations"] + search["final_verification_evaluations"]
            + doc["parameter_diagnostics"]["diagnostic_evaluations"]
        )
        row.update(objective=doc["scores"][OBJECTIVE], evaluations=evaluation_count,
                   transfer=doc["model"]["dtl_parameters"]["transfer"],
                   counts=counts(doc_path, case["reference"]), doc_sha256=sha(doc_path))
        return row, doc
    return row, None


def baseline(binary, case, inputs, out):
    result, _ = stage(binary, case, inputs, out / "baseline", "DTL", CAP - 29, 180)
    return result


def boundary(binary, case, inputs, out):
    first = out / "boundary"
    seed, doc = stage(binary, case, inputs, first, "DL", (CAP - 29) // 4, 180)
    if doc is None:
        return {"status": seed["status"], "boundary": seed}
    remaining_evaluations = CAP - seed["evaluations"] - 29
    remaining_wall = 180 - seed["wall_seconds"]
    result, _ = stage(binary, case, inputs, out / "continuation", "DTL", remaining_evaluations,
                      remaining_wall, (first / "aioi.gene_tree.nwk", doc))
    if "objective" in result:
        assert result["objective"] >= seed["objective"] - TOLERANCE, case["family"]
        result["evaluations"] += seed["evaluations"]
        assert result["evaluations"] <= CAP
    for key in ("wall_seconds", "cpu_seconds"):
        result[key] += seed[key]
    result["peak_rss_bytes"] = max(seed["peak_rss_bytes"], result["peak_rss_bytes"])
    result["boundary"] = seed
    return result


def evaluate(binary, case, inputs, out):
    order = [baseline, boundary]
    random.Random("boundary-20261112-" + case["family"]).shuffle(order)
    row = {"family": case["family"]}
    for arm in order:
        row[arm.__name__] = arm(binary, case, inputs, out)
    return row


def summarize(rows, verified):
    common = [row for row in rows if all(row[k]["status"] == "success" for k in ("baseline", "boundary"))]
    improved = [r["family"] for r in common if r["boundary"]["objective"] > r["baseline"]["objective"] + TOLERANCE]
    worse = [r["family"] for r in common if r["boundary"]["objective"] < r["baseline"]["objective"] - TOLERANCE]
    recovered = sorted(set(improved) & {v["family"] for v in verified})
    report = {"families": len(rows), "common_success": len(common), "verified_misses": verified,
              "objective_improved": improved, "objective_worse": worse, "verified_misses_improved": recovered}
    for key in ("baseline", "boundary"):
        totals = list(map(sum, zip(*(r[key]["counts"] for r in common))))
        tp, fp, fn, tn = totals
        report[key] = {"status": dict(Counter(r[key]["status"] for r in rows)),
                       "counts": totals, "f1": 2 * tp / (2 * tp + fp + fn),
                       **{name: statistics.median(r[key][name] for r in common)
                          for name in ("wall_seconds", "cpu_seconds", "peak_rss_bytes", "evaluations")}}
    for name in ("wall_seconds", "cpu_seconds"):
        report["paired_median_" + name + "_ratio"] = statistics.median(
            r["boundary"][name] / r["baseline"][name] for r in common
        )
    report["advance"] = (
        len(recovered) >= 2 and report["boundary"]["f1"] >= report["baseline"]["f1"] - .01
        and report["boundary"]["status"].get("success", 0) >= report["baseline"]["status"].get("success", 0)
        and report["paired_median_cpu_seconds_ratio"] <= 1.25
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    args = parser.parse_args()
    output, binary = args.output.resolve(), args.aioi.resolve()
    output.mkdir()
    design = HERE / "design.json"
    assert sha(binary) == json.loads(design.read_text())["baseline_aioi_sha256"]
    archive_audit = json.loads(args.archive.with_name("execution-audit.json").read_text())
    assert sha(args.archive) == archive_audit["sha256"]
    inputs = output / "inputs"
    with ZipFile(args.archive) as archive:
        cases = json.loads(archive.read("manifest.json"))["cases"]
        status = {row["family"]: row for row in map(json.loads, archive.read("results.jsonl").splitlines())}
        assert len(cases) == len(status) == 158
        for case in cases:
            family = case["family"]
            path = inputs / family
            path.mkdir(parents=True)
            for name in INPUT_NAMES:
                checked_extract(archive, f"inputs/{family}/{name}", path / name, case["inputs"][name])
        selected = [case for case in cases
                    if status[case["family"]]["methods"]["aioi_DL"]["likelihoods"][-1]
                    > status[case["family"]]["methods"]["aioi_DTL"]["likelihoods"][-1] + TOLERANCE]
        verified = [probe(binary, c, inputs / c["family"], archive, status[c["family"]], output) for c in selected]
    (output / "identity.json").write_text(json.dumps(verified, indent=2) + "\n")
    print(f"Verified {len(verified)} T=0 boundary counterexamples", flush=True)
    if len(verified) < 2:
        return
    with ThreadPoolExecutor(max_workers=4) as pool, (output / "rows.jsonl").open("w", buffering=1) as stream:
        rows = []
        for row in pool.map(lambda case: evaluate(binary, case, inputs / case["family"], output / case["family"]), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
            if len(rows) % 25 == 0:
                print(f"{len(rows)}/158 families finished", flush=True)
    report = summarize(rows, verified)
    report["provenance"] = {"design_sha256": sha(design), "script_sha256": sha(Path(__file__)),
                            "binary_sha256": sha(binary), "input_archive_sha256": sha(args.archive)}
    (output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
