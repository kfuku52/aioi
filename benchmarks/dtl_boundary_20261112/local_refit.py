"""Measure one additional fixed-tree DTL refit on a locally proposed tree."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics
from zipfile import ZipFile

from development import (CAP, HERE, INPUT_NAMES, OBJECTIVE, TOLERANCE, checked_extract, counts,
                         execute, make_command, options, sha, stage)


def prepare(archive, output):
    assert sha(archive) == json.loads(archive.with_name("execution-audit.json").read_text())["sha256"]
    with ZipFile(archive) as zipped:
        cases = json.loads(zipped.read("manifest.json"))["cases"]
        for case in cases:
            family = case["family"]
            folder = output / "inputs" / family
            folder.mkdir(parents=True)
            for name in INPUT_NAMES:
                checked_extract(zipped, f"inputs/{family}/{name}", folder / name, case["inputs"][name])
    return cases


def status(timing):
    return next(iter(timing["limit_reason"]), {0: "success", 4: "infeasible", 6: "partial"}.get(
        timing["exit_code"], "failed"
    ))


def assess(binary, helper, case, output):
    family = case["family"]
    inputs = output / "inputs" / family
    folder = output / "runs" / family
    ordinary = folder / "ordinary"
    base, _ = stage(binary, case, inputs, ordinary, "DTL", CAP - 29, 180)
    row = {"family": family, "baseline": base, "chosen": "baseline"}
    if base["status"] != "success":
        return row | {"extra_status": "baseline_incomplete"}
    # The upper bound includes every ordered pair of graph nodes as a possible
    # SPR, two NNI per node, and every root of each shortlisted proposal.
    nodes = 2 * case["leaves"] - 1
    proposal_bound = nodes * (nodes + 2) + 4 * (nodes - 2)
    if CAP - base["evaluations"] < proposal_bound + 10_029:
        return row | {"extra_status": "insufficient_evaluations"}
    proposal_dir = folder / "proposal"
    proposal_dir.mkdir()
    command = [str(helper), *(str(inputs / file) for file in ("species.nwk", "mapping.tsv", "alignment.fasta")),
               str(ordinary / "aioi.gene_tree.nwk")]
    if (case["datatype"], case["model"]) != ("aa", "WAG"):
        command.extend((case["datatype"], case["model"]))
    proposal_timing = execute(command, proposal_dir, wall_limit=180 - base["wall_seconds"])
    row["proposal"] = {"argv": command, **proposal_timing}
    if status(proposal_timing) != "success":
        return row | {"extra_status": status(proposal_timing)}
    proposal = json.loads((proposal_dir / "stdout.log").read_text())
    assert proposal["evaluations"] <= proposal_bound
    row["proposal"].update(proposal)
    remaining_wall = 180 - base["wall_seconds"] - proposal_timing["wall_seconds"]
    if remaining_wall <= 0:
        return row | {"extra_status": "timeout"}
    refit_dir = folder / "refit"
    refit_dir.mkdir()
    tree = refit_dir / "proposal.nwk"
    tree.write_text(proposal["tree"] + "\n")
    argv = make_command("aioi_DTL", {"aioi": binary}, case, inputs, refit_dir, True)
    options(argv, "--gene-tree", tree)
    (refit_dir / "initial-rates.json").write_text(json.dumps({"duplication": .1, "transfer": 0, "loss": .1}) + "\n")
    refit = execute(argv, refit_dir, wall_limit=remaining_wall)
    row["refit"] = {"argv": argv, **refit}
    row["extra_status"] = status(refit)
    for key in ("wall_seconds", "cpu_seconds"):
        row[key] = base[key] + proposal_timing[key] + refit[key]
    row["peak_rss_bytes"] = max(base["peak_rss_bytes"], proposal_timing["peak_rss_bytes"], refit["peak_rss_bytes"])
    if row["wall_seconds"] > 180:
        row["extra_status"] = "timeout"
    if row["extra_status"] != "success":
        return row
    doc_path = refit_dir / "aioi.run.json"
    doc = json.loads(doc_path.read_text())
    assert doc["model"]["reconciliation"] == "DTL" and doc["search"]["stop_reason"] == "fixed-tree-evaluation"
    assert (refit_dir / "aioi.gene_tree.nwk").read_text().strip() == proposal["tree"]
    count = doc["search"]["evaluations"] + doc["search"]["final_verification_evaluations"]
    count += doc["parameter_diagnostics"]["diagnostic_evaluations"]
    row["evaluations"] = base["evaluations"] + proposal["evaluations"] + count
    assert row["evaluations"] <= CAP
    row["refit"].update(objective=doc["scores"][OBJECTIVE], evaluations=count,
                        counts=counts(doc_path, case["reference"]), run_sha256=sha(doc_path))
    if row["refit"]["objective"] > base["objective"] + TOLERANCE:
        row["chosen"] = "refit"
    return row


def summarize(rows, known):
    complete = [r for r in rows if r["extra_status"] == "success"]
    s = {"baseline_status": dict(Counter(r["baseline"]["status"] for r in rows)),
         "extra_status": dict(Counter(r["extra_status"] for r in rows)), "common": len(complete)}
    for label, arm in (("baseline", lambda r: "baseline"), ("proposal", lambda r: r["chosen"])):
        tp, fp, fn, tn = map(sum, zip(*(r[arm(r)]["counts"] for r in complete)))
        s[label] = {"counts": [tp, fp, fn, tn], "f1": 2 * tp / (2 * tp + fp + fn)}
    s["improved"] = [r["family"] for r in complete if r["chosen"] == "refit"]
    s["improved_known_misses"] = sorted(known.intersection(s["improved"]))
    for measure in ("wall_seconds", "cpu_seconds", "peak_rss_bytes", "evaluations"):
        s["median_ratio_" + measure] = statistics.median(r[measure] / r["baseline"][measure] for r in complete)
    s["advance"] = (
        len(s["improved_known_misses"]) >= 2 and s["proposal"]["f1"] >= s["baseline"]["f1"] - .01
        and len(complete) == s["baseline_status"].get("success", 0) and s["median_ratio_cpu_seconds"] <= 1.25
    )
    return s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("prior", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--helper", required=True, type=Path)
    args = parser.parse_args()
    binary, helper, output = args.aioi.resolve(), args.helper.resolve(), args.output.resolve()
    assert sha(binary) == json.loads((HERE / "design.json").read_text())["baseline_aioi_sha256"]
    output.mkdir()
    cases = prepare(args.archive, output)
    known = {r["family"] for r in json.loads(args.prior.read_text())["verified_misses"]}
    with ThreadPoolExecutor(max_workers=4) as pool, (output / "rows.jsonl").open("w", buffering=1) as stream:
        rows = []
        for row in pool.map(lambda case: assess(binary, helper, case, output), cases):
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    s = summarize(rows, known)
    s["hashes"] = {"design": sha(HERE / "refit_design.json"), "source": sha(HERE / "local_proposal.cpp"),
                   "script": sha(Path(__file__)), "aioi": sha(binary), "helper": sha(helper),
                   "archive": sha(args.archive), "prior": sha(args.prior)}
    (output / "summary.json").write_text(json.dumps(s, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
