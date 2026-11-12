"""Profile the cost of DTLX root-eta scoring on plant controls."""
import argparse
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "branch_endpoint_20261112"))
from compare import INPUTS, fit, sha


def prepare(archive, output, expected):
    if sha(archive) != expected:
        raise ValueError("The held-out input archive does not match the registration")
    chosen = []
    with ZipFile(archive) as zipped:
        for cohort in ("grass", "dodder"):
            manifest = json.loads(zipped.read(f"{cohort}/manifest.json"))
            cases = sorted(manifest["families"], key=lambda c: (c["leaves"] * c["sites"], c["family"]))
            for j in range(6):
                case = cases[j * (len(cases) - 1) // 5]
                target = output / "inputs" / case["family"]
                target.mkdir(parents=True)
                for filename in INPUTS:
                    path = target / filename
                    path.write_bytes(zipped.read(f"{cohort}/{case['family']}/{filename}"))
                    if sha(path) != case["inputs"][filename]:
                        raise ValueError(f"Input checksum differs: {path}")
                chosen.append(case)
    return chosen


def summarize(rows):
    profiled = []
    unsuccessful = []
    for row in rows:
        record = row["baseline"]
        if record["status"] != "success":
            unsuccessful.append((row["family"], record["status"]))
            continue
        phases = record["timing"]["phases"]
        profiles = phases["root_eta_profile"]["calls"]
        calls = phases["reconciliation_evaluate"]["calls"]
        time = phases["run"]["inclusive_seconds"]
        eta_time = phases["root_eta_profile"]["inclusive_seconds"]
        profiled.append({
            "family": row["family"], "profiles": profiles, "reconciliation_calls": calls,
            "max_removable_call_fraction": 2 * profiles / calls if calls else 0,
            "inclusive_root_eta_seconds": eta_time, "inclusive_run_seconds": time,
            "root_eta_time_fraction": eta_time / time,
            "exclusive_phase_fractions": {
                key: value["exclusive_seconds"] / time for key, value in phases.items()
            },
        })
    return {
        "profiled": profiled,
        "unsuccessful": unsuccessful,
        "median_upper_call_fraction": median(row["max_removable_call_fraction"] for row in profiled),
        "median_root_eta_time_fraction": median(row["root_eta_time_fraction"] for row in profiled),
        "max_root_eta_time_fraction": max(row["root_eta_time_fraction"] for row in profiled),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--model", choices=("DTL", "DTLX"), default="DTLX")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    design = json.loads((HERE / "design.json").read_text())
    cases = prepare(args.archive, output, design["input_sha256"])
    baseline = args.baseline.resolve()
    cases = [cases[i] for i in (0, 2, 5, 6, 8, 11)]
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as log:
        for case in cases:
            name = case["family"]
            record = fit(baseline, args.model, case, output / "inputs" / name,
                         output / name / "0" / "baseline", profile=True)
            row = {"family": name, "rep": 0, "baseline": record}
            log.write(json.dumps(row, allow_nan=False) + "\n")
            rows.append(row)
            print(f"{name} done", flush=True)
    summary = summarize(rows)
    summary["binaries"] = {"baseline": sha(baseline)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
