"""Collect exact outputs and paired fixed-tree event decoder timings."""

import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "natural_hgt_20261111"))
from run_pilot import execute, sha


def workloads(archive, output):
    if sha(archive) != json.loads(archive.with_name("execution-audit.json").read_text())["sha256"]:
        raise ValueError("Input archive checksum differs")
    for size in (16, 32, 64):
        for model in ("DTL", "DTLX"):
            yield "synthetic", f"{size}-{model}", [str(size), model]
    with ZipFile(archive) as zipped:
        cases = json.loads(zipped.read("manifest.json"))["cases"]
        states = {r["family"]: r["methods"]["aioi_DTLX"]
                  for r in map(json.loads, zipped.read("results.jsonl").splitlines())}
        for case in sorted(cases, key=lambda c: (-c["leaves"], c["family"]))[:12]:
            f = case["family"]
            entries = [
                (f"inputs/{f}/species.nwk", case["inputs"]["species.nwk"]),
                (f"results/{f}/aioi_DTLX/aioi.gene_tree.nwk", states[f]["gene_tree_sha256"]),
                (f"inputs/{f}/mapping.tsv", case["inputs"]["mapping.tsv"]),
                (f"results/{f}/aioi_DTLX/aioi.run.json", states[f]["history_sha256"]),
            ]
            files = []
            for name, expected in entries:
                p = Path(zipped.extract(name, output / "inputs"))
                if sha(p) != expected:
                    raise ValueError(f"Input checksum differs: {name}")
                files.append(str(p))
            yield "yeast", f, files


def measure(binary, work, args, profile):
    work.mkdir(parents=True)
    timing = execute([str(binary), "profile" if profile else "plain", *args], work)
    status = next(iter(timing["limit_reason"]), "success" if timing["exit_code"] == 0 else "failed")
    record = {"status": status, **timing}
    if status == "success":
        out = work / "stdout.log"
        doc = json.loads(out.read_text())
        record.update(output_sha256=sha(out), roots=len(doc["roots"]),
                      logical_evaluations=doc["root_likelihood_evaluations"])
        if profile:
            record["rec_eval_calls"] = json.loads(
                (work / "stderr.log").read_text()
            )["phases"]["reconciliation_evaluate"]["calls"]
    return record


def summarize(rows):
    complete = [r for r in rows if all(arm["status"] == "success" for arm in r["arms"].values())]
    status = Counter((name, arm["status"]) for r in rows for name, arm in r["arms"].items())
    result = {"statuses": {"/".join(k): v for k, v in sorted(status.items())}}
    if "candidate" in rows[0]["arms"]:
        result["mismatches"] = [
            [r["case"], r["rep"]] for r in complete
            if r["arms"]["baseline"]["output_sha256"] != r["arms"]["candidate"]["output_sha256"]
        ]
        result["profiles"] = [{k: r["arms"][k]["rec_eval_calls"] for k in ("baseline", "candidate")}
                              | {"case": r["case"], "roots": r["arms"]["baseline"]["roots"]}
                              for r in complete if r["rep"] == 0]
        for cohort in ("synthetic", "yeast"):
            subset = [r for r in complete if r["cohort"] == cohort and r["rep"]]
            result[cohort] = {
                key: statistics.median(r["arms"]["candidate"][key] / r["arms"]["baseline"][key] for r in subset)
                for key in ("cpu_seconds", "wall_seconds", "peak_rss_bytes")
            } if subset else {}
        result["advance"] = (
            len(complete) == len(rows) and not result["mismatches"]
            and all(r["candidate"] < r["baseline"] for r in result["profiles"])
            and result["synthetic"]["cpu_seconds"] <= .95 and result["yeast"]["cpu_seconds"] <= 1.05
        )
    else:
        result["baseline_profiles"] = [{"case": r["case"], **r["arms"]["baseline"]} for r in complete]
    return result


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
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as stream:
        for case_index, (cohort, case, inputs) in enumerate(workloads(args.archive, output)):
            for rep in range(4 if args.candidate else 1):
                order = list(binaries)
                if (case_index + rep) % 2:
                    order.reverse()
                arms = {k: measure(binaries[k], output / case / str(rep) / k, inputs, rep == 0) for k in order}
                row = {"cohort": cohort, "case": case, "rep": rep, "arms": arms}
                stream.write(json.dumps(row, allow_nan=False) + "\n")
                rows.append(row)
    summary = summarize(rows)
    summary["hashes"] = {k: sha(v) for k, v in binaries.items()} | {
        "design": sha(HERE / "design.json"), "source": sha(HERE / "driver.cpp"),
        "archive": sha(args.archive), "script": sha(Path(__file__)),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
