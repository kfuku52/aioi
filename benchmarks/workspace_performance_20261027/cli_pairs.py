#!/usr/bin/env python3
"""Paired complete inference on input-selected standing regression data."""
import argparse
import collections
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/generax"))
import fair_compare as f


def scientific(path):
    value = f.read(path)
    for key in ("arguments", "git_commit", "local_msc_profile_seconds"):
        value.pop(key, None)
    for key in ("seconds", "peak_rss_bytes"):
        value.get("runtime", {}).pop(key, None)
    return value


def equal(a, b, path="", differences=None):
    """Keep structural/work comparisons exact; allow only numerical roundoff."""
    if differences is None:
        differences = []
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            differences.append([path, "keys"])
        for key in a.keys() & b.keys():
            if key != "software_version":
                equal(a[key], b[key], path + "/" + key, differences)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            differences.append([path, "length"])
        for i, (x, y) in enumerate(zip(a, b)):
            equal(x, y, path + "/" + str(i), differences)
    elif type(a) is float or type(b) is float:
        if a != b and not (isinstance(a, (float, int)) and isinstance(b, (float, int))
                          and math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-8)):
            differences.append([path, a, b])
    elif a != b:
        differences.append([path, a, b])
    return differences


def main():
    assert os.environ.get("AIOI_ROUND2_LOCK_HELD") == "1", "Use run_serial.py"
    p = argparse.ArgumentParser()
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--aioi", type=Path, required=True)
    p.add_argument("--directory", type=Path, required=True)
    o = p.parse_args()
    o.directory.mkdir(parents=True, exist_ok=False)
    cfg = f.read(ROOT / "benchmarks/generax/fair_suite.json")
    cfg["timing_epoch"] = "workspace-cli-20261027-v1"
    # Metadata-only selection, before execution: same input for all three models.
    data = sorted((d for d in f.datasets(cfg) if d["sites"] == 100),
                  key=lambda d: (-d["genes"], d["id"]))[0]
    engines = {name: f.engine(path) for name, path in
               (("baseline", o.baseline), ("candidate", o.aioi))}
    f.dump(o.directory / "protocol.json", dict(
        config=cfg, dataset=data, engines=engines, host=f.host(), repetitions=7,
        warmups=1, selection="Most genes among standing 100-site inputs, lexical ID tie",
        comparison="All JSON structure/integers/work exact; floats atol1e-8 rtol1e-11; tree bytes exact",
        driver_sha256=f.sha(__file__), collector_sha256=f.sha(ROOT / "benchmarks/generax/fair_compare.py")))
    rows, summaries = [], []
    for method in ("aioi_DL", "aioi_DTL", "aioi_DTLX"):
        ratios, cpu_ratios, rss_ratios, differences = [], [], [], []
        for rep in range(-1, 7):
            pair = {}
            order = ("baseline", "candidate") if rep < 0 or rep % 2 == 0 else ("candidate", "baseline")
            for variant in order:
                folder = o.directory / "runs" / f"{method}-{rep}-{variant}"
                row = dict(method=method, variant=variant, repetition=rep,
                           **f.execute(f.command(data, method, Path(engines[variant]["path"]), cfg, folder),
                                       folder, time.perf_counter() + 60))
                if row["status"] in ("success", "partial") and not row["finished_before_deadline"]:
                    row["status"] = "late-output"
                rows.append(row)
                pair[variant] = row
                f.dump(o.directory / "attempts.json", rows)
            if all(row["status"] == "success" for row in pair.values()):
                before, after = (Path(pair[v]["folder"]) for v in ("baseline", "candidate"))
                diff = equal(scientific(before / "aioi.run.json"), scientific(after / "aioi.run.json"))
                for name in ("aioi.search.jsonl",):
                    x, y = ([json.loads(line) for line in (folder / name).read_text().splitlines()]
                            for folder in (before, after))
                    diff += equal(x, y, "/trace")
                if (before / "aioi.gene_tree.nwk").read_bytes() != (after / "aioi.gene_tree.nwk").read_bytes():
                    diff.append(["/tree", "bytes differ"])
                if diff:
                    differences.append(dict(repetition=rep, differences=diff))
                if rep >= 0:
                    ratios.append(pair["candidate"]["wall_seconds"] / pair["baseline"]["wall_seconds"])
                    cpu_ratios.append(pair["candidate"]["cpu_seconds"] / pair["baseline"]["cpu_seconds"])
                    rss_ratios.append(pair["candidate"]["process_peak_rss_bytes"] / pair["baseline"]["process_peak_rss_bytes"])
            else:
                differences.append(dict(repetition=rep, statuses={k: v["status"] for k, v in pair.items()}))
        summary = dict(method=method, dataset=data["id"], pairs=len(ratios), wall_ratios=ratios,
                       median_wall_ratio=statistics.median(ratios) if ratios else None,
                       median_cpu_ratio=statistics.median(cpu_ratios) if cpu_ratios else None,
                       median_rss_ratio=statistics.median(rss_ratios) if rss_ratios else None,
                       differences=differences,
                       statuses=dict(collections.Counter(r["status"] for r in rows if r["method"] == method)))
        summaries.append(summary)
        f.dump(o.directory / "summary.json", summaries)
        print(json.dumps(summary), flush=True)
    for engine in engines.values():
        assert f.engine(Path(engine["path"])) == engine, "Engine changed during measurement"
    assert not any(r["differences"] for r in summaries), "Inspect retained output/work differences"


if __name__ == "__main__":
    main()
