#!/usr/bin/env python3
"""Audit every planned paired cell, including failed readouts and missing rows."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import statistics

from edge_speed_followup import metric_ratio, scientific


def exact_scientific(path):
    # Preserve numeric tokens, including signed zero; ordinary Python numeric
    # equality would silently equate -0.0 and +0.0 in a supposedly exact audit.
    number = lambda token: ("JSON-number", token)
    return scientific(json.loads(path.read_text(), parse_float=number, parse_int=number))


def summarize(base, comparison_count=3, folder_pattern="pair-{comparison}-{condition}", repetitions=5):
    if repetitions < 1:
        raise ValueError("Repetitions must be positive")
    rows_per_cell = 2*(repetitions+1)
    cells, errors = [], []
    totals = collections.Counter()
    for comparison in range(comparison_count):
        for condition in range(8):
            folder = base / folder_pattern.format(comparison=comparison, condition=condition)
            path = folder / "samples.json"
            rows = json.loads(path.read_text()) if path.exists() else []
            slots = {(r["repetition"], r["variant"]): r for r in rows}
            if len(slots) != len(rows):
                errors.append(dict(cell=folder.name, kind="duplicate-slot"))
            expected = {(rep, variant) for rep in range(-1, repetitions) for variant in ["baseline", "candidate"]}
            if set(slots) - expected:
                errors.append(dict(cell=folder.name, kind="unexpected-slot"))
            missing = len(expected - set(slots))
            statuses = collections.Counter(r["status"] for r in rows)
            statuses["missing"] += missing
            totals.update(statuses)
            pairs, differences = [], []
            for rep in range(-1, repetitions):
                left, right = [slots.get((rep, variant)) for variant in ["baseline", "candidate"]]
                if not left or not right or left["status"] != "success" or right["status"] != "success":
                    continue
                paths = [Path(row["folder"]) for row in [left, right]]
                paths = [p if p.exists() else folder / p.name for p in paths]
                records = [exact_scientific(p / "aioi.run.json") for p in paths]
                if records[0] != records[1]:
                    differences.append(dict(repetition=rep, kind="scientific-record",
                        fields=[k for k in records[0] if records[0][k] != records[1].get(k)]))
                for suffix in ["gene_tree.nwk", "search.jsonl"]:
                    files = [p / ("aioi." + suffix) for p in paths]
                    if files[0].exists() != files[1].exists() or files[0].exists() and files[0].read_bytes() != files[1].read_bytes():
                        differences.append(dict(repetition=rep, kind=suffix))
                if rep >= 0:
                    pairs.append({k: metric_ratio(right[k], left[k])
                                  for k in ["wall_seconds", "cpu_seconds", "process_peak_rss_bytes"]})
            entry = dict(comparison=comparison, condition=condition, mode="infer" if condition % 2 else "evaluate",
                         planned_rows=rows_per_cell, actual_rows=len(rows), statuses=dict(statuses), pairs=pairs,
                         differences=differences, exact_completed_pairs=len(pairs),
                         medians={k: statistics.median([r[k] for r in pairs if r[k] is not None])
                             if any(r[k] is not None for r in pairs) else None
                             for k in ["wall_seconds", "cpu_seconds", "process_peak_rss_bytes"]},
                         zero_cpu_rows=sum(r.get("cpu_seconds") == 0 for r in rows))
            if differences:
                errors.append(dict(cell=folder.name, kind="scientific-differences", details=differences))
            cells.append(entry)
    comparisons = []
    for index in range(comparison_count):
        scope = [c for c in cells if c["comparison"] == index]
        inference = [c for c in scope if c["mode"] == "infer"]
        complete = all(c["actual_rows"] == c["planned_rows"] and c["statuses"].get("success", 0) == rows_per_cell
                       and len(c["pairs"]) == repetitions and not c["differences"] for c in scope)
        def geometric(cells):
            values = [p["wall_seconds"] for c in cells for p in c["pairs"]]
            return math.exp(statistics.mean(math.log(v) for v in values)) if values else None
        inference_ratio = geometric(inference)
        comparisons.append(dict(comparison=index, completed_all_conditions=complete,
            whole_inference_wall_geomean=inference_ratio, all_commands_wall_geomean=geometric(scope),
            no_condition_wall_regression_over5percent=all(c["medians"]["wall_seconds"] is not None
                and c["medians"]["wall_seconds"] <= 1.05 for c in scope),
            no_condition_rss_regression_over10percent=all(c["medians"]["process_peak_rss_bytes"] is not None
                and c["medians"]["process_peak_rss_bytes"] <= 1.1 for c in scope)))
    return dict(planned_rows=8*rows_per_cell*comparison_count, actual_rows=sum(c["actual_rows"] for c in cells), statuses=dict(totals),
                scientific_errors=errors, cells=cells, comparisons=comparisons,
                cpu_precision="CPU ratios remain null when GNU time rounds either side to0.00s; raw CPU rows retained")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--single-comparison-prefix", help="Registered one-candidate follow-up folders: PREFIX0 through PREFIX7")
    parser.add_argument("--repetitions", type=int, default=5)
    args = parser.parse_args()
    result = summarize(args.base.resolve(), 1, args.single_comparison_prefix + "{condition}", args.repetitions) if args.single_comparison_prefix else summarize(args.base.resolve(), repetitions=args.repetitions)
    result["analyzer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result["helper_sha256"] = hashlib.sha256(Path(__file__).with_name("edge_speed_followup.py").read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: result[k] for k in ["planned_rows", "actual_rows", "statuses", "comparisons"]}, indent=2))
    if result["scientific_errors"]:
        raise SystemExit("Independent readout found scientific mismatches")


if __name__ == "__main__":
    main()
