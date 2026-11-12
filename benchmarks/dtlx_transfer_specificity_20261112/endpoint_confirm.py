"""Validate the fixed endpoint transfer report on new simulated histories."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from crossed import evaluate, native_state, signatures
from run import event_summary, native_events, sha


def count_events(expected, calls):
    tp = sum((expected & calls).values())
    return [tp, sum(calls.values()) - tp, sum(expected.values()) - tp]


def family_row(source, work, binary, case, ordinary):
    family = case["family"]
    if ordinary["status"] != "success":
        return {"family": family, "cohort": case["cohort"], "status": ordinary["status"]}
    state = native_state(source, family, "DTLX")
    calls = signatures(native_events(state["outputs"]["reconciliation_document"])["T2"])
    expected = signatures(case["truth"]["T2"])
    baseline = count_events(expected, calls)
    if baseline != ordinary["T"]:
        raise ValueError(f"Ordinary transfer score mismatch: {family}")
    row = {"family": family, "cohort": case["cohort"], "status": "success",
           "eta": state["model"]["eta"], "baseline_T2": baseline,
           "alternate_T2": baseline, "choice": "not_endpoint"}
    if row["eta"] == 1:
        inputs = source / "inputs" / family
        if any(sha(inputs / path) != fingerprint for path, fingerprint in case["inputs"].items()):
            raise ValueError(f"Input fingerprint differs: {family}")
        replay = evaluate(binary, work, inputs, state, state["model"]["dtl_parameters"], 0)
        row["fixed_zero_status"] = replay["status"]
        if replay["status"] == "infeasible":
            row["choice"] = "zero_infeasible"
        elif replay["status"] == "success":
            row["alternate_T2"] = count_events(expected, signatures(replay["T2"]))
            row["choice"] = "zero_used"
            row["objective_change"] = replay["scores"]["objective_value"] - state["scores"]["objective_value"]
        else:
            row["status"] = replay["status"]
    return row


def summarize(rows, cohort):
    group = [r for r in rows if r["cohort"] == cohort]
    paired = [r for r in group if r["status"] == "success"]
    base, alt = (np.asarray([r[name] for r in paired]) for name in ("baseline_T2", "alternate_T2"))
    draws = np.random.default_rng(221126411).integers(len(paired), size=(10000, len(paired)))
    if cohort == "DL":
        before, after = (data[:, 1] > 0 for data in (base, alt))
        effects = after[draws].mean(axis=1) - before[draws].mean(axis=1)
        points = {"baseline_T2_FPR": float(before.mean()), "alternate_T2_FPR": float(after.mean()),
                  "baseline_false_positive_families": int(before.sum()), "alternate_false_positive_families": int(after.sum())}
    else:
        def f1(tp, fp, fn):
            return 2 * tp / (2 * tp + fp + fn)
        effects = f1(*alt[draws].sum(axis=1).T) - f1(*base[draws].sum(axis=1).T)
        points = {"baseline_T2": event_summary(base), "alternate_T2": event_summary(alt)}
    costs = [r["objective_change"] for r in paired if "objective_change" in r]
    return {
        "families": len(group), "paired_families": len(paired),
        "statuses": dict(Counter(r["status"] for r in group)),
        "choices": dict(Counter(r["choice"] for r in paired)),
        "median_objective_change_nats": float(np.median(costs)) if costs else None,
        "paired_alternate_minus_baseline_95_percent_interval": np.quantile(effects, [.025, .975]).tolist(),
        **points,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--aioi", type=Path, required=True)
    args = parser.parse_args()
    source, output, binary = args.source.resolve(), args.output.resolve(), args.aioi.resolve()
    hashes = json.loads((source / "summary.json").read_text())["hashes"]
    if sha(binary) != hashes["aioi"] or sha(source / "manifest.json") != hashes["manifest"]:
        raise ValueError("Comparison executable or manifest does not match")
    cases = json.loads((source / "manifest.json").read_text())
    ordinary = {r["family"]: r["aioi_DTLX"]
                for r in (json.loads(line) for line in (source / "rows.jsonl").read_text().splitlines())}
    if len(cases) != len(ordinary) or len(cases) != 360:
        raise ValueError("Incomplete six-method panel")
    work = output / "scratch"
    work.mkdir(parents=True, exist_ok=False)
    rows = []
    with (output / "rows.jsonl").open("w", buffering=1) as stream:
        for case in cases:
            row = family_row(source, work, binary, case, ordinary[case["family"]])
            rows.append(row)
            stream.write(json.dumps(row, allow_nan=False) + "\n")
    reports = {cohort: summarize(rows, cohort) for cohort in ("DL", "DTL", "DTLX")}
    negative = reports["DL"]
    positive = [reports[cohort] for cohort in ("DTL", "DTLX")]
    ci = "paired_alternate_minus_baseline_95_percent_interval"
    advance = (
        all(r["paired_families"] == r["families"] == 120 for r in reports.values())
        and negative["alternate_T2_FPR"] <= negative["baseline_T2_FPR"] and negative[ci][1] <= .02
        and all(r["alternate_T2"]["f1"] >= r["baseline_T2"]["f1"] for r in positive)
        and any(r[ci][0] > 0 for r in positive)
    )
    (output / "summary.json").write_text(json.dumps({
        "advance": advance, "source_hashes": hashes, "cohorts": reports,
    }, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
