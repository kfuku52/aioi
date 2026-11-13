"""Audit the locked benchmark ledger and recompute decisions from all rows."""
import argparse
from collections import Counter
import json
from pathlib import Path

from run import (DESIGN, METHODS, PAIRS, assess_development, comparison, delta_fpr, read, report,
                 safeguards, select, sha)


def audit(work, design):
    base = work / "development"
    lock = read(base / "threshold-lock.json")
    assert lock["development_rows_sha256"] == sha(base / "rows.jsonl")
    assert lock["design_sha256"] == sha(DESIGN)
    by_phase = {}
    for phase, family_count in (("development", 360), ("confirmation", 480), ("plant", 139)):
        folder = work / phase
        document = read(folder / "summary.json")
        manifest = read(folder / "manifest.json")
        assert document["audit"]["manifest_sha256"] == sha(folder / "manifest.json")
        assert document["audit"]["rows_sha256"] == sha(folder / "rows.jsonl")
        assert document["audit"]["source_sha256"] == sha(Path(__file__).with_name("run.py"))
        assert document["audit"]["binary_sha256"] == {key: design[key.lower()+"_sha256"] for key in ("aioi", "GeneRax")}
        rows = [json.loads(line) for line in (folder / "rows.jsonl").read_text().splitlines()]
        expected = [(r["family"], r["cohort"]) for r in manifest]
        assert expected == [(r["family"], r["cohort"]) for r in rows]
        assert len(expected) == len(set(expected)) == family_count
        counts = Counter()
        gate_counts = Counter()
        negatives = Counter()
        for row in rows:
            methods = set(METHODS if phase != "development" else [m for m in METHODS if m.startswith("aioi_")])
            assert set(row["ordinary"]) == methods
            assert set(row["components"]) == {m for pair in PAIRS.values() for m in pair}
            for kind, outcomes in (("ordinary", row["ordinary"]), ("components", row["components"])):
                for arm, outcome in outcomes.items():
                    counts[outcome["status"]] += 1
                    if outcome["status"] == "success" and arm.startswith("aioi_"):
                        cap = 250_000 if kind == "components" else 500_000
                        assert outcome["evaluations"] <= cap
            for arm, (null, alternative) in PAIRS.items():
                result = select(row["components"], arm, lock["threshold_nats"])
                gate_counts[result["status"]] += 1
                if result["status"] == "success":
                    a, b = (row["components"][m] for m in (null, alternative))
                    assert result["choice"] == (alternative if b["joint"] - a["joint"] > lock["threshold_nats"] else null)
                    assert result["tree_sha256"] == row["components"][result["choice"]]["tree_sha256"]
                    assert result["wall_seconds"] <= 180 and result["evaluations"] <= 500_000
                    negatives[arm] += result["delta_nats"] < -1e-7
        if phase == "development":
            scores, computed = assess_development(rows, design)
            assert scores == document["screens"] and computed == document["lock"]
            assert computed == {k: lock[k] for k in computed}
        else:
            assert lock == document["lock"]
            results = report(rows, lock["threshold_nats"], design)
            assert results == document["results"]
            if phase == "confirmation":
                negatives_only = [r for r in rows if r["cohort"] in ("DL", "DLX")]
                pooled = {m: comparison(negatives_only, m, lock["threshold_nats"], design) for m in PAIRS}
                assert pooled == document["pooled_negative"]
                passed = safeguards(results) and all(
                    delta_fpr(r) <= -.03 and r["paired_95"]["family_T2_call_rate"][1] < 0
                    for r in pooled.values())
                assert passed == document["simulation_gate_pass"]
            else:
                passed = True
                for cohort, group in results.items():
                    positive = cohort.endswith("_positive")
                    label = "correct_direction" if positive else "false_positive"
                    for r in group["comparisons"].values():
                        if r["complete_pairs"] != r["scheduled"]:
                            passed = False
                            continue
                        before, after = (r[key]["labels"].get(label, 0) for key in ("baseline", "gated"))
                        passed &= after >= before if positive else after <= before
                assert passed == document["plant_gate_pass"]
        by_phase[phase] = {"families": family_count, "fits": dict(counts), "gate_outcomes": dict(gate_counts),
                           "negative_likelihood_delta": dict(negatives)}
    return {"status": "verified", "phases": by_phase, "threshold_nats": lock["threshold_nats"],
            "development_pass": lock["development_pass"]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.work, read(DESIGN)), indent=2))
