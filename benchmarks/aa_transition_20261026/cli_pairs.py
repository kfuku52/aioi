#!/usr/bin/env python3
"""Registered whole-inference controls for twenty-state transition product reuse.

Use the common run_serial.py gateway. This is a performance control on known
inputs, separate from the standing all-five accuracy regression.
"""
import argparse
import collections
import copy
import json
import os
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f

SERIES = 2
REPETITIONS = 7
WARMUPS = 1
AA_SOURCE = "benchmarks/results/performance-adoption-20261022/fresh-aa"
MODELS = ("LG+G4+I", "WAG")


def select_cells(panel):
    """Select only by input metadata, before inference or timing is observed."""
    standing = f.read(ROOT / "benchmarks/generax/fair_suite.json")
    cells = []
    if panel in ("all", "dna"):
        data = sorted((d for d in f.datasets(standing) if d["sites"] == 100),
                      key=lambda d: (-d["genes"], d["id"]))[0]
        for method in ("aioi_DL", "aioi_DTL", "aioi_DTLX"):
            cells.append(dict(id="standing-" + method, dataset=data, method=method,
                              config=dict(standing)))
    if panel in ("all", "aa"):
        aa_cfg = dict(standing, sources=[dict(directory=AA_SOURCE, select="all", namespace="aa-control")],
                      substitution_models=["LG+G4+I"])
        original = sorted(f.datasets(aa_cfg), key=lambda d: (d["genes"], d["id"]))[0]
        for model in MODELS:
            data = copy.deepcopy(original)
            data.update(id=original["id"] + ".fit-" + model, model=model)
            cells.append(dict(id="AA-" + model + "-aioi_DL", dataset=data, method="aioi_DL",
                              config=dict(aa_cfg, substitution_models=list(MODELS))))
    for cell in cells:
        cell["config"].update(timing_epoch="aa-transition-delivery-20261026-v1", budget_seconds=60.0)
    return cells


def scientific(path):
    """Exclude only invocation identity, version identity and measured times."""
    value = f.read(path)
    for key in ("arguments", "git_commit", "software_version", "local_msc_profile_seconds"):
        value.pop(key, None)
    for key in ("seconds", "peak_rss_bytes"):
        value.get("runtime", {}).pop(key, None)
    return value


def exact_differences(before, after):
    differences = []
    if scientific(before / "aioi.run.json") != scientific(after / "aioi.run.json"):
        differences.append("scientific_record_or_work")
    for suffix in ("gene_tree.nwk", "search.jsonl"):
        if (before / ("aioi." + suffix)).read_bytes() != (after / ("aioi." + suffix)).read_bytes():
            differences.append(suffix)
    return differences


def resource_summary(rows):
    variants = {}
    for variant in ("baseline", "candidate"):
        chosen = [r for r in rows if r["variant"] == variant]
        variants[variant] = {}
        for field in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes"):
            values = [r[field] for r in chosen if r.get(field) is not None]
            variants[variant][field] = dict(observed=len(values), median=statistics.median(values) if values else None)
    return variants


