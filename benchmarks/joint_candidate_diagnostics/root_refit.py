"""Diagnose parameter-boundary effects on the generating rooted tree."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from study import call, event_metrics, native_args, native_events, read, save, sha


def fit(aioi, inputs, path, tree, rates, eta, arm, timing):
    path.mkdir()
    argv = native_args(aioi, inputs, tree, rates, eta, "off") + ["--traceback-mode", "viterbi_derivation"]
    if arm == "refit":
        argv[argv.index("--parameter-mode") + 1] = "ml"
        argv[argv.index("--x-rate") + 1] = "auto"
    status = call(argv, path, timing)
    data = read(path / "stdout.log") if timing[path.name]["exit_code"] in (0, 4, 6) else None
    if status != "success":
        return {"status": "no_legal_history" if timing[path.name]["exit_code"] == 4 else status}
    search = data["search"]
    evaluations = search["evaluations"] + search["final_verification_evaluations"]
    evaluations += (data["parameter_diagnostics"] or {}).get("diagnostic_evaluations", 0)
    assert evaluations <= 500000
    return {"status": status, "evaluations": evaluations, "scores": data["scores"],
            "model": {k: data["model"][k] for k in ("eta", "dtl_parameters")},
            "events": native_events(data["outputs"]["reconciliation_document"])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--development", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    rows = [json.loads(line) for line in (args.development / "rows.jsonl").open()]
    assert len(rows) == 48 and all(r["status"] == "success" for r in rows)
    assert read(args.development / "registration.json")["aioi_sha256"] == sha(args.aioi)
    results = []
    for row in rows:
        case, fixed = row["case"], row["fixed_rates"]
        inputs = args.archive / "simulation" / "inputs" / row["family"]
        assert all(sha(inputs / name) == digest for name, digest in case["inputs"].items())
        timing = {}
        with TemporaryDirectory(prefix="family-") as temp:
            path = Path(temp)
            tree = path / "truth.nwk"
            tree.write_text(case["tree"])
            fixed_rates = path / "fixed.json"
            save(fixed_rates, {k: fixed[k] for k in ("duplication", "transfer", "loss")})
            initial_rates = path / "initial.json"
            save(initial_rates, dict.fromkeys(("duplication", "transfer", "loss"), .1))
            result = {"family": row["family"], "transfer": row["transfer"], "timing": timing}
            for arm, rates in (("fixed", fixed_rates), ("refit", initial_rates)):
                trial = fit(args.aioi.resolve(), inputs, path / arm, tree, rates, fixed["eta"], arm, timing)
                if trial["status"] == "success":
                    trial["metrics"] = event_metrics(case, tree, trial.pop("events"))
                result[arm] = trial
            if result["fixed"]["status"] == result["refit"]["status"] == "success":
                a, b = (result[arm]["scores"]["log_sequence"] for arm in ("fixed", "refit"))
                assert abs(a - b) < 1e-8
            results.append(result)
    counts = {}
    for arm in ("fixed", "refit"):
        good = [r for r in results if r[arm]["status"] == "success"]
        counts[arm] = {
            "statuses": dict(Counter(r[arm]["status"] for r in results)),
            "T2": [sum(r[arm]["metrics"]["T"][i] for r in good) for i in range(3)],
            "negative_family_FP": [
                sum(r["transfer"] == 0 and r[arm]["metrics"]["T"][1] > 0 for r in good),
                sum(r["transfer"] == 0 for r in good),
            ],
            "D": [sum(r[arm]["metrics"]["D"][i] for r in good) for i in range(2)],
            "X": [sum(r[arm]["metrics"]["X_counts"][i] for r in good) for i in range(3)],
            "T_zero": sum(r[arm]["model"]["dtl_parameters"]["transfer"] == 0 for r in good),
        }
    payload = {"families": len(rows), "design_sha256": sha(Path(__file__).with_name("root_refit_design.json")),
               "aioi_sha256": sha(args.aioi), "counts": counts, "rows": results}
    args.output.write_bytes(gzip.compress(json.dumps(payload, allow_nan=False).encode(), mtime=0))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
