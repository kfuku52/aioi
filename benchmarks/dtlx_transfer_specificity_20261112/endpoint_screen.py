"""Screen a fixed-state zero-eta transfer list when the fit reached eta=1."""
from collections import Counter
import gzip
import json
from pathlib import Path

from run import event_summary, matched_counts, t_signature

VALIDATION = Path(__file__).resolve().parents[2] / "docs/validation"


def gz_json(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def crossed_arms(path):
    records = {}
    for line in gzip.decompress(path.read_bytes()).splitlines():
        row = json.loads(line)
        if row["tree"] == row["rates"] == "DTLX":
            arms = records.setdefault(row["family"], {})
            if row["x"] in arms:
                raise ValueError(f"Repeated fitted DTLX state for {row['family']}")
            arms[row["x"]] = row
    if any(set(v) != {"zero", "fitted"} for v in records.values()):
        raise ValueError("Missing an endpoint comparison")
    return records


def select(arms):
    fitted, zero = arms["fitted"], arms["zero"]
    if fitted["status"] != "success":
        raise ValueError("Missing original DTLX fit")
    if fitted["eta"] != 1:
        return fitted, "interior"
    if zero["status"] == "infeasible":
        return fitted, "zero_infeasible"
    if zero["status"] != "success":
        raise ValueError("Unexpected alternate status")
    return zero, "zero_used"


def measure(records, key, truth=None):
    choices = Counter()
    baseline, alternate, costs = [], [], []
    for family, arms in sorted(records.items()):
        before = arms["fitted"]
        after, choice = select(arms)
        choices[choice] += 1
        if choice == "zero_used":
            costs.append({"family": family, "delta_log_likelihood":
                          after["scores"]["objective_value"] - before["scores"]["objective_value"]})
        if truth is None:
            baseline.append(bool(before[key]))
            alternate.append(bool(after[key]))
        else:
            expected = list(map(t_signature, truth[family]))
            baseline.append(matched_counts(expected, list(map(t_signature, before[key]))))
            alternate.append(matched_counts(expected, list(map(t_signature, after[key]))))
    report = {"families": len(records), "choices": dict(choices), "objective_changes": costs}
    if truth is None:
        report.update(baseline_transfer_positive=sum(baseline), alternate_transfer_positive=sum(alternate))
    else:
        report.update(baseline_T2=event_summary(baseline), alternate_T2=event_summary(alternate))
    return report


def main():
    truth = {case["family"]: case["truth"]["T2"] for case in
             gz_json(VALIDATION / "dtlx-transfer-specificity-20261112/manifest.json.gz")}
    simulation = crossed_arms(VALIDATION / "dtlx-transfer-specificity-crossed-20261112/rows.jsonl.gz")
    plants = crossed_arms(VALIDATION / "natural-hgt-heldout-crossed-20261112/rows.jsonl.gz")
    reports = {
        cohort: measure({k: v for k, v in simulation.items() if v["fitted"]["cohort"] == cohort}, "T2", truth)
        for cohort in ("DTL", "DTLX")
    }
    reports.update({
        cohort: measure({k: v for k, v in plants.items() if v["fitted"]["cohort"] == cohort}, "transfers")
        for cohort in ("grass", "dodder")
    })
    if [r["families"] for r in reports.values()] != [120, 120, 34, 100]:
        raise ValueError("Cohort denominators differ from the preregistration")
    transfer = [reports[cohort] for cohort in ("DTL", "DTLX")]
    vertical = [reports[cohort] for cohort in ("grass", "dodder")]
    advance = (
        any(r["alternate_T2"]["tp"] > r["baseline_T2"]["tp"] for r in transfer)
        and all(r["alternate_T2"]["f1"] >= r["baseline_T2"]["f1"] for r in transfer)
        and all(r["alternate_transfer_positive"] <= r["baseline_transfer_positive"] for r in vertical)
    )
    print(json.dumps({"advance": advance, "cohorts": reports}, indent=2))


if __name__ == "__main__":
    main()