def summarize(cell, series, rows, comparisons):
    selected = [r for r in rows if r["cell"] == cell["id"] and r["series"] == series]
    measured = [r for r in selected if r["repetition"] >= 0]
    ratios = {field: [] for field in ("wall_seconds", "cpu_seconds", "process_peak_rss_bytes")}
    unavailable = {field: [] for field in ratios}
    valid = []
    for rep in range(REPETITIONS):
        pair = {r["variant"]: r for r in measured if r["repetition"] == rep}
        complete = len(pair) == 2 and all(r["status"] == "success" and r.get("finished_before_deadline") for r in pair.values())
        if complete:
            valid.append(rep)
        for field in ratios:
            a, b = (pair.get(v, {}).get(field) for v in ("baseline", "candidate"))
            if complete and a is not None and b is not None and a > 0 and b > 0:
                ratios[field].append(b / a)
            else:
                unavailable[field].append(rep)
    return dict(cell=cell["id"], dataset=cell["dataset"]["id"], method=cell["method"], series=series,
                planned_measured_commands=REPETITIONS * 2, planned_warmup_commands=WARMUPS * 2,
                measured_statuses=dict(collections.Counter(r["status"] for r in measured)),
                warmup_statuses=dict(collections.Counter(r["status"] for r in selected if r["repetition"] < 0)),
                completed_pairs=len(valid), comparisons=comparisons, resources=resource_summary(measured),
                paired_ratios={field: dict(ratios=values, median=statistics.median(values) if values else None,
                                          unavailable_pairs=unavailable[field], faster_pairs=sum(v < 1 for v in values))
                               for field, values in ratios.items()})


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--panel", choices=("all", "dna", "aa"), default="all")
    args = parser.parse_args()
    cells = select_cells(args.panel)
    engines = {name: f.engine(path) for name, path in (("baseline", args.baseline), ("candidate", args.aioi))}
    if not all(e["available"] for e in engines.values()):
        raise RuntimeError("Both explicit binary paths must exist")
    args.directory = args.directory.resolve()
    args.directory.mkdir(parents=True, exist_ok=False)
    helpers = {str(p.relative_to(ROOT)): f.sha(p) for p in
               (ROOT / "benchmarks/generax/fair_compare.py", ROOT / "benchmarks/generax/fair_suite.json",
                ROOT / "benchmarks/performance_round2_20261023/run_serial.py", Path(__file__).resolve())}
    plan = dict(schema="aioi-aa-transition-cli-pairs-1", panel=args.panel, cells=cells, engines=engines, host=f.host(),
                series=SERIES, repetitions=REPETITIONS, warmups_per_variant_per_series=WARMUPS,
                planned_commands=len(cells) * SERIES * (REPETITIONS + WARMUPS) * 2,
                helper_sha256=helpers,
                selection="Standing: maximum genes among 100-site inputs, then lexical ID, all three native methods. AA: minimum genes in preserved fresh-AA manifest, then lexical ID, same complete alignment fitted explicitly as LG+G4+I and WAG under DL.",
                order="Alternating variants within each series; invert starting variant in series2, balancing all14 measured pairs.",
                comparison="Exact scientific JSON, search JSONL bytes and gene tree bytes; only arguments/git_commit/software_version/local_msc_profile_seconds and runtime seconds/peakRSS excluded.",
                preflight="Run both warmup variants; if either is incomplete retain both and label every planned measured command not-run-preflight-incomplete. Never replace input or drop denominator.",
                scope="Known performance fixtures; WAG is an explicit additional fit on the same AA alignment, not a new accuracy cohort. CPU1; no overlap with builds/tests/audits.",
                limits="Whole-command60s and500000 counted evaluations are ceilings, not equal consumed wall/CPU time or equal evaluations. All failures/partials/timeouts/not-run remain visible.")
    f.dump(args.directory / "protocol.json", plan)
    rows, summaries = [], []
    for series in range(SERIES):
        for cell in cells:
            comparisons = []
            feasible = True
            for rep in range(-WARMUPS, REPETITIONS):
                pair = {}
                order = ("baseline", "candidate") if (max(rep, 0) + series) % 2 == 0 else ("candidate", "baseline")
                for variant in order:
                    identity = dict(cell=cell["id"], dataset=cell["dataset"]["id"], model=cell["dataset"]["model"],
                                    method=cell["method"], variant=variant, series=series, repetition=rep)
                    if not feasible:
                        row = dict(identity, status="not-run-preflight-incomplete")
                    else:
                        folder = args.directory / "runs" / f"series{series}-{cell['id']}-{rep}-{variant}"
                        command = f.command(cell["dataset"], cell["method"], Path(engines[variant]["path"]), cell["config"], folder)
                        row = dict(identity, **f.execute(command, folder, time.perf_counter() + cell["config"]["budget_seconds"]))
                        if row["status"] in ("success", "partial") and not row["finished_before_deadline"]:
                            row["status"] = "late-output"
                        if row["status"] == "success":
                            try:
                                contract = f.outputs(folder, cell["method"], cell["config"], cell["dataset"]["model"])
                                row["counted_evaluations"] = contract["counted_evaluations"]
                                row["stop_reason"] = contract["stop_reason"]
                            except (ValueError, KeyError, OSError) as error:
                                row.update(status="invalid-output", error=str(error))
                        if row["status"] == "success" and (row["resource_fallback"] or not row.get("process_peak_rss_bytes")):
                            row.update(status="invalid-resource", error="Exact process peak RSS unavailable")
                        row["output_inventory"] = f.inventory(folder)
                    rows.append(row)
                    pair[variant] = row
                    f.dump(args.directory / "attempts.json", rows)
                    print(json.dumps({k: row[k] for k in ("cell", "series", "repetition", "variant", "status")}), flush=True)
                complete = all(r["status"] == "success" and r.get("finished_before_deadline") for r in pair.values())
                difference = exact_differences(*(Path(pair[v]["folder"]) for v in ("baseline", "candidate"))) if complete else None
                comparisons.append(dict(repetition=rep, complete=complete, exact=difference == [] if complete else None,
                                        differences=difference, statuses={v: r["status"] for v, r in pair.items()}))
                if rep < 0 and not complete:
                    feasible = False
            summary = summarize(cell, series, rows, comparisons)
            summaries.append(summary)
            f.dump(args.directory / "summary.json", summaries)
            print(json.dumps(summary), flush=True)
    for engine in engines.values():
        if f.engine(Path(engine["path"])) != engine:
            raise RuntimeError("Measured engine/library changed")
    if select_cells(args.panel) != cells or any(f.sha(ROOT / p) != h for p, h in helpers.items()):
        raise RuntimeError("Input/helper changed during measurement")
    assert len(rows) == plan["planned_commands"]
    differences = [dict(cell=s["cell"], series=s["series"], **c) for s in summaries for c in s["comparisons"]
                   if c["complete"] and not c["exact"]]
    incomplete = [r for r in rows if r["status"] != "success"]
    receipt = dict(status="passed" if not differences and not incomplete else "gate-failed", planned=len(rows),
                   statuses=dict(collections.Counter(r["status"] for r in rows)),
                   exact_completed_pairs=sum(c["complete"] and c["exact"] for s in summaries for c in s["comparisons"]),
                   scientific_differences=differences, incomplete_commands=len(incomplete),
                   protocol_sha256=f.sha(args.directory / "protocol.json"),
                   attempts_sha256=f.sha(args.directory / "attempts.json"), summary_sha256=f.sha(args.directory / "summary.json"))
    f.dump(args.directory / "receipt.json", receipt)
    print(json.dumps(receipt), flush=True)
    if receipt["status"] != "passed":
        raise SystemExit("Retained scientific differences or incomplete attempts; inspect evidence")


if __name__ == "__main__":
    main()
