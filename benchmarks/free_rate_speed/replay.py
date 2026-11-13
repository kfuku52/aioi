from concurrent.futures import ThreadPoolExecutor
import argparse
import collections
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import platform

root = Path.cwd()
sys.path.insert(0, str(root / "benchmarks/natural_hgt_20261111"))
from run_pilot import execute


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


p = argparse.ArgumentParser()
p.add_argument("original", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--baseline", type=Path, required=True)
p.add_argument("--candidate", type=Path, required=True)
p.add_argument("--plant-only", action="store_true")
p.add_argument("--profile", action="store_true")
p.add_argument("--families", nargs="+", help="Restrict to named registered families")
p.add_argument("--modifier", choices=("R4", "R4+I"), help="Measure one modifier")
a = p.parse_args()
binaries = {k: getattr(a, k).resolve() for k in ("baseline", "candidate")}
a.output.mkdir()
sources = {
    x["family"]: x
    for x in read(a.original / "simulation/manifest.json")
    + read(a.original / "plant/manifest.json")
}
rows = {
    x["family"]: x
    for x in map(
        json.loads, (a.original / "simulation/rows.jsonl").read_text().splitlines()
    )
}
plant = read(a.original / "plant/summary.json")["results"]
rows[plant["family"]] = plant
families = [
    f"{g}-{i:03d}"
    for g in ("gamma", "free", "free_invariant")
    for i in (8, 11, 12, 15, 68, 71, 72, 75)
]
if a.families is not None:
    if (
        a.plant_only
        or len(set(a.families)) != len(a.families)
        or not set(a.families) <= set(rows)
    ):
        p.error("Use unique registered family names with --families")
    families = a.families
cases = [
    (f, m)
    for f in ([plant["family"]] if a.plant_only else families)
    for m in ("R4", "R4+I")
]
if a.modifier:
    cases = [(family, model) for family, model in cases if model == a.modifier]


def pair(i, key):
    family, method = key
    argv = rows[family]["search"][method]["argv"]
    source = sources[family]
    input_path = Path(argv[argv.index("--alignment") + 1]).parent
    assert all(sha(input_path / name) == h for name, h in source["inputs"].items())
    result = {"family": family, "model": method, "inputs": source["inputs"], "runs": {}}
    for version in tuple(binaries) if i % 2 == 0 else tuple(reversed(binaries)):
        prefix = a.output / family / method / version / "aioi"
        prefix.parent.mkdir(parents=True)
        command = argv.copy()
        command[0] = str(binaries[version])
        command[command.index("--prefix") + 1] = str(prefix)
        if a.profile:
            command += ["--profile-timing", str(prefix.with_suffix(".timing.json"))]
        run = execute(command, prefix.parent)
        rc = run["exit_code"]
        run.update(
            argv=command,
            status=next(iter(run["limit_reason"]), None)
            or (
                "timeout"
                if run["wall_seconds"] > 180
                else {0: "success", 6: "partial"}.get(rc, "failed")
            ),
        )
        if prefix.with_suffix(".run.json").exists():
            value = read(prefix.with_suffix(".run.json"))
            search = value["search"]
            run.update(
                scores=value["scores"],
                fitted_model=value["model"],
                search=search,
                reconciliation_state_sha256=value.get("reconciliation_state_sha256"),
                history=value.get("outputs", {}).get("reconciliation_document"),
                event_inference=value.get("event_inference"),
                tree_sha256=sha(prefix.with_suffix(".gene_tree.nwk")),
                trace_sha256=sha(prefix.with_suffix(".search.jsonl")),
            )
        result["runs"][version] = run
    before, after = (result["runs"][v] for v in binaries)
    if "scores" in before and "scores" in after:
        result["differences"] = [
            k
            for k in (
                "status",
                "scores",
                "fitted_model",
                "search",
                "reconciliation_state_sha256",
                "history",
                "event_inference",
                "tree_sha256",
                "trace_sha256",
            )
            if before[k] != after[k]
        ]
    print(
        family,
        method,
        before["status"],
        after["status"],
        round(before["cpu_seconds"], 2),
        round(after["cpu_seconds"], 2),
        result.get("differences"),
        flush=True,
    )
    return result


with (
    (a.output / "rows.jsonl").open("w", buffering=1) as ledger,
    ThreadPoolExecutor(max_workers=1 if a.plant_only else 4) as pool,
):
    for row in pool.map(lambda v: pair(*v), enumerate(cases)):
        ledger.write(json.dumps(row, allow_nan=False) + "\n")
records = [json.loads(x) for x in (a.output / "rows.jsonl").read_text().splitlines()]
report = {
    "host": platform.platform(),
    "binaries": {k: sha(v) for k, v in binaries.items()},
    "groups": {},
}
for group, selected in [
    ("all", records),
    *[(m, [r for r in records if r["model"] == m]) for m in ("R4", "R4+I")],
]:
    matches = [r for r in selected if r.get("differences") == []]
    report["groups"][group] = {
        "cases": len(selected),
        "exact": len(matches),
        "statuses": {
            v: dict(collections.Counter(r["runs"][v]["status"] for r in selected))
            for v in binaries
        },
        "paired_ratios_candidate_to_baseline": {
            metric: median(
                [
                    r["runs"]["candidate"][metric] / r["runs"]["baseline"][metric]
                    for r in matches
                ]
            )
            if matches
            else None
            for metric in ("wall_seconds", "cpu_seconds", "peak_rss_bytes")
        },
        "all_attempt_cpu_ratio": median(
            r["runs"]["candidate"]["cpu_seconds"] / r["runs"]["baseline"]["cpu_seconds"]
            for r in selected
        )
        if selected
        else None,
    }
(a.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
