#!/usr/bin/env python3
"""Registered full-inference pairs and all-five panels for an explicit binary."""
from collections import Counter
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "benchmarks/results/performance-round2-20261023"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as fair


def helpers():
    paths = [ROOT / "benchmarks/generax" / name for name in
             ("fair_compare.py", "conditions_metrics.py", "trees.py")]
    paths += [HERE / ("fair_" + name + "_suite.json") for name in ("standing", "aa")]
    return {str(path.relative_to(ROOT)): fair.sha(path) for path in paths}


def normalized(path):
    record = fair.read(path)
    for key in ("runtime", "arguments", "outputs", "local_msc_profile_seconds", "git_commit"):
        record.pop(key, None)
    return record


def compare(left, right):
    mismatches = []
    if left["status"] != right["status"]:
        mismatches.append("status")
    if all(r["status"] in ("success", "partial") for r in (left, right)):
        a, b = (Path(r["folder"]) for r in (left, right))
        if normalized(a / "aioi.run.json") != normalized(b / "aioi.run.json"):
            mismatches.append("scientific_record_or_work")
        for suffix in ("gene_tree.nwk", "search.jsonl"):
            if (a / ("aioi." + suffix)).read_bytes() != (b / ("aioi." + suffix)).read_bytes():
                mismatches.append(suffix)
    return mismatches


def pairs(args):
    registration = ROOT / "docs/performance_round2_20261023/integrated-protocol.json"
    protocol = fair.read(registration)
    base = OUT / ("integrated-pairs-" + args.series)
    base.mkdir(exist_ok=False)
    engines = {"baseline": fair.engine(args.baseline), "candidate": fair.engine(args.aioi)}
    provenance = helpers()
    suites = {name: fair.read(HERE / ("fair_" + name + "_suite.json")) for name in ("standing", "aa")}
    datasets = {name: {d["id"]: d for d in fair.datasets(suite)} for name, suite in suites.items()}
    fair.dump(base / "protocol.json", dict(registration=protocol, registration_sha256=fair.sha(registration),
        engines=engines, host=fair.host(), driver_sha256=fair.sha(__file__), helper_sha256=provenance))
    rows, summaries = [], []
    for cell in protocol["cells"]:
        data = datasets[cell["source"]][cell["dataset"]]
        cfg = dict(suites[cell["source"]], budget_seconds=protocol["wall_ceiling_seconds"])
        feasible = True
        differences = []
        for rep in range(-1, protocol["repetitions"]):
            pair = {}
            for variant in (("baseline", "candidate") if rep < 0 or rep % 2 == 0 else ("candidate", "baseline")):
                identity = dict(dataset=cell["dataset"], method=cell["method"], repetition=rep, variant=variant)
                if not feasible:
                    row = dict(identity, status="not-run-preflight-incomplete")
                else:
                    folder = base / "runs" / (cell["dataset"].replace(":", "_") + "-" + cell["method"] + "-" + str(rep) + "-" + variant)
                    command = fair.command(data, cell["method"], Path(engines[variant]["path"]), cfg, folder)
                    row = dict(identity, **fair.execute(command, folder, time.perf_counter() + protocol["wall_ceiling_seconds"]))
                    print(cell["dataset"], cell["method"], rep, variant, row["status"], round(row["wall_seconds"], 3), flush=True)
                rows.append(row)
                pair[variant] = row
                fair.dump(base / "samples.json", rows)
            if feasible:
                delta = compare(pair["baseline"], pair["candidate"])
                if delta:
                    differences.append(dict(repetition=rep, fields=delta))
                if rep == -1 and any(r["status"] != "success" for r in pair.values()):
                    feasible = False
        measured = [r for r in rows if r["dataset"] == cell["dataset"] and r["method"] == cell["method"] and r["repetition"] >= 0]
        ratios = []
        for rep in range(protocol["repetitions"]):
            a, b = ({r["variant"]: r for r in measured if r["repetition"] == rep}[v] for v in ("baseline", "candidate"))
            if a["status"] == b["status"] == "success":
                ratios.append(b["wall_seconds"] / a["wall_seconds"])
        summary = dict(cell=cell, statuses=dict(Counter(r["status"] for r in measured)), paired_wall_ratios=ratios,
                       median_paired_wall_ratio=statistics.median(ratios) if ratios else None,
                       candidate_faster_pairs=sum(v < 1 for v in ratios), scientific_differences=differences, variants={})
        for variant in engines:
            selected = [r for r in measured if r["variant"] == variant and "wall_seconds" in r]
            summary["variants"][variant] = {}
            for key in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes"):
                values = [r[key] for r in selected if r.get(key) is not None]
                summary["variants"][variant][key] = statistics.median(values) if values else None
        summaries.append(summary)
        fair.dump(base / "summary.json", summaries)
    for engine in engines.values():
        assert fair.engine(Path(engine["path"])) == engine, "Measured engine changed"
    assert helpers() == provenance, "Benchmark helper or suite changed"
    if any(s["scientific_differences"] for s in summaries):
        raise SystemExit("Scientific/work mismatches retained; adoption gate failed")


def five(args):
    commands = []
    engine = fair.engine(args.aioi)
    provenance = helpers()
    fair.dump(OUT / "five-driver-provenance.json", dict(engine=engine,
        helper_sha256=provenance, driver_sha256=fair.sha(__file__)))
    for name in ("standing", "aa"):
        panel = OUT / ("five-" + name)
        assert not panel.exists(), "Preserve prior five-method evidence"
        command = [sys.executable, str(ROOT / "benchmarks/generax/fair_compare.py"),
            "--suite", str(HERE / ("fair_" + name + "_suite.json")), "--aioi", str(args.aioi.resolve()),
            "--directory", str(panel), "--cache", str(OUT / ("five-cache-" + name)), "--no-import"]
        commands.append(dict(panel=name, command=command))
        fair.dump(OUT / "five-commands.json", commands)
        with (OUT / ("five-" + name + ".log")).open("w") as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        commands[-1]["exit_code"] = result.returncode
        fair.dump(OUT / "five-commands.json", commands)
        print(name, result.returncode, flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
    assert fair.engine(args.aioi) == engine, "Measured engine changed"
    assert helpers() == provenance, "Benchmark helper or suite changed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pairs", "five"))
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, default=OUT / "baseline-build/aioi")
    parser.add_argument("--series", default="initial")
    args = parser.parse_args()
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    if sys.version_info < (3, 10):
        raise SystemExit("Use bundled development Python >=3.10")
    (pairs if args.action == "pairs" else five)(args)


if __name__ == "__main__":
    main()
