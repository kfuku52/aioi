"""Attribute fixed-root transfer errors to competing reconciliation histories."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "joint_candidate_diagnostics"))
from study import call, event_metrics, generate, read, save, sha
from root_refit import fit
from event_counts import shape
from event_decision_verify import Indicator, SplitIndicator
from masses import SplitMasses, observed_splits

ARMS = ("fitted", "true_eta", "true_transfer", "generating")
ATOL = 2e-9


def read_gzip(path):
    with gzip.open(path, "rt") as handle:
        return [json.loads(line) for line in handle]


def canonical(raw):
    return tuple(tuple(part) for part in json.loads(raw))


def verify_mass(kernel, g, eta, event, categories, log_likelihood):
    def indicator(engine, **kwargs):
        oracle = engine(**kernel.base.arguments, **kwargs)
        score = oracle.evaluate(g, eta)["log_likelihood"]
        return math.expm1(score - log_likelihood)
    exact = indicator(Indicator, target=["T2", *event], tilt=2.)
    assert abs(exact - categories["correct"]) < ATOL
    daughters = sorted(map(list, event[:2]))
    for name, observed in (("duplication", categories["D"]), ("speciation", categories["S"])):
        assert abs(indicator(SplitIndicator, daughters=daughters, event=name) - observed) < ATOL


def event_rows(kernel, case, g, eta, called, log_likelihood, native_max, audit):
    known = set(map(canonical, case["truth"]["T2"]))
    present = observed_splits(g)
    universe = known | called
    results = []
    for event in sorted(universe):
        a, b, _, _ = event
        split = tuple(sorted((a, b)))
        def score_outcomes(expected, maximize):
            score, duplication, speciation, directed, absent = kernel.evaluate(g, eta, split, maximize=maximize)
            assert abs(score - expected) < ATOL, (score, expected, maximize)
            correct = directed.get(event, 0.)
            competitors = {k: v for k, v in directed.items() if k != event}
            aggregate = (lambda values: max(values, default=0.)) if maximize else sum
            wrong = aggregate(v for k, v in competitors.items() if k[:2] == (a, b))
            reversed_mass = aggregate(v for k, v in competitors.items() if k[:2] == (b, a))
            return ({"correct": correct, "wrong_branches": wrong, "reversed": reversed_mass,
                     "D": duplication, "S": speciation, "absent": absent}, directed, competitors)

        categories, directed, competitors = score_outcomes(log_likelihood, False)
        peaks, _, _ = score_outcomes(native_max, True)
        assert abs(sum(categories.values()) - 1.) < ATOL
        top = max(competitors.values(), default=0.)
        row = {"event": event, "true": event in known, "called": event in called, "in_G": split in present,
               "mass": categories, "best_wrong_placement_mass": top,
               "n_placements": len(directed), "strict_best_T2": categories["correct"] > top,
               "relative_max_weight": peaks}
        assert not row["called"] or abs(peaks["correct"] - 1.) < ATOL
        assert row["called"] or peaks["correct"] <= max(v for k, v in peaks.items() if k != "correct") + ATOL
        if audit and event in known:
            verify_mass(kernel, g, eta, event, categories, log_likelihood)
            row["independent_indicator_audit"] = True
        results.append(row)
    return results


def evaluate_case(aioi, iqtree, source, output, row, development, audit):
    case = row["case"]
    timing = {}
    with TemporaryDirectory(dir=output, prefix="family-") as temp:
        path = Path(temp)
        if development:
            inputs = source / "simulation" / "inputs" / case["family"]
        else:
            inputs = path / "inputs"
            inputs.mkdir()
            recreated = generate(iqtree, case, inputs, timing)
            if recreated is None:
                return {"family": case["family"], "status": "simulation_failed", "timing": timing}
            assert recreated["inputs"] == case["inputs"] and recreated["truth"] == case["truth"]
            assert recreated["tree"] == case["tree"]
        assert all(sha(inputs / name) == digest for name, digest in case["inputs"].items())
        tree = path / "truth.nwk"
        tree.write_text(case["tree"])
        g = shape(case["tree"])
        species = (inputs / "species.nwk").read_text()
        mapping = read(inputs / "mapping.json")
        transfer = case["transfer"]
        index = int(case["family"].rsplit("-", 1)[1])
        truth_eta = .2 if index % 2 else 0.
        start = path / "start.json"
        save(start, dict.fromkeys(("duplication", "transfer", "loss"), .1))
        fitted = fit(aioi, inputs, path / "refit", tree, start, 0., "refit", timing)
        records = {"fitted": fitted}
        rate_conditions = {}
        if fitted["status"] == "success":
            fitted_rates = {k: fitted["model"]["dtl_parameters"][k] for k in ("duplication", "transfer", "loss")}
            fitted_eta = fitted["model"]["eta"]
            rate_conditions = {"fitted": (fitted_rates, fitted_eta), "true_eta": (fitted_rates, truth_eta),
                               "true_transfer": (fitted_rates | {"transfer": transfer}, fitted_eta)}
        rate_conditions["generating"] = ({"duplication": .25, "transfer": transfer, "loss": .35}, truth_eta)
        for arm, (rates, eta) in rate_conditions.items():
            if arm != "fitted":
                values = path / f"{arm}.json"
                save(values, rates)
                records[arm] = fit(aioi, inputs, path / arm, tree, values, eta, "fixed", timing)
            trial = records[arm]
            if trial["status"] != "success":
                if timing[arm]["exit_code"] == 2:
                    trial["status"] = "inadmissible_parameters"
                continue
            trial["metrics"] = event_metrics(case, tree, trial["events"])
            called = set(map(canonical, trial["events"]["T2"]))
            kernel = SplitMasses(species, mapping, rates)
            exact = kernel.base.evaluate(g, eta)["log_likelihood"]
            assert abs(exact - trial["scores"]["log_reconciliation"]) < ATOL
            native_max = read(path / ("refit" if arm == "fitted" else arm) / "stdout.log")[
                "traceback"]["replayed_log_weight"]
            trial["target_events"] = event_rows(kernel, case, g, eta, called, exact, native_max, audit)
            targets = trial["target_events"]
            trial["metrics"]["T_recipient_signature"] = trial["metrics"]["T"]
            trial["metrics"]["T"] = [
                sum(row["true"] and row["called"] for row in targets),
                sum(not row["true"] and row["called"] for row in targets),
                sum(row["true"] and not row["called"] for row in targets),
            ]
        for arm in ARMS:
            records.setdefault(arm, {"status": "missing_fitted"})
        return {"family": case["family"], "generator": case["generator"], "status": "success",
                "true_T2": len(case["truth"]["T2"]), "transfer": transfer,
                "truth_eta": truth_eta, "arms": records, "timing": timing}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aioi", required=True, type=Path)
    p.add_argument("--iqtree", required=True, type=Path)
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    p.add_argument("--development", action="store_true")
    a = p.parse_args()
    rows = read_gzip(a.input)
    assert len(rows) == (48 if a.development else 240)
    assert all(row["status"] == "success" for row in rows)
    a.output.mkdir()
    save(a.output / "registration.json", {"design_sha256": sha(HERE / "design.json"),
         "input_sha256": sha(a.input), "aioi_sha256": sha(a.aioi), "iqtree_sha256": sha(a.iqtree),
         "source_sha256": {p.name: sha(p) for p in HERE.glob("*.py")}, "families": [r["family"] for r in rows]})

    def run(item):
        i, row = item
        try:
            return evaluate_case(a.aioi.resolve(), a.iqtree.resolve(), a.archive, a.output, row,
                                 a.development, i % 8 == 0)
        except (AssertionError, ValueError, KeyError, RuntimeError, OSError):
            import traceback
            return {"family": row["family"], "status": "invalid_output", "error": traceback.format_exc()}

    with (a.output / "rows.jsonl").open("x", buffering=1) as out, ThreadPoolExecutor(max_workers=a.workers) as pool:
        for i, row in enumerate(pool.map(run, enumerate(rows)), 1):
            out.write(json.dumps(row, allow_nan=False) + "\n")
            print(i, row["family"], row["status"], row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
