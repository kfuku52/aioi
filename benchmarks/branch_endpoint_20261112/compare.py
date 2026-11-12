"""Measure repeated branch-bound scoring and check paired outputs exactly."""

import argparse
import json
from pathlib import Path
import statistics
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import execute, make_command, sha

MODELS = ("DL", "DTL", "DTLX")
SCIENTIFIC_FIELDS = ("scores", "model", "search", "status", "reconciliation_state_sha256")
INPUTS = ("alignment.fasta", "mapping.tsv", "species.nwk", "initial.nwk")


def prepare(archive, output):
    if sha(archive) != json.loads(archive.with_name("execution-audit.json").read_text())["sha256"]:
        raise ValueError("Input archive checksum differs")
    with ZipFile(archive) as zipped:
        manifest = json.loads(zipped.read("manifest.json"))
        cases = sorted(manifest["cases"], key=lambda c: (-c["leaves"] * c["sites"], c["family"]))[:12]
        for case in cases:
            for filename in INPUTS:
                entry = f"inputs/{case['family']}/{filename}"
                target = Path(zipped.extract(entry, output))
                if sha(target) != case["inputs"][filename]:
                    raise ValueError(f"Input checksum differs: {entry}")
    return cases


def fit(binary, model, case, inputs, path, profile):
    path.mkdir(parents=True)
    argv = make_command(f"aioi_{model}", {"aioi": binary}, case, inputs, path, False)
    timing = path / "profile.json"
    if profile:
        argv.extend(("--profile-timing", str(timing)))
    measurement = execute(argv, path)
    record = {"argv": argv, **measurement}
    run = path / "aioi.run.json"
    if not run.is_file() or measurement["limit_reason"]:
        record["status"] = measurement["limit_reason"][0] if measurement["limit_reason"] else "failed"
        return record
    doc = json.loads(run.read_text())
    record["status"] = doc["status"]
    record["scientific"] = {key: doc[key] for key in SCIENTIFIC_FIELDS}
    record["scientific"]["history"] = doc["outputs"]["reconciliation_document"]
    record["tree_sha256"] = sha(path / "aioi.gene_tree.nwk")
    record["trace_sha256"] = sha(path / "aioi.search.jsonl")
    if profile:
        record["timing"] = json.loads(timing.read_text())
    return record


def equivalent(before, after):
    return all(before.get(key) == after.get(key) for key in (
        "exit_code", "status", "scientific", "tree_sha256", "trace_sha256",
    ))


def compare(cases, binaries, output):
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as stream:
        for i, case in enumerate(cases):
            family = case["family"]
            for j, model in enumerate(MODELS):
                # An instrumented warmup per arm is retained for call counts,
                # and excluded from the paired wall/CPU comparison.
                for rep in range(4) if len(binaries) == 2 else range(1):
                    profile = rep == 0
                    row = {"family": family, "model": model, "rep": rep}
                    order = list(binaries)
                    if (i + j + rep) % 2:
                        order.reverse()
                    for arm in order:
                        row[arm] = fit(binaries[arm], model, case, output / "inputs" / family,
                                       output / family / model / str(rep) / arm, profile)
                    if len(binaries) == 2:
                        row["equivalent"] = equivalent(row["baseline"], row["candidate"])
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
                    rows.append(row)
            print(f"Finished {family}", flush=True)
    return rows


def summarize(rows):
    summary = {}
    if "candidate" not in rows[0]:
        return summary
    timed = [r for r in rows if r["rep"] and all(r[a]["status"] == "success" for a in ("baseline", "candidate"))]
    summary["mismatch"] = [[r["family"], r["model"], r["rep"]] for r in rows if not r["equivalent"]]
    summary["unsuccessful"] = [[r["family"], r["model"], r["rep"], arm, r[arm]["status"]]
                               for r in rows for arm in ("baseline", "candidate") if r[arm]["status"] != "success"]
    for measure in ("cpu_seconds", "wall_seconds", "peak_rss_bytes"):
        ratios = [r["candidate"][measure] / r["baseline"][measure] for r in timed]
        summary[measure + "_median_paired_ratio"] = statistics.median(ratios) if ratios else None
    cpu_by_family_model = {}
    for row in timed:
        key = row["family"] + "/" + row["model"]
        cpu_by_family_model.setdefault(key, []).append(row["candidate"]["cpu_seconds"] / row["baseline"]["cpu_seconds"])
    summary["family_model_median_cpu_ratios"] = {k: statistics.median(v) for k, v in cpu_by_family_model.items()}
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir()
    binaries = {"baseline": args.baseline.resolve()}
    if args.candidate:
        binaries["candidate"] = args.candidate.resolve()
    cases = prepare(args.archive, output)
    rows = compare(cases if args.candidate else cases[:3], binaries, output)
    summary = summarize(rows)
    summary.update(binaries={k: sha(v) for k, v in binaries.items()}, archive_sha256=sha(args.archive),
                   design_sha256=sha(HERE / "design.json"), script_sha256=sha(Path(__file__)))
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
