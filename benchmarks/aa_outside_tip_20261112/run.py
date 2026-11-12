"""Paired full-search timing for an exact amino-acid outside-message shortcut."""
import argparse
import json
from pathlib import Path
import runpy
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "branch_endpoint_20261112"))
from compare import equivalent, fit, prepare as prepare_yeast, sha


def cases_for(panel, archive, output):
    if panel == "yeast":
        return prepare_yeast(archive, output)
    plant = runpy.run_path(str(HERE.parent / "root_eta_endpoint_20261112" / "compare.py"))
    design = json.loads((HERE.parent / "root_eta_endpoint_20261112" / "design.json").read_text())
    return [case for case in plant["prepare"](archive, output, design["input_sha256"])
            if case["family"].startswith("dodder-")]


def summarize(rows):
    timed = [row for row in rows if row["repetition"] > 0
             and all(row[arm]["status"] == "success" for arm in ("baseline", "candidate"))]
    profiles = [row for row in rows if row["repetition"] == 0
                and all(row[arm]["status"] == "success" for arm in ("baseline", "candidate"))]
    summary = {
        "pairs": len(rows), "timed_pairs": len(timed), "profiled_pairs": len(profiles),
        "mismatch": [[r["family"], r["model"], r["repetition"]] for r in rows
                     if not equivalent(r["baseline"], r["candidate"])],
        "unsuccessful": [[r["family"], r["model"], r["repetition"], arm, r[arm]["status"]]
                         for r in rows for arm in ("baseline", "candidate") if r[arm]["status"] != "success"],
    }
    for measure in ("cpu_seconds", "wall_seconds", "peak_rss_bytes"):
        ratios = [r["candidate"][measure] / r["baseline"][measure] for r in timed]
        summary[measure + "_median_ratio"] = median(ratios) if ratios else None
    summary["cpu_median_by_family_model"] = {
        f"{family}/{model}": median(
            row["candidate"]["cpu_seconds"] / row["baseline"]["cpu_seconds"]
            for row in timed if (row["family"], row["model"]) == (family, model)
        ) for family, model in sorted({(r["family"], r["model"]) for r in timed})
    }
    summary["edge_outside_profile_ratios"] = [{
        "family": row["family"], "model": row["model"],
        **{
            key: row["candidate"]["timing"]["phases"]["edge_outside"][key]
            / row["baseline"]["timing"]["phases"]["edge_outside"][key]
            for key in ("inclusive_seconds", "exclusive_seconds")
        },
    } for row in profiles]
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--panel", choices=("plant", "yeast"), required=True)
    args = parser.parse_args()
    binaries = {"baseline": args.baseline.resolve(), "candidate": args.candidate.resolve()}
    fingerprints = {arm: sha(path) for arm, path in binaries.items()}
    if fingerprints["baseline"] == fingerprints["candidate"]:
        raise ValueError("The baseline and candidate executables have identical SHA-256")
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    cases = cases_for(args.panel, args.archive, output)
    models = ("DTLX",) if args.panel == "plant" else ("DTL", "DTLX")
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as log:
        for index, case in enumerate(cases):
            name = case["family"]
            for model_index, model in enumerate(models):
                for rep in range(4):
                    row = {"family": name, "model": model, "repetition": rep}
                    order = list(binaries)
                    if (index + model_index + rep) % 2:
                        order.reverse()
                    for arm in order:
                        row[arm] = fit(binaries[arm], model, case, output / "inputs" / name,
                                       output / name / model / str(rep) / arm, profile=rep == 0)
                    log.write(json.dumps(row, allow_nan=False) + "\n")
                    rows.append(row)
                print(name, model, flush=True)
    summary = summarize(rows)
    summary.update(binaries=fingerprints, archive_sha256=sha(args.archive))
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
